# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
File Explorer Context Extractor (COM Shell.Application)

Zero-keystroke, zero-clipboard folder and selected-file extraction supporting
Windows 11 tabbed File Explorer via `ShellTabWindowClass` disambiguation.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional, Tuple
import urllib.parse

try:
    import win32gui
except ImportError:  # pragma: no cover
    win32gui = None

from caster_user_content.resources.capture.base import (
    ContextExtractor,
    ForegroundWindow,
    suggest_spoken_name,
)
from caster_user_content.resources.models import CapturedResource


def _location_url_to_path(location_url: str) -> str:
    """Convert a `file:///C:/...` COM LocationURL into a normalized OS path."""
    if not location_url:
        return ""
    if location_url.lower().startswith("file:///"):
        raw = urllib.parse.unquote(location_url[8:])
        return os.path.normpath(raw.replace("/", os.sep))
    if location_url.lower().startswith("file://"):
        raw = urllib.parse.unquote(location_url[7:])
        return os.path.normpath(raw.replace("/", os.sep))
    return ""


def _get_active_shell_tab_hwnd(explorer_hwnd: int) -> int:
    """Locate the currently visible `ShellTabWindowClass` child HWND in Windows 11 Explorer."""
    if not win32gui or not explorer_hwnd:
        return 0
    found: List[int] = []

    def _cb(child_hwnd: int, _ctx) -> None:
        try:
            cls = win32gui.GetClassName(child_hwnd)
            if cls == "ShellTabWindowClass" and win32gui.IsWindowVisible(child_hwnd):
                found.append(child_hwnd)
        except Exception:
            pass

    try:
        win32gui.EnumChildWindows(explorer_hwnd, _cb, None)
    except Exception:
        return 0
    return found[0] if found else 0


class FileExplorerExtractor(ContextExtractor):
    """Captures active folder or selected file path from Windows File Explorer."""

    def matches(self, window: ForegroundWindow, preferred_kind: Optional[str] = None) -> bool:
        if preferred_kind in ("website", "snippet"):
            return False
        return window.exe_name == "explorer.exe"

    def capture(self, window: ForegroundWindow, preferred_kind: Optional[str] = None) -> Optional[CapturedResource]:
        # Lazy-import win32com so module loading never initializes COM STA before
        # pywinauto/comtypes can initialize MTA on Caster's main thread.
        try:
            import win32com.client
        except ImportError:
            return None

        try:
            shell = win32com.client.Dispatch("Shell.Application")
            com_windows = shell.Windows()
        except Exception:
            return None

        active_tab_hwnd = _get_active_shell_tab_hwnd(window.hwnd)
        title_prefix = window.title.split(" - File Explorer")[0].strip().lower()

        candidates: List[Tuple[int, object, str, str]] = []
        for idx in range(com_windows.Count):
            try:
                com_win = com_windows.Item(idx)
                com_hwnd = int(com_win.HWND)
                loc_name = str(com_win.LocationName or "")
                loc_url = str(com_win.LocationURL or "")
            except Exception:
                continue

            if com_hwnd != window.hwnd:
                continue

            # Score matching quality for Windows 11 multi-tab windows sharing one top-level HWND.
            score = 1
            if active_tab_hwnd:
                try:
                    # ShellBrowser window handle matches the active ShellTabWindowClass on Win11.
                    if int(getattr(com_win, "Document", None).Application.HWND) == com_hwnd:
                        score = 2
                except Exception:
                    pass
            if title_prefix and loc_name.strip().lower() == title_prefix:
                score = 5
            elif title_prefix and title_prefix in loc_name.strip().lower():
                score = 3

            candidates.append((score, com_win, loc_name, loc_url))

        if not candidates:
            return None

        candidates.sort(key=lambda item: item[0], reverse=True)
        _, selected_win, loc_name, loc_url = candidates[0]

        # If user asked specifically for a file, inspect Explorer's selected items first.
        if preferred_kind == "file":
            try:
                selected_items = selected_win.Document.SelectedItems()
                if selected_items and selected_items.Count > 0:
                    item_path = str(selected_items.Item(0).Path)
                    if item_path and os.path.isfile(item_path):
                        stem = Path(item_path).stem
                        return CapturedResource(
                            kind="file",
                            value=item_path,
                            suggested_name=suggest_spoken_name(stem),
                            source_app="File Explorer",
                            scopes=["editor", "ide_quick_open"],
                        )
            except Exception:
                pass

        folder_path = _location_url_to_path(loc_url)
        if not folder_path:
            # Fallback for virtual folders like Desktop / Downloads when LocationURL is empty.
            try:
                folder_path = str(selected_win.Document.Folder.Self.Path)
            except Exception:
                folder_path = ""

        if not folder_path:
            return None

        name_source = Path(folder_path).name or loc_name
        return CapturedResource(
            kind="directory",
            value=folder_path,
            suggested_name=suggest_spoken_name(name_source),
            source_app="File Explorer",
            scopes=["cli", "explorer"],
        )
