"""
Cli Module

Copyright (c) 2024-2026 Amir Farhadi
SPDX-License-Identifier: Apache-2.0
"""

from dragonfly import Choice, DictListRef, MappingRule, Pause, Mimic

from castervoice.lib.actions import Key

from castervoice.lib.actions import Text
from castervoice.lib.ctrl.mgr.rule_details import RuleDetails
from castervoice.lib.merge.state.short import R

from caster_user_content.resources import resource_registry
from caster_user_content.rules.apps.cli import cli_support


class CommandLineRule(MappingRule):
    mapping = {
        "go <path>": R(Text("cd %(path)s") + Key("enter")),
        "dirrup": R(Text("cd ../ ; ls;") + Key("enter")),
        "dir home": R(Text("cd; ls;") + Key("enter")),
        "pi twelve": R(Text("$p312 ")),
        "pi quit": R(Text("quit()") + Key("enter")),
        "pi exit": R(Text("exit()") + Key("enter")),
        # sqlite
        "see exit": R(Text(".exit") + Key("enter")),
        "wiper": R(Text("clear") + Key("enter")),
        # Redmine
        "start redmine": R(
            Mimic("go redmine") + Pause("50") + Text("bundle exec rails server -e production") + Key("enter")
        ),
    }
    extras = [
        DictListRef("path", resource_registry.dict_list("cli_paths", owner="CommandLineRule")),
        Choice("python_command", cli_support.PYTHON_COMMANDS),
    ]
    defaults = {}


_executables = [
    "cmd",
]


def get_rule():
    return CommandLineRule, RuleDetails(name="Command Line", executable=_executables)
