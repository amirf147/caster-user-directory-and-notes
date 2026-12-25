# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Unit & Integration Tests for the Foot Pedal XML-RPC IPC Plugin
"""

import unittest
from unittest.mock import MagicMock, patch
import xmlrpc.client

from caster_user_content.plugins import foot_pedal_ipc


class _FakeEngineModesManager:
    def __init__(self, initial_mode: str = "on"):
        self.mode = initial_mode

    def get_mic_mode(self) -> str:
        return self.mode

    def set_mic_mode(self, target_mode: str) -> None:
        self.mode = target_mode


class _FakeNexus:
    def __init__(self, manager):
        self.engine_modes_manager = manager


class TestFootPedalIpcPlugin(unittest.TestCase):
    def test_plugin_lifecycle_and_loopback_xmlrpc_toggle(self):
        manager = _FakeEngineModesManager(initial_mode="on")
        nexus = _FakeNexus(manager)
        plugin = foot_pedal_ipc.get_plugin()

        plugin.initialize(nexus, {"host": "127.0.0.1", "port": 0})
        with patch.object(foot_pedal_ipc, "get_current_engine", return_value=None):
            plugin.start()
            try:
                self.assertTrue(plugin.is_running)
                self.assertIsNotNone(plugin.bound_port)
                self.assertGreater(plugin.bound_port, 0)

                proxy = xmlrpc.client.ServerProxy(f"http://127.0.0.1:{plugin.bound_port}/", allow_none=True)
                self.assertEqual(proxy.toggle_mic_mode(), "Toggled to sleeping")
                self.assertEqual(manager.mode, "sleeping")

                self.assertEqual(proxy.toggle_mic_mode(), "Toggled to on")
                self.assertEqual(manager.mode, "on")
            finally:
                plugin.stop()

        self.assertFalse(plugin.is_running)
        self.assertIsNone(plugin.bound_port)

    def test_toggle_marshals_to_dragonfly_engine_timer_when_present(self):
        manager = _FakeEngineModesManager(initial_mode="sleeping")
        plugin = foot_pedal_ipc.FootPedalIpcPlugin()
        plugin.initialize(_FakeNexus(manager), {})

        callbacks = []
        fake_timer = MagicMock()
        fake_engine = MagicMock()

        def _create_timer(cb, _interval):
            callbacks.append(cb)
            return fake_timer

        fake_engine.create_timer.side_effect = _create_timer

        with patch.object(foot_pedal_ipc, "get_current_engine", return_value=fake_engine):
            result = plugin.toggle_caster_mic()
            self.assertEqual(result, "Toggled to on")
            self.assertEqual(manager.mode, "sleeping")
            self.assertEqual(len(callbacks), 1)

            callbacks[0]()
            fake_timer.stop.assert_called_once()
            self.assertEqual(manager.mode, "on")

    def test_toggle_reports_uninitialized_manager(self):
        plugin = foot_pedal_ipc.FootPedalIpcPlugin()
        plugin.initialize(None, {})
        with patch.object(foot_pedal_ipc.control, "nexus", return_value=None):
            self.assertEqual(plugin.toggle_caster_mic(), "Manager not initialized")


if __name__ == "__main__":
    unittest.main()
