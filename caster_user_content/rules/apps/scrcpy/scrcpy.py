"""
Scrcpy Module

Copyright (c) 2024-2026 Amir Farhadi
SPDX-License-Identifier: Apache-2.0
"""

from dragonfly import DictListRef, MappingRule, Pause

from castervoice.lib.actions import Key, Mouse

from castervoice.lib.actions import Text
from castervoice.lib.ctrl.mgr.rule_details import RuleDetails
from castervoice.lib.merge.state.short import R

from caster_user_content import environment_variables as ev
from caster_user_content.resources import resource_registry


class ScreenCopyRule(MappingRule):
    mapping = {
        "go home": R(Key("a-h")),
        "go back": R(Key("a-b")),
        "show menu": R(Key("a-m")),
        "switcher": R(Key("a-s")),
        "hit power": R(Key("a-p")),
        "phone screen off": R(Key("a-o")),
        "phone screen on": R(Key("as-o")),
        "show (alerts | notifications)": R(Key("a-n")),
        "show quick settings": R(Key("alt:down, n/20, n, alt:up")),
        "hide (alerts | notifications)": R(Key("a-a")),
        "show f p s": R(Key("a-i")),
        # Swiping actions
        "swipe":  # Right to left
        R(Mouse("(0.8, 0.5)/20, left:down/20, <-300, 0>/20, left:up")),
        "lipe":  # Left to right
        R(Mouse("(0.1, 0.5)/20, left:down/20, <300, 0>/20, left:up")),
        "swee":  # Bottom to top
        R(Mouse("(0.5, 0.85)/20, left:down/20, <0, -800>/20, left:up")),
        "swoo":  # Top to bottom
        R(Mouse("(0.5, 0.2)/20, left:down/20, <0, 800>/20, left:up")),
        # Opening Applications
        "open <app>": R(
            Key("a-h")
            + Pause("50")
            + Mouse("(0.5, 0.85)/20, left:down/20, <0, -800>/20, left:up")
            + Pause("70")
            + Key("s-tab:2, enter")
            + Pause("100")
            + Text("%(app)s")
            + Pause("30")
            + Key("enter:2")
        ),
    }
    extras = [
        DictListRef("app", resource_registry.dict_list("phone_apps", owner="ScreenCopyRule")),
    ]
    defaults = {}


def get_rule():
    return ScreenCopyRule, RuleDetails(name="ScreenCopy", executable="scrcpy", title=ev.SCRCPY_TITLE)
