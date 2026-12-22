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

import ctypes
from ctypes import wintypes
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


class _PROCESSENTRY32(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", wintypes.LONG),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", ctypes.c_char * 260),
    ]


class _PBI(ctypes.Structure):
    _fields_ = [
        ("Reserved1", ctypes.c_void_p),
        ("PebBaseAddress", ctypes.c_void_p),
        ("Reserved2", ctypes.c_void_p * 2),
        ("UniqueProcessId", ctypes.c_size_t),
        ("Reserved3", ctypes.c_void_p),
    ]


class _UNICODE_STRING(ctypes.Structure):
    _fields_ = [
        ("Length", wintypes.USHORT),
        ("MaximumLength", wintypes.USHORT),
        ("Buffer", ctypes.c_void_p),
    ]


def _get_descendant_processes(root_pid: int) -> List[Tuple[int, str]]:
    """Return `(pid, exe_name_lower)` pairs for all descendants of `root_pid`."""
    if not root_pid:
        return []
    result: List[Tuple[int, str]] = []
    try:
        # TH32CS_SNAPPROCESS = 0x00000002
        h_snap = ctypes.windll.kernel32.CreateToolhelp32Snapshot(0x00000002, 0)
        if h_snap == -1:
            return []
        try:
            pe = _PROCESSENTRY32()
            pe.dwSize = ctypes.sizeof(_PROCESSENTRY32)
            children_map: Dict[int, List[int]] = {}
            exe_map: Dict[int, str] = {}
            if ctypes.windll.kernel32.Process32First(h_snap, ctypes.byref(pe)):
                while True:
                    children_map.setdefault(pe.th32ParentProcessID, []).append(pe.th32ProcessID)
                    exe_map[pe.th32ProcessID] = pe.szExeFile.decode("utf-8", errors="ignore").lower()
                    if not ctypes.windll.kernel32.Process32Next(h_snap, ctypes.byref(pe)):
                        break
        finally:
            ctypes.windll.kernel32.CloseHandle(h_snap)

        queue = [root_pid]
        visited = set()
        while queue:
            cur = queue.pop(0)
            if cur in visited:
                continue
            visited.add(cur)
            for child in children_map.get(cur, []):
                result.append((child, exe_map.get(child, "")))
                queue.append(child)
    except Exception:
        return []
    return result


def read_peb_cwd(pid: int) -> Optional[str]:
    """Read a 64-bit Windows process's Win32 PEB `CurrentDirectory.DosPath`."""
    if not pid:
        return None
    try:
        # PROCESS_QUERY_INFORMATION (0x0400) | PROCESS_VM_READ (0x0010)
        h_proc = ctypes.windll.kernel32.OpenProcess(0x0410, False, pid)
        if not h_proc:
            return None
        try:
            pbi = _PBI()
            status = ctypes.windll.ntdll.NtQueryInformationProcess(
                h_proc, 0, ctypes.byref(pbi), ctypes.sizeof(pbi), None
            )
            if status != 0 or not pbi.PebBaseAddress:
                return None
            proc_params_ptr = ctypes.c_void_p()
            bytes_read = ctypes.c_size_t()
            # 64-bit PEB: ProcessParameters pointer at offset 0x20
            if not ctypes.windll.kernel32.ReadProcessMemory(
                h_proc,
                ctypes.c_void_p(pbi.PebBaseAddress + 0x20),
                ctypes.byref(proc_params_ptr),
                ctypes.sizeof(proc_params_ptr),
                ctypes.byref(bytes_read),
            ):
                return None
            if not proc_params_ptr.value:
                return None
            # RTL_USER_PROCESS_PARAMETERS: CurrentDirectory.DosPath at offset 0x38
            us = _UNICODE_STRING()
            if not ctypes.windll.kernel32.ReadProcessMemory(
                h_proc,
                ctypes.c_void_p(proc_params_ptr.value + 0x38),
                ctypes.byref(us),
                ctypes.sizeof(us),
                ctypes.byref(bytes_read),
            ):
                return None
            if not us.Length or not us.Buffer:
                return None
            buf = ctypes.create_unicode_buffer(us.Length // 2)
            if not ctypes.windll.kernel32.ReadProcessMemory(
                h_proc, ctypes.c_void_p(us.Buffer), buf, us.Length, ctypes.byref(bytes_read)
            ):
                return None
            value = buf.value.rstrip("\\/")
            return value + "\\" if len(value) == 2 and value[1] == ":" else value
        finally:
            ctypes.windll.kernel32.CloseHandle(h_proc)
    except Exception:
        return None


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
