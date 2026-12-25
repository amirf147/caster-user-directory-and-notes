# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Typed 64-Bit-Safe Win32 Process, Window, and PEB Helpers

Centralizes raw `ctypes` Win32/NT API bindings with explicit `argtypes` and
`restype` prototypes on isolated `WinDLL` instances so 64-bit `HANDLE`, `HWND`,
and `SIZE_T` values are never truncated and third-party libraries sharing
`ctypes.windll` are not mutated.
"""

from __future__ import annotations

from collections import deque
import ctypes
from ctypes import wintypes
import os
import sys
from typing import Dict, List, Optional, Tuple

ASFW_ANY = -1
ASFW_ANY_DWORD = 0xFFFFFFFF
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
TH32CS_SNAPPROCESS = 0x00000002
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
PROCESS_QUERY_INFORMATION = 0x0400
PROCESS_VM_READ = 0x0010
KEYEVENTF_KEYUP = 0x0002
SW_RESTORE = 9


class PROCESSENTRY32(ctypes.Structure):
    """Win32 `PROCESSENTRY32` structure for Toolhelp32 process enumeration."""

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


class PROCESS_BASIC_INFORMATION(ctypes.Structure):
    """64-bit `PROCESS_BASIC_INFORMATION` layout for `NtQueryInformationProcess`."""

    _fields_ = [
        ("Reserved1", ctypes.c_void_p),
        ("PebBaseAddress", ctypes.c_void_p),
        ("Reserved2", ctypes.c_void_p * 2),
        ("UniqueProcessId", ctypes.c_size_t),
        ("Reserved3", ctypes.c_void_p),
    ]


class UNICODE_STRING(ctypes.Structure):
    """Win32/NT `UNICODE_STRING` header inside `RTL_USER_PROCESS_PARAMETERS`."""

    _fields_ = [
        ("Length", wintypes.USHORT),
        ("MaximumLength", wintypes.USHORT),
        ("Buffer", ctypes.c_void_p),
    ]


def _init_win32_dlls():
    """Create private typed `WinDLL` bindings on Windows; returns `(None, None, None)` elsewhere."""
    if sys.platform != "win32":
        return None, None, None

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    ntdll = ctypes.WinDLL("ntdll", use_last_error=True)

    # user32 prototypes
    user32.AllowSetForegroundWindow.argtypes = [wintypes.DWORD]
    user32.AllowSetForegroundWindow.restype = wintypes.BOOL

    user32.GetForegroundWindow.argtypes = []
    user32.GetForegroundWindow.restype = wintypes.HWND

    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD

    user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    user32.GetWindowTextLengthW.restype = ctypes.c_int

    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowTextW.restype = ctypes.c_int

    user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    user32.FindWindowW.restype = wintypes.HWND

    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.ShowWindow.restype = wintypes.BOOL

    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.SetForegroundWindow.restype = wintypes.BOOL

    user32.SwitchToThisWindow.argtypes = [wintypes.HWND, wintypes.BOOL]
    user32.SwitchToThisWindow.restype = None

    user32.keybd_event.argtypes = [wintypes.BYTE, wintypes.BYTE, wintypes.DWORD, ctypes.c_size_t]
    user32.keybd_event.restype = None

    # kernel32 prototypes
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE

    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL

    kernel32.QueryFullProcessImageNameW.argtypes = [
        wintypes.HANDLE,
        wintypes.DWORD,
        wintypes.LPWSTR,
        ctypes.POINTER(wintypes.DWORD),
    ]
    kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL

    kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE

    kernel32.Process32First.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32)]
    kernel32.Process32First.restype = wintypes.BOOL

    kernel32.Process32Next.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32)]
    kernel32.Process32Next.restype = wintypes.BOOL

    kernel32.ReadProcessMemory.argtypes = [
        wintypes.HANDLE,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_size_t,
        ctypes.POINTER(ctypes.c_size_t),
    ]
    kernel32.ReadProcessMemory.restype = wintypes.BOOL

    # ntdll prototypes
    ntdll.NtQueryInformationProcess.argtypes = [
        wintypes.HANDLE,
        ctypes.c_ulong,
        ctypes.c_void_p,
        ctypes.c_ulong,
        ctypes.POINTER(ctypes.c_ulong),
    ]
    ntdll.NtQueryInformationProcess.restype = ctypes.c_long

    return user32, kernel32, ntdll


_user32, _kernel32, _ntdll = _init_win32_dlls()


def allow_set_foreground_window(pid: int = ASFW_ANY) -> bool:
    """Allow the specified process (or `ASFW_ANY`) to set foreground focus."""
    if _user32 is None:
        return False
    try:
        dword_pid = ASFW_ANY_DWORD if pid == ASFW_ANY else int(pid)
        return bool(_user32.AllowSetForegroundWindow(dword_pid))
    except Exception:
        return False


def get_foreground_hwnd() -> int:
    """Return the active foreground HWND, or `0` if unavailable."""
    if _user32 is None:
        return 0
    try:
        return int(_user32.GetForegroundWindow() or 0)
    except Exception:
        return 0


def get_window_pid(hwnd: Optional[int]) -> Optional[int]:
    """Return the process ID owning `hwnd`, or `None` if invalid."""
    if _user32 is None or not hwnd:
        return None
    try:
        pid = wintypes.DWORD(0)
        res = _user32.GetWindowThreadProcessId(int(hwnd), ctypes.byref(pid))
        return int(pid.value) if (res and pid.value > 0) else None
    except Exception:
        return None


def get_window_title(hwnd: int) -> str:
    """Return the Unicode title text for `hwnd`, or an empty string."""
    if _user32 is None or not hwnd:
        return ""
    try:
        length = _user32.GetWindowTextLengthW(int(hwnd))
        if length <= 0:
            return ""
        buf = ctypes.create_unicode_buffer(length + 1)
        _user32.GetWindowTextW(int(hwnd), buf, length + 1)
        return buf.value
    except Exception:
        return ""


def find_window(class_name: Optional[str] = None, window_name: Optional[str] = None) -> int:
    """Find a top-level window handle by class name and/or title."""
    if _user32 is None:
        return 0
    try:
        return int(_user32.FindWindowW(class_name, window_name) or 0)
    except Exception:
        return 0


def show_window(hwnd: int, cmd_show: int = SW_RESTORE) -> bool:
    """Invoke `ShowWindow` on `hwnd`."""
    if _user32 is None or not hwnd:
        return False
    try:
        return bool(_user32.ShowWindow(int(hwnd), int(cmd_show)))
    except Exception:
        return False


def set_foreground_window(hwnd: int) -> bool:
    """Invoke `SetForegroundWindow` on `hwnd`."""
    if _user32 is None or not hwnd:
        return False
    try:
        return bool(_user32.SetForegroundWindow(int(hwnd)))
    except Exception:
        return False


def switch_to_this_window(hwnd: int, alt_tab: bool = True) -> None:
    """Invoke legacy shell activation `SwitchToThisWindow` on `hwnd`."""
    if _user32 is None or not hwnd:
        return
    try:
        _user32.SwitchToThisWindow(int(hwnd), bool(alt_tab))
    except Exception:
        pass


def send_keybd_event(vk: int, scan: int = 0, flags: int = 0, extra_info: int = 0) -> None:
    """Synthesize a single keyboard event via typed `user32.keybd_event`."""
    if _user32 is None:
        return
    _user32.keybd_event(int(vk), int(scan), int(flags), int(extra_info))


def get_process_exe_path(pid: int) -> str:
    """Return the full executable path for `pid`, or an empty string."""
    if _kernel32 is None or not pid:
        return ""
    try:
        h_proc = _kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
        if not h_proc:
            return ""
        try:
            buf = ctypes.create_unicode_buffer(1024)
            size = wintypes.DWORD(1024)
            if _kernel32.QueryFullProcessImageNameW(h_proc, 0, buf, ctypes.byref(size)):
                return buf.value
        finally:
            _kernel32.CloseHandle(h_proc)
    except Exception:
        pass
    return ""


def get_window_exe_name(hwnd: Optional[int]) -> str:
    """Return the lowercase executable basename for `hwnd`, or an empty string."""
    pid = get_window_pid(hwnd)
    if not pid:
        return ""
    exe_path = get_process_exe_path(pid)
    return os.path.basename(exe_path).lower() if exe_path else ""


def get_descendant_processes(root_pid: int) -> List[Tuple[int, str]]:
    """Return `(pid, exe_name_lower)` pairs for all descendants of `root_pid`."""
    if _kernel32 is None or not root_pid:
        return []
    result: List[Tuple[int, str]] = []
    try:
        h_snap = _kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
        if not h_snap or h_snap == INVALID_HANDLE_VALUE:
            return []
        try:
            pe = PROCESSENTRY32()
            pe.dwSize = ctypes.sizeof(PROCESSENTRY32)
            children_map: Dict[int, List[int]] = {}
            exe_map: Dict[int, str] = {}
            if _kernel32.Process32First(h_snap, ctypes.byref(pe)):
                while True:
                    children_map.setdefault(int(pe.th32ParentProcessID), []).append(int(pe.th32ProcessID))
                    exe_map[int(pe.th32ProcessID)] = pe.szExeFile.decode("utf-8", errors="ignore").lower()
                    if not _kernel32.Process32Next(h_snap, ctypes.byref(pe)):
                        break
        finally:
            _kernel32.CloseHandle(h_snap)

        queue: deque[int] = deque([int(root_pid)])
        visited = set()
        while queue:
            current = queue.popleft()
            if current in visited:
                continue
            visited.add(current)
            for child_pid in children_map.get(current, ()):
                result.append((child_pid, exe_map.get(child_pid, "")))
                queue.append(child_pid)
    except Exception:
        return []
    return result


def read_process_peb_cwd(pid: int) -> Optional[str]:
    """Read a 64-bit Windows process's Win32 PEB `CurrentDirectory.DosPath`."""
    if _kernel32 is None or _ntdll is None or not pid:
        return None
    if ctypes.sizeof(ctypes.c_void_p) != 8:
        return None

    try:
        h_proc = _kernel32.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, int(pid))
        if not h_proc:
            return None
        try:
            pbi = PROCESS_BASIC_INFORMATION()
            status = _ntdll.NtQueryInformationProcess(h_proc, 0, ctypes.byref(pbi), ctypes.sizeof(pbi), None)
            if status != 0 or not pbi.PebBaseAddress:
                return None

            proc_params_ptr = ctypes.c_void_p()
            bytes_read = ctypes.c_size_t()
            # 64-bit PEB: ProcessParameters pointer at offset 0x20
            if not _kernel32.ReadProcessMemory(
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
            us = UNICODE_STRING()
            if not _kernel32.ReadProcessMemory(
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
            if not _kernel32.ReadProcessMemory(
                h_proc,
                ctypes.c_void_p(us.Buffer),
                buf,
                us.Length,
                ctypes.byref(bytes_read),
            ):
                return None

            value = buf.value.rstrip("\\/")
            return value + "\\" if len(value) == 2 and value[1] == ":" else value
        finally:
            _kernel32.CloseHandle(h_proc)
    except Exception:
        return None
