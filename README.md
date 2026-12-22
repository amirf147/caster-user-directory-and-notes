# Caster User Directory

A high-performance, Windows-only personal voice computing and automation toolkit built on Caster and Dragonfly.

This repository houses custom voice grammars, a live TOML resource registry with foreground capture, low-latency window switching utilities, hardware IPC bridges, and engineering research into Windows UI Automation, speech engine threading, and real-time desktop context tracking.

> 📚 **[Documentation Hub](docs/README.md)**  
> Master navigation, architectural blueprints, subsystem deep dives, and technical specifications for all repository subsystems.

---

## 🤖 .agents Folder

Contains workflows (such as `/commit`, `/relative-paths`, and `/adversarial-architecture-review`) and workspace configuration rules specifically for the **Antigravity** editor.

---

## ⚡ Key Engineering & Voice Automations

* **[Unified Live TOML Resource Registry](docs/features/resource_registry.md)**: Typed object-oriented registry (`caster_user_content/resources/`) backed by untracked `data/resources.toml`, replacing static `environment_variables.py` `Choice` bindings across 17 rule modules and `app_switcher.py`. Supports 13 live per-rule `DictListRef` projections with `st_mtime_ns` hot-reloading, six foreground context capture extractors (File Explorer lazy COM, browsers, 3-tier PowerShell/Windows Terminal CWD hook/PEB/clipboard, ADCE-first IDE files, snippets, active apps), out-of-process PySide2 Quick-Add/Manager dialogs, and a Kaldi `update_list` parent-grammar compatibility guard.
* **[CLI Editor Launcher & AST Variable Tracker](docs/future_ideas/003_variable_changer_teardown_and_reliable_editor_navigation_architecture.md)**: Console-free editor CLI launcher ([`editor_launcher.py`](caster_user_content/util/editor_launcher.py)) with `--goto` support and live `st_mtime`-checked Python `ast` symbol tracking ([`variable_tracker.py`](caster_user_content/util/variable_tracker.py)), eliminating `Win+R` synthetic keystroke fragility and `.var_positions.json` disk caching for `edit <file_path>` and `modify <env_var>`.
* **[Named Virtual Desktop Navigation](caster_user_content/rules/global/workspace_names.py)**: Dynamic Dragonfly `DictListRef` grammar (`go/send/move work [space] <workspace>`) synchronized in the background against `winvda.get_desktops()` with camelCase splitting and pronunciation overrides.
* **[Dynamic Cursor Hardware Compositor & Bridge](https://github.com/amirf147/dynamic-cursor)**: Native C++20 32-bit ARGB hardware cursor compositor over `\\.\pipe\dynamic_cursor`, paired with the Caster `dynamic_cursor` plugin to project live microphone states and ADCE semantic focus badges directly onto the Windows cursor.
* **[WinStasis (`winst`) Window State Snapshot & Two-Pass Restoration Engine](https://github.com/amirf147/winstasis)**: Standalone C# CLI tool (`winst`) for deterministic multi-monitor window geometry snapshotting and workspace restoration across Windows Virtual Desktops. Resolves intra-session window drift via Two-Pass Hybrid Matching (Pass 1 exact HWND + title; Pass 2 process fallback filtering empty titles to protect `Shell_TrayWnd`), with exclusive allocation tracking (`claimedHwnds`) and monitor boundary clamping.
* **[Extensible Plugin Architecture, Plugin Manager GUI, & Shared Runtime](https://github.com/amirf147/caster-plugins)**: Standardized plugin lifecycle contract (`PluginBase`, `PluginManager`), centralized `settings.toml [plugins]` controls, schema-driven `plugin_manager` GUI, and a unified `plugins/common/` runtime (`DesktopContextProvider`, `NamedPipeTransport`, two-phase `context_resolver.py`) powering `taskbar_hud`, `adce`, `plugin_manager`, and `dynamic_cursor` (`themed_hud` retired November 2026).
* **[Native Taskbar HUD Windhawk Mod](https://github.com/amirf147/caster-taskbar-hud)**: Native C++ Windhawk modification (`caster-taskbar-hud.wh.cpp`) packaged and distributed as a native Windhawk mod at **[caster-taskbar-hud](https://github.com/amirf147/caster-taskbar-hud)**. Injects real-time speech telemetry, active Dragonfly rules, and ADCE semantic zones into Windows 11 taskbar XAML via Named Pipe (`\\.\pipe\CasterTaskbarHud`).
* **[Native HUD Process Lifecycle & Strategy Pattern](docs/caster_hud/017_native_hud_process_lifecycle_and_plugin_decoupling.md)**: Resilient cross-platform process containment using the Strategy Pattern (`WindowsProcessStrategy` with Win32 Job Objects, `LinuxProcessStrategy` with `prctl(PR_SET_PDEATHSIG)` process groups, and `DarwinProcessStrategy`), self-healing auto-recovery on `show_hud()`, graceful termination `stop_hud()`, and asynchronous queuing in `HudPrintMessageHandler`.
* **[Core Engine Microphone Listener Observer Pattern](docs/caster_hud/017_native_hud_process_lifecycle_and_plugin_decoupling.md)**: First-class observer pattern in `EngineModesManager` (`engine_manager.py`) replacing polling and monkey-patching with thread-safe, synchronous notification of microphone state transitions (`sleeping`, `listening`, `off`) to `taskbar_hud`, `dynamic_cursor`, and hardware bridges.
* **[Active Desktop Context Engine (ADCE) & Sub-Window Context Stream](https://github.com/amirf147/active-desktop-context-engine)**: Active production out-of-process .NET 10 daemon streaming real-time window focus, virtual desktop awareness, Notepad/web extraction, and sub-window semantic zones over SSE (port 8424), feeding `powershell_context.py`, `taskbar_hud`, `dynamic_cursor`, and IDE file capture ([ADCE Terminal Guide](docs/features/adce_dynamic_terminal_context_guide.md), [Incubation Archive](docs/accessibility_mcp/CONTEXT.md)).
* **[Automated Rule Catalog & Context Resolver](docs/caster_hud/016_automated_rule_catalog_and_adce_context_resolution.md)**: Automated in-memory and AST-based voice rule discovery synchronized with `rules.toml`, with two-phase `FuncContext` evaluation and Windows Shell overlay exclusions.
* **[App & Window Switcher v3.1](docs/features/app_switcher.md)**: Sub-millisecond direct Win32 window switching, workspace isolation, Tier 4 taskbar shell hotkey fail-safe, guarded keystate context managers, executable matching for standalone Antigravity windows, and live `resource_registry` alias lookups ([Blueprint](docs/architecture/app_switcher_architectural_blueprint.md), [Timeline](docs/history/app_switcher_timeline.md)).
* **[WinVDA Virtual Desktop Subsystem](https://github.com/amirf147/winvda)**: Clean-room, zero-cached-state Windows Virtual Desktop engine ([006](docs/pyvda/006_winvda_clean_room_engine_realization_and_caster_migration.md)) replacing legacy `pyvda` in Caster production, built on direct ctypes vtable dispatch, transient MTA sessions immune to Explorer restarts, exact-match sub-AUMID normalization ([003](docs/pyvda/003_pyvda_multi_window_xaml_island_pinning_architecture.md)), and native Task View parity ([005](docs/pyvda/005_task_view_pinning_internals_and_shell_reverse_engineering.md)).
* **[Upstream VirtualDesktopAccessor COM Hardening & Multi-Window Pinning Engine](https://github.com/Ciantic/VirtualDesktopAccessor/pull/115)**: Resolution of unmanaged COM heap leakage in `IApplicationView::GetAppUserModelId` via a zero-overhead Rust RAII wrapper (`APPIDPWSTR`), extended to resolve modern XAML Island sub-AUMID pinning disparity with dynamic switch reconciliation ([008](docs/pyvda/008_virtual_desktop_accessor_com_heap_hardening_and_raii_breakdown.md)).
* **[Virtual Desktop Pinning Architecture, Phonetic Misrecognition & Grammar Ergonomics](docs/features/virtual_desktop_pinning_and_grammar_ergonomics.md)**: Voice-driven pinning and unpinning across virtual workspaces, phonetic coarticulation failure analysis (`pin window` -> `new window`), Kaldi decoder language model priors, and Caster noun-first syntactic alignment.
* **[Foot Pedal & XML-RPC IPC Bridge](docs/features/foot_pedal.md)**: Hardware debouncing, smart tap/drag/scroll control for the Olympus RS31H foot pedal, paired with a local XML-RPC IPC bridge for thread-safe microphone toggling.
* **[Top Voice Automations Showcase](docs/features/top_voice_automations.md)**: Curated showcase of desktop, editor, and system voice workflows.

---

## 🧭 Technical Journey & Recent Focus

Our ongoing work focuses on live resource management, deterministic editor and workspace navigation, real-time desktop context tracking, window switching, and speech engine responsiveness:

### 1. Active Production: Unified Live TOML Resource Registry & Foreground Context Capture
* **Status (Active Production - Deployed & Verified, December 2026, commit `eed94a6`)**: Replaced static `environment_variables.py` `Choice` bindings across 17 consumer rule modules and `app_switcher.py` with a typed object-oriented `ResourceRegistry` under [`caster_user_content/resources/`](caster_user_content/resources/), persisted to untracked `data/resources.toml` and projected live into per-rule Dragonfly `DictListRef` grammars without restarting Caster.
* **Core Architecture & Engineering Breakthroughs**:
  * **Atomic Store & 13 Live Projections**: Typed dataclasses (`models.py`), `${var}` interpolation (`VariableResolver`), Dragonfly spoken-spec expansion (`spec_expander.py`), and atomic `tomlkit` writes (`store.py`) project each entry across 13 named grammar scopes with background `st_mtime_ns` polling.
  * **Kaldi `update_list` Compatibility & CCR Isolation**: Patched `KaldiCompiler.update_list` in [`registry.py`](caster_user_content/resources/registry.py) to recompile against `kaldi_rule.parent_grammar`, fixing `GrammarError: Cannot add list while loaded.` on rules mixing `IntegerRef` and `DictListRef`. Kept [`WindowSwitchingCCRRule`](caster_user_content/rules/global/window_switching_ccr.py) (`CCRType.GLOBAL`) on `Choice` backed by `resource_registry` to avoid sharing one mutable `DictList` across merged CCR grammars.
  * **Pluggable Foreground Capture & Out-of-Process PySide2 UI**: Implemented six `ContextExtractor` strategies (File Explorer lazy COM with Windows 11 `ShellTabWindowClass`, browser address-bar URLs, 3-tier PowerShell/Windows Terminal CWD `$PROFILE` hook + Win32 PEB + clipboard fallback, ADCE-first IDE files, selected text snippets, and active apps) feeding isolated PySide2 Quick-Add and Resource Manager dialogs (`runner_bridge.py`) that trigger instant reload on save. Verified by 17 unit, live recognition, and regression tests in [`tests/test_resource_registry.py`](tests/test_resource_registry.py).
* **Key Documentation**:
  * 📖 **[Unified Live TOML Resource Registry Guide](docs/features/resource_registry.md)**
  * 🏛️ **[Technical Journey & Architecture Log](docs/history/technical_journey.md#1-active-production-unified-live-toml-resource-registry--foreground-context-capture)**
  * 📜 **[Status Update History](status-update-history.md)**

### 2. Active Production: CLI Editor Launcher & AST Variable Tracker
* **Status (Active Production - Deployed & Verified, December 2026, commit `3d9c208`)**: Realized [Future Idea 003](docs/future_ideas/003_variable_changer_teardown_and_reliable_editor_navigation_architecture.md), replacing `Win+R` synthetic keystrokes, blind `Pause("150")` waits, and the stale `.var_positions.json` disk cache in [`editor_commands.py`](caster_user_content/rules/global/editor_commands.py).
* **Core Architecture & Engineering Breakthroughs**:
  * **Console-Free CLI Subprocess Launcher**: [`editor_launcher.py`](caster_user_content/util/editor_launcher.py) spawns `EDITOR_CLI` (defaulting to `antigravity-ide`) with `CREATE_NO_WINDOW`, `STARTUPINFO`, `AllowSetForegroundWindow(ASFW_ANY)`, and native `--goto <file>:<line>` arguments.
  * **mtime-Checked AST Symbol Lookup**: [`variable_tracker.py`](caster_user_content/util/variable_tracker.py) parses top-level assignments via Python `ast` with a regex fallback on `SyntaxError`, re-scanning automatically on `st_mtime` changes.
* **Key Documentation**:
  * 📐 **[003: Variable Changer Teardown & Reliable Editor Navigation (Implemented)](docs/future_ideas/003_variable_changer_teardown_and_reliable_editor_navigation_architecture.md)**
  * ⚙️ **[editor_launcher.py](caster_user_content/util/editor_launcher.py)** & **[variable_tracker.py](caster_user_content/util/variable_tracker.py)**

### 3. Active Production: Named Virtual Desktop Navigation via WinVDA
* **Status (Active Production - Deployed & Verified, November 2026, commit `b32cf41`)**: Added [`workspace_names.py`](caster_user_content/rules/global/workspace_names.py) (`WorkspaceNamesRule`), mapping named Windows Virtual Desktops into a live Dragonfly `DictListRef` synchronized every 5 seconds via `winvda.get_desktops()` with camelCase splitting and pronunciation overrides for `go/send/move work [space] <workspace>`.

### 4. Active Production: Dynamic Cursor Hardware Compositor & Event-Driven Bridge
* **Status (Active Production - Deployed & Published, November 2026, `caster-plugins` commit `27cba7a`)**: Built and integrated **[`amirf147/dynamic-cursor`](https://github.com/amirf147/dynamic-cursor)**, a native C++20 32-bit ARGB hardware cursor compositor over `\\.\pipe\dynamic_cursor`, paired with the Caster `dynamic_cursor` plugin to project microphone states (awake, sleeping, muted) and ADCE semantic focus badges (web, code, terminal, document) directly onto the Windows cursor with zero polling loops.

### 5. Active Production: Caster Plugins Runtime Consolidation, Plugin Manager GUI, & `themed_hud` Retirement
* **Status (Active Production - Deployed & Verified, October - November 2026, `caster-plugins` commits `db9f53c`, `b24ae1d`, `43175f8`)**: Retired the modular PySide2 `themed_hud` overlay to eliminate core `hud_support` monkey-patching and dual TCP IPC overhead; shipped the schema-driven `plugin_manager` GUI and headless registry engine (`SettingsTomlStore` single `threading.RLock`, orphan plugin pruning); and consolidated shared desktop focus tracking (`DesktopContextProvider`, 40 ms debouncer, ADCE SSE ingestion) and Win32 Named Pipe transport (`NamedPipeTransport`) under `plugins/common/` in **[`amirf147/caster-plugins`](https://github.com/amirf147/caster-plugins)**.

### 6. Active Tooling: WinStasis (`winst`) Omniscient Window State Snapshot & Two-Pass Hybrid Restoration Engine
* **Status (Active Production Tooling - Deployed & Verified)**: Built and deployed **WinStasis** (`winst`), a standalone C# CLI utility for deterministic multi-monitor window state snapshotting and restoration across Windows Virtual Desktops. Resolves intra-session window drift using Two-Pass Hybrid Matching (Pass 1 exact active `HWND` + `Process Name` + `Window Title`; Pass 2 `Process Name` fallback filtering empty titles to protect `Shell_TrayWnd`), exclusive window allocation (`claimedHwnds`), and monitor boundary clamping.
* **Key Documentation**:
  * 🏛️ **[WinStasis Domain Context](https://github.com/amirf147/winstasis/blob/master/CONTEXT.md)**
  * 📋 **[Two-Pass Window Matching ADR 0009](https://github.com/amirf147/winstasis/blob/master/docs/adr/0009-two-pass-window-matching.md)**
  * 📋 **[Hybrid Window Matching ADR 0001](https://github.com/amirf147/winstasis/blob/master/docs/adr/0001-hybrid-window-matching.md)**

### 7. Active Production: Cross-Platform Native HUD Process Lifecycle, Engine Mic Observer, & Plugin Architecture
* **Status (Active Production - Deployed & Verified)**: Upgraded Caster's core display and extensibility foundation across three subsystems:
  1. **Native HUD Process Hardening & Strategy Pattern ([017](docs/caster_hud/017_native_hud_process_lifecycle_and_plugin_decoupling.md))**: Encapsulated OS-specific process containment (`process_lifecycle.py`) with Windows Job Objects (`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`), Linux `prctl(PR_SET_PDEATHSIG)` process groups, and macOS session isolation, alongside self-healing `show_hud()`, graceful `stop_hud()`, and asynchronous queuing in `HudPrintMessageHandler`.
  2. **Core Engine Microphone Listener Observer Pattern**: Added `register_mic_mode_listener` / `unregister_mic_mode_listener` to `EngineModesManager` (`engine_manager.py`), broadcasting mic mode transitions synchronously with isolated exception boundaries.
  3. **Extensible Plugin Architecture ([015](docs/caster_hud/015_foundational_plugin_system_and_hud_modularization.md))**: Deployed `PluginBase`, `PluginManager`, `plugin_cli.py`, and `settings.toml [plugins]`, removing legacy pseudo-rule wrappers (`taskbar_hud_rule.py`).

### 8. Active Production: Out-of-Process Desktop Context Observation, Automated Rule Catalog, & ADCE Sub-Window Authority
* **Status (Active Production - Deployed, Operational, & Expanded in November 2026)**: The out-of-process .NET 10 **Active Desktop Context Engine (ADCE)** remains the active production authority for sub-window desktop context across Caster (port 8424 SSE), expanded in November 2026 with native virtual desktop awareness, Notepad editor buffer extraction, and leaf-level web document perception. Paired with the unified `context_resolver.py` rule catalog (in-memory Caster rule inspection with AST fallback and `rules.toml` filtering), it drives `powershell_context.py`, `taskbar_hud`, `dynamic_cursor`, and IDE file capture. *(An October 2026 Phase 0 exploration for an embedded pure-Python UIA backend was not implemented and is archived in [Status Update History](status-update-history.md).)*
* **Key Documentation**:
  * 🚀 **[Active Desktop Context Engine Repository](https://github.com/amirf147/active-desktop-context-engine)**
  * 🏛️ **[Out-of-Process Desktop Observation & ADCE HUD Realization (014)](docs/caster_hud/014_out_of_process_desktop_observation_and_adce_hud_realization.md)**
  * 🏛️ **[Automated Rule Catalog & ADCE Context Resolution (016)](docs/caster_hud/016_automated_rule_catalog_and_adce_context_resolution.md)**
  * 📖 **[ADCE Dynamic IDE Terminal Context Guide](docs/features/adce_dynamic_terminal_context_guide.md)**

### 9. Active Production: Native Taskbar HUD Windhawk Mod & Standalone Plugin Catalog (Published)
* **Status (Active Production - Published & Deployed)**: Implemented, verified, and published the native C++ Windhawk modification (`caster-taskbar-hud.wh.cpp`) in **[`amirf147/caster-taskbar-hud`](https://github.com/amirf147/caster-taskbar-hud)**, injecting WinRT XAML controls into `SystemTrayFrameGrid` across Windows 11 taskbars via asynchronous overlapped Named Pipe IPC (`\\.\pipe\CasterTaskbarHud`), unified single command strip layout (~160px), and `RightTapped` Win32 context menu with registry persistence.
* **Key Documentation**:
  * 🌐 **[Caster Taskbar HUD Repository](https://github.com/amirf147/caster-taskbar-hud)**
  * 📦 **[Caster Plugins Distribution Repository](https://github.com/amirf147/caster-plugins)**
  * 🖥️ **[Taskbar HUD Windhawk Injection & Telemetry Explainer (012)](docs/caster_hud/012_taskbar_hud_windhawk_mod_and_caster_bridge_explainer.md)**

### 10. Active Production: WinVDA Zero-Cached-State Virtual Desktop Engine & Upstream VirtualDesktopAccessor Hardening
* **Status (Active Production - Deployed & Published)**: Built and published **[WinVDA](https://github.com/amirf147/winvda)** (Apache-2.0) to replace `pyvda` in Caster production, eliminating Explorer restart crashes, apartment threading collisions, and XAML Island sub-AUMID (`~Wh~w<HEX_HWND>`) pinning blind spots. Contributed upstream COM heap hardening to `Ciantic/VirtualDesktopAccessor` ([PR #115](https://github.com/Ciantic/VirtualDesktopAccessor/pull/115)) via the `APPIDPWSTR` Rust RAII wrapper (`CoTaskMemFree` in `Drop`) and multi-window XAML Island pinning parity (`fix/xaml-island-multi-window-pinning`).
* **Key Documentation**:
  * 🌐 **[WinVDA Public Repository](https://github.com/amirf147/winvda)**
  * 🪟 **[WinVDA Realization & Caster Migration (006)](docs/pyvda/006_winvda_clean_room_engine_realization_and_caster_migration.md)**
  * 🪟 **[VirtualDesktopAccessor COM Heap Hardening & RAII Architecture (008)](docs/pyvda/008_virtual_desktop_accessor_com_heap_hardening_and_raii_breakdown.md)**
  * 🎙️ **[Virtual Desktop Pinning & Grammar Ergonomics](docs/features/virtual_desktop_pinning_and_grammar_ergonomics.md)**

### 11. Native Win32 App Switcher & Tier 4 Taskbar Fail-Safe (Active Production v3.1)
* **Status (Active Production)**: Upgraded [`caster_user_content/util/app_switcher.py`](caster_user_content/util/app_switcher.py) with 4-tier progressive Win32 focus escalation (0-10ms `SetForegroundWindow`, guarded `_alt_key_bypass()`, `_attached_threads()`, and Tier 4 read-only taskbar discovery + `Win+<N>` / `Win+T` shell hotkeys), UIPI elevation boundary documentation, standalone Antigravity executable matching (`3cfe927`), and live `resource_registry` integration (`eed94a6`).
* **Key Docs**: [App Switcher Blueprint v3](docs/architecture/app_switcher_architectural_blueprint.md) | [Troubleshooting Findings & UIPI Post-Mortem](docs/troubleshooting/app_switcher_findings.md) | [App Switcher Focus Analysis](docs/architecture/app_switcher_focus_analysis.md) | [App Switcher Evolution Timeline](docs/history/app_switcher_timeline.md).

### 12. Historical Status & Archived Investigations
* **[Technical Journey Log](docs/history/technical_journey.md)**: Complete ordered log of active production systems and foundational milestones.
* **[Status Update History](status-update-history.md)**: Full archive of previous status updates (including the archived October 2026 In-Process UIA Phase 0 exploration, Dynamic Sub-Window Grammar Activation, LexiconCode PR #881 investigation, Wayfinder session, Dragonfly BPC Fork Kaldi race condition fixes, and 2024 development logs).
* **[Repository Timeline & 2-Year Technical Journey](docs/history/repository_timeline.md)**: Historical retrospective covering early repository foundations through mid-2026 (Kaldi ASR migration, desktop automation, AI IDE workflows, and initial window switching).
* **[Kaldi Compiler & Engine Race Condition Post-Mortem](docs/troubleshooting/kaldi_crash_explanation.md)**: Root-cause debugging of Caster speech compiler crashes.
* **[Speech Stack Thread Architecture Report](docs/architecture/Speech_Stack_Thread_Architecture_and_Diagnostic_Report.md)**: Thread interaction models and execution boundaries.

---

## 📂 Repository Structure

* `caster_user_content/rules/`: Live voice grammars, application-specific rules, and global macros (including `resource_management.py`, `workspace_names.py`, and `editor_commands.py`).
* `caster_user_content/resources/`: Unified Live TOML Resource Registry (`models.py`, `store.py`, `registry.py`, `capture/`, `gui/`).
* `caster_user_content/util/`: User runtime helpers (`app_switcher.py`, `editor_launcher.py`, `variable_tracker.py`, `powershell_context.py`, display scaling utilities).
* `settings/` & `data/`: Untracked personal configuration (`settings.toml` `[plugins]` toggles, `rules.toml`, `data/resources.toml`, `data/terminal_cwd.json`).
* `scripts/`: Migration utilities, hook installers, and validation scripts (`migrate_env_to_resources.py`, `install_powershell_cwd_hook.py`, `check_absolute_paths.py`, `check_command_uniqueness.py`).
* `tests/`: Automated unit, live recognition, and regression tests (`tests/test_resource_registry.py`).
* `docs/`: Comprehensive [Documentation Hub](docs/README.md) and [Repository Brain](docs/context/repository-brain.md).
* `.agents/`: Workflows and workspace rules for the Antigravity editor.
* `config/examples/`: Sanitized environment and settings templates.
