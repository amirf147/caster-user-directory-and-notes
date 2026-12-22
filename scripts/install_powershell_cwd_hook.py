#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Install (or print) the lightweight PowerShell `$PROFILE` prompt hook used by
`PowerShellTerminalExtractor` for zero-keystroke active-tab CWD capture.

Usage:
    py -3.10 scripts/install_powershell_cwd_hook.py --print
    py -3.10 scripts/install_powershell_cwd_hook.py --install
"""

import argparse
from pathlib import Path
import subprocess
import sys

HOOK_MARKER_START = "# >>> Caster Resource Registry CWD Hook >>>"
HOOK_MARKER_END = "# <<< Caster Resource Registry CWD Hook <<<"

HOOK_BLOCK = f"""{HOOK_MARKER_START}
if (-not (Get-Variable -Name _CasterOriginalPrompt -Scope Global -ErrorAction SilentlyContinue)) {{
    $global:_CasterOriginalPrompt = $function:prompt
    function global:prompt {{
        try {{
            $hookFile = Join-Path $env:LOCALAPPDATA 'caster\\data\\terminal_cwd.json'
            $dir = Split-Path -Parent $hookFile
            if (-not (Test-Path $dir)) {{ New-Item -ItemType Directory -Path $dir -Force | Out-Null }}
            $map = @{{}}
            if (Test-Path $hookFile) {{
                $raw = Get-Content -Path $hookFile -Raw -ErrorAction SilentlyContinue
                if ($raw) {{
                    $parsed = $raw | ConvertFrom-Json -ErrorAction SilentlyContinue
                    if ($parsed) {{
                        $parsed.PSObject.Properties | ForEach-Object {{ $map[$_.Name] = $_.Value }}
                    }}
                }}
            }}
            $map["$PID"] = @{{ cwd = $PWD.Path; ts = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() / 1000.0 }}
            $tmp = "$hookFile.$PID.tmp"
            ($map | ConvertTo-Json -Compress -Depth 4) | Set-Content -Path $tmp -Encoding UTF8 -NoNewline
            Move-Item -Path $tmp -Destination $hookFile -Force
        }} catch {{}}
        & $global:_CasterOriginalPrompt
    }}
}}
{HOOK_MARKER_END}
"""


def get_profile_paths() -> list[Path]:
    """Query PowerShell 7 (`pwsh`) and Windows PowerShell (`powershell`) `$PROFILE` paths."""
    paths: list[Path] = []
    for shell in ("pwsh", "powershell"):
        try:
            proc = subprocess.run(
                [shell, "-NoProfile", "-Command", "$PROFILE.CurrentUserCurrentHost"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                p = Path(proc.stdout.strip())
                if p not in paths:
                    paths.append(p)
        except Exception:
            continue
    return paths


def install_into(profile_path: Path) -> str:
    profile_path.parent.mkdir(parents=True, exist_ok=True)
    existing = profile_path.read_text(encoding="utf-8") if profile_path.exists() else ""
    if HOOK_MARKER_START in existing and HOOK_MARKER_END in existing:
        start = existing.index(HOOK_MARKER_START)
        end = existing.index(HOOK_MARKER_END) + len(HOOK_MARKER_END)
        updated = existing[:start] + HOOK_BLOCK.rstrip() + existing[end:]
        action = "Updated"
    else:
        sep = "\n\n" if existing and not existing.endswith("\n\n") else ""
        updated = existing + sep + HOOK_BLOCK
        action = "Installed"
    profile_path.write_text(updated, encoding="utf-8")
    return f"{action} hook in {profile_path}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Print or install the PowerShell CWD hook for Caster.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--print", action="store_true", help="Print the PowerShell hook snippet without modifying files."
    )
    group.add_argument("--install", action="store_true", help="Install/update the hook in detected $PROFILE files.")
    args = parser.parse_args()

    if args.install:
        profiles = get_profile_paths()
        if not profiles:
            print("No PowerShell executables found.", file=sys.stderr)
            return 1
        for p in profiles:
            print(install_into(p))
        return 0

    print(HOOK_BLOCK)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
