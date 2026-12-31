# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2024-2026 Amir Farhadi

"""
Unit & Integration Tests for the Unified Caster Resource Registry
"""

import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from dragonfly import DictList, DictListRef, Function, Grammar, MappingRule
from dragonfly.engines.backend_text import get_engine

from caster_user_content.resources.capture.base import ForegroundWindow, suggest_spoken_name
from caster_user_content.resources.capture.browser import _clean_browser_title
from caster_user_content.resources.capture.explorer import _location_url_to_path
from caster_user_content.resources.capture.service import ContextCaptureService
from caster_user_content.resources.capture.terminal import PowerShellTerminalExtractor
from caster_user_content.resources.models import (
    ApplicationResource,
    CommandResource,
    DirectoryResource,
    FileResource,
    ProjectResource,
    SnippetResource,
    VariableResolver,
    WebsiteResource,
)
from caster_user_content.resources.registry import ResourceRegistry
from caster_user_content.resources.spec_expander import expand_spoken_spec, validate_spoken_phrase
from caster_user_content.resources.store import ResourceSnapshot, ResourceStore


class TestSpecExpander(unittest.TestCase):
    def test_optional_group(self):
        self.assertEqual(expand_spoken_spec("[my] documents"), ["documents", "my documents"])

    def test_alternatives(self):
        self.assertEqual(expand_spoken_spec("(fire | firefox) c c r"), ["fire c c r", "firefox c c r"])

    def test_top_level_pipe(self):
        self.assertEqual(expand_spoken_spec("wind | windsurf"), ["wind", "windsurf"])

    def test_nested_whitespace_and_case(self):
        self.assertEqual(expand_spoken_spec("Azure (Costs | Billing)"), ["azure costs", "azure billing"])
        self.assertEqual(expand_spoken_spec("[google] a i studio"), ["a i studio", "google a i studio"])

    def test_preserve_apostrophe(self):
        self.assertEqual(expand_spoken_spec("master's theses"), ["master's theses"])

    def test_validate_warnings(self):
        self.assertTrue(validate_spoken_phrase(""))
        self.assertTrue(validate_spoken_phrase("[unclosed"))
        self.assertTrue(any("digits" in w for w in validate_spoken_phrase("folder 2")))
        self.assertEqual(validate_spoken_phrase("[my] folder"), [])


class TestModelsAndResolver(unittest.TestCase):
    def test_recursive_variable_resolve_and_collapse(self):
        resolver = VariableResolver({"root": "C:/FakeRoot", "rules": "${root}/rules"})
        self.assertEqual(resolver.resolve("${rules}/apps"), "C:/FakeRoot/rules/apps")
        self.assertEqual(resolver.collapse("C:\\FakeRoot\\rules\\apps\\demo.py"), "${rules}/apps/demo.py")

    def test_file_resource_derives_filename(self):
        resolver = VariableResolver({"rules": "C:/FakeRoot/rules"})
        fr = FileResource(id="demo", spoken=("demo",), path="${rules}/global/demo.py")
        self.assertEqual(fr.filename(resolver), "demo.py")


class TestStoreAndRegistry(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.store_path = Path(self._tmp.name) / "resources.toml"
        self.store = ResourceStore(self.store_path)

    def tearDown(self):
        self._tmp.cleanup()

    def test_atomic_round_trip_and_live_dictlist_reload(self):
        snap = ResourceSnapshot(
            variables={"base": "C:/FakeBase", "rules": "${base}/rules"},
            directories=[
                DirectoryResource(id="d1", spoken=("[my] docs",), path="${base}/docs", scopes=("cli", "explorer"))
            ],
            files=[
                FileResource(
                    id="f1",
                    spoken=("demo",),
                    path="${rules}/demo.py",
                    category="caster",
                    scopes=("editor", "ide_quick_open"),
                )
            ],
            websites=[WebsiteResource(id="w1", spoken=("(gh | github)",), url="https://github.com/", insertable=True)],
            applications=[
                ApplicationResource(
                    id="a1",
                    display_name="EditorA",
                    window_aliases=("colt",),
                    window_alias_priority=1,
                    exe_names=("ea.exe",),
                    tab_switch_mode="ctrl_pgdn",
                ),
                ApplicationResource(
                    id="a2",
                    display_name="EditorB",
                    window_aliases=("colt",),
                    window_alias_priority=2,
                    exe_names=("eb.exe",),
                    tab_switch_mode="ctrl_pgdn",
                ),
            ],
            commands=[
                CommandResource(id="c1", spoken=("pi ten",), command="py -3.10", shell_scopes=("powershell", "cmd")),
                CommandResource(id="c2", spoken=("restart demo",), command="demo.bat", shell_scopes=("run",)),
            ],
            projects=[ProjectResource(id="p1", spoken=("caster",), repo_name="caster", antigravity_name="caster")],
            snippets=[SnippetResource(id="s1", spoken=("multi line",), text="line one\nline two", category="general")],
        )
        self.store.save(snap)

        reg = ResourceRegistry(store=self.store, auto_watch=False)
        dl_cli = reg.dict_list("cli_paths", owner="RuleA")
        dl_exp = reg.dict_list("explorer_paths", owner="RuleB")
        dl_snip = reg.dict_list("insertable_text", owner="RuleC")
        self.assertIsNot(dl_cli, dl_exp)
        self.assertIsInstance(dl_cli, DictList)

        self.assertIn("docs", dl_cli)
        self.assertIn("my docs", dl_cli)
        self.assertIn("docs", dl_exp)
        self.assertEqual(reg.get_projection("caster_file_names")["demo"], "demo.py")
        self.assertEqual(reg.get_projection("windows_app_aliases")["colt"], ["EditorA", "EditorB"])
        self.assertEqual(reg.get_tab_switch_apps("ctrl_pgdn"), ["EditorA", "EditorB"])
        self.assertEqual(reg.get_projection("insertable_text")["multi line"], "line one\nline two")
        self.assertEqual(reg.get_projection("insertable_text")["github"], "https://github.com/")

        # Live upsert immediately updates subscribed DictLists without restart.
        reg.upsert(DirectoryResource(id="d2", spoken=("new spot",), path="${base}/spot", scopes=("cli", "explorer")))
        self.assertIn("new spot", dl_cli)
        self.assertIn("new spot", dl_exp)

        reg.upsert(SnippetResource(id="s2", spoken=("quick note",), text="hello world"))
        self.assertEqual(dl_snip["quick note"], "hello world")

        # Collision detection catches duplicate expanded phrases.
        collisions = reg.find_collisions(["docs"], ["cli_paths"])
        self.assertEqual(len(collisions), 1)
        self.assertEqual(collisions[0].existing_id, "d1")
        self.assertEqual(reg.find_collisions(["docs"], ["cli_paths"], exclude_id="d1"), [])

        # Delete propagates immediately.
        self.assertTrue(reg.delete("d2"))
        self.assertNotIn("new spot", dl_cli)

    def test_directory_antigravity_scope_and_project_directory_link(self):
        snap = ResourceSnapshot(
            variables={"repos": "C:/FakeRepos"},
            directories=[
                DirectoryResource(
                    id="site_dir",
                    spoken=("website",),
                    path="${repos}/demo-site.github.io",
                    scopes=("cli", "explorer", "antigravity"),
                ),
                DirectoryResource(
                    id="home_stuff_dir",
                    spoken=("home stuff",),
                    path="${repos}/Demo-Workspace",
                    scopes=("cli", "explorer", "antigravity"),
                ),
            ],
            projects=[
                ProjectResource(
                    id="home_alias",
                    spoken=("home",),
                    directory_id="home_stuff_dir",
                ),
            ],
        )
        self.store.save(snap)

        reg = ResourceRegistry(store=self.store, auto_watch=False)
        ag_proj = reg.get_projection("antigravity_projects")
        cli_proj = reg.get_projection("cli_paths")
        exp_proj = reg.get_projection("explorer_paths")

        self.assertEqual(ag_proj["website"], "demo-site.github.io")
        self.assertEqual(ag_proj["home stuff"], "Demo-Workspace")
        self.assertEqual(ag_proj["home"], "Demo-Workspace")
        self.assertIn("website", cli_proj)
        self.assertIn("website", exp_proj)
        self.assertIn("home stuff", cli_proj)
        # Project-only alias must not leak into CLI/Explorer paths.
        self.assertNotIn("home", cli_proj)
        self.assertNotIn("home", exp_proj)

    def test_dragonfly_live_recognition_without_reload(self):
        reg = ResourceRegistry(store=self.store, auto_watch=False)
        dl = reg.dict_list("cli_paths", owner="LiveTestRule")
        captured = []

        class LiveRule(MappingRule):
            mapping = {"go <path>": Function(lambda path: captured.append(path))}
            extras = [DictListRef("path", dl)]

        engine = get_engine()
        grammar = Grammar("test_live_registry")
        grammar.add_rule(LiveRule())
        grammar.load()
        try:
            reg.upsert(DirectoryResource(id="live1", spoken=("alpha zone",), path="C:/FakeAlpha", scopes=("cli",)))
            engine.mimic(["go", "alpha", "zone"])
            self.assertEqual(captured, ["C:/FakeAlpha"])
        finally:
            grammar.unload()

    def test_kaldi_update_list_uses_parent_grammar(self):
        from caster_user_content.resources.registry import _install_kaldi_update_list_compat

        try:
            from dragonfly.engines.backend_kaldi.compiler import KaldiCompiler
        except ImportError:
            import sys
            import types

            class _FakeKaldiCompiler:
                def update_list(self, lst, grammar):
                    raise AssertionError("unpatched update_list should not run")

            fake_mod = types.ModuleType("dragonfly.engines.backend_kaldi.compiler")
            fake_mod.KaldiCompiler = _FakeKaldiCompiler
            with patch.dict(sys.modules, {"dragonfly.engines.backend_kaldi.compiler": fake_mod}):
                _install_kaldi_update_list_compat()
                KaldiCompiler = _FakeKaldiCompiler
        else:
            _install_kaldi_update_list_compat()

        self.assertTrue(getattr(KaldiCompiler.update_list, "_caster_parent_grammar_fix", False))
        fake_compiler = MagicMock()
        rule_a = MagicMock()
        rule_a.parent_grammar = "grammar_a"
        rule_a.parent_rule = "rule_a"
        rule_a.reload.return_value.__enter__.return_value = None
        rule_a.reload.return_value.__exit__.return_value = False
        lst = DictList("shared_list")
        fake_compiler.kaldi_rules_by_listreflist_dict = {id(lst): {rule_a}}

        KaldiCompiler.update_list(fake_compiler, lst, "triggering_grammar_b")
        fake_compiler._compile_rule_root.assert_called_once_with("rule_a", "grammar_a", rule_a)


class TestCaptureHelpers(unittest.TestCase):
    def test_suggest_spoken_name(self):
        self.assertEqual(suggest_spoken_name("Job-Postings_2026"), "job postings 2026")
        self.assertEqual(suggest_spoken_name("WinStasis"), "win stasis")

    def test_location_url_to_path(self):
        expected = os.path.normpath("C:\\Fake Folder\\Sub Dir")
        self.assertEqual(_location_url_to_path("file:///C:/Fake%20Folder/Sub%20Dir"), expected)

    def test_clean_browser_title(self):
        self.assertEqual(_clean_browser_title("GitHub - Waterfox", "https://github.com/"), "git hub")
        self.assertEqual(_clean_browser_title("My Page — Google Chrome", "https://example.com/"), "my page")

    def test_terminal_hook_tier_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            hook_path = Path(tmp) / "terminal_cwd.json"
            existing_dir = tmp
            hook_path.write_text(json.dumps({"9999": {"cwd": existing_dir, "ts": 100.0}}), encoding="utf-8")
            extractor = PowerShellTerminalExtractor(hook_path=hook_path)
            win = ForegroundWindow(hwnd=1, pid=9999, exe_path="pwsh.exe", exe_name="pwsh.exe", title="PowerShell")
            with patch("caster_user_content.resources.capture.terminal._get_descendant_processes", return_value=[]):
                res = extractor.capture(win)
            self.assertIsNotNone(res)
            self.assertEqual(os.path.normpath(res.value), os.path.normpath(existing_dir))

    def test_capture_service_fallback(self):
        svc = ContextCaptureService(extractors=[])
        win = ForegroundWindow(hwnd=0, pid=0, exe_path="", exe_name="unknown.exe", title="Unknown")
        res = svc.capture_foreground(preferred_kind="website", window=win)
        self.assertEqual(res.kind, "website")
        self.assertEqual(res.value, "")

    def test_explorer_extractor_mock(self):
        from caster_user_content.resources.capture.explorer import FileExplorerExtractor

        fake_win = MagicMock()
        fake_win.HWND = 1234
        fake_win.LocationName = "FakeDir"
        fake_win.LocationURL = "file:///C:/FakeDir"
        fake_shell = MagicMock()
        fake_shell.Windows.return_value.Count = 1
        fake_shell.Windows.return_value.Item.return_value = fake_win

        import win32com.client

        with patch.object(win32com.client, "Dispatch", return_value=fake_shell):
            with patch("caster_user_content.resources.capture.explorer._get_active_shell_tab_hwnd", return_value=0):
                win = ForegroundWindow(
                    hwnd=1234, pid=1, exe_path="explorer.exe", exe_name="explorer.exe", title="FakeDir - File Explorer"
                )
                res = FileExplorerExtractor().capture(win)
        self.assertIsNotNone(res)
        self.assertEqual(res.kind, "directory")
        self.assertEqual(res.value, os.path.normpath("C:\\FakeDir"))


if __name__ == "__main__":
    unittest.main()
