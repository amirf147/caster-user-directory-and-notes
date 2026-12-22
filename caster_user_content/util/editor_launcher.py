"""
Editor Launcher Module

Provides console-free subprocess launching for Antigravity IDE (and compatible
VS Code-family CLIs) with native workspace-window routing and `--goto` support.

Copyright (c) 2024-2026 Amir Farhadi
SPDX-License-Identifier: Apache-2.0
"""

from dataclasses import dataclass
from pathlib import Path
import ctypes
import shutil
import subprocess
import sys
from typing import List, Optional

from castervoice.lib import printer

from caster_user_content import environment_variables as ev

ASFW_ANY = -1
DEFAULT_EDITOR_CLI = "antigravity-ide"


@dataclass(frozen=True)
class EditorConfig:
    """Configuration for invoking an external code editor CLI."""

    cli_command: str = DEFAULT_EDITOR_CLI
    supports_goto: bool = True


class EditorLauncher:
    """Launches files in an editor CLI without synthetic keystrokes or shell windows."""

    def __init__(self, config: Optional[EditorConfig] = None):
        if config is None:
            cli = getattr(ev, "EDITOR_CLI", DEFAULT_EDITOR_CLI)
            config = EditorConfig(cli_command=cli)
        self.config = config

    def resolve_executable(self) -> Optional[str]:
        """Resolve the configured editor CLI command on PATH."""
        return shutil.which(self.config.cli_command)

    def build_command(
        self,
        file_path,
        line: Optional[int] = None,
        column: Optional[int] = None,
        reuse_window: bool = False,
        new_window: bool = False,
    ) -> List[str]:
        """Build the argv list for opening a file (optionally at a line/column)."""
        executable = self.resolve_executable()
        if not executable:
            raise FileNotFoundError(f"Editor CLI '{self.config.cli_command}' was not found on PATH.")

        target = Path(file_path).resolve()
        cmd: List[str] = [executable]

        if reuse_window:
            cmd.append("-r")
        elif new_window:
            cmd.append("-n")

        if line is not None and self.config.supports_goto:
            location = f"{target}:{int(line)}"
            if column is not None:
                location = f"{location}:{int(column)}"
            cmd.extend(["--goto", location])
        else:
            cmd.append(str(target))

        return cmd

    def _allow_foreground(self) -> None:
        """Permit the spawned editor window to take foreground focus on Windows."""
        if sys.platform != "win32":
            return
        try:
            ctypes.windll.user32.AllowSetForegroundWindow(ASFW_ANY)
        except Exception:
            pass

    def open_file(
        self,
        file_path,
        line: Optional[int] = None,
        column: Optional[int] = None,
        reuse_window: bool = False,
        new_window: bool = False,
    ) -> bool:
        """Open a file in the associated editor window without spawning a console."""
        target = Path(file_path).resolve()
        if not target.exists():
            printer.out(f"EditorLauncher: File not found: {target}")
            return False

        try:
            cmd = self.build_command(
                target,
                line=line,
                column=column,
                reuse_window=reuse_window,
                new_window=new_window,
            )
        except FileNotFoundError as exc:
            printer.out(f"EditorLauncher: {exc}")
            return False

        self._allow_foreground()

        popen_kwargs = {
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
        }
        if sys.platform == "win32":
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startupinfo.wShowWindow = subprocess.SW_HIDE
            popen_kwargs["startupinfo"] = startupinfo
            popen_kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)

        try:
            subprocess.Popen(cmd, **popen_kwargs)
            return True
        except Exception as exc:
            printer.out(f"EditorLauncher: Failed to launch '{target}': {exc}")
            return False


default_launcher = EditorLauncher()


def open_file(
    file_path,
    line: Optional[int] = None,
    column: Optional[int] = None,
    reuse_window: bool = False,
    new_window: bool = False,
) -> bool:
    """Open a file using the default EditorLauncher instance."""
    return default_launcher.open_file(
        file_path,
        line=line,
        column=column,
        reuse_window=reuse_window,
        new_window=new_window,
    )
