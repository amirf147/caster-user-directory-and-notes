# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Resource Management Global Rule

Captures active foreground context (File Explorer folders/files, browser URLs,
PowerShell/Windows Terminal working directories, IDE files, selected text
snippets, and running applications) and opens the non-blocking PySide2
Quick-Add or Resource Manager dialog with instant live DictList reloading.
"""

from dragonfly import Function, MappingRule

from castervoice.lib import printer
from castervoice.lib.ctrl.mgr.rule_details import RuleDetails
from castervoice.lib.merge.state.short import R

from caster_user_content.resources.capture import capture_service
from caster_user_content.resources.gui import runner_bridge
from caster_user_content.resources.registry import resource_registry
from caster_user_content.util import editor_launcher


def _quick_add(preferred_kind=None):
    captured = capture_service.capture_foreground(preferred_kind=preferred_kind)
    printer.out(f"ResourceManagement: Captured {captured.kind} from {captured.source_app}: {captured.value[:80]!r}")
    runner_bridge.launch_quick_add(captured)


def _open_manager():
    runner_bridge.launch_manager()


def _edit_resources_toml():
    path = resource_registry.store.path
    if not path.exists():
        printer.out(f"ResourceManagement: Store file not found: {path}")
        return
    editor_launcher.open_file(path)


def _refresh_resources():
    resource_registry.reload(force=True, log=True)


class ResourceManagementRule(MappingRule):
    pronunciation = "resource management"

    mapping = {
        "add [this] (path | folder)": R(Function(_quick_add, preferred_kind=None)),
        "add [this] (site | website)": R(Function(_quick_add, preferred_kind="website")),
        "add [this] file": R(Function(_quick_add, preferred_kind="file")),
        "add [this] app": R(Function(_quick_add, preferred_kind="app")),
        "add [this] (text | snippet)": R(Function(_quick_add, preferred_kind="snippet")),
        "manage resources": R(Function(_open_manager)),
        "edit resources": R(Function(_edit_resources_toml)),
        "refresh resources": R(Function(_refresh_resources)),
    }


def get_rule():
    details = RuleDetails(name="Resource Management")
    return ResourceManagementRule, details
