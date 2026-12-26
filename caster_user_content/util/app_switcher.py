# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
App Switcher Adapter & Backward-Compatible Facade for Caster User Content

Delegates window focusing, WinVDA cross-virtual-desktop switching, and alias
persistence to the external ``app_switcher`` plugin (``caster-plugins``), while
binding ``caster_user_content.resources.resource_registry`` as its live
``AppCatalog``.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from pathlib import Path
import re
import sys
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Union

from caster_user_content.resources import resource_registry

# Resolve `caster_user_content/` relative to this module rather than hardcoding a home path.
CASTER_USER_DIR = Path(__file__).resolve().parents[1]
ALIASES_FILE = CASTER_USER_DIR / "window_aliases.json"

_DEFAULT_CTRL_TAB_APPS = ["Waterfox", "Firefox", "Windows Terminal"]
_DEFAULT_CTRL_PGDN_APPS = ["Windsurf", "Cursor", "VSCodium", "Visual Studio Code", "Antigravity IDE"]
_DEFAULT_WINDOWS_APP_NAMES = set(
    _DEFAULT_CTRL_TAB_APPS + _DEFAULT_CTRL_PGDN_APPS + ["File Explorer", "Windows PowerShell"]
)
_SEPARATORS = (" - ", " – ", " — ")
_RUNNING_WINDOW_SUFFIX_RE = re.compile(r"\s*-\s*\d+\s+running\s+window.*$", flags=re.IGNORECASE)
_ADMIN_PREFIX_RE = re.compile(r"^administrator:\s*", flags=re.IGNORECASE)


def _import_plugin_package():
    """
    Import the ``app_switcher`` plugin prioritizing the bare top-level package
    name added to ``sys.path`` by Caster's ``PluginManager`` so runtime rules
    and plugins share a single canonical service instance.
    """
    plugins_dir = CASTER_USER_DIR / "plugins"
    if (plugins_dir / "app_switcher").is_dir() and str(plugins_dir) not in sys.path:
        sys.path.insert(0, str(plugins_dir))

    try:
        import app_switcher as plugin_pkg  # type: ignore[import-not-found]

        if hasattr(plugin_pkg, "get_service"):
            return plugin_pkg
    except ImportError:
        pass

    try:
        from caster_user_content.plugins import app_switcher as plugin_pkg  # type: ignore[import-not-found]

        if hasattr(plugin_pkg, "get_service"):
            return plugin_pkg
    except ImportError:
        pass

    return None


_plugin = _import_plugin_package()
PLUGIN_AVAILABLE: bool = _plugin is not None


class ResourceRegistryAppCatalog:
    """Adapts ``caster_user_content.resources.resource_registry`` to the plugin's AppCatalog protocol."""

    def __init__(self, registry=None):
        self._registry = registry or resource_registry

    def get_windows_app_names(self) -> Set[str]:
        return self._registry.get_windows_app_names() or set(_DEFAULT_WINDOWS_APP_NAMES)

    def get_tab_switch_apps(self, mode: str) -> List[str]:
        apps = self._registry.get_tab_switch_apps(mode)
        if apps:
            return apps
        if mode == "ctrl_tab":
            return list(_DEFAULT_CTRL_TAB_APPS)
        if mode == "ctrl_pgdn":
            return list(_DEFAULT_CTRL_PGDN_APPS)
        return []

    def get_exe_match_map(self) -> Dict[str, List[str]]:
        return self._registry.get_exe_match_map()

    def get_spoken_app_aliases(self) -> Dict[str, Any]:
        return self._registry.get_projection("windows_app_aliases")


_catalog_bound = False


def get_service():
    """Return the canonical ``AppSwitcherService`` wired to ``resource_registry``."""
    global _catalog_bound
    if _plugin is None:
        raise RuntimeError(
            "The 'app_switcher' Caster plugin is not installed in caster_user_content/plugins/. "
            "Install or sync it from caster-plugins first."
        )
    service = _plugin.get_service()
    if not _catalog_bound:
        service.set_app_catalog(ResourceRegistryAppCatalog())
        service.alias_store.set_filepath(ALIASES_FILE, reload=False)
        _catalog_bound = True
    return service


class _LiveAliasesView(Mapping):
    """Read-only mapping view delegating to the canonical AliasStore without import-time I/O."""

    def _data(self) -> Dict[str, Any]:
        if _plugin is None:
            return {}
        return get_service().list_aliases()

    def __getitem__(self, key: str) -> Any:
        return self._data()[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self._data())

    def __len__(self) -> int:
        return len(self._data())


# Backward-compatible live view of persisted aliases (performs no disk I/O at import time).
aliases: Mapping[str, Any] = _LiveAliasesView()


def extract_app_name(caption: str, sorted_app_names: Optional[Iterable[str]] = None) -> str:
    """Normalize an application name from a window title or taskbar caption."""
    if _plugin is not None:
        known = (
            list(sorted_app_names)
            if sorted_app_names is not None
            else sorted(ResourceRegistryAppCatalog().get_windows_app_names(), key=len, reverse=True)
        )
        return _plugin.extract_app_name(caption, known_app_names=known)

    # Lightweight standalone fallback for environments without synced plugins (e.g. bare CI).
    if not caption:
        return "<blank>"
    cleaned = _RUNNING_WINDOW_SUFFIX_RE.sub("", caption.strip()).strip()
    cleaned = _ADMIN_PREFIX_RE.sub("", cleaned).strip()
    cleaned_lower = cleaned.lower()
    candidates = (
        list(sorted_app_names)
        if sorted_app_names is not None
        else sorted(ResourceRegistryAppCatalog().get_windows_app_names(), key=len, reverse=True)
    )
    for name in candidates:
        if name.lower() in cleaned_lower:
            return name
    if cleaned_lower.startswith(("windows powershell", "powershell", "pwsh", "caster: status window")):
        return "Windows PowerShell"
    if cleaned_lower.startswith("copilot"):
        return "Copilot"
    if cleaned_lower.startswith(("windows terminal", "terminal")):
        return "Windows Terminal"
    for sep in _SEPARATORS:
        if sep in cleaned:
            parts = cleaned.split(sep)
            if len(parts) >= 2:
                return parts[-1].strip()
    return cleaned


def switch_to_app(
    app_name: Union[str, Sequence[str]],
    instance: int = 1,
    *,
    cross_desktop: Optional[bool] = None,
) -> bool:
    """Switch to the requested application instance, returning True on verified focus."""
    return bool(get_service().switch_to_app(app_name, instance=instance, cross_desktop=cross_desktop))


def switch_to_alias(window_alias: Any, *, cross_desktop: Optional[bool] = None) -> bool:
    """Switch to a named window/tab alias (crossing virtual desktops when enabled)."""
    return bool(get_service().switch_to_alias(window_alias, cross_desktop=cross_desktop))


def switch_to_title(window_title: str, *, cross_desktop: Optional[bool] = None) -> bool:
    """Activate a window whose title contains ``window_title``, returning True on success."""
    return bool(get_service().switch_to_title(window_title, cross_desktop=cross_desktop))


# Backward-compatible alias for older rules calling `app_switcher.title(...)`.
title = switch_to_title


def set_window(window_alias: Any) -> None:
    get_service().set_window(window_alias)


def set_page(window_alias: Any) -> None:
    get_service().set_page(window_alias)


def clear_alias() -> None:
    get_service().clear_alias()


def clear_all_aliases() -> None:
    get_service().clear_all_aliases()


def list_aliases() -> Dict[str, Any]:
    return get_service().list_aliases()


def show_window_info() -> None:
    get_service().show_window_info()


if __name__ == "__main__":
    show_window_info()
