# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Browser URL Context Extractor

Uses clipboard-preserving address-bar capture because empirical Waterfox UIA
probes took ~390 ms and returned None. Supports Waterfox, Firefox, Edge, Chrome,
and Brave.
"""

from __future__ import annotations

import re
import time
from typing import Optional
from urllib.parse import urlparse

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

_BROWSER_CONFIG = {
    "waterfox.exe": ("Waterfox", "c-l/4, c-c"),
    "firefox.exe": ("Firefox", "c-l/4, c-c"),
    "msedge.exe": ("Edge", "a-d/4, c-c"),
    "chrome.exe": ("Chrome", "c-l/4, c-c"),
    "brave.exe": ("Brave", "c-l/4, c-c"),
}

_TITLE_SUFFIX_RE = re.compile(
    r"\s*(?:—|–|-)\s*(?:Waterfox|Mozilla Firefox|Firefox|Microsoft\s*Edge|Google Chrome|Brave)\s*$",
    re.IGNORECASE,
)

_URL_SCHEME_RE = re.compile(r"^(?:https?|file|about|chrome|edge|moz-extension):", re.IGNORECASE)


def _clean_browser_title(title: str, url: str) -> str:
    cleaned = _TITLE_SUFFIX_RE.sub("", (title or "")).strip()
    if cleaned:
        return suggest_spoken_name(cleaned, max_words=4)
    try:
        host = urlparse(url).netloc
        host = re.sub(r"^www\.", "", host, flags=re.IGNORECASE)
        return suggest_spoken_name(host.split(".")[0], max_words=3)
    except Exception:
        return ""


class BrowserUrlExtractor(ContextExtractor):
    """Extracts the active tab URL from supported desktop web browsers."""

    def matches(self, window: ForegroundWindow, preferred_kind: Optional[str] = None) -> bool:
        if preferred_kind in ("snippet", "application", "file"):
            return False
        return window.exe_name in _BROWSER_CONFIG

    def capture(self, window: ForegroundWindow, preferred_kind: Optional[str] = None) -> Optional[CapturedResource]:
        if Key is None or window.exe_name not in _BROWSER_CONFIG:
            return None

        source_label, copy_keys = _BROWSER_CONFIG[window.exe_name]
        sentinel = "__CASTER_CAPTURE_SENTINEL__"

        with preserve_clipboard():
            try:
                pyperclip.copy(sentinel)
            except Exception:
                pass
            time.sleep(0.02)
            Key(copy_keys).execute()
            captured = wait_for_clipboard_change(sentinel, timeout=0.6)
            Key("escape").execute()

        url = (captured or "").strip()
        if not url or url == sentinel or not _URL_SCHEME_RE.match(url):
            return None

        return CapturedResource(
            kind="website",
            value=url,
            suggested_name=_clean_browser_title(window.title, url),
            source_app=source_label,
            scopes=[],
        )
