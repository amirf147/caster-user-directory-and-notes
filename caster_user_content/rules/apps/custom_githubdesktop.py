"""
Custom GitHub Desktop Rule

Base commands derived from Caster GitHubDeskRule (castervoice/rules/apps/git_clients/githubdesktop.py)
Copyright (c) 2015-2026 Caster Contributors

Custom repository navigation commands and workflow extensions:
Copyright (c) 2024-2026 Amir Farhadi
SPDX-License-Identifier: LGPL-3.0-or-later
"""

from dragonfly import Repeat, MappingRule, ShortIntegerRef, DictListRef, Pause

from castervoice.lib.actions import Key, Text

from castervoice.lib.ctrl.mgr.rule_details import RuleDetails
from castervoice.lib.merge.state.short import R

from caster_user_content.resources import resource_registry


class CustomGitHubDeskRule(MappingRule):
    pronunciation = "custom git hub desk"
    mapping = {
        "new repository": R(Key("c-n")),
        "add local repository": R(Key("c-o")),
        "clone repository": R(Key("cs-o")),
        "options | (show (settings | options))": R(Key("c-comma")),
        "changes": R(Key("c-1")),
        "history": R(Key("c-2")),
        "repos": R(Key("c-t")),
        "branches [list]": R(Key("c-b")),
        "zoom in [<n>]": R(Key("c-equals")) * Repeat(extra="n"),
        "zoom out [<n>]": R(Key("c-minus")) * Repeat(extra="n"),
        "reset zoom": R(Key("c-0")),
        "push [repository]": R(Key("c-p")),
        "pull [repository]": R(Key("cs-p")),
        "remove repository": R(Key("c-delete")),
        "view on github": R(Key("cs-g")),
        "(terminal | command prompt)": R(Key("c-backtick")),
        "explorer": R(Key("cs-f")),
        "edit": R(Key("cs-a")),
        "new branch": R(Key("cs-n")),
        "rename branch": R(Key("cs-r")),
        "delete branch": R(Key("cs-d")),
        "update from master": R(Key("cs-u")),
        "compare to branch": R(Key("cs-b")),
        "merge into current [branch]": R(Key("cs-m")),
        "compare on github": R(Key("cs-c")),
        "[create] pull request": R(Key("c-r")),
        # Composite commands
        # Switch to a specific repository
        "switch to <repository>": R(Key("escape/3, c-t") + Pause("30") + Text("%(repository)s") + Key("enter")),
        "fast update": R(Key("a-f/3, escape, tab:13, enter")),  # Use the generate commit message button
    }
    extras = [
        ShortIntegerRef("n", 1, 10),
        DictListRef("repository", resource_registry.dict_list("github_repos", owner="CustomGitHubDeskRule")),
    ]
    defaults = {"n": 1}


def get_rule():
    return CustomGitHubDeskRule, RuleDetails(name="github desktop", executable="GitHubDesktop")
