# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
IDE Active File, Selected Text Snippet, and Active Application Extractors
"""

from __future__ import annotations

import os
from pathlib import Path
import time
from typing import Optional

import pyperclip

try:
    from castervoice.lib.actions import Key
except Exception:  # pragma: no cover
    Key = None

from caster_user_content.resources.capture.base import (
    ContextExtractor,
    ForegroundWindow,
    preserve_clipboard,
    suggest_spoken_name,
    wait_for_clipboard_change,
)
from caster_user_content.resources.models import CapturedResource

_IDE_EXES = frozenset(
    {
        "code.exe",
        "antigravity ide.exe",
        "cursor.exe",
        "windsurf.exe",
        "vscodium.exe",
    }
)


def _is_caster_rule_path(file_path: str) -> bool:
    norm = file_path.replace("\\", "/").lower()
    return "/caster_user_content/" in norm or "/caster/settings/" in norm or "/caster/data/" in norm


class IdeFileExtractor(ContextExtractor):
    """Captures the active file path from VS Code-family IDEs (ADCE first, Ctrl+K P fallback)."""

    def matches(self, window: ForegroundWindow, preferred_kind: Optional[str] = None) -> bool:
        if preferred_kind in ("website", "snippet", "application"):
            return False
        if preferred_kind == "directory":
            return False
        return window.exe_name in _IDE_EXES

    def _get_adce_active_file(self) -> Optional[str]:
        try:
            try:
                from adce import adce
            except ImportError:
                from caster_user_content.plugins.adce import adce

            if adce.is_connected():
                active = adce.get_current_context().get("active_file") or ""
                if active and os.path.isfile(active):
                    return active
        except Exception:
            pass
        return None

    def capture(self, window: ForegroundWindow, preferred_kind: Optional[str] = None) -> Optional[CapturedResource]:
        file_path = self._get_adce_active_file()

        if not file_path and Key is not None:
            sentinel = "__CASTER_IDE_FILE_SENTINEL__"
            with preserve_clipboard():
                try:
                    pyperclip.copy(sentinel)
                except Exception:
                    pass
                time.sleep(0.02)
                # Standard VS Code / Cursor / Windsurf / Antigravity IDE: Copy Path of Active File
                Key("c-k, p").execute()
                raw = wait_for_clipboard_change(sentinel, timeout=0.6)
            candidate = (raw or "").strip().strip('"')
            if candidate and candidate != sentinel and os.path.isfile(candidate):
                file_path = candidate

        if not file_path:
            return None

        scopes = ["editor", "ide_quick_open"] if _is_caster_rule_path(file_path) else ["editor"]
        return CapturedResource(
            kind="file",
            value=os.path.normpath(file_path),
            suggested_name=suggest_spoken_name(Path(file_path).stem),
            source_app=window.exe_name,
            scopes=scopes,
            metadata={"category": "caster" if _is_caster_rule_path(file_path) else "general"},
        )


class SelectionTextExtractor(ContextExtractor):
    """Captures selected text (or current clipboard contents) as a SnippetResource (`INSERTABLE_TEXT`)."""

    def matches(self, window: ForegroundWindow, preferred_kind: Optional[str] = None) -> bool:
        return preferred_kind == "snippet"

    def capture(self, window: ForegroundWindow, preferred_kind: Optional[str] = None) -> Optional[CapturedResource]:
        sentinel = "__CASTER_SNIPPET_SENTINEL__"
        captured = ""
        previous_clip = ""

        with preserve_clipboard() as orig:
            previous_clip = orig or ""
            if Key is not None:
                try:
                    pyperclip.copy(sentinel)
                except Exception:
                    pass
                time.sleep(0.02)
                Key("c-c").execute()
                raw = wait_for_clipboard_change(sentinel, timeout=0.35)
                if raw and raw != sentinel:
                    captured = raw

        text = captured if captured else previous_clip
        suggested = suggest_spoken_name(text.strip().splitlines()[0] if text.strip() else "", max_words=3)
        return CapturedResource(
            kind="snippet",
            value=text,
            suggested_name=suggested,
            source_app=window.exe_name or "Clipboard",
            scopes=[],
        )


class ActiveAppExtractor(ContextExtractor):
    """Captures the foreground application's executable path and window title identifier."""

    def matches(self, window: ForegroundWindow, preferred_kind: Optional[str] = None) -> bool:
        return preferred_kind == "application"

    def capture(self, window: ForegroundWindow, preferred_kind: Optional[str] = None) -> Optional[CapturedResource]:
        try:
            from caster_user_content.util.app_switcher import extract_app_name

            display_name = extract_app_name(window.title) if window.title else ""
        except Exception:
            display_name = ""

        if not display_name or display_name == "<blank>":
            display_name = Path(window.exe_path).stem if window.exe_path else window.title

        return CapturedResource(
            kind="application",
            value=window.exe_path or "",
            suggested_name=suggest_spoken_name(display_name, max_words=3),
            source_app=display_name or window.exe_name,
            scopes=[],
            metadata={
                "display_name": display_name,
                "exe_name": window.exe_name,
                "window_title": window.title,
            },
        )
