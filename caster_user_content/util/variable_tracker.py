"""
Variable Tracker Module

Provides live mtime-checked AST symbol lookup for Python files with a safe
line-scan fallback when a file contains temporary syntax errors.

Copyright (c) 2024-2026 Amir Farhadi
SPDX-License-Identifier: Apache-2.0
"""

import ast
from pathlib import Path
import re
from typing import Dict, Optional

from caster_user_content import environment_variables as ev

_ASSIGN_FALLBACK_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\s*(?::[^=]+)?=")


class VariableTracker:
    """Tracks top-level variable definitions and their line numbers in a Python file."""

    def __init__(self, file_path):
        self.file_path = Path(file_path).resolve()
        self.var_positions: Dict[str, int] = {}
        self._last_mtime: Optional[float] = None
        self._ensure_fresh()

    def _ensure_fresh(self) -> None:
        """Re-scan the file whenever its modification time has changed."""
        try:
            current_mtime = self.file_path.stat().st_mtime
        except OSError:
            return

        if self._last_mtime is None or current_mtime != self._last_mtime:
            self.scan_file()

    def _scan_with_ast(self, source: str) -> Dict[str, int]:
        """Parse source with AST and collect top-level assignment line numbers."""
        tree = ast.parse(source, filename=str(self.file_path))
        positions: Dict[str, int] = {}

        for node in tree.body:
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        positions[target.id] = node.lineno
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                positions[node.target.id] = node.lineno

        return positions

    def _scan_with_fallback(self, source: str) -> Dict[str, int]:
        """Fallback line scanner used when the file cannot be parsed as valid Python."""
        positions: Dict[str, int] = {}

        for line_no, raw_line in enumerate(source.splitlines(), start=1):
            if raw_line.startswith((" ", "\t")):
                continue
            stripped = raw_line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            match = _ASSIGN_FALLBACK_RE.match(stripped)
            if match:
                positions[match.group(1)] = line_no

        return positions

    def scan_file(self) -> Dict[str, int]:
        """Scan the target file and refresh the in-memory symbol table."""
        try:
            current_mtime = self.file_path.stat().st_mtime
            source = self.file_path.read_text(encoding="utf-8")
        except OSError:
            self.var_positions = {}
            self._last_mtime = None
            return self.var_positions

        try:
            self.var_positions = self._scan_with_ast(source)
        except SyntaxError:
            self.var_positions = self._scan_with_fallback(source)

        self._last_mtime = current_mtime
        return self.var_positions

    def get_line_number(self, var_name: str) -> Optional[int]:
        """Return the current 1-based line number for a variable, or None if missing."""
        self._ensure_fresh()
        return self.var_positions.get(var_name)


_tracker_registry: Dict[Path, VariableTracker] = {}


def get_tracker(file_path) -> VariableTracker:
    """Return a cached VariableTracker instance for the given file path."""
    resolved = Path(file_path).resolve()
    tracker = _tracker_registry.get(resolved)
    if tracker is None:
        tracker = VariableTracker(resolved)
        _tracker_registry[resolved] = tracker
    return tracker


# Default tracker for the environment variables file
var_tracker = get_tracker(ev.ENVIRONMENT_FILE)
