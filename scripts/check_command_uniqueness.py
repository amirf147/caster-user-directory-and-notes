#!/usr/bin/env python3
"""
Check Voice Rule Contracts & Command Uniqueness Module

Validates Caster rules under ``caster_user_content/rules/`` for:
1. Valid Python syntax across all rule modules.
2. CCR RuleDetails contract: rules specifying a non-None ``ccrtype`` must not
   pass ``name`` or ``grammar_name`` (Caster silently aborts registration).
3. Duplicate voice command specs within ``caster_user_content/rules/global/``.

Pass ``--all`` to also print informational cross-app collisions.

Copyright (c) 2024-2026 Amir Farhadi
SPDX-License-Identifier: Apache-2.0
"""

import argparse
import ast
from collections import defaultdict
import os
from pathlib import Path
import sys

# Directory to scan
RULES_DIR = Path("caster_user_content") / "rules"


class RuleContractVisitor(ast.NodeVisitor):
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.mappings: dict[str, list[str]] = {}
        self.ccr_violations: list[tuple[int, list[str]]] = []

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        # Look for a class-level attribute named 'mapping'
        for item in node.body:
            if isinstance(item, ast.Assign):
                for target in item.targets:
                    if isinstance(target, ast.Name) and target.id == "mapping":
                        if isinstance(item.value, ast.Dict):
                            extracted_keys = []
                            for key in item.value.keys:
                                if isinstance(key, ast.Constant) and isinstance(key.value, str):
                                    extracted_keys.append(key.value)
                            if extracted_keys:
                                self.mappings[node.name] = extracted_keys
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        fn = node.func
        fn_name = fn.id if isinstance(fn, ast.Name) else (fn.attr if isinstance(fn, ast.Attribute) else None)
        if fn_name == "RuleDetails":
            kw = {k.arg: k.value for k in node.keywords if k.arg}
            has_ccr = "ccrtype" in kw and not (isinstance(kw["ccrtype"], ast.Constant) and kw["ccrtype"].value is None)
            forbidden = [arg for arg in ("name", "grammar_name") if arg in kw]
            if has_ccr and forbidden:
                self.ccr_violations.append((node.lineno, forbidden))
        self.generic_visit(node)


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate Caster rule syntax, CCR contracts, and command uniqueness.")
    parser.add_argument(
        "--all",
        action="store_true",
        help="Also print informational collisions across mutually exclusive app-scoped rules.",
    )
    args = parser.parse_args()

    if not RULES_DIR.exists():
        print(f"Rules directory '{RULES_DIR}' not found. Ensure you are running this from the repository root.")
        sys.exit(1)

    print(f"Validating rule contracts and command uniqueness in '{RULES_DIR}'...")
    global_registry: dict[str, list[tuple[str, str]]] = defaultdict(list)
    all_registry: dict[str, list[tuple[str, str]]] = defaultdict(list)
    syntax_errors: list[tuple[str, str]] = []
    ccr_errors: list[tuple[str, int, list[str]]] = []

    for root, _, files in os.walk(RULES_DIR):
        for file in sorted(files):
            if not file.endswith(".py"):
                continue
            file_path = Path(root) / file
            posix_path = file_path.as_posix()
            is_global = "/global/" in posix_path

            try:
                content = file_path.read_text(encoding="utf-8")
                tree = ast.parse(content, filename=posix_path)
            except Exception as exc:
                syntax_errors.append((posix_path, str(exc)))
                continue

            visitor = RuleContractVisitor(posix_path)
            visitor.visit(tree)

            for lineno, forbidden in visitor.ccr_violations:
                ccr_errors.append((posix_path, lineno, forbidden))

            for class_name, keys in visitor.mappings.items():
                for key in keys:
                    normalized = key.strip()
                    all_registry[normalized].append((posix_path, class_name))
                    if is_global:
                        global_registry[normalized].append((posix_path, class_name))

    failures = 0

    for path, err in syntax_errors:
        failures += 1
        print(f"Syntax error in {path}: {err}")

    for path, lineno, forbidden in ccr_errors:
        failures += 1
        print(
            f"CCR RuleDetails contract violation in {path}:{lineno}: "
            f"CCR rule specifies forbidden argument(s) {', '.join(forbidden)}."
        )

    global_collisions = {cmd: occ for cmd, occ in global_registry.items() if len(occ) > 1}
    for cmd, occurrences in sorted(global_collisions.items()):
        failures += 1
        print(f"\nGlobal voice command collision for '{cmd}':")
        for path, class_name in occurrences:
            print(f"  - File: {path}, Class: {class_name}")

    if args.all:
        app_collisions = {cmd: occ for cmd, occ in all_registry.items() if len(occ) > 1}
        for cmd, occurrences in sorted(app_collisions.items()):
            print(f"\n[info] Cross-rule collision for '{cmd}':")
            for path, class_name in occurrences:
                print(f"  - File: {path}, Class: {class_name}")
        print(f"\nInformational cross-rule collisions: {len(app_collisions)}")

    if failures > 0:
        print(f"\nFound {failures} rule validation failure(s).")
        sys.exit(1)

    print("All rule syntax, CCR RuleDetails contracts, and global voice command checks passed.")
    sys.exit(0)


if __name__ == "__main__":
    main()
