<!-- SPDX-License-Identifier: Apache-2.0 -->
<!-- Copyright (c) 2024-2026 Amir Farhadi -->

[ 🏠 Docs Home ](../README.md) › [ 📁 Features ](../README.md#features) › **Unified Live TOML Resource Registry**

---

# Unified Live TOML Resource Registry

> **Document Status:** Active Production Feature Guide  
> **Primary Package:** [`caster_user_content/resources/`](../../caster_user_content/resources/)  
> **Voice Rule:** [`caster_user_content/rules/global/resource_management.py`](../../caster_user_content/rules/global/resource_management.py)  
> **Test Suite:** [`tests/test_resource_registry.py`](../../tests/test_resource_registry.py)

---

## 1. Problem Statement & Architectural Shift

Previously, spoken targets for directories, rule files, websites, application aliases, shell commands, repository names, and insertable text snippets lived as static Python dictionaries inside the untracked `caster_user_content/environment_variables.py`. Consumer voice rules bound those dictionaries directly into static Dragonfly `Choice` extras at grammar load time.

That design introduced four operational bottlenecks:
1. **Restart Penalty on Every Edit:** Adding a folder, URL, snippet, or application alias required manually editing `environment_variables.py` and rebooting Caster so grammars could recompile static `Choice` tables.
2. **Duplicated Data Definitions:** A single filesystem path often appeared separately in CLI path maps, File Explorer path maps, and editor file maps, causing drift across modules.
3. **No Foreground Capture Workflow:** Users had to copy paths or URLs manually, format Python dictionary entries, and check for spoken phrase collisions by hand.
4. **Tight Consumer Coupling:** Seventeen rule modules and `app_switcher.py` imported raw dictionary constants directly instead of consuming typed domain projections.

The **Unified Live TOML Resource Registry** (`caster_user_content/resources/`) replaces static `Choice` bindings with a typed object-oriented store persisted to untracked `data/resources.toml`, projected live into per-rule Dragonfly `DictListRef` grammars with automatic `st_mtime_ns` watching and out-of-process PySide2 capture dialogs.

---

## 2. Package Architecture

The subsystem is divided into four decoupled layers under [`caster_user_content/resources/`](../../caster_user_content/resources/):

| Layer | Modules | Responsibility |
| :--- | :--- | :--- |
| **Domain Models & Spec Expansion** | [`models.py`](../../caster_user_content/resources/models.py), [`spec_expander.py`](../../caster_user_content/resources/spec_expander.py) | Typed dataclasses (`DirectoryResource`, `FileResource`, `WebsiteResource`, `ApplicationResource`, `CommandResource`, `ProjectResource`, `SnippetResource`, `CapturedResource`), `${var}` interpolation via `VariableResolver`, and Dragonfly spoken-spec expansion (`[optional]` and `(a | b)` alternatives). |
| **Atomic TOML Persistence** | [`store.py`](../../caster_user_content/resources/store.py), [`resources.example.toml`](../../caster_user_content/resources/resources.example.toml) | `ResourceStore` and `ResourceSnapshot` backed by `tomlkit`, writing `data/resources.toml` atomically via same-directory temporary files and `os.replace()`. |
| **Live Registry & Projections** | [`registry.py`](../../caster_user_content/resources/registry.py) | Thread-safe `ResourceRegistry` (`threading.RLock`), per-rule `DictList` subscriptions (`with dl: dl.set(mapping)`), background `st_mtime_ns` polling, collision checks (`CollisionInfo`), backward-compatible `LiveProjectionDict` proxies, and the Kaldi `update_list` compatibility guard. |
| **Foreground Context Capture** | [`capture/service.py`](../../caster_user_content/resources/capture/service.py), [`explorer.py`](../../caster_user_content/resources/capture/explorer.py), [`browser.py`](../../caster_user_content/resources/capture/browser.py), [`terminal.py`](../../caster_user_content/resources/capture/terminal.py), [`ide_and_app.py`](../../caster_user_content/resources/capture/ide_and_app.py) | Pluggable `ContextExtractor` strategies extracting active targets from File Explorer, browsers, PowerShell and Windows Terminal, VS Code-family IDEs, selected text, and active foreground windows. |
| **Out-of-Process PySide2 UI** | [`gui/runner_bridge.py`](../../caster_user_content/resources/gui/runner_bridge.py), [`gui/runner.py`](../../caster_user_content/resources/gui/runner.py), [`gui/quick_add_dialog.py`](../../caster_user_content/resources/gui/quick_add_dialog.py), [`gui/manager_window.py`](../../caster_user_content/resources/gui/manager_window.py) | Isolated subprocess dialogs spawned with `CREATE_NO_WINDOW` and `AllowSetForegroundWindow(ASFW_ANY)`. Saving exits with code `0`, triggering an immediate `resource_registry.reload(force=True, log=True)` without blocking the speech thread. |

---

## 3. Data Model & Named Projections

A single resource entry in `data/resources.toml` declares its `scopes` or `shell_scopes` and projects automatically into the relevant rule grammars. Table 1 documents the thirteen runtime projections produced by `ResourceRegistry._build_projections()`:

| Projection Name | Source Resource Types | Scope / Condition | Primary Consumers |
| :--- | :--- | :--- | :--- |
| `cli_paths` | `DirectoryResource`, `FileResource` | `"cli"` in `scopes` | CLI & PowerShell rules |
| `explorer_paths` | `DirectoryResource`, `FileResource` | `"explorer"` in `scopes` | File Explorer & File Dialog rules |
| `caster_file_paths` | `FileResource` | `"editor"` in `scopes` | Global `editor_commands.py` (`edit <file_path>`) |
| `caster_file_names` | `FileResource` | `"ide_quick_open"` in `scopes` | VS Code & Antigravity IDE quick-open rules |
| `websites` | `WebsiteResource` | All websites | Firefox & Edge rules |
| `windows_app_aliases` | `ApplicationResource` | `window_aliases` sorted by `window_alias_priority` | `app_switcher.py` & `WindowSwitchingCCRRule` |
| `programs` | `ApplicationResource` | `platform != "phone"` with `start_menu_query` | Global launcher commands |
| `phone_apps` | `ApplicationResource` | `platform == "phone"` | `scrcpy.py` |
| `executables` | `CommandResource` | `"powershell"` or `"cmd"` in `shell_scopes` | CLI & PowerShell rules |
| `run_commands` | `CommandResource` | `"run"` in `shell_scopes` | Global Run-dialog commands |
| `github_repos` | `ProjectResource` | Non-empty `repo_name` | `custom_githubdesktop.py` |
| `antigravity_projects` | `ProjectResource` | Non-empty `antigravity_name` | `antigravity.py` |
| `insertable_text` | `SnippetResource`, plus cross-projected entries | Explicit snippets (highest priority) or `"insertable"` / `insertable = true` | `global_nonccr_extended.py`, Writer, PowerShell |

---

## 4. Foreground Context Capture Strategies

`ContextCaptureService` (`capture/service.py`) dispatches foreground extraction across six ordered `ContextExtractor` implementations:

1. **`SelectionTextExtractor` (`ide_and_app.py`)**: Captures highlighted text when snippet capture is explicitly requested, preserving the prior clipboard contents.
2. **`ActiveAppExtractor` (`ide_and_app.py`)**: Captures executable name, window title, and display metadata for active application aliasing.
3. **`FileExplorerExtractor` (`explorer.py`)**: Uses lazy `Shell.Application` COM inspection with zero keystrokes and zero clipboard mutation. Disambiguates Windows 11 tabbed File Explorer windows by locating the visible `ShellTabWindowClass` child HWND and resolving `LocationURL` paths and selected items.
4. **`BrowserUrlExtractor` (`browser.py`)**: Supports Waterfox, Firefox, Edge, Chrome, and Brave via clipboard-preserving address-bar capture (`Ctrl+L, Ctrl+C` or `Alt+D, Ctrl+C`). Chosen because empirical Waterfox UIA probes took ~390 ms and returned `None`.
5. **`PowerShellTerminalExtractor` (`terminal.py`)**: Implements a three-tier CWD resolution pipeline:
   - Tier 1: Zero-keystroke PowerShell `$PROFILE` prompt hook writing to `data/terminal_cwd.json` (installed via [`scripts/install_powershell_cwd_hook.py`](../../scripts/install_powershell_cwd_hook.py)), matched against descendant PIDs of the foreground terminal window.
   - Tier 2: Direct Win32 PEB `CurrentDirectory.DosPath` read (< 0.05 ms) for `cmd.exe` and non-PowerShell shells where the OS PEB tracks CWD accurately.
   - Tier 3: Clipboard-preserving `(Get-Location).Path | Set-Clipboard` fallback.
6. **`IdeFileExtractor` (`ide_and_app.py`)**: Captures the active file path from VS Code, Antigravity IDE, Cursor, Windsurf, and VSCodium by querying live ADCE telemetry first, falling back to clipboard-preserving `Ctrl+K P` if ADCE does not expose a path.

---

## 5. Voice Commands & Tooling

[`ResourceManagementRule`](../../caster_user_content/rules/global/resource_management.py) exposes live capture and maintenance commands globally:

| Spoken Command | Action |
| :--- | :--- |
| `add [this] (path \| folder)` | Captures the foreground context automatically and opens the Quick-Add dialog. |
| `add [this] (site \| website)` | Captures the active browser URL and opens Quick-Add prefilled as a website. |
| `add [this] file` | Captures the active IDE or Explorer file and opens Quick-Add prefilled as a file. |
| `add [this] app` | Captures the active application metadata and opens Quick-Add prefilled as an application. |
| `add [this] (text \| snippet)` | Captures selected text and opens Quick-Add prefilled as an insertable snippet. |
| `manage resources` | Launches the out-of-process PySide2 Resource Manager window. |
| `edit resources` | Opens `data/resources.toml` directly via [`editor_launcher.open_file()`](../../caster_user_content/util/editor_launcher.py). |
| `refresh resources` | Forces an immediate reload of `data/resources.toml` into all subscribed `DictList` projections. |

Migration and setup helper scripts live in [`scripts/`](../../scripts/):
- [`scripts/migrate_env_to_resources.py`](../../scripts/migrate_env_to_resources.py): Migrates existing dictionaries from `environment_variables.py` into `data/resources.toml`.
- [`scripts/install_powershell_cwd_hook.py`](../../scripts/install_powershell_cwd_hook.py): Installs the zero-keystroke PowerShell `$PROFILE` hook backing Tier 1 terminal CWD capture.

---

## 6. Kaldi & Dragonfly Concurrency Invariants

Two upstream Dragonfly/Kaldi constraints shape how `ResourceRegistry` binds live lists:

1. **`KaldiCompiler.update_list` Parent-Grammar Fix (`registry.py`)**: Dragonfly's `IntegerRef` and `ShortIntegerRef` share a global internal list (`_MagnitudeIntBuilder_empty`) across grammars. When another grammar using an integer ref loads, upstream `KaldiCompiler.update_list(self, lst, grammar)` passes the triggering `grammar` instead of `kaldi_rule.parent_grammar` during recompilation, raising `GrammarError: Cannot add list while loaded.` for any rule combining `IntegerRef` with `DictListRef`. `_install_kaldi_update_list_compat()` patches `KaldiCompiler.update_list` to recompile against each rule's own `parent_grammar`.
2. **Global CCR Isolation (`window_switching_ccr.py`)**: `WindowSwitchingCCRRule` uses `CCRType.GLOBAL`, meaning Caster merges it into every application CCR grammar. Because `KaldiCompiler.update_list()` cannot safely share one `DictList` across multiple loaded CCR grammars simultaneously, `WindowSwitchingCCRRule` keeps `app_name` as a `Choice` populated from `resource_registry.get_projection("windows_app_aliases")`, while non-global rules subscribe via per-rule `DictList` instances.

---

## 7. Verification

The automated test suite in [`tests/test_resource_registry.py`](../../tests/test_resource_registry.py) covers 17 unit, live Kaldi recognition, and regression tests spanning TOML atomic persistence, spoken-spec expansion, collision detection, projection generation, and the `KaldiCompiler.update_list` compatibility guard:

```powershell
py -3.10 -m pytest tests/test_resource_registry.py
```
