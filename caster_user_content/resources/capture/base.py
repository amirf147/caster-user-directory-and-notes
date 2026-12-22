# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Base Types & Helpers for Foreground Context Capture Extractors
"""

from __future__ import annotations

from abc import ABC, abstractmethod
import contextlib
import ctypes
from ctypes import wintypes
from dataclasses import dataclass
import os
import re
import time
from typing import Iterator, Optional

import pyperclip

from caster_user_content.resources.models import CapturedResource


@dataclass(frozen=True)
class ForegroundWindow:
    """Snapshot of the active Win32 foreground window."""

    hwnd: int
    pid: int
    exe_path: str
    exe_name: str
    title: str


class ContextExtractor(ABC):
    """Strategy interface for extracting a `CapturedResource` from an active window."""

    @abstractmethod
    def matches(self, window: ForegroundWindow, preferred_kind: Optional[str] = None) -> bool:
        """Return True if this extractor handles the given window and preferred kind."""

    @abstractmethod
    def capture(self, window: ForegroundWindow, preferred_kind: Optional[str] = None) -> Optional[CapturedResource]:
        """Extract a `CapturedResource` from the window, or None if unavailable."""


def _query_process_exe_path(pid: int) -> str:
    """Return full executable path for a PID using Win32 QueryFullProcessImageNameW."""
    if not pid:
        return ""
    try:
        # PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        h_proc = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
        if not h_proc:
            return ""
        try:
            buf = ctypes.create_unicode_buffer(1024)
            size = wintypes.DWORD(1024)
            if ctypes.windll.kernel32.QueryFullProcessImageNameW(h_proc, 0, buf, ctypes.byref(size)):
                return buf.value
        finally:
            ctypes.windll.kernel32.CloseHandle(h_proc)
    except Exception:
        pass
    return ""


def get_foreground_window() -> ForegroundWindow:
    """Query the active foreground window handle, PID, executable, and title."""
    try:
        hwnd = int(ctypes.windll.user32.GetForegroundWindow() or 0)
        if not hwnd:
            return ForegroundWindow(hwnd=0, pid=0, exe_path="", exe_name="", title="")

        pid = wintypes.DWORD(0)
        ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))

        length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
        title = ""
        if length > 0:
            buf = ctypes.create_unicode_buffer(length + 1)
            ctypes.windll.user32.GetWindowTextW(hwnd, buf, length + 1)
            title = buf.value

        exe_path = _query_process_exe_path(pid.value)
        exe_name = os.path.basename(exe_path).lower() if exe_path else ""
        return ForegroundWindow(hwnd=hwnd, pid=pid.value, exe_path=exe_path, exe_name=exe_name, title=title)
    except Exception:
        return ForegroundWindow(hwnd=0, pid=0, exe_path="", exe_name="", title="")


def suggest_spoken_name(raw: str, max_words: int = 5) -> str:
    """
    Normalize a folder name, filename stem, or page title into a clean lowercase
    spoken alias suggestion suitable for Kaldi.
    """
    if not raw:
        return ""
    # Split camelCase / PascalCase boundaries before stripping punctuation.
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", str(raw))
    text = re.sub(r"[_\-\./\\]+", " ", text)
    text = re.sub(r"[^A-Za-z0-9'\s]+", " ", text)
    words = [w.lower() for w in text.split() if w.strip()]
    if max_words and len(words) > max_words:
        words = words[:max_words]
    return " ".join(words)


@contextlib.contextmanager
def preserve_clipboard() -> Iterator[str]:
    """
    Temporarily snapshot the text clipboard and guarantee restoration on exit.
    Yields the previous clipboard string.
    """
    try:
        original = pyperclip.paste()
    except Exception:
        original = ""
    try:
        yield original
    finally:
        # Small pause lets target app finish reading/writing before restoring.
        time.sleep(0.05)
        try:
            pyperclip.copy(original)
        except Exception:
            pass


def wait_for_clipboard_change(previous: str, timeout: float = 0.6, poll_interval: float = 0.025) -> str:
    """Poll clipboard until text changes from `previous` or timeout expires."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            current = pyperclip.paste()
            if current != previous and current.strip():
                return current
        except Exception:
            pass
        time.sleep(poll_interval)
    try:
        return pyperclip.paste()
    except Exception:
        return ""
