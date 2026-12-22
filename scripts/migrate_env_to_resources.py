#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
One-Time Idempotent Migration Script: environment_variables.py + sm_bringme.toml -> data/resources.toml

Usage:
    py -3.10 scripts/migrate_env_to_resources.py --dry-run
    py -3.10 scripts/migrate_env_to_resources.py
"""

from __future__ import annotations

import argparse
from collections import OrderedDict
import os
from pathlib import Path
import shutil
import sys
import tomlkit

# Ensure repo root is on sys.path when invoked as a script.
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from caster_user_content.resources.models import (  # noqa: E402
    ApplicationResource,
    CommandResource,
    DirectoryResource,
    FileResource,
    ProjectResource,
    SnippetResource,
    VariableResolver,
    WebsiteResource,
    slugify_id,
)
from caster_user_content.resources.spec_expander import expand_spoken_spec  # noqa: E402
from caster_user_content.resources.store import (  # noqa: E402
    ResourceSnapshot,
    ResourceStore,
    default_store_path,
)

# Confirmed canonical tab-switch modes and exe names matching app_switcher.py behavior.
_KNOWN_APP_EXTRAS = {
    "Waterfox": {"exe_names": ("waterfox.exe",), "tab_switch_mode": "ctrl_tab"},
    "Firefox": {"exe_names": ("firefox.exe",), "tab_switch_mode": "ctrl_tab"},
    "Windows Terminal": {"exe_names": ("windowsterminal.exe", "wt.exe"), "tab_switch_mode": "ctrl_tab"},
    "Windows PowerShell": {"exe_names": ("powershell.exe", "pwsh.exe")},
    "Antigravity IDE": {"exe_names": ("antigravity ide.exe",), "tab_switch_mode": "ctrl_pgdn"},
    "Antigravity Standalone": {"exe_names": ("antigravity.exe",)},
    "Windsurf": {"exe_names": ("windsurf.exe",), "tab_switch_mode": "ctrl_pgdn"},
    "Cursor": {"exe_names": ("cursor.exe",), "tab_switch_mode": "ctrl_pgdn"},
    "VSCodium": {"exe_names": ("vscodium.exe",), "tab_switch_mode": "ctrl_pgdn"},
    "Visual Studio Code": {"exe_names": ("code.exe",), "tab_switch_mode": "ctrl_pgdn"},
}

# Known file extensions that belong in `[[files]]` rather than `[[directories]]` when
# encountered in PATHS / FILE_EXPLORER_PATHS.
_FILE_EXTS = {".exe", ".jar", ".py", ".toml", ".json", ".txt", ".pdf", ".bat", ".cmd", ".ps1"}


def _norm_key(p: str) -> str:
    if not p:
        return ""
    if p == "~":
        return os.path.normcase(os.path.normpath(os.path.expanduser("~")))
    return os.path.normcase(os.path.normpath(p.rstrip("\\/")))


def _unique_id(base_id: str, used: set[str]) -> str:
    if base_id not in used:
        used.add(base_id)
        return base_id
    i = 2
    while f"{base_id}_{i}" in used:
        i += 1
    candidate = f"{base_id}_{i}"
    used.add(candidate)
    return candidate


def _extract_raw_dict(module, name: str) -> dict:
    val = getattr(module, name, {})
    if isinstance(val, dict):
        return dict(val)
    # If already migrated to LiveProjectionDict, fall back to dict(val).
    try:
        return dict(val)
    except Exception:
        return {}


def _extract_raw_set(module, name: str) -> set:
    val = getattr(module, name, set())
    try:
        return set(val)
    except Exception:
        return set()


def _parse_bringme(bringme_path: Path) -> dict:
    if not bringme_path.exists():
        return {}
    with open(bringme_path, "r", encoding="utf-8") as fh:
        return tomlkit.parse(fh.read()).unwrap()


def _collapse_or_keep(raw: str, resolver: VariableResolver) -> str:
    if not raw or raw == "~":
        return raw
    return resolver.collapse(raw)


def _build_snapshot(ev_module, bringme: dict) -> tuple[ResourceSnapshot, list[str]]:
    notes: list[str] = []
    used_ids: set[str] = set()

    # 1. Portable variables table derived dynamically from ev_module
    variables: dict[str, str] = OrderedDict()
    caster_user = getattr(ev_module, "CASTER_USER_DIRECTORY", "")
    rules_dir = getattr(ev_module, "RULES", "")
    google_apps = getattr(ev_module, "GOOGLE_APPS_DIRECTORY", "")
    redmine_dir = getattr(ev_module, "REDMINE_DIRECTORY", "")
    job_search = getattr(ev_module, "JOB_SEARCH", "")
    job_postings = getattr(ev_module, "JOB_POSTINGS", "")

    if caster_user:
        variables["caster_user"] = caster_user.replace("\\", "/")
    if rules_dir:
        variables["rules"] = "${caster_user}/caster_user_content/rules"
    if google_apps:
        variables["google_apps"] = VariableResolver().collapse(google_apps)
    if redmine_dir:
        variables["redmine_dir"] = VariableResolver().collapse(redmine_dir)
    if job_search:
        variables["job_search"] = VariableResolver().collapse(job_search)
    if job_postings:
        variables["job_postings"] = VariableResolver().collapse(job_postings)

    # Extra path/value variables referenced inside commands and snippets
    for attr, var_name in [
        ("GCAL_NOTIFIER_EXE", "gcal_notifier_exe"),
        ("GMAIL_READER_EXE", "gmail_reader_exe"),
        ("READBACK_EXE", "readback_exe"),
        ("CHROME_DEBUG_BAT", "chrome_debug_bat"),
        ("REDMINE_ISSUES", "redmine_issues"),
        ("HOME_ADDRESS", "home_address"),
        ("ADDRESS_FINLAND", "address_finland"),
        ("CITY_FINLAND", "city_finland"),
        ("ZIP_CODE_FINLAND", "zip_code_finland"),
        ("PHONE_FINLAND", "phone_finland"),
        ("ZIP_CODE", "zip_code"),
        ("CITY_STATE", "city_state"),
        ("CITY", "city"),
        ("PHONE", "phone"),
        ("FORMATTED_PHONE", "formatted_phone"),
        ("FULL_NAME", "full_name"),
        ("FIRST_NAME", "first_name"),
        ("LAST_NAME", "last_name"),
        ("EMAIL", "email"),
        ("SCHOOL_EMAIL", "school_email"),
        ("SCHOOL", "school"),
        ("EMPLOYER", "employer"),
        ("DEGREE", "degree"),
        ("SPECIALIZATION", "specialization"),
        ("MAJOR", "major"),
        ("DEGREE_TITLE", "degree_title"),
        ("LINKEDIN_PROFILE", "linkedin_profile"),
        ("REFERENCE_ONE_FIRST_NAME", "ref_one_first_name"),
        ("REFERENCE_ONE_LAST_NAME", "ref_one_last_name"),
        ("REFERENCE_ONE_TITLE", "ref_one_title"),
        ("REFERENCE_ONE_PHONE", "ref_one_phone"),
        ("REFERENCE_ONE_EMAIL", "ref_one_email"),
    ]:
        val = getattr(ev_module, attr, None)
        if val:
            if var_name.endswith(("_exe", "_bat")):
                variables[var_name] = VariableResolver(variables).collapse(str(val))
            else:
                variables[var_name] = str(val)

    resolver = VariableResolver(variables)

    # 2. Directories + path-hosted executable/jar files (PATHS + FILE_EXPLORER_PATHS + bringme [folder])
    paths_dict = _extract_raw_dict(ev_module, "PATHS")
    explorer_dict = _extract_raw_dict(ev_module, "FILE_EXPLORER_PATHS")
    insertable_dict = _extract_raw_dict(ev_module, "INSERTABLE_TEXT")

    # Apply confirmed drift resolutions:
    # - job postings -> Job-Postings-2026
    # - statistics -> Statistical-Data-Analysis
    if "job postings" in paths_dict and "job postings" in explorer_dict:
        if paths_dict["job postings"] != explorer_dict["job postings"]:
            notes.append(
                f"Resolved drift 'job postings': using PATHS target {paths_dict['job postings']!r} "
                f"(over FILE_EXPLORER_PATHS {explorer_dict['job postings']!r})."
            )
            explorer_dict["job postings"] = paths_dict["job postings"]

    if "statistics" in paths_dict and "statistics" in explorer_dict:
        if paths_dict["statistics"] != explorer_dict["statistics"]:
            notes.append(
                f"Resolved drift 'statistics': using PATHS target {paths_dict['statistics']!r} "
                f"(over FILE_EXPLORER_PATHS {explorer_dict['statistics']!r})."
            )
            explorer_dict["statistics"] = paths_dict["statistics"]

    # Map normalized target path -> {spoken: [...], scopes: set(...), raw: ...}
    path_groups: OrderedDict[str, dict] = OrderedDict()

    def _add_path_entry(spoken: str, raw_target: str, scope: str) -> None:
        nk = _norm_key(raw_target)
        # Keep special non-absolute names like "Desktop" distinct.
        if raw_target.lower() == "desktop":
            nk = "special:desktop"
        group = path_groups.setdefault(
            nk,
            {
                "raw": raw_target,
                "spoken": [],
                "scopes": set(),
            },
        )
        if spoken not in group["spoken"]:
            group["spoken"].append(spoken)
        group["scopes"].add(scope)

    for k, v in paths_dict.items():
        _add_path_entry(k, v, "cli")
    for k, v in explorer_dict.items():
        _add_path_entry(k, v, "explorer")

    # Merge any extra custom folders from sm_bringme.toml not already represented.
    bringme_folders = bringme.get("folder", {}) or {}
    existing_path_phrases = set()
    for grp in path_groups.values():
        for sp in grp["spoken"]:
            existing_path_phrases.update(expand_spoken_spec(sp))
    for k, v in bringme_folders.items():
        if all(p not in existing_path_phrases for p in expand_spoken_spec(k)):
            _add_path_entry(k, v, "explorer")
            notes.append(f"Imported bringme [folder] entry {k!r} -> {v!r}.")

    directories: list[DirectoryResource] = []
    files: list[FileResource] = []
    seen_file_paths: dict[str, int] = {}

    for group in path_groups.values():
        raw_target = group["raw"]
        ext = Path(raw_target).suffix.lower() if raw_target else ""
        # "parrot.py" is a directory name in PATHS; check disk when possible.
        is_file = (
            os.path.isfile(raw_target)
            if os.path.exists(raw_target)
            else (ext in _FILE_EXTS and not raw_target.endswith("parrot.py"))
        )
        scopes = tuple(s for s in ("cli", "explorer") if s in group["scopes"])
        base_id = slugify_id(group["spoken"][0], prefix="file" if is_file else "dir")
        collapsed = _collapse_or_keep(raw_target, resolver)

        if is_file:
            res_id = _unique_id(base_id, used_ids)
            fr = FileResource(
                id=res_id,
                spoken=tuple(group["spoken"]),
                path=collapsed,
                category="binary" if ext in (".exe", ".jar") else "general",
                scopes=scopes,
            )
            seen_file_paths[_norm_key(raw_target)] = len(files)
            files.append(fr)
        else:
            res_id = _unique_id(base_id, used_ids)
            directories.append(
                DirectoryResource(
                    id=res_id,
                    spoken=tuple(group["spoken"]),
                    path=collapsed,
                    scopes=scopes,
                )
            )

    # 3. Caster Files (CASTER_FILE_PATHS + CASTER_FILE_NAMES)
    cfp = _extract_raw_dict(ev_module, "CASTER_FILE_PATHS")
    cfn = _extract_raw_dict(ev_module, "CASTER_FILE_NAMES")

    # Apply confirmed fixes for taskbar and outlook plus typo "takbar.py".
    real_taskbar = os.path.join(rules_dir, "global", "taskbar.py")
    real_outlook = os.path.join(rules_dir, "apps", "office", "custom_outlook.py")
    if "taskbar" in cfp and not os.path.exists(cfp["taskbar"]) and os.path.exists(real_taskbar):
        notes.append(f"Fixed 'taskbar' path: {cfp['taskbar']!r} -> {real_taskbar!r}.")
        cfp["taskbar"] = real_taskbar
    if "task bar" in cfn and cfn["task bar"] == "takbar.py":
        notes.append("Fixed typo 'task bar': 'takbar.py' -> 'taskbar.py'.")
        cfn["task bar"] = "taskbar.py"
    if "outlook" in cfp and not os.path.exists(cfp["outlook"]) and os.path.exists(real_outlook):
        notes.append(f"Fixed 'outlook' path: {cfp['outlook']!r} -> {real_outlook!r}.")
        cfp["outlook"] = real_outlook

    # Map basename -> full path from CASTER_FILE_PATHS for linking CASTER_FILE_NAMES-only entries.
    basename_to_full: dict[str, str] = {}
    for _, full in cfp.items():
        basename_to_full[Path(full).name.lower()] = full

    # Also discover real files under caster_user_content and settings for orphan CASTER_FILE_NAMES entries.
    caster_root = Path(caster_user) if caster_user else REPO_ROOT
    discovered_files: dict[str, str] = {}
    for scan_sub in ("caster_user_content", "settings", "data"):
        sub_path = caster_root / scan_sub
        if sub_path.exists():
            for root, dirs, fnames in os.walk(sub_path):
                dirs[:] = [d for d in dirs if d != "__pycache__"]
                for fn in fnames:
                    discovered_files.setdefault(fn.lower(), os.path.join(root, fn))

    file_groups: OrderedDict[str, dict] = OrderedDict()

    def _add_caster_file(spoken: str, full_path: str, scope: str, fname_override: str = "") -> None:
        nk = _norm_key(full_path) if full_path else f"name:{fname_override.lower()}"
        grp = file_groups.setdefault(
            nk,
            {
                "full_path": full_path,
                "spoken": [],
                "scopes": set(),
                "filename_override": "",
            },
        )
        if spoken not in grp["spoken"]:
            grp["spoken"].append(spoken)
        grp["scopes"].add(scope)
        if fname_override and not full_path:
            grp["filename_override"] = fname_override

    for k, full in cfp.items():
        _add_caster_file(k, full, "editor")

    for k, fname in cfn.items():
        fl = fname.lower()
        full = basename_to_full.get(fl) or discovered_files.get(fl, "")
        if not full:
            notes.append(f"Caster file name {k!r} ({fname!r}) not found on disk; keeping filename_override.")
        _add_caster_file(k, full, "ide_quick_open", fname_override=fname)

    for grp in file_groups.values():
        full = grp["full_path"]
        collapsed = _collapse_or_keep(full, resolver) if full else ""
        nk = _norm_key(full) if full else ""
        scopes = tuple(s for s in ("editor", "ide_quick_open") if s in grp["scopes"])
        if nk and nk in seen_file_paths:
            idx = seen_file_paths[nk]
            existing = files[idx]
            merged_spoken = list(existing.spoken)
            for s in grp["spoken"]:
                if s not in merged_spoken:
                    merged_spoken.append(s)
            merged_scopes = tuple(dict.fromkeys(existing.scopes + scopes))
            files[idx] = FileResource(
                id=existing.id,
                spoken=tuple(merged_spoken),
                path=existing.path,
                category="caster",
                scopes=merged_scopes,
                filename_override=existing.filename_override,
            )
            continue

        base_id = slugify_id(grp["spoken"][0], prefix="file")
        res_id = _unique_id(base_id, used_ids)
        files.append(
            FileResource(
                id=res_id,
                spoken=tuple(grp["spoken"]),
                path=collapsed,
                category="caster",
                scopes=scopes,
                filename_override=grp["filename_override"],
            )
        )

    # 4. Websites (WEBSITES + mark insertable if also in INSERTABLE_TEXT + bringme [website])
    websites_dict = _extract_raw_dict(ev_module, "WEBSITES")
    insertable_values = {str(v).strip() for v in insertable_dict.values()}
    websites: list[WebsiteResource] = []
    seen_web_phrases: set[str] = set()

    for k, url in websites_dict.items():
        url_str = str(url)
        is_ins = url_str.strip() in insertable_values
        collapsed_url = "${redmine_issues}" if url_str == variables.get("redmine_issues") else url_str
        base_id = slugify_id(k, prefix="web")
        res_id = _unique_id(base_id, used_ids)
        websites.append(
            WebsiteResource(
                id=res_id,
                spoken=(k,),
                url=collapsed_url,
                category="general",
                insertable=is_ins,
            )
        )
        seen_web_phrases.update(expand_spoken_spec(k))

    for k, url in (bringme.get("website", {}) or {}).items():
        if all(p not in seen_web_phrases for p in expand_spoken_spec(k)):
            base_id = slugify_id(k, prefix="web")
            res_id = _unique_id(base_id, used_ids)
            websites.append(WebsiteResource(id=res_id, spoken=(k,), url=str(url), category="caster"))
            notes.append(f"Imported bringme [website] entry {k!r} -> {url!r}.")

    # 5. Applications (WINDOWS_APP_NAMES + WINDOWS_APP_ALIASES + PROGRAM_NAMES + APP_NAMES + bringme [program])
    win_names = _extract_raw_set(ev_module, "WINDOWS_APP_NAMES")
    win_aliases = _extract_raw_dict(ev_module, "WINDOWS_APP_ALIASES")
    prog_names = _extract_raw_dict(ev_module, "PROGRAM_NAMES")
    phone_apps = _extract_raw_dict(ev_module, "APP_NAMES")
    bringme_progs = bringme.get("program", {}) or {}

    app_map: OrderedDict[str, dict] = OrderedDict()

    def _ensure_app(display_name: str) -> dict:
        key = display_name.lower()
        return app_map.setdefault(
            key,
            {
                "display_name": display_name,
                "spoken": [],
                "window_titles": [],
                "window_aliases": [],
                "window_alias_priority": 100,
                "executable": "",
                "exe_names": list(_KNOWN_APP_EXTRAS.get(display_name, {}).get("exe_names", ())),
                "start_menu_query": "",
                "tab_switch_mode": _KNOWN_APP_EXTRAS.get(display_name, {}).get("tab_switch_mode", "none"),
                "platform": "windows",
            },
        )

    for name in sorted(win_names):
        entry = _ensure_app(name)
        if name not in entry["window_titles"]:
            entry["window_titles"].append(name)

    for alias, target in win_aliases.items():
        targets = target if isinstance(target, (list, tuple)) else [target]
        for prio, disp in enumerate(targets):
            entry = _ensure_app(disp)
            if alias not in entry["window_aliases"]:
                entry["window_aliases"].append(alias)
            if len(targets) > 1:
                entry["window_alias_priority"] = min(entry["window_alias_priority"], prio + 1)

    for spoken, query in prog_names.items():
        # Attempt to attach to existing app by matching display name or query substring.
        matched_key = None
        ql = str(query).lower()
        for k, entry in app_map.items():
            if k == ql or ql in k or k in ql:
                matched_key = k
                break
        if matched_key:
            entry = app_map[matched_key]
        else:
            entry = _ensure_app(str(query).title())
        if spoken not in entry["spoken"]:
            entry["spoken"].append(spoken)
        entry["start_menu_query"] = str(query)

    for spoken, exe_path in bringme_progs.items():
        exe_base = os.path.basename(str(exe_path)).lower()
        matched_key = None
        for k, entry in app_map.items():
            if exe_base in [e.lower() for e in entry["exe_names"]]:
                matched_key = k
                break
        if not matched_key:
            for sp in expand_spoken_spec(spoken):
                for k, entry in app_map.items():
                    if sp in k:
                        matched_key = k
                        break
                if matched_key:
                    break
        if matched_key:
            entry = app_map[matched_key]
            entry["executable"] = _collapse_or_keep(str(exe_path), resolver)
            if exe_base not in [e.lower() for e in entry["exe_names"]]:
                entry["exe_names"].append(exe_base)
        else:
            disp = expand_spoken_spec(spoken)[0].title() if expand_spoken_spec(spoken) else spoken
            entry = _ensure_app(disp)
            entry["executable"] = _collapse_or_keep(str(exe_path), resolver)
            entry["exe_names"].append(exe_base)
            notes.append(f"Imported bringme [program] entry {spoken!r} -> {exe_path!r}.")

    applications: list[ApplicationResource] = []
    for entry in app_map.values():
        res_id = _unique_id(slugify_id(entry["display_name"], prefix="app"), used_ids)
        applications.append(
            ApplicationResource(
                id=res_id,
                spoken=tuple(entry["spoken"]),
                display_name=entry["display_name"],
                window_titles=tuple(entry["window_titles"]),
                window_aliases=tuple(entry["window_aliases"]),
                window_alias_priority=entry["window_alias_priority"],
                executable=entry["executable"],
                exe_names=tuple(entry["exe_names"]),
                start_menu_query=entry["start_menu_query"],
                tab_switch_mode=entry["tab_switch_mode"],
                platform="windows",
            )
        )

    for spoken, target in phone_apps.items():
        res_id = _unique_id(slugify_id(f"phone_{target}", prefix="app"), used_ids)
        applications.append(
            ApplicationResource(
                id=res_id,
                spoken=(spoken,),
                display_name=str(target),
                start_menu_query=str(target),
                platform="phone",
            )
        )

    # 6. Commands (EXECUTABLES + RUN_COMMANDS)
    commands: list[CommandResource] = []
    execs_dict = _extract_raw_dict(ev_module, "EXECUTABLES")
    run_dict = _extract_raw_dict(ev_module, "RUN_COMMANDS")

    for spoken, cmd_str in execs_dict.items():
        val = str(cmd_str)
        # Preserve variable references for known executable constants
        for vkey in ("gcal_notifier_exe", "gmail_reader_exe", "readback_exe"):
            resolved_v = resolver.resolve(f"${{{vkey}}}")
            if resolved_v and resolved_v in val:
                val = val.replace(resolved_v, f"${{{vkey}}}")
        res_id = _unique_id(slugify_id(spoken, prefix="cmd"), used_ids)
        commands.append(
            CommandResource(
                id=res_id,
                spoken=(spoken,),
                command=val,
                shell_scopes=("powershell", "cmd"),
            )
        )

    for spoken, cmd_str in run_dict.items():
        val = str(cmd_str)
        for vkey in ("gcal_notifier_exe", "gmail_reader_exe", "readback_exe", "chrome_debug_bat"):
            resolved_v = resolver.resolve(f"${{{vkey}}}")
            if resolved_v and resolved_v in val:
                val = val.replace(resolved_v, f"${{{vkey}}}")
        elevated = "RunAs" in val
        res_id = _unique_id(slugify_id(f"run_{spoken}", prefix="cmd"), used_ids)
        commands.append(
            CommandResource(
                id=res_id,
                spoken=(spoken,),
                command=val,
                shell_scopes=("run",),
                elevated=elevated,
            )
        )

    # 7. Projects (GITHUB_REPOS + ANTIGRAVITY_PROJECTS)
    gh_repos = _extract_raw_dict(ev_module, "GITHUB_REPOS")
    ag_projects = _extract_raw_dict(ev_module, "ANTIGRAVITY_PROJECTS")
    proj_map: OrderedDict[str, dict] = OrderedDict()

    for spoken, repo in gh_repos.items():
        key = str(repo).lower()
        p = proj_map.setdefault(
            key, {"repo_name": "", "antigravity_name": "", "github_spoken": [], "antigravity_spoken": []}
        )
        p["repo_name"] = str(repo)
        if spoken not in p["github_spoken"]:
            p["github_spoken"].append(spoken)

    for spoken, ag_name in ag_projects.items():
        key = str(ag_name).lower()
        p = proj_map.setdefault(
            key, {"repo_name": "", "antigravity_name": "", "github_spoken": [], "antigravity_spoken": []}
        )
        p["antigravity_name"] = str(ag_name)
        if spoken not in p["antigravity_spoken"]:
            p["antigravity_spoken"].append(spoken)

    projects: list[ProjectResource] = []
    for key, p in proj_map.items():
        all_spoken = list(dict.fromkeys(p["github_spoken"] + p["antigravity_spoken"]))
        same_spoken = p["github_spoken"] == p["antigravity_spoken"]
        res_id = _unique_id(slugify_id(key, prefix="proj"), used_ids)
        projects.append(
            ProjectResource(
                id=res_id,
                spoken=tuple(all_spoken)
                if same_spoken or not p["github_spoken"] or not p["antigravity_spoken"]
                else (),
                repo_name=p["repo_name"],
                antigravity_name=p["antigravity_name"],
                github_spoken=() if same_spoken else tuple(p["github_spoken"]),
                antigravity_spoken=() if same_spoken else tuple(p["antigravity_spoken"]),
            )
        )

    # 8. Snippets (INSERTABLE_TEXT)
    snippets: list[SnippetResource] = []
    for spoken, text_val in insertable_dict.items():
        val = str(text_val)
        # Skip values already represented verbatim by websites marked insertable=True?
        # Keep explicit snippets only when not covered, OR keep exact parity as snippets
        # if spoken phrasing differs from website phrasing.
        covered_by_web = any(
            w.insertable
            and w.resolve(resolver) == val
            and set(expand_spoken_spec(spoken)) <= set(w.expanded_spoken_forms())
            for w in websites
        )
        if covered_by_web:
            continue
        res_id = _unique_id(slugify_id(spoken, prefix="snip"), used_ids)
        snippets.append(
            SnippetResource(
                id=res_id,
                spoken=(spoken,),
                text=val,
                category="general",
            )
        )

    snapshot = ResourceSnapshot(
        variables=dict(variables),
        directories=directories,
        files=files,
        websites=websites,
        applications=applications,
        commands=commands,
        projects=projects,
        snippets=snippets,
    )
    return snapshot, notes


def main() -> int:
    parser = argparse.ArgumentParser(description="Migrate environment_variables.py & sm_bringme.toml to resources.toml")
    parser.add_argument("--dry-run", action="store_true", help="Print migration report without writing files.")
    parser.add_argument("--output", type=Path, default=default_store_path(), help="Target TOML file path.")
    args = parser.parse_args()

    from caster_user_content import environment_variables as ev_module

    bringme_path = REPO_ROOT / "settings" / "sm_bringme.toml"
    bringme = _parse_bringme(bringme_path)

    snapshot, notes = _build_snapshot(ev_module, bringme)

    print("Migration Summary:")
    print(f"  variables:    {len(snapshot.variables)}")
    print(f"  directories:  {len(snapshot.directories)}")
    print(f"  files:        {len(snapshot.files)}")
    print(f"  websites:     {len(snapshot.websites)}")
    print(f"  applications: {len(snapshot.applications)}")
    print(f"  commands:     {len(snapshot.commands)}")
    print(f"  projects:     {len(snapshot.projects)}")
    print(f"  snippets:     {len(snapshot.snippets)}")

    if notes:
        print("\nNotes & Drift Resolutions:")
        for note in notes:
            print(f"  - {note}")

    if args.dry_run:
        print(f"\n[dry-run] No file written. Target would be: {args.output}")
        return 0

    if args.output.exists():
        backup = args.output.with_suffix(".toml.bak")
        shutil.copy2(args.output, backup)
        print(f"\nBacked up existing file to {backup}")

    store = ResourceStore(args.output)
    store.save(snapshot)
    print(f"\nWrote unified resource registry to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
