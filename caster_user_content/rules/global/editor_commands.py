"""
Editor Commands Module

Opens configured files and jumps directly to variable definitions using the
editor CLI rather than synthetic Run-dialog keystrokes.

Copyright (c) 2024-2026 Amir Farhadi
SPDX-License-Identifier: Apache-2.0
"""

from dragonfly import Choice, Function, MappingRule
from castervoice.lib import printer
from castervoice.lib.ctrl.mgr.rule_details import RuleDetails
from castervoice.lib.merge.state.short import R

from caster_user_content import environment_variables as ev
from caster_user_content.util import editor_launcher, variable_tracker


def edit_file(file_path):
    """Open a configured file path in the associated IDE window."""
    editor_launcher.open_file(file_path)


def go_to_variable(env_var):
    """Open the environment variables file directly at the variable definition line."""
    symbol = env_var.upper()
    line_number = variable_tracker.var_tracker.get_line_number(symbol)
    if line_number is None:
        printer.out(f"EditorCommands: Variable '{symbol}' not found in {ev.ENVIRONMENT_FILE}")
        return
    printer.out(f"EditorCommands: Opening {symbol} at line {line_number}")
    editor_launcher.open_file(ev.ENVIRONMENT_FILE, line=line_number)


class EditorCommandsRule(MappingRule):
    pronunciation = "editor commands"
    mapping = {
        "edit <file_path>": R(Function(edit_file)),
        "modify <env_var>": R(Function(go_to_variable)),
    }
    extras = [
        Choice("file_path", ev.CASTER_FILE_PATHS),
        Choice("env_var", ev.ENVIRONMENT_VARIABLES),
    ]
    defaults = {}


def get_rule():
    details = RuleDetails(name="Editor Commands")
    return EditorCommandsRule, details
