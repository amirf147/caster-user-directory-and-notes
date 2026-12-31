# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Thread-Safe Resource Registry & Live Dragonfly DictList Factory

Provides:
- Per-rule `dragonfly.DictList` instances so every grammar owns its own list.
- Live hot-reloading into Kaldi via `with dl: dl.set(mapping)`.
- Background `st_mtime_ns` polling so manual TOML edits propagate automatically.
- Collision checking for Quick-Add validation.
- Backward-compatible mapping proxies for `environment_variables.py`.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
import threading
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from dragonfly import DictList

try:
    from castervoice.lib import printer
except Exception:  # pragma: no cover - standalone test fallback

    class _FallbackPrinter:
        @staticmethod
        def out(msg: str) -> None:
            print(msg)

    printer = _FallbackPrinter()

from caster_user_content.resources.models import (
    CommandResource,
    DirectoryResource,
    FileResource,
    Resource,
    SnippetResource,
    VariableResolver,
    WebsiteResource,
)
from caster_user_content.resources.spec_expander import expand_spoken_spec
from caster_user_content.resources.store import ResourceSnapshot, ResourceStore


def _install_kaldi_update_list_compat() -> None:
    """
    Guard against an upstream Dragonfly `KaldiCompiler.update_list` bug.

    Dragonfly's `IntegerRef` / `ShortIntegerRef` share a global internal list
    (`_MagnitudeIntBuilder_empty`) across grammars. When any subsequent grammar
    with an integer ref loads, `Grammar.load()` triggers `update_list()` on that
    shared list. Upstream `KaldiCompiler.update_list(self, lst, grammar)` passes
    the triggering `grammar` instead of `kaldi_rule.parent_grammar` when
    recompiling rules from other grammars, causing `GrammarError: Cannot add
    list while loaded.` for any rule that combines `IntegerRef` with `DictListRef`.
    """
    try:
        from dragonfly.engines.backend_kaldi.compiler import KaldiCompiler
    except Exception:
        return

    if getattr(KaldiCompiler.update_list, "_caster_parent_grammar_fix", False):
        return

    def _patched_update_list(self, lst, grammar):
        lst_kaldi_rules = list(self.kaldi_rules_by_listreflist_dict.get(id(lst), ()))
        for kaldi_rule in lst_kaldi_rules:
            target_grammar = getattr(kaldi_rule, "parent_grammar", None) or grammar
            with kaldi_rule.reload():
                self._compile_rule_root(kaldi_rule.parent_rule, target_grammar, kaldi_rule)

    _patched_update_list._caster_parent_grammar_fix = True
    KaldiCompiler.update_list = _patched_update_list


_install_kaldi_update_list_compat()


@dataclass(frozen=True)
class CollisionInfo:
    """Represents a spoken phrase collision inside a target projection."""

    phrase: str
    projection: str
    existing_id: str
    existing_label: str


class LiveProjectionDict(Mapping):
    """Read-only mapping proxy delegating live reads to `ResourceRegistry`."""

    def __init__(self, registry: ResourceRegistry, projection: str):
        self._registry = registry
        self._projection = projection

    def _data(self) -> Dict[str, Any]:
        return self._registry.get_projection(self._projection)

    def __getitem__(self, key: str) -> Any:
        return self._data()[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self._data())

    def __len__(self) -> int:
        return len(self._data())

    def __repr__(self) -> str:
        return f"LiveProjectionDict({self._projection!r}, {len(self._data())} entries)"

    def copy(self) -> Dict[str, Any]:
        return dict(self._data())


class ResourceRegistry:
    """Central in-memory projection engine for Caster resources."""

    def __init__(self, store: Optional[ResourceStore] = None, auto_watch: bool = False, watch_interval: float = 1.5):
        self.store = store or ResourceStore()
        self._lock = threading.RLock()
        self._snapshot: ResourceSnapshot = ResourceSnapshot()
        self._resolver: VariableResolver = VariableResolver()
        self._last_mtime_ns: Optional[int] = None
        self._projections: Dict[str, Dict[str, Any]] = {}
        self._projection_owners: Dict[str, Dict[str, Tuple[str, str]]] = {}
        # List of (projection_name, DictList) pairs; each rule gets its own DictList.
        self._subscriptions: List[Tuple[str, DictList]] = []
        self._stop_event = threading.Event()
        self._watch_thread: Optional[threading.Thread] = None
        self._watch_interval = watch_interval

        self.reload(force=True, log=False)
        if auto_watch:
            self.start_watcher(interval=watch_interval)

    @property
    def snapshot(self) -> ResourceSnapshot:
        with self._lock:
            return self._snapshot

    @property
    def resolver(self) -> VariableResolver:
        with self._lock:
            return self._resolver

    def _build_projections(
        self, snapshot: ResourceSnapshot, resolver: VariableResolver
    ) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, Dict[str, Tuple[str, str]]]]:
        projections: Dict[str, Dict[str, Any]] = {
            "cli_paths": {},
            "explorer_paths": {},
            "caster_file_paths": {},
            "caster_file_names": {},
            "websites": {},
            "windows_app_aliases": {},
            "programs": {},
            "phone_apps": {},
            "executables": {},
            "run_commands": {},
            "github_repos": {},
            "antigravity_projects": {},
            "insertable_text": {},
        }
        owners: Dict[str, Dict[str, Tuple[str, str]]] = {k: {} for k in projections}

        def _put(proj: str, phrase: str, value: Any, res_id: str, label: str) -> None:
            projections[proj][phrase] = value
            owners[proj][phrase] = (res_id, label)

        # Directories -> cli_paths, explorer_paths, optional antigravity_projects & insertable_text
        dir_by_id: Dict[str, DirectoryResource] = {}
        for d in snapshot.directories:
            dir_by_id[d.id] = d
            resolved = d.resolve(resolver)
            ag_name = Path(resolved).name if resolved else ""
            for phrase in d.expanded_spoken_forms():
                if "cli" in d.scopes:
                    _put("cli_paths", phrase, resolved, d.id, d.path)
                if "explorer" in d.scopes:
                    _put("explorer_paths", phrase, resolved, d.id, d.path)
                if "antigravity" in d.scopes and ag_name:
                    _put("antigravity_projects", phrase, ag_name, d.id, ag_name)
                if "insertable" in d.scopes:
                    _put("insertable_text", phrase, resolved, d.id, d.path)

        # Files -> caster_file_paths, caster_file_names, and optional cli/explorer/insertable
        for f in snapshot.files:
            resolved = f.resolve(resolver)
            fname = f.filename(resolver)
            for phrase in f.expanded_spoken_forms():
                if "editor" in f.scopes:
                    _put("caster_file_paths", phrase, resolved, f.id, fname or f.path)
                if "ide_quick_open" in f.scopes and fname:
                    _put("caster_file_names", phrase, fname, f.id, fname)
                if "cli" in f.scopes:
                    _put("cli_paths", phrase, resolved, f.id, f.path)
                if "explorer" in f.scopes:
                    _put("explorer_paths", phrase, resolved, f.id, f.path)
                if "insertable" in f.scopes:
                    _put("insertable_text", phrase, resolved, f.id, f.path)

        # Websites -> websites, optional insertable_text
        for w in snapshot.websites:
            resolved = w.resolve(resolver)
            for phrase in w.expanded_spoken_forms():
                _put("websites", phrase, resolved, w.id, resolved)
                if w.insertable:
                    _put("insertable_text", phrase, resolved, w.id, resolved)

        # Applications -> windows_app_aliases (grouped by priority), programs, phone_apps
        alias_buckets: Dict[str, List[Tuple[int, str, str]]] = {}
        for app in snapshot.applications:
            if app.platform == "phone":
                target = app.start_menu_query or app.display_name
                for phrase in app.expanded_spoken_forms():
                    _put("phone_apps", phrase, target, app.id, app.display_name)
                continue

            if app.start_menu_query:
                for phrase in app.expanded_spoken_forms():
                    _put("programs", phrase, app.start_menu_query, app.id, app.display_name)

            for alias in app.expanded_window_aliases():
                alias_buckets.setdefault(alias, []).append((app.window_alias_priority, app.id, app.display_name))

        for alias, entries in alias_buckets.items():
            entries.sort(key=lambda item: item[0])
            names = [item[2] for item in entries]
            val: Any = names[0] if len(names) == 1 else names
            _put("windows_app_aliases", alias, val, entries[0][1], ", ".join(names))

        # Commands -> executables, run_commands
        for cmd in snapshot.commands:
            resolved = cmd.resolve(resolver)
            for phrase in cmd.expanded_spoken_forms():
                if "powershell" in cmd.shell_scopes or "cmd" in cmd.shell_scopes:
                    _put("executables", phrase, resolved, cmd.id, resolved)
                if "run" in cmd.shell_scopes:
                    _put("run_commands", phrase, resolved, cmd.id, resolved)

        # Projects -> github_repos, antigravity_projects (resolving linked directory_id fallback)
        for proj in snapshot.projects:
            linked_dir = dir_by_id.get(proj.directory_id) if proj.directory_id else None
            ag_name = proj.antigravity_name
            if not ag_name and linked_dir is not None:
                resolved_dir = linked_dir.resolve(resolver)
                ag_name = Path(resolved_dir).name if resolved_dir else ""
            if proj.repo_name:
                for phrase in proj.expanded_github_spoken():
                    _put("github_repos", phrase, proj.repo_name, proj.id, proj.repo_name)
            if ag_name:
                for phrase in proj.expanded_antigravity_spoken():
                    _put("antigravity_projects", phrase, ag_name, proj.id, ag_name)

        # Snippets -> insertable_text (explicit snippets take precedence over cross-projected entries)
        for snip in snapshot.snippets:
            resolved = snip.resolve(resolver)
            preview = resolved.replace("\n", " ")[:60]
            for phrase in snip.expanded_spoken_forms():
                _put("insertable_text", phrase, resolved, snip.id, preview)

        return projections, owners

    def reload(self, force: bool = False, log: bool = False) -> bool:
        """
        Reload `resources.toml` if modified (or when `force=True`) and push updates
        to every subscribed per-rule Dragonfly `DictList`.
        """
        current_mtime = self.store.get_mtime_ns()
        with self._lock:
            if not force and current_mtime == self._last_mtime_ns:
                return False

            snapshot = self.store.load()
            resolver = VariableResolver(snapshot.variables)
            projections, owners = self._build_projections(snapshot, resolver)

            self._snapshot = snapshot
            self._resolver = resolver
            self._projections = projections
            self._projection_owners = owners
            self._last_mtime_ns = current_mtime
            subs = list(self._subscriptions)

        updated_count = 0
        for proj_name, dl in subs:
            new_map = projections.get(proj_name, {})
            if dict(dl) != new_map:
                try:
                    grammar = getattr(dl, "_grammar", None)
                    if grammar is not None and not getattr(grammar, "loaded", False):
                        dict.clear(dl)
                        dict.update(dl, new_map)
                    else:
                        with dl:
                            dl.set(new_map)
                    updated_count += 1
                except Exception as exc:
                    printer.out(f"ResourceRegistry: Failed to update DictList '{dl.name}': {exc}")

        if log:
            total = len(snapshot.all_resources())
            printer.out(f"ResourceRegistry: Loaded {total} resources (updated {updated_count} live DictLists).")
        return True

    def dict_list(self, projection: str, owner: str) -> DictList:
        """
        Create and subscribe a dedicated `dragonfly.DictList` for a specific rule.
        Each rule must own its own `DictList` because Dragonfly binds `ListBase._grammar`
        to a single grammar instance.
        """
        with self._lock:
            if projection not in self._projections:
                raise KeyError(f"Unknown resource projection: {projection!r}")
            initial = dict(self._projections[projection])
            dl = DictList(f"res_{projection}_{owner}", initial)
            self._subscriptions.append((projection, dl))
            return dl

    def get_projection(self, projection: str) -> Dict[str, Any]:
        with self._lock:
            if projection not in self._projections:
                raise KeyError(f"Unknown resource projection: {projection!r}")
            return dict(self._projections[projection])

    def as_dict_proxy(self, projection: str) -> LiveProjectionDict:
        """Return a read-only live mapping proxy for backward compatibility."""
        with self._lock:
            if projection not in self._projections:
                raise KeyError(f"Unknown resource projection: {projection!r}")
        return LiveProjectionDict(self, projection)

    def get_variable(self, name: str, default: Optional[str] = None) -> Optional[str]:
        with self._lock:
            if name not in self._snapshot.variables:
                return default
            return self._resolver.resolve(self._snapshot.variables[name])

    def get_path(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """Look up a resolved filesystem path by spoken phrase or resource id."""
        low = (key or "").strip().lower()
        with self._lock:
            for proj in ("cli_paths", "explorer_paths", "caster_file_paths"):
                if low in self._projections[proj]:
                    return str(self._projections[proj][low])
            item = self._snapshot.get_by_id(key)
            if isinstance(item, (DirectoryResource, FileResource)):
                return item.resolve(self._resolver)
        return default

    def get_command(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """Look up a resolved shell executable or Run command by spoken phrase or id."""
        low = (key or "").strip().lower()
        with self._lock:
            for proj in ("executables", "run_commands"):
                if low in self._projections[proj]:
                    return str(self._projections[proj][low])
            item = self._snapshot.get_by_id(key)
            if isinstance(item, CommandResource):
                return item.resolve(self._resolver)
        return default

    def get_website(self, key: str, default: Optional[str] = None) -> Optional[str]:
        low = (key or "").strip().lower()
        with self._lock:
            if low in self._projections["websites"]:
                return str(self._projections["websites"][low])
            item = self._snapshot.get_by_id(key)
            if isinstance(item, WebsiteResource):
                return item.resolve(self._resolver)
        return default

    def get_snippet(self, key: str, default: Optional[str] = None) -> Optional[str]:
        low = (key or "").strip().lower()
        with self._lock:
            if low in self._projections["insertable_text"]:
                return str(self._projections["insertable_text"][low])
            item = self._snapshot.get_by_id(key)
            if isinstance(item, SnippetResource):
                return item.resolve(self._resolver)
        return default

    def get_windows_app_names(self) -> Set[str]:
        """Return all known Windows window title substrings for `app_switcher.py`."""
        names: Set[str] = set()
        with self._lock:
            for app in self._snapshot.applications:
                if app.platform != "windows":
                    continue
                if app.window_titles:
                    names.update(app.window_titles)
                elif app.display_name and app.window_aliases:
                    names.add(app.display_name)
        return names

    def get_tab_switch_apps(self, mode: str) -> List[str]:
        """Return window title identifiers using the specified tab-switch shortcut mode."""
        out: List[str] = []
        with self._lock:
            for app in self._snapshot.applications:
                if app.platform == "windows" and app.tab_switch_mode == mode:
                    if app.window_titles:
                        for t in app.window_titles:
                            if t not in out:
                                out.append(t)
                    elif app.display_name and app.display_name not in out:
                        out.append(app.display_name)
        return out

    def get_exe_match_map(self) -> Dict[str, List[str]]:
        """Map lowercase executable basenames to matching lowercase display names/titles."""
        mapping: Dict[str, List[str]] = {}
        with self._lock:
            for app in self._snapshot.applications:
                if app.platform != "windows" or not app.exe_names:
                    continue
                candidates: List[str] = []
                if app.display_name:
                    candidates.append(app.display_name.lower())
                for t in app.window_titles:
                    tl = t.lower()
                    if tl not in candidates:
                        candidates.append(tl)
                for exe in app.exe_names:
                    el = exe.lower()
                    bucket = mapping.setdefault(el, [])
                    for c in candidates:
                        if c not in bucket:
                            bucket.append(c)
        return mapping

    def find_collisions(
        self,
        spoken_specs: Iterable[str],
        projections: Iterable[str],
        exclude_id: Optional[str] = None,
    ) -> List[CollisionInfo]:
        """Detect existing spoken phrase collisions in the specified target projections."""
        phrases: List[str] = []
        for spec in spoken_specs:
            phrases.extend(expand_spoken_spec(spec))

        collisions: List[CollisionInfo] = []
        with self._lock:
            for proj in projections:
                owner_map = self._projection_owners.get(proj, {})
                for phrase in phrases:
                    if phrase in owner_map:
                        existing_id, label = owner_map[phrase]
                        if exclude_id and existing_id == exclude_id:
                            continue
                        collisions.append(
                            CollisionInfo(
                                phrase=phrase,
                                projection=proj,
                                existing_id=existing_id,
                                existing_label=label,
                            )
                        )
        return collisions

    def upsert(self, resource: Resource, log: bool = False) -> None:
        """Persist a resource change and immediately hot-reload live DictLists."""
        self.store.upsert(resource)
        self.reload(force=True, log=log)

    def delete(self, resource_id: str, log: bool = False) -> bool:
        """Delete a resource by id and immediately hot-reload live DictLists."""
        removed = self.store.delete(resource_id)
        if removed:
            self.reload(force=True, log=log)
        return removed

    def list_resources(self, kind: Optional[str] = None) -> List[Resource]:
        with self._lock:
            if kind is None:
                return self._snapshot.all_resources()
            return list(self._snapshot.collection_for(kind))

    def get_resource(self, resource_id: str) -> Optional[Resource]:
        with self._lock:
            return self._snapshot.get_by_id(resource_id)

    def start_watcher(self, interval: Optional[float] = None) -> None:
        """Start daemon thread polling `resources.toml` `st_mtime_ns` for live edits."""
        if interval is not None:
            self._watch_interval = float(interval)
        with self._lock:
            if self._watch_thread and self._watch_thread.is_alive():
                return
            self._stop_event.clear()
            self._watch_thread = threading.Thread(
                target=self._watch_loop,
                name="ResourceRegistryWatcher",
                daemon=True,
            )
            self._watch_thread.start()

    def stop_watcher(self) -> None:
        self._stop_event.set()
        thread = self._watch_thread
        if thread:
            thread.join(timeout=1.0)
            self._watch_thread = None

    def _watch_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                self.reload(force=False, log=True)
            except Exception as exc:
                printer.out(f"ResourceRegistry: Watch reload error: {exc}")
            self._stop_event.wait(self._watch_interval)


# Global singleton with background watcher active so IDE edits reload automatically.
resource_registry = ResourceRegistry(auto_watch=True)
