# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Unit Tests for App Switcher WinVDA Integration & Hot-Path Hardening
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


class TestAppSwitcherWinVda(unittest.TestCase):
    def test_caster_user_dir_resolves_relative_to_module(self):
        expected = Path(app_switcher.__file__).resolve().parents[1]
        self.assertEqual(app_switcher.CASTER_USER_DIR, expected)

    def test_windows_os_adapter_does_not_eagerly_init_uia(self):
        with patch.object(app_switcher, "Desktop") as mock_desktop:
            adapter = app_switcher.WindowsOSAdapter()
            self.assertIsNone(adapter._desktop_uia)
            mock_desktop.assert_not_called()

    def test_is_window_on_current_desktop_uses_winvda_snapshot(self):
        adapter = app_switcher.WindowsOSAdapter()
        d1 = uuid.uuid4()
        d2 = uuid.uuid4()

        fake_winvda = MagicMock()
        fake_winvda.get_current_desktop.return_value = _FakeDesktop(id=d1, number=1, name="Work")

        with patch.object(app_switcher, "winvda", fake_winvda), patch.object(app_switcher, "WINVDA_AVAILABLE", True):
            self.assertEqual(adapter.get_current_desktop_id(), d1)

            # Same desktop
            fake_winvda.get_window_view.return_value = _FakeWindowView(hwnd=101, title="Editor", desktop_id=d1)
            self.assertTrue(adapter.is_window_on_current_desktop(101, d1))

            # Different desktop and unpinned
            fake_winvda.get_window_view.return_value = _FakeWindowView(hwnd=102, title="Browser", desktop_id=d2)
            self.assertFalse(adapter.is_window_on_current_desktop(102, d1))

            # Pinned single window on another desktop
            fake_winvda.get_window_view.return_value = _FakeWindowView(
                hwnd=103, title="Notes", desktop_id=d2, is_pinned=True
            )
            self.assertTrue(adapter.is_window_on_current_desktop(103, d1))

            # Pinned XAML Island sub-AUMID app on another desktop
            fake_winvda.get_window_view.return_value = _FakeWindowView(
                hwnd=104,
                title="Windows Terminal",
                app_id="Microsoft.WindowsTerminal_8wekyb3d8bbwe!App~Wh~w00123456",
                desktop_id=d2,
                is_app_pinned=True,
            )
            self.assertTrue(adapter.is_window_on_current_desktop(104, d1))

            # Exception fails open without crashing window switching
            fake_winvda.get_window_view.side_effect = RuntimeError("shell busy")
            self.assertTrue(adapter.is_window_on_current_desktop(105, d1))

    def test_switch_to_app_hoists_registry_lookups_out_of_window_loop(self):
        d1 = uuid.uuid4()
        open_windows = [
            (10, "Document 1 - Notepad"),
            (20, "README.md - Visual Studio Code"),
            (30, "PowerShell - Windows Terminal"),
        ]

        with (
            patch.object(app_switcher.os_env, "get_current_desktop_id", return_value=d1),
            patch.object(app_switcher.os_env, "get_open_windows", return_value=open_windows),
            patch.object(app_switcher.os_env, "get_window_exe_name", return_value="notepad.exe"),
            patch.object(app_switcher.os_env, "is_window_on_current_desktop", return_value=True),
            patch.object(app_switcher.os_env, "restore_and_focus", return_value=True) as mock_focus,
            patch.object(
                app_switcher.resource_registry,
                "get_exe_match_map",
                return_value={"notepad.exe": ["notepad"]},
            ) as mock_exe_map,
            patch.object(
                app_switcher,
                "_get_windows_app_names",
                return_value={"Visual Studio Code", "Windows Terminal"},
            ) as mock_app_names,
        ):
            ok = app_switcher.switch_to_app("Windows Terminal")
            self.assertTrue(ok)
            mock_focus.assert_called_once_with(30, app_name="Windows Terminal", instance=1)
            self.assertEqual(mock_exe_map.call_count, 1)
            self.assertEqual(mock_app_names.call_count, 1)

    def test_extract_app_name_and_alias_registry_round_trip(self):
        self.assertEqual(
            app_switcher.extract_app_name("Administrator: Windows PowerShell - 2 running windows"),
            "Windows PowerShell",
        )
        self.assertEqual(app_switcher.extract_app_name(""), "<blank>")

        with tempfile.TemporaryDirectory() as tmp:
            alias_path = Path(tmp) / "aliases.json"
            reg = app_switcher.AliasRegistry(alias_path)
            info = app_switcher.WindowInfo(handle=42, title="Docs - Waterfox", is_tab=True, window_type="ctrl_tab")
            reg.set("docs", info)

            reloaded = app_switcher.AliasRegistry(alias_path)
            self.assertEqual(reloaded.get("docs"), info)
            self.assertEqual(reloaded.remove_by_handle(42), ["docs"])
            self.assertIsNone(reloaded.get("docs"))


if __name__ == "__main__":
    unittest.main()
