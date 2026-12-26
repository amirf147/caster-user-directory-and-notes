# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Window Switching Non-CCR Mapping Rule

Uses the modular rule builders from the ``app_switcher`` plugin.

Toggle ``INCLUDE_SWITCHING_COMMANDS = True`` (and disable or remove
``window_switching_ccr.py``) to run all app and alias switching strictly as a
single discrete ``MappingRule`` with live ``DictListRef`` hot-reloading.
"""

from dragonfly import Choice, Dictation, DictListRef, Function, MappingRule, Mouse, ShortIntegerRef

from castervoice.lib.ctrl.mgr.rule_details import RuleDetails
from castervoice.lib.merge.state.short import R

from caster_user_content.environment_variables import WINDOW_ALIASES
from caster_user_content.resources import resource_registry
from caster_user_content.util import app_switcher

# Set True (and disable WindowSwitchingCCRRule) to switch apps purely via MappingRule
# with live DictListRef hot-reloading instead of CCR.
INCLUDE_SWITCHING_COMMANDS = False
CENTER_MOUSE_ON_SWITCH = True

_app_aliases_dictlist = resource_registry.dict_list("windows_app_aliases", owner="WindowSwitchingRule")


def _build_rule_class():
    if app_switcher.PLUGIN_AVAILABLE:
        plugin = app_switcher._plugin
        service = app_switcher.get_service()
        binding = plugin.RuleBindingConfig(
            app_aliases=_app_aliases_dictlist,
            predefined_aliases=WINDOW_ALIASES,
            center_mouse=CENTER_MOUSE_ON_SWITCH,
            include_cross_desktop_app_command=True,
            management_pronunciation="window switching",
            combined_pronunciation="window switching",
        )
        if INCLUDE_SWITCHING_COMMANDS:
            return plugin.build_combined_mapping_rule_class(
                service,
                binding,
                class_name="WindowSwitchingRule",
            )
        return plugin.build_alias_management_rule_class(
            service,
            binding,
            class_name="WindowSwitchingRule",
            include_cross_desktop_app=True,
        )

    # Lightweight fallback if the app_switcher plugin is not synced in this environment.
    def _list_aliases():
        print("\nCurrent Aliases:")
        for alias, info in app_switcher.aliases.items():
            alias_type = "Tab" if info.is_tab else "Window"
            print(f"{alias}: {alias_type} - {info.title}")

    def _set_window(predefined_alias=None, dictated_alias=None):
        alias = predefined_alias or dictated_alias
        if alias:
            app_switcher.set_window(alias)

    def _set_page(predefined_alias=None, dictated_alias=None):
        alias = predefined_alias or dictated_alias
        if alias:
            app_switcher.set_page(alias)

    def _go_app(app_name, instance=1):
        if app_switcher.switch_to_app(app_name, instance=instance, cross_desktop=True) and CENTER_MOUSE_ON_SWITCH:
            Mouse("(0.5, 0.5)").execute()

    class WindowSwitchingRule(MappingRule):
        pronunciation = "window switching"

        mapping = {
            "set window <predefined_alias>": R(Function(_set_window)),
            "set window <dictated_alias>": R(Function(_set_window)),
            "set page <predefined_alias>": R(Function(_set_page)),
            "set page <dictated_alias>": R(Function(_set_page)),
            "clear alias": R(Function(app_switcher.clear_alias)),
            "alias reset": R(Function(app_switcher.clear_all_aliases)),
            "list aliases": R(Function(_list_aliases)),
            "show app info": R(Function(app_switcher.show_window_info)),
            "go app <app_name> [<instance>]": R(Function(_go_app)),
        }

        extras = [
            Choice("predefined_alias", {a: a for a in WINDOW_ALIASES}),
            Dictation("dictated_alias"),
            DictListRef("app_name", _app_aliases_dictlist),
            ShortIntegerRef("instance", 1, 10),
        ]

        defaults = {"instance": 1}

    return WindowSwitchingRule


WindowSwitchingRule = _build_rule_class()


def get_rule():
    details = RuleDetails(name="Window Switching")
    return WindowSwitchingRule, details
