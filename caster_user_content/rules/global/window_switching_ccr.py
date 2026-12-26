# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Window Switching CCR Rule (Optional Continuous Command Recognition Adapter)

Delegates rule construction to the modular ``app_switcher`` plugin.
To switch purely via discrete MappingRule (with live DictListRef hot-reloading
and zero CCR grammar overhead), disable this rule and either set
``INCLUDE_SWITCHING_COMMANDS = True`` in ``window_switching.py`` or configure
``[plugins.app_switcher] rule_mode = "mapping"``.
"""

from dragonfly import Choice, Dictation, Function, Mouse, ShortIntegerRef

from castervoice.lib.const import CCRType
from castervoice.lib.ctrl.mgr.rule_details import RuleDetails
from castervoice.lib.merge.mergerule import MergeRule
from castervoice.lib.merge.state.short import R

from caster_user_content.environment_variables import WINDOW_ALIASES
from caster_user_content.resources import resource_registry
from caster_user_content.util import app_switcher

CENTER_MOUSE_ON_SWITCH = True


def _build_rule_class():
    if app_switcher.PLUGIN_AVAILABLE:
        plugin = app_switcher._plugin
        service = app_switcher.get_service()
        binding = plugin.RuleBindingConfig(
            # CCRType.GLOBAL rules are merged into every app CCR grammar; pass a
            # static Choice projection rather than a shared DictList.
            app_aliases=resource_registry.get_projection("windows_app_aliases"),
            predefined_aliases=WINDOW_ALIASES,
            center_mouse=CENTER_MOUSE_ON_SWITCH,
            include_cross_desktop_app_command=False,
            ccr_pronunciation="window switching c c r",
        )
        return plugin.build_switching_ccr_rule_class(
            service,
            binding,
            class_name="WindowSwitchingCCRRule",
        )

    def _switch_to_app(app_name, instance):
        if app_switcher.switch_to_app(app_name, instance) and CENTER_MOUSE_ON_SWITCH:
            Mouse("(0.5, 0.5)").execute()

    def _switch_to_alias(predefined_alias=None, dictated_alias=None):
        alias = predefined_alias or dictated_alias
        if alias and app_switcher.switch_to_alias(alias) and CENTER_MOUSE_ON_SWITCH:
            Mouse("(0.5, 0.5)").execute()

    class WindowSwitchingCCRRule(MergeRule):
        pronunciation = "window switching c c r"

        mapping = {
            "[switch [to]] <predefined_alias>": R(Function(_switch_to_alias)),
            "switch [to] <dictated_alias>": R(Function(_switch_to_alias)),
            "<app_name> [<instance>]": R(Function(_switch_to_app)),
        }
        extras = [
            Choice("predefined_alias", {a: a for a in WINDOW_ALIASES}),
            Dictation("dictated_alias"),
            ShortIntegerRef("instance", 1, 10),
            Choice("app_name", resource_registry.get_projection("windows_app_aliases")),
        ]
        defaults = {
            "instance": 1,
        }

    return WindowSwitchingCCRRule


WindowSwitchingCCRRule = _build_rule_class()


def get_rule():
    # CCRType.GLOBAL rules must never declare `name` or `grammar_name` in RuleDetails.
    details = RuleDetails(ccrtype=CCRType.GLOBAL)
    return WindowSwitchingCCRRule, details
