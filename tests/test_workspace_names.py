# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Unit Tests for Named Virtual Desktop Navigation (WinVDA + UUID Keys)
"""

from dataclasses import dataclass
import importlib
import threading
import unittest
from unittest.mock import MagicMock, patch
import uuid

from dragonfly import DictList

workspace_names = importlib.import_module("caster_user_content.rules.global.workspace_names")


@dataclass(frozen=True)
class _FakeDesktop:
    id: uuid.UUID
    number: int
    name: str


class TestWorkspaceNames(unittest.TestCase):
    def test_build_named_desktops_map_uses_stable_uuids_and_pronunciation_variants(self):
        d1 = _FakeDesktop(id=uuid.uuid4(), number=1, name="Desktop 1")
        d2 = _FakeDesktop(id=uuid.uuid4(), number=2, name="WinStasis")
        d3 = _FakeDesktop(id=uuid.uuid4(), number=3, name="winvda")
        d4 = _FakeDesktop(id=uuid.uuid4(), number=4, name="   ")

        mapping, by_id = workspace_names.build_named_desktops_map(
            [d1, d2, d3, d4],
            extra_overrides={"winstasis": "win stasis custom"},
        )

        # Unnamed / default "Desktop 1" are ignored in spoken grammar
        self.assertNotIn("desktop 1", mapping)
        # Spoken forms map to stable UUIDs rather than volatile desktop numbers
        self.assertEqual(mapping["winstasis"], d2.id)
        self.assertEqual(mapping["win stasis"], d2.id)
        self.assertEqual(mapping["win stasis custom"], d2.id)
        self.assertEqual(mapping["winvda"], d3.id)
        self.assertEqual(mapping["win v d a"], d3.id)
        self.assertEqual(by_id[d2.id], d2)

    def test_apply_dictlist_update_skips_update_list_when_grammar_unloaded(self):
        dl = DictList("test_unloaded_ws")
        fake_grammar = MagicMock()
        fake_grammar.loaded = False
        dl._grammar = fake_grammar

        target_id = uuid.uuid4()
        workspace_names._apply_dictlist_update(dl, {"coding": target_id})

        self.assertEqual(dict(dl), {"coding": target_id})
        fake_grammar.update_list.assert_not_called()

    def test_sync_manager_marshals_off_thread_updates_to_engine_timer(self):
        dl = DictList("test_marshal_ws")
        mgr = workspace_names.WorkspaceSyncManager(dl, interval=60.0)
        target_id = uuid.uuid4()
        fake_desktops = [_FakeDesktop(id=target_id, number=2, name="Coding")]

        callbacks = []
        fake_timer = MagicMock()
        fake_engine = MagicMock()

        def _create_timer(cb, _interval):
            callbacks.append(cb)
            return fake_timer

        fake_engine.create_timer.side_effect = _create_timer

        with (
            patch.object(workspace_names, "winvda") as mock_winvda,
            patch.object(workspace_names, "get_current_engine", return_value=fake_engine),
        ):
            mock_winvda.get_desktops.return_value = fake_desktops
            worker = threading.Thread(target=mgr.sync)
            worker.start()
            worker.join(timeout=2.0)

            self.assertEqual(len(callbacks), 1)
            # DictList is not mutated until the Dragonfly engine timer fires.
            self.assertEqual(dict(dl), {})
            callbacks[0]()
            fake_timer.stop.assert_called_once()
            self.assertEqual(dict(dl), {"coding": target_id})

    def test_go_send_move_dispatch_uuid_to_winvda(self):
        target_id = uuid.uuid4()
        fake_win = MagicMock(handle=999)

        with (
            patch.object(workspace_names, "winvda") as mock_winvda,
            patch.object(workspace_names, "allow_set_foreground_window") as mock_asfw,
            patch.object(workspace_names.Window, "get_foreground", return_value=fake_win),
        ):
            workspace_names.move_to_named_workspace(target_id, follow=True)
            mock_winvda.move_window_to_desktop.assert_called_once_with(999, target_id)
            mock_asfw.assert_called_once()
            mock_winvda.switch_desktop.assert_called_once_with(target_id)


if __name__ == "__main__":
    unittest.main()
