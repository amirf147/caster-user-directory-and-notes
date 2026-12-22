# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Non-blocking Subprocess Bridge for Launching Resource Registry Dialogs

Spawns the PySide2 dialog in an isolated child process so Kaldi's recognition
thread never blocks, and immediately calls `resource_registry.reload()` on exit
code 0 so newly added entries are speakable right away.
"""

from __future__ import annotations

import ctypes
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
from typing import Optional

try:
    from castervoice.lib import printer
except Exception:  # pragma: no cover

    class _FallbackPrinter:
        @staticmethod
        def out(msg: str) -> None:
            print(msg)

    printer = _FallbackPrinter()

from caster_user_content.resources.models import CapturedResource
from caster_user_content.resources.registry import resource_registry

ASFW_ANY = -1
_active_manager_proc: Optional[subprocess.Popen] = None


def _allow_foreground() -> None:
    if sys.platform == "win32":
        try:
            ctypes.windll.user32.AllowSetForegroundWindow(ASFW_ANY)
        except Exception:
            pass


def _package_parent_dir() -> str:
    # `<caster_user>/` so `-m caster_user_content.resources.gui.runner` always resolves.
    return str(Path(__file__).resolve().parents[3])


def _build_env() -> dict:
    env = os.environ.copy()
    root = _package_parent_dir()
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{root}{os.pathsep}{existing}" if existing else root
    return env


def _spawn_and_watch(cmd: list[str]) -> subprocess.Popen:
    _allow_foreground()
    popen_kwargs = {
        "env": _build_env(),
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
    }
    if sys.platform == "win32":
        popen_kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)

    proc = subprocess.Popen(cmd, **popen_kwargs)

    def _wait_and_reload() -> None:
        code = proc.wait()
        if code == 0:
            resource_registry.reload(force=True, log=True)

    threading.Thread(target=_wait_and_reload, name="ResourceGuiReloadMonitor", daemon=True).start()
    return proc


def launch_quick_add(captured: CapturedResource) -> subprocess.Popen:
    """Write captured context payload to a temp JSON file and launch QuickAddDialog."""
    data_dir = resource_registry.store.path.parent
    data_dir.mkdir(parents=True, exist_ok=True)
    fd, payload_path = tempfile.mkstemp(prefix=".quick_add_", suffix=".json", dir=str(data_dir))
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(captured.to_dict(), fh, indent=2)

    cmd = [
        sys.executable,
        "-m",
        "caster_user_content.resources.gui.runner",
        "--mode",
        "quick-add",
        "--payload",
        payload_path,
    ]
    return _spawn_and_watch(cmd)


def launch_manager() -> subprocess.Popen:
    """Launch (or focus) the ResourceManagerWindow subprocess."""
    global _active_manager_proc
    if _active_manager_proc is not None and _active_manager_proc.poll() is None:
        if sys.platform == "win32":
            try:
                user32 = ctypes.windll.user32
                hwnd = user32.FindWindowW(None, "Caster Resource Manager")
                if hwnd:
                    user32.ShowWindow(hwnd, 9)  # SW_RESTORE
                    user32.SetForegroundWindow(hwnd)
                    return _active_manager_proc
            except Exception:
                pass

    cmd = [sys.executable, "-m", "caster_user_content.resources.gui.runner", "--mode", "manager"]
    _active_manager_proc = _spawn_and_watch(cmd)
    return _active_manager_proc
