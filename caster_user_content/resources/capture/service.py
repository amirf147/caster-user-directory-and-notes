# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Context Capture Orchestration Service

Runs registered `ContextExtractor` strategies against the active foreground
window and returns a `CapturedResource` ready for the Quick-Add dialog.
"""

from __future__ import annotations

from typing import List, Optional

from caster_user_content.resources.capture.base import (
    ContextExtractor,
    ForegroundWindow,
    get_foreground_window,
)
from caster_user_content.resources.capture.browser import BrowserUrlExtractor
from caster_user_content.resources.capture.explorer import FileExplorerExtractor
from caster_user_content.resources.capture.ide_and_app import (
    ActiveAppExtractor,
    IdeFileExtractor,
    SelectionTextExtractor,
)
from caster_user_content.resources.capture.terminal import PowerShellTerminalExtractor
from caster_user_content.resources.models import CapturedResource

_KIND_ALIASES = {
    "path": None,
    "folder": "directory",
    "dir": "directory",
    "directory": "directory",
    "site": "website",
    "url": "website",
    "website": "website",
    "file": "file",
    "app": "application",
    "application": "application",
    "text": "snippet",
    "snippet": "snippet",
    "command": "command",
}


class ContextCaptureService:
    """Dispatches foreground capture across extensible extractor strategies."""

    def __init__(self, extractors: Optional[List[ContextExtractor]] = None):
        if extractors is None:
            extractors = [
                SelectionTextExtractor(),
                ActiveAppExtractor(),
                FileExplorerExtractor(),
                BrowserUrlExtractor(),
                PowerShellTerminalExtractor(),
                IdeFileExtractor(),
            ]
        self._extractors = list(extractors)

    def register(self, extractor: ContextExtractor, prepend: bool = False) -> None:
        if prepend:
            self._extractors.insert(0, extractor)
        else:
            self._extractors.append(extractor)

    def capture_foreground(
        self,
        preferred_kind: Optional[str] = None,
        window: Optional[ForegroundWindow] = None,
    ) -> CapturedResource:
        """
        Capture a resource from the active foreground window. Always returns a
        `CapturedResource` (falling back to an empty dialog payload if no extractor
        produces a target).
        """
        norm_kind = _KIND_ALIASES.get(preferred_kind.lower(), preferred_kind) if preferred_kind else None
        win = window if window is not None else get_foreground_window()

        for extractor in self._extractors:
            try:
                if extractor.matches(win, preferred_kind=norm_kind):
                    result = extractor.capture(win, preferred_kind=norm_kind)
                    if result is not None:
                        return result
            except Exception:
                continue

        fallback_kind = norm_kind or "directory"
        return CapturedResource(
            kind=fallback_kind,
            value="",
            suggested_name="",
            source_app=win.exe_name or win.title or "Desktop",
            scopes=["cli", "explorer"] if fallback_kind == "directory" else [],
        )


capture_service = ContextCaptureService()
