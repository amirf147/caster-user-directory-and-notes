"""
Workspace Names Navigation Module

Copyright (c) 2024-2026 Amir Farhadi
SPDX-License-Identifier: Apache-2.0
"""

from __future__ import annotations

import re
import sys
import threading
from typing import Any, Dict, Iterable, Mapping, Optional, Tuple

from dragonfly import DictList, DictListRef, Function, MappingRule, Window, get_current_engine

try:
    from castervoice.lib import printer
    from castervoice.lib.ctrl.mgr.rule_details import RuleDetails
    from castervoice.lib.merge.state.short import R
except Exception:  # pragma: no cover - standalone test fallback

    class _FallbackPrinter:
        @staticmethod
        def out(msg: str) -> None:
            print(msg)

    printer = _FallbackPrinter()
    RuleDetails = None
    R = lambda action, **_kwargs: action  # noqa: E731

try:
    import winvda
except ImportError:
    winvda = None
    printer.out("WorkspaceNames: winvda package not installed. Named workspace commands disabled.")

from caster_user_content.util.win32_process import allow_set_foreground_window

try:
    from caster_user_content.environment_variables import WORKSPACE_PRONUNCIATION_OVERRIDES
except ImportError:
    WORKSPACE_PRONUNCIATION_OVERRIDES = {}

DEFAULT_OVERRIDES = {
    "winvda": "win v d a",
}

workspace_dictlist = DictList("workspace_dictlist")


def _clean_phrase(text: str) -> str:
    cleaned = re.sub(r"[_\-]+", " ", text)
    cleaned = re.sub(r"[^\w\s]", "", cleaned).strip()
    return re.sub(r"\s+", " ", cleaned)


def build_named_desktops_map(
    desktops: Iterable[Any],
    extra_overrides: Optional[Mapping[str, str]] = None,
) -> Tuple[Dict[str, Any], Dict[Any, Any]]:
    """
    Construct `(spoken_phrase -> desktop.id, desktop.id -> desktop)` mappings.

    Keys target stable desktop UUIDs rather than volatile 1-based desktop
    numbers so inserting or closing workspaces between polls never targets
    the wrong desktop.
    """
    mapping: Dict[str, Any] = {}
    desktops_by_id: Dict[Any, Any] = {}

    overrides = dict(DEFAULT_OVERRIDES)
    if extra_overrides:
        overrides.update(extra_overrides)

    for desktop in desktops:
        desktop_id = getattr(desktop, "id", None)
        if desktop_id is not None:
            desktops_by_id[desktop_id] = desktop

        raw_name = desktop.name.strip() if getattr(desktop, "name", None) else ""
        # Ignore unnamed or default Windows desktop names (e.g. "Desktop 1")
        if not raw_name or re.match(r"^desktop\s+\d+$", raw_name, re.IGNORECASE):
            continue

        spoken_forms = set()
        lower_name = raw_name.lower()

        # 1. Direct lowercased without punctuation
        cleaned = _clean_phrase(lower_name)
        if cleaned:
            spoken_forms.add(cleaned)

        # 2. PascalCase / camelCase splitting (e.g. "WinStasis" -> "win stasis")
        split_camel = _clean_phrase(re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", raw_name).lower())
        if split_camel:
            spoken_forms.add(split_camel)

        # 3. Custom pronunciation / acronym overrides
        for target_key, alias_val in overrides.items():
            if target_key.lower() in (lower_name, cleaned):
                alias_clean = _clean_phrase(alias_val.lower())
                if alias_clean:
                    spoken_forms.add(alias_clean)

        target_value = desktop_id if desktop_id is not None else desktop.number
        for spoken in spoken_forms:
            mapping[spoken] = target_value

    return mapping, desktops_by_id


def _get_named_desktops_snapshot() -> Tuple[Dict[str, Any], Dict[Any, Any]]:
    """Query winvda and construct the spoken-phrase-to-desktop-UUID snapshot."""
    if winvda is None:
        return {}, {}
    try:
        desktops = winvda.get_desktops()
    except Exception as exc:
        printer.out(f"WorkspaceNames: Desktop enumeration failed: {exc}")
        return {}, {}

    return build_named_desktops_map(desktops, WORKSPACE_PRONUNCIATION_OVERRIDES)


def _apply_dictlist_update(dict_list: DictList, new_map: Dict[str, Any]) -> None:
    """Safely update a Dragonfly DictList without triggering unloaded-grammar errors."""
    grammar = getattr(dict_list, "_grammar", None)
    if grammar is not None and not getattr(grammar, "loaded", False):
        dict.clear(dict_list)
        dict.update(dict_list, new_map)
        return
    with dict_list:
        dict_list.set(new_map)


class WorkspaceSyncManager:
    """Manages periodic background and on-demand synchronization of named workspaces."""

    def __init__(self, dict_list: DictList, interval: float = 5.0):
        self._dict_list = dict_list
        self._interval = interval
        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._last_snapshot: Optional[Dict[str, Any]] = None
        self._desktops_by_id: Dict[Any, Any] = {}
        self._pending_timers: set = set()

    def describe_desktop(self, target: Any) -> str:
        """Return a human-readable label for a desktop UUID or number."""
        with self._lock:
            desktop = self._desktops_by_id.get(target)
        if desktop is not None:
            return f"'{desktop.name}' (#{desktop.number})"
        return str(target)

    def _schedule_dictlist_update(self, new_map: Dict[str, Any]) -> None:
        """Marshal live DictList updates onto the Dragonfly engine loop when off-thread."""
        on_worker = threading.current_thread() is not threading.main_thread()
        if on_worker:
            try:
                engine = get_current_engine()
            except Exception:
                engine = None
            if engine is not None and hasattr(engine, "create_timer"):
                timer_ref: Dict[str, Any] = {}

                def _apply_on_engine() -> None:
                    timer = timer_ref.get("timer")
                    if timer is not None:
                        timer.stop()
                        self._pending_timers.discard(timer)
                    try:
                        _apply_dictlist_update(self._dict_list, new_map)
                    except Exception as exc:
                        printer.out(f"WorkspaceNames: DictList update failed: {exc}")

                timer = engine.create_timer(_apply_on_engine, 0.001)
                timer_ref["timer"] = timer
                self._pending_timers.add(timer)
                return

        _apply_dictlist_update(self._dict_list, new_map)

    def sync(self, log: bool = False) -> bool:
        new_map, desktops_by_id = _get_named_desktops_snapshot()
        with self._lock:
            self._desktops_by_id = desktops_by_id
            changed = new_map != self._last_snapshot
            if changed:
                self._last_snapshot = dict(new_map)

        if changed:
            self._schedule_dictlist_update(new_map)
            if log:
                printer.out(f"WorkspaceNames: Synced {len(new_map)} phrases: {list(new_map.keys())}")
            return True

        if log:
            printer.out("WorkspaceNames: Already up to date.")
        return False

    def start(self) -> None:
        with self._lock:
            if self._thread and self._thread.is_alive():
                return
            self._stop_event.clear()
            self._thread = threading.Thread(
                target=self._run,
                name="WorkspaceSyncDaemon",
                daemon=True,
            )
            self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        with self._lock:
            thread = self._thread
            self._thread = None
        if thread and thread is not threading.current_thread():
            thread.join(timeout=1.0)
        for timer in list(self._pending_timers):
            try:
                timer.stop()
            except Exception:
                pass
        self._pending_timers.clear()

    def _run(self) -> None:
        while not self._stop_event.is_set():
            try:
                self.sync(log=False)
            except Exception:
                pass
            self._stop_event.wait(self._interval)


def _init_module_sync_manager() -> WorkspaceSyncManager:
    """Stop any prior module-reload daemon before creating the active sync manager."""
    prior = getattr(sys, "_caster_workspace_sync_manager", None)
    if prior is not None:
        try:
            prior.stop()
        except Exception:
            pass

    manager = WorkspaceSyncManager(workspace_dictlist)
    sys._caster_workspace_sync_manager = manager
    if winvda is not None:
        manager.sync(log=False)
        manager.start()
    return manager


sync_manager = _init_module_sync_manager()


def go_to_named_workspace(workspace: Any) -> None:
    if winvda is None:
        printer.out("WorkspaceNames: winvda is not available.")
        return
    try:
        allow_set_foreground_window()
        winvda.switch_desktop(workspace)
        printer.out(f"Switched to workspace {sync_manager.describe_desktop(workspace)}")
    except Exception as exc:
        printer.out(f"Failed to switch to workspace {sync_manager.describe_desktop(workspace)}: {exc}")


def send_to_named_workspace(workspace: Any) -> None:
    if winvda is None:
        printer.out("WorkspaceNames: winvda is not available.")
        return
    try:
        window = Window.get_foreground()
        if window and window.handle:
            winvda.move_window_to_desktop(window.handle, workspace)
            printer.out(f"Moved current window to workspace {sync_manager.describe_desktop(workspace)}")
    except Exception as exc:
        printer.out(f"Failed to move window to workspace {sync_manager.describe_desktop(workspace)}: {exc}")


def move_to_named_workspace(workspace: Any, follow: bool = True) -> None:
    send_to_named_workspace(workspace)
    if follow:
        go_to_named_workspace(workspace)


def refresh_named_workspaces() -> None:
    sync_manager.sync(log=True)


def list_named_workspaces() -> None:
    if winvda is None:
        printer.out("WorkspaceNames: winvda is not available.")
        return
    try:
        desktops = winvda.get_desktops()
        printer.out("\nActive Virtual Desktops:")
        for desktop in desktops:
            printer.out(f"  #{desktop.number}: '{desktop.name}' (id={desktop.id})")
        printer.out(f"\nRecognized Spoken Workspace Phrases:\n  {list(workspace_dictlist.keys())}\n")
    except Exception as exc:
        printer.out(f"Failed to list workspaces: {exc}")


class WorkspaceNamesRule(MappingRule):
    pronunciation = "workspace names"

    mapping = {
        "go work [space] <workspace>": R(Function(go_to_named_workspace)),
        "send work [space] <workspace>": R(Function(send_to_named_workspace)),
        "move work [space] <workspace>": R(Function(move_to_named_workspace, follow=True)),
        "refresh work [spaces]": R(Function(refresh_named_workspaces)),
        "list work [spaces]": R(Function(list_named_workspaces)),
    }

    extras = [
        DictListRef("workspace", workspace_dictlist),
    ]


def get_rule():
    details = RuleDetails(name="Workspace Names")
    return WorkspaceNamesRule, details
