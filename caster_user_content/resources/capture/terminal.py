# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Hybrid PowerShell / Windows Terminal CWD Extractor

Resolution tiers:
1. Zero-keystroke PowerShell `$PROFILE` prompt hook (`data/terminal_cwd.json`),
   matched against descendant PIDs of the foreground terminal window.
2. Win32 PEB `CurrentDirectory.DosPath` read (< 0.05 ms) for `cmd.exe` and
   non-PowerShell shells where PEB tracks CWD accurately.
3. Clipboard-preserving PowerShell `(Get-Location).Path | Set-Clipboard` fallback.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import time
from typing import Dict, List, Optional, Tuple

import pyperclip

try:
    from castervoice.lib.actions import Key, Text
except Exception:  # pragma: no cover
    Key = None
    Text = None

from caster_user_content.resources.capture.base import (
    ContextExtractor,
    ForegroundWindow,
    preserve_clipboard,
    suggest_spoken_name,
    wait_for_clipboard_change,
)
from caster_user_content.resources.models import CapturedResource
from caster_user_content.util.win32_process import get_descendant_processes, read_process_peb_cwd

_TERMINAL_EXES = frozenset(
    {
        "windowsterminal.exe",
        "wt.exe",
        "powershell.exe",
        "pwsh.exe",
        "cmd.exe",
    }
)

_IDE_EXES = frozenset(
    {
        "code.exe",
        "antigravity ide.exe",
        "cursor.exe",
        "windsurf.exe",
        "vscodium.exe",
    }
)


def default_cwd_hook_path() -> Path:
    return Path(__file__).resolve().parents[3] / "data" / "terminal_cwd.json"


def _get_descendant_processes(root_pid: int) -> List[Tuple[int, str]]:
    """Return `(pid, exe_name_lower)` pairs for all descendants of `root_pid`."""
    return get_descendant_processes(root_pid)


def read_peb_cwd(pid: int) -> Optional[str]:
    """Read a 64-bit Windows process's Win32 PEB `CurrentDirectory.DosPath`."""
    return read_process_peb_cwd(pid)


class PowerShellTerminalExtractor(ContextExtractor):
    """Captures active working directory from Windows Terminal, PowerShell, CMD, or IDE terminals."""

    def __init__(self, hook_path: Optional[Path] = None):
        self.hook_path = Path(hook_path) if hook_path is not None else default_cwd_hook_path()

    def _is_ide_terminal_active(self, window: ForegroundWindow) -> bool:
        if window.exe_name not in _IDE_EXES:
            return False
        try:
            from caster_user_content.util.powershell_context import is_powershell_active

            return bool(is_powershell_active(executable=window.exe_name, title=window.title, handle=window.hwnd))
        except Exception:
            return False

    def matches(self, window: ForegroundWindow, preferred_kind: Optional[str] = None) -> bool:
        if preferred_kind in ("website", "snippet", "application", "file"):
            return False
        if window.exe_name in _TERMINAL_EXES:
            return True
        return self._is_ide_terminal_active(window)

    def _read_hook_map(self) -> Dict[str, dict]:
        if not self.hook_path.exists():
            return {}
        try:
            with open(self.hook_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, dict):
                return data
        except Exception:
            pass
        return {}

    def _capture_from_hook(self, candidate_pids: List[int]) -> Optional[str]:
        hook_data = self._read_hook_map()
        if not hook_data:
            return None

        best_ts = -1.0
        best_cwd: Optional[str] = None
        for pid in candidate_pids:
            entry = hook_data.get(str(pid))
            if not isinstance(entry, dict):
                continue
            cwd = str(entry.get("cwd", "")).strip()
            ts = float(entry.get("ts", 0.0))
            if cwd and os.path.isdir(cwd) and ts >= best_ts:
                best_ts = ts
                best_cwd = cwd
        return best_cwd

    def _capture_from_clipboard_fallback(self, is_cmd: bool) -> Optional[str]:
        if Key is None or Text is None:
            return None
        sentinel = "__CASTER_CWD_SENTINEL__"
        cmd = "echo %CD% | clip" if is_cmd else "(Get-Location).Path | Set-Clipboard"
        with preserve_clipboard():
            try:
                pyperclip.copy(sentinel)
            except Exception:
                pass
            time.sleep(0.02)
            Text(cmd, pause=0.0).execute()
            Key("enter").execute()
            raw = wait_for_clipboard_change(sentinel, timeout=0.9)
        path = (raw or "").strip().strip('"')
        if path and path != sentinel and os.path.isdir(path):
            return path
        return None

    def capture(self, window: ForegroundWindow, preferred_kind: Optional[str] = None) -> Optional[CapturedResource]:
        descendants = _get_descendant_processes(window.pid)
        candidate_pids = [window.pid] + [pid for pid, _ in descendants]
        shell_descendants = [(pid, exe) for pid, exe in descendants if exe in ("pwsh.exe", "powershell.exe", "cmd.exe")]

        cwd: Optional[str] = None
        source_label = "Windows Terminal" if window.exe_name in ("windowsterminal.exe", "wt.exe") else window.exe_name

        # Tier 1: Zero-keystroke PowerShell $PROFILE hook (exact active tab $PWD).
        cwd = self._capture_from_hook(candidate_pids)

        # Tier 2: Win32 PEB CWD (accurate for cmd.exe or standalone shells without Push-Location drift).
        if not cwd:
            if window.exe_name == "cmd.exe":
                cwd = read_peb_cwd(window.pid)
            elif shell_descendants and len(shell_descendants) == 1 and shell_descendants[0][1] == "cmd.exe":
                cwd = read_peb_cwd(shell_descendants[0][0])

        # Tier 3: Clipboard-preserving prompt command fallback for PowerShell / ambiguous WT tabs.
        if not cwd:
            is_cmd = window.exe_name == "cmd.exe"
            cwd = self._capture_from_clipboard_fallback(is_cmd=is_cmd)

        if not cwd:
            return None

        return CapturedResource(
            kind="directory",
            value=os.path.normpath(cwd),
            suggested_name=suggest_spoken_name(Path(cwd).name or cwd),
            source_app=source_label,
            scopes=["cli", "explorer"],
        )
