# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Global Copilot Desktop Module
"""

from dragonfly import Dictation, Function, MappingRule, Mouse, Pause

from castervoice.lib import utilities
from castervoice.lib.actions import Key, Text
from castervoice.lib.ctrl.mgr.rule_details import RuleDetails
from castervoice.lib.merge.state.short import R

from caster_user_content.util import app_switcher


def _focus_copilot() -> None:
    if app_switcher.switch_to_title("Copilot"):
        Pause("50").execute()
        Mouse("(0.5, 0.5)").execute()


def _close_copilot() -> None:
    # Guard Alt+F4 so a missing Copilot window never closes the active foreground app.
    if app_switcher.switch_to_title("Copilot"):
        Pause("30").execute()
        Key("a-f4").execute()


def _minimize_copilot() -> None:
    if app_switcher.switch_to_title("Copilot"):
        Pause("30").execute()
        utilities.minimize_window()


class GlobalCopilotDesktopRule(MappingRule):
    pronunciation = "global copilot desktop"
    mapping = {
        # Copilot from Microsoft
        "(show | hide) q | cuse": R(Key("a-space") + Pause("50") + Mouse("(0.5, 0.5)")),
        "new q": R(Key("a-space/180")),
        "q <prompt>": R(Key("a-space/180") + Text("%(prompt)s")),
        "new q max": R(Key("a-space/180, a-q")),
        "q clipboard": R(Key("a-space/180") + Key("c-v")),
        "chats": R(Function(_focus_copilot)),
        "close q": R(Function(_close_copilot)),
        "min q | minx": R(Function(_minimize_copilot)),
    }
    extras = [Dictation("prompt")]
    defaults = {}


def get_rule():
    details = RuleDetails(name="Global Copilot Desktop")
    return GlobalCopilotDesktopRule, details
