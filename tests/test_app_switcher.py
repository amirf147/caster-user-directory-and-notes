# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Unit & Integration Tests for the App Switcher Adapter, ResourceRegistry Catalog,
Modular Rule Modes, and Guarded Caller Rules.
"""

from dataclasses import dataclass
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch
import uuid

from caster_user_content.util import app_switcher


@dataclass(frozen=True)
class _FakeWindowView:
    hwnd: int
    title: str
    app_id: str = ""
    desktop_id: object = None
    is_pinned: bool = False
    is_app_pinned: bool = False


@dataclass(frozen=True)
class _FakeDesktop:
    id: uuid.UUID
    number: int
    name: str


class TestAppSwitcherAdapter(unittest.TestCase):
    def test_caster_user_dir_resolves_relative_to_module(self):
        expected = Path(app_switcher.__file__).resolve().parents[1]
        self.assertEqual(app_switcher.CASTER_USER_DIR, expected)
        self.assertEqual(app_switcher.ALIASES_FILE, expected / "window_aliases.json")

    def test_resource_registry_catalog_bridges_and_falls_back(self):
        fake_reg = MagicMock()
        fake_reg.get_windows_app_names.return_value = {"CustomIDE"}
        fake_reg.get_tab_switch_apps.side_effect = lambda mode: ["CustomIDE"] if mode == "ctrl_pgdn" else []
        fake_reg.get_exe_match_map.return_value = {"custom.exe": ["customide"]}
        fake_reg.get_projection.return_value = {"ide": "CustomIDE"}

        catalog = app_switcher.ResourceRegistryAppCatalog(registry=fake_reg)
        self.assertEqual(catalog.get_windows_app_names(), {"CustomIDE"})
        self.assertEqual(catalog.get_tab_switch_apps("ctrl_pgdn"), ["CustomIDE"])
        # Empty registry ctrl_tab falls back to built-in defaults
        self.assertIn("Waterfox", catalog.get_tab_switch_apps("ctrl_tab"))
        self.assertEqual(catalog.get_exe_match_map(), {"custom.exe": ["customide"]})
        self.assertEqual(catalog.get_spoken_app_aliases(), {"ide": "CustomIDE"})

    def test_extract_app_name_both_plugin_and_fallback_paths(self):
        self.assertEqual(
            app_switcher.extract_app_name("Administrator: Windows PowerShell - 2 running windows"),
            "Windows PowerShell",
        )
        self.assertEqual(app_switcher.extract_app_name(""), "<blank>")

        # Verify pure-Python CI fallback works identically when plugin is absent
        with patch.object(app_switcher, "_plugin", None):
            self.assertEqual(
                app_switcher.extract_app_name("Administrator: Windows PowerShell - 2 running windows"),
                "Windows PowerShell",
            )
            self.assertEqual(app_switcher.extract_app_name(""), "<blank>")

    def test_copilot_close_guard_does_not_send_alt_f4_when_switch_fails(self):
        import importlib
        import sys
        import types

        from dragonfly import Key as DfKey, Text as DfText
        import dragonfly.engines as de

        prev_engine = de._default_engine
        stub_modules = {}
        try:
            import castervoice  # noqa: F401
        except ImportError:
            cv = types.ModuleType("castervoice")
            cv_lib = types.ModuleType("castervoice.lib")
            cv_utils = types.ModuleType("castervoice.lib.utilities")
            cv_utils.minimize_window = MagicMock()
            cv_actions = types.ModuleType("castervoice.lib.actions")
            cv_actions.Key = DfKey
            cv_actions.Text = DfText
            cv_ctrl = types.ModuleType("castervoice.lib.ctrl")
            cv_mgr = types.ModuleType("castervoice.lib.ctrl.mgr")
            cv_rd = types.ModuleType("castervoice.lib.ctrl.mgr.rule_details")
            cv_rd.RuleDetails = MagicMock
            cv_merge = types.ModuleType("castervoice.lib.merge")
            cv_state = types.ModuleType("castervoice.lib.merge.state")
            cv_short = types.ModuleType("castervoice.lib.merge.state.short")
            cv_short.R = lambda action, **_kw: action
            cv_lib.utilities = cv_utils
            stub_modules = {
                "castervoice": cv,
                "castervoice.lib": cv_lib,
                "castervoice.lib.utilities": cv_utils,
                "castervoice.lib.actions": cv_actions,
                "castervoice.lib.ctrl": cv_ctrl,
                "castervoice.lib.ctrl.mgr": cv_mgr,
                "castervoice.lib.ctrl.mgr.rule_details": cv_rd,
                "castervoice.lib.merge": cv_merge,
                "castervoice.lib.merge.state": cv_state,
                "castervoice.lib.merge.state.short": cv_short,
            }

        try:
            with patch.dict(sys.modules, stub_modules):
                global_copilot_desktop = importlib.import_module(
                    "caster_user_content.rules.apps.chat.copilot.global_copilot_desktop"
                )
                with (
                    patch.object(global_copilot_desktop.app_switcher, "switch_to_title", return_value=False) as mock_sw,
                    patch.object(global_copilot_desktop, "Key") as mock_key,
                    patch.object(global_copilot_desktop, "Pause") as mock_pause,
                ):
                    global_copilot_desktop._close_copilot()
                    mock_sw.assert_called_once_with("Copilot")
                    mock_pause.assert_not_called()
                    mock_key.assert_not_called()
        finally:
            if stub_modules:
                sys.modules.pop("caster_user_content.rules.apps.chat.copilot.global_copilot_desktop", None)
            de._default_engine = prev_engine


@unittest.skipUnless(app_switcher.PLUGIN_AVAILABLE, "app_switcher plugin not synced in this environment")
class TestAppSwitcherPluginIntegration(unittest.TestCase):
    def test_canonical_service_binds_resource_registry_catalog(self):
        service = app_switcher.get_service()
        self.assertIsInstance(service.catalog, app_switcher.ResourceRegistryAppCatalog)
        self.assertEqual(service.alias_store.filepath, app_switcher.ALIASES_FILE.resolve())

    def test_cross_desktop_alias_switch_and_non_destructive_uipi_handling(self):
        plugin = app_switcher._plugin
        d1 = uuid.uuid4()
        d2 = uuid.uuid4()

        fake_vda = MagicMock()
        fake_vda.get_current_desktop.return_value = _FakeDesktop(id=d1, number=1, name="Caster")
        fake_vda.get_window_view.return_value = _FakeWindowView(hwnd=505, title="Remote IDE", desktop_id=d2)

        fake_focus_backend = MagicMock()
        fake_focus_backend.is_window.return_value = True
        fake_focus_backend.get_foreground_window.side_effect = [100, 505]
        fake_focus_backend.is_iconic.return_value = False
        fake_focus_backend.is_cloaked.return_value = False
        fake_focus_backend.set_foreground_window.return_value = (True, 0)

        fake_win_backend = MagicMock()
        fake_win_backend.get_active_window.return_value = (505, "Remote IDE", "code.exe")

        with tempfile.TemporaryDirectory() as tmp:
            store = plugin.AliasStore(Path(tmp) / "aliases.json")
            store.set(
                "remote",
                plugin.WindowAlias(handle=505, title="Remote IDE", desktop_id=str(d2)),
            )
            svc = plugin.AppSwitcherService(
                focus_engine=plugin.FocusEngine(backend=fake_focus_backend, sleep_fn=lambda _: None),
                resolver=plugin.WindowResolver(
                    window_backend=fake_win_backend,
                    desktop_adapter=plugin.VirtualDesktopAdapter(vda_module=fake_vda),
                    catalog=app_switcher.ResourceRegistryAppCatalog(),
                ),
                alias_store=store,
                notifier=lambda _: None,
                cross_desktop_aliases=True,
                sleep_fn=lambda _: None,
            )

            with patch.object(app_switcher, "get_service", return_value=svc):
                self.assertTrue(app_switcher.switch_to_alias("remote"))
                fake_vda.switch_desktop.assert_called_once_with(d2)

    def test_modular_rules_satisfy_caster_rule_details_contracts(self):
        import importlib
        import dragonfly.engines as de

        prev_engine = de._default_engine
        try:
            window_switching = importlib.import_module("caster_user_content.rules.global.window_switching")
            window_switching_ccr = importlib.import_module("caster_user_content.rules.global.window_switching_ccr")

            map_cls, map_details = window_switching.get_rule()
            self.assertEqual(map_details.name, "Window Switching")
            self.assertIsNone(map_details.declared_ccrtype)
            self.assertIn("go app <app_name> [<instance>]", map_cls.mapping)

            ccr_cls, ccr_details = window_switching_ccr.get_rule()
            self.assertIsNotNone(ccr_details.declared_ccrtype)
            self.assertIsNone(ccr_details.name)
            self.assertIsNone(getattr(ccr_details, "grammar_name", None))
            self.assertIn("<app_name> [<instance>]", ccr_cls.mapping)

            # Verify toggling INCLUDE_SWITCHING_COMMANDS produces a combined MappingRule cleanly
            with patch.object(window_switching, "INCLUDE_SWITCHING_COMMANDS", True):
                combined_cls = window_switching._build_rule_class()
                self.assertIn("<app_name> [<instance>]", combined_cls.mapping)
                self.assertIn("set window <dictated_alias>", combined_cls.mapping)
                self.assertIn("go app <app_name> [<instance>]", combined_cls.mapping)
        finally:
            de._default_engine = prev_engine


if __name__ == "__main__":
    unittest.main()
