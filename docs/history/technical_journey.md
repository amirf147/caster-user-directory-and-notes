[ 🏠 Docs Home ](../README.md) › [ 📁 History ](../README.md#history) › **Technical Journey & Recent Focus**

---

# Technical Journey & Recent Focus

Our ongoing work focuses on live resource management, deterministic editor and workspace navigation, real-time desktop context tracking, window switching, and speech engine responsiveness. Below is a structured summary of our journey, ordered from active production focus back to foundational milestones:

### 1. Active Production: Unified Live TOML Resource Registry & Foreground Context Capture
- **Status (Active Production - Deployed & Verified, December 2026, commit `eed94a6`)**: Replaced static `environment_variables.py` `Choice` bindings across 17 consumer rule modules and `app_switcher.py` with a typed object-oriented `ResourceRegistry` under [`caster_user_content/resources/`](../../caster_user_content/resources/). Persists personal paths, files, websites, applications, commands, projects, and insertable snippets in untracked `data/resources.toml` and projects them live into per-rule Dragonfly `DictListRef` grammars without restarting Caster.
- **Core Architecture & Engineering Breakthroughs**:
  - **Typed Domain Model & Atomic TOML Store**: Defined typed dataclasses (`DirectoryResource`, `FileResource`, `WebsiteResource`, `ApplicationResource`, `CommandResource`, `ProjectResource`, `SnippetResource`) with `${var}` interpolation (`VariableResolver`), Dragonfly spoken-spec expansion (`spec_expander.py`), and atomic `tomlkit` writes via same-directory temp files and `os.replace()`.
  - **Per-Rule Live `DictListRef` Hot-Reloading**: Projects a single TOML entry across 13 named scopes (`cli_paths`, `explorer_paths`, `caster_file_paths`, `caster_file_names`, `websites`, `windows_app_aliases`, `programs`, `phone_apps`, `executables`, `run_commands`, `github_repos`, `antigravity_projects`, `insertable_text`). Background `st_mtime_ns` polling pushes updates to each rule's owned `DictList` immediately when `data/resources.toml` changes.
  - **Kaldi `update_list` Compatibility & CCR Isolation**: Added `_install_kaldi_update_list_compat()` in [`registry.py`](../../caster_user_content/resources/registry.py) to patch an upstream Dragonfly bug where `KaldiCompiler.update_list()` passed the triggering grammar instead of `kaldi_rule.parent_grammar`, preventing `GrammarError: Cannot add list while loaded.` on rules combining `IntegerRef` with `DictListRef`. Kept [`WindowSwitchingCCRRule`](../../caster_user_content/rules/global/window_switching_ccr.py) (`CCRType.GLOBAL`) on a `Choice` backed by `resource_registry` so merged CCR grammars never share one mutable `DictList`.
  - **Pluggable Foreground Capture Strategies**: Built six `ContextExtractor` strategies in [`capture/`](../../caster_user_content/resources/capture/): lazy COM File Explorer capture with Windows 11 `ShellTabWindowClass` tab disambiguation, clipboard-preserving browser URL capture, a 3-tier PowerShell/Windows Terminal CWD pipeline (zero-keystroke `$PROFILE` hook in `data/terminal_cwd.json`, Win32 PEB read under 0.05 ms, and clipboard fallback), ADCE-first IDE file capture, selected text snippet capture, and active app metadata capture.
  - **Out-of-Process PySide2 Quick-Add & Resource Manager UI**: Spawns dialogs in an isolated child process (`runner_bridge.py`, `CREATE_NO_WINDOW`, `AllowSetForegroundWindow(ASFW_ANY)`) so Kaldi recognition never blocks. Exiting with code `0` triggers an immediate registry reload.
  - **Voice Rule, Migration Tooling, & Regression Suite**: Exposed global commands (`add [this] (path | folder | site | file | app | snippet)`, `manage resources`, `edit resources`, `refresh resources`) in [`resource_management.py`](../../caster_user_content/rules/global/resource_management.py), added [`scripts/migrate_env_to_resources.py`](../../scripts/migrate_env_to_resources.py) and [`scripts/install_powershell_cwd_hook.py`](../../scripts/install_powershell_cwd_hook.py), and verified 17 unit, live recognition, and regression tests in [`tests/test_resource_registry.py`](../../tests/test_resource_registry.py).
- **Key Documentation & Code**:
  * 📖 **[Unified Live TOML Resource Registry Guide](../features/resource_registry.md)** *(Active Feature Guide)*
  * 📦 **[Resource Registry Package](../../caster_user_content/resources/)**
  * 🎙️ **[Resource Management Global Rule](../../caster_user_content/rules/global/resource_management.py)**
  * 🧪 **[Resource Registry Test Suite](../../tests/test_resource_registry.py)**

---

### 2. Active Production: CLI Editor Launcher & AST Variable Tracker
- **Status (Active Production - Deployed & Verified, December 2026, commit `3d9c208`)**: Implemented the core architecture specified in [Future Idea 003](../future_ideas/003_variable_changer_teardown_and_reliable_editor_navigation_architecture.md), eliminating fragile `Win+R` Run-dialog keystrokes, fixed `Pause("150")` timing races, and the stale `.var_positions.json` disk cache in [`editor_commands.py`](../../caster_user_content/rules/global/editor_commands.py).
- **Core Architecture & Engineering Breakthroughs**:
  - **Console-Free Editor CLI Subprocess Launcher**: Created [`editor_launcher.py`](../../caster_user_content/util/editor_launcher.py) (`EditorLauncher`, `EditorConfig`, `open_file()`) to invoke the configured editor CLI (`EDITOR_CLI`, defaulting to `antigravity-ide`) using `CREATE_NO_WINDOW`, `STARTUPINFO` (`SW_HIDE`), `AllowSetForegroundWindow(ASFW_ANY)`, and native `--goto <file>:<line>` arguments.
  - **Live mtime-Checked AST Symbol Tracking**: Refactored [`variable_tracker.py`](../../caster_user_content/util/variable_tracker.py) to parse top-level `ast.Assign` and `ast.AnnAssign` nodes directly from Python source files with exact 1-based `node.lineno` indices, automatic `st_mtime` cache invalidation, a regex line-scan fallback on temporary `SyntaxError`s, and a cached `get_tracker()` registry.
  - **Global & Antigravity Voice Workflows**: Updated `edit <file_path>` and `modify <env_var>` in [`editor_commands.py`](../../caster_user_content/rules/global/editor_commands.py) to call `editor_launcher.open_file()` directly, and expanded [`antigravity.py`](../../caster_user_content/rules/apps/antigravity.py) with `go <project>`, `new chat`, `show settings`, and `select model` commands.
- **Key Documentation & Code**:
  * 📐 **[003: Variable Changer Teardown & Reliable Editor Navigation (Implemented)](../future_ideas/003_variable_changer_teardown_and_reliable_editor_navigation_architecture.md)**
  * ⚙️ **[editor_launcher.py](../../caster_user_content/util/editor_launcher.py)** & **[variable_tracker.py](../../caster_user_content/util/variable_tracker.py)**
  * 🎙️ **[editor_commands.py](../../caster_user_content/rules/global/editor_commands.py)**

---

### 3. Active Production: Named Virtual Desktop Navigation via WinVDA
- **Status (Active Production - Deployed & Verified, November 2026, commit `b32cf41`)**: Built [`workspace_names.py`](../../caster_user_content/rules/global/workspace_names.py) (`WorkspaceNamesRule`), binding live Windows Virtual Desktop names directly to voice commands without requiring manual desktop indices or grammar restarts.
- **Core Architecture & Engineering Breakthroughs**:
  - **Live `DictListRef` Synchronization (`WorkspaceSyncManager`)**: Polls `winvda.get_desktops()` on a 5-second background daemon thread, filtering out default unnamed desktops (`Desktop N`), splitting `PascalCase`/`camelCase` names (for example, `WinStasis` to `win stasis`), applying `WORKSPACE_PRONUNCIATION_OVERRIDES`, and pushing diffs into `workspace_dictlist`.
  - **Named Workspace Grammar**: Exposes `go work [space] <workspace>`, `send work [space] <workspace>`, `move work [space] <workspace>` (move and follow), `refresh work [spaces]`, and `list work [spaces]`, calling `AllowSetForegroundWindow(ASFW_ANY)` before desktop switches to preserve focus handoff.
- **Key Documentation & Code**:
  * 🎙️ **[workspace_names.py](../../caster_user_content/rules/global/workspace_names.py)**
  * 🌐 **[WinVDA Public Repository](https://github.com/amirf147/winvda)**

---

### 4. Active Production: Dynamic Cursor Hardware Compositor & Event-Driven Caster Bridge
- **Status (Active Production - Deployed & Published, November 2026, `caster-plugins` commit `27cba7a`)**: Built and integrated **[`amirf147/dynamic-cursor`](https://github.com/amirf147/dynamic-cursor)** and its companion Caster plugin (`caster_user_content/plugins/dynamic_cursor/`), projecting live microphone state and ADCE sub-window focus context directly onto the Windows hardware cursor.
- **Core Architecture & Engineering Breakthroughs**:
  - **Native C++20 ARGB Cursor Compositor**: Runs as an out-of-process Win32 tray sink (`dynamic-cursor-tray.exe`) listening on Named Pipe `\\.\pipe\dynamic_cursor`. Arbitrates priority channels, composites 32-bit ARGB bitmaps in memory via `CreateDIBSection`, caches up to 64 cursor handles in an LRU `HardwareCursorDriver`, and renders onto the hardware cursor plane (`SetSystemCursor`) plus on-demand layered companion toasts with zero polling loops.
  - **Caster & ADCE Integration**: Subscribes to `EngineModesManager` microphone state transitions (tinting the cursor green for awake, red for sleeping, gray for muted) and maps ADCE canonical `SemanticZone` focus events onto procedural corner sprites (web, code, terminal, document) over the shared `NamedPipeTransport`.
- **Key Documentation**:
  * 🌐 **[Dynamic Cursor Repository](https://github.com/amirf147/dynamic-cursor)** *(Native C++20 Compositor & Protocol)*
  * 📦 **[Caster Plugins Repository](https://github.com/amirf147/caster-plugins)** *(`plugins/dynamic_cursor`)*

---

### 5. Active Production: Caster Plugins Runtime Consolidation, Plugin Manager GUI, & `themed_hud` Retirement
- **Status (Active Production - Deployed & Verified, October - November 2026, `caster-plugins` commits `db9f53c`, `b24ae1d`, `43175f8`)**: Consolidated the standalone plugin ecosystem in **[`amirf147/caster-plugins`](https://github.com/amirf147/caster-plugins)**, shipped the `plugin_manager` GUI and registry engine, retired the legacy PySide2 `themed_hud` overlay, and unified shared desktop context and Named Pipe transports under `plugins/common/`.
- **Core Architecture & Engineering Breakthroughs**:
  - **Retirement of `themed_hud`**: Removed the standalone PySide2 `themed_hud` plugin to eliminate core `hud_support` monkey-patching and dual TCP IPC overhead. Active production runs `taskbar_hud`, `adce`, `plugin_manager`, and `dynamic_cursor` in `settings/settings.toml` with `[hud] enabled = false`.
  - **Shared Runtime Foundation (`plugins/common/`)**: Extracted `DesktopContextProvider` (`desktop_context.py`: single Win32 foreground hook, 40 ms debouncer, ADCE SSE ingestion retaining active window data across disconnects, immutable `ContextSnapshot`, canonical `SemanticZone`), `NamedPipeTransport` (`named_pipe.py`: 64-bit ctypes declarations, drop-oldest queue, state replay on reconnect), and unified two-phase `context_resolver.py` (in-memory Caster rule inspection with AST fallback and Windows Shell overlay exclusions).
  - **Plugin Manager GUI & Registry Engine (`plugin_manager`)**: Built a schema-driven PySide2 configuration window and headless registry engine with `SettingsTomlStore` protected by a single `threading.RLock`, runtime IPC reload hooks, orphan plugin directory pruning in the sync engine, and companion voice rules (`rules.py`).
- **Key Documentation**:
  * 📦 **[Caster Plugins Distribution Repository](https://github.com/amirf147/caster-plugins)**
  * 🧠 **[Repository Brain (Canonical SSOT)](../context/repository-brain.md)**
  * 📜 **[Status Update History](../../status-update-history.md)**

---

### 6. Active Tooling: WinStasis (`winst`) Omniscient Window State Snapshot & Two-Pass Hybrid Restoration Engine
- **Status (Active Production Tooling - Deployed & Verified)**: Built and deployed **WinStasis** (`winst`), a standalone C# CLI utility for deterministic multi-monitor window state snapshotting and restoration across Windows Virtual Desktops. Resolved window drift and matching ambiguities using Two-Pass Hybrid Matching.
- **Core Architecture & Engineering Breakthroughs**:
  - **Omniscient Workspace Tracking**: Orchestrates application window placement across all active Windows Virtual Desktops globally. Wraps undocumented Windows Shell COM interface `IVirtualDesktopManagerInternal` via `Slions.VirtualDesktop`, bypassing OS restrictions to detect and reapply desktop assignments and Task View pinned window flags ("Show this window on all desktops").
  - **Two-Pass Hybrid Matching Resolution**: Diagnosed intra-session window drift where applications remain open but their runtime titles shift, causing single-attribute matching to fail or misbind. Implemented two-pass resolution:
    1. *Pass 1 (Exact Match)*: Validates active `HWND`s and matches exact `Process Name` + `Window Title`.
    2. *Pass 2 (Process Fallback)*: Matches unallocated candidate windows by `Process Name` alone. Enforces mandatory non-empty title filtering, preventing generic matches from claiming system surfaces such as `Shell_TrayWnd`.
  - **Exclusive Window Allocation (`claimedHwnds`)**: Maintained an in-memory allocation registry during restoration passes. Once an active OS window handle is claimed by a profile record, it is marked unavailable, guaranteeing that multiple profile entries never fight for or move the same physical window.
  - **Boundary Clamping & Display Salvage**: When restoring profiles across dynamic monitor disconnects or resolution changes, `winst` clamps coordinates to the nearest visible monitor boundary rather than abandoning the window off-screen. If a target Virtual Desktop GUID was destroyed, the window safely falls back to the active workspace.
  - **UIPI Security Compliance**: Documents and enforces User Interface Privilege Isolation constraints. Standard unprivileged invocations manage Medium-Integrity applications; elevated administrator windows require running `winst` with administrative privileges.
- **Key Documentation**:
  * 🏛️ **[WinStasis Domain Context](https://github.com/amirf147/winstasis/blob/master/CONTEXT.md)**
  * 📋 **[Two-Pass Window Matching ADR 0009](https://github.com/amirf147/winstasis/blob/master/docs/adr/0009-two-pass-window-matching.md)**
  * 📋 **[Hybrid Window Matching ADR 0001](https://github.com/amirf147/winstasis/blob/master/docs/adr/0001-hybrid-window-matching.md)**

---

### 7. Active Production: Cross-Platform Native HUD Process Hardening & Strategy Pattern
- **Status (Active Production - Deployed & Verified)**: Refactored and hardened Caster's native Heads-Up Display process lifecycle (`castervoice/asynch/hud_support.py`), eliminating orphaned processes, process-launch race conditions, and unhandled socket errors. Encapsulated OS-specific process containment using the **Strategy Pattern** (`process_lifecycle.py`), implementing native Windows Job Objects (`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE`), Linux `prctl(PR_SET_PDEATHSIG)` process groups, and macOS session isolation. Built self-healing auto-recovery on `show_hud()`, graceful termination `stop_hud()`, port-release verification, clean `restart_hud()`, and asynchronous queuing in `HudPrintMessageHandler`. Added comprehensive voice commands in `caster_rule.py` and prepared a standalone upstream branch (`feat/hud-process-hardening`, commits `08d6aae3`, `06355d4e`) decoupled from the plugin system.
- **Key Documentation**:
  * 🏛️ **[Native HUD Process Lifecycle & Plugin Decoupling (017)](../caster_hud/017_native_hud_process_lifecycle_and_plugin_decoupling.md)** *(Active Production Architecture & Canonical Reference)*
  * 📋 **[Caster HUD Master Requirements & Specifications (005)](../caster_hud/005_caster_hud_requirements_and_specifications.md)**
  * 🧠 **[Repository Brain (Canonical SSOT)](../context/repository-brain.md)**
  * 📜 **[Status Update History](../../status-update-history.md)**

---

### 8. Active Production: Core Engine Microphone Listener Observer Pattern
- **Status (Active Production - Deployed & Verified)**: Implemented a first-class observer pattern in Caster core (`castervoice/lib/ctrl/mgr/engine_manager.py`, commit `698de89a`, branch `feat/engine-mic-listener`) for tracking microphone state transitions (`sleeping`, `listening`, `off`). Eliminates polling and monkey-patching across UI overlays, foot pedal hardware bridges, `taskbar_hud`, and `dynamic_cursor`. Synchronously and deterministically delivers state transitions to registered observers with isolated exception boundaries.
- **Key Documentation**:
  * 🏛️ **[Native HUD Process Lifecycle & Plugin Decoupling (017)](../caster_hud/017_native_hud_process_lifecycle_and_plugin_decoupling.md)**
  * 🧠 **[Repository Brain (Canonical SSOT)](../context/repository-brain.md)**

---

### 9. Active Production: Native Taskbar HUD Windhawk Mod & Standalone Plugin Catalog (Published)
- **Status (Active Production - Published & Deployed)**: Implemented, verified, and published the native C++ Windhawk modification (`caster-taskbar-hud.wh.cpp`, 1612 lines) in its dedicated standalone distribution repository at **[`amirf147/caster-taskbar-hud`](https://github.com/amirf147/caster-taskbar-hud)**, and launched the modular plugin distribution repository at **[`amirf147/caster-plugins`](https://github.com/amirf147/caster-plugins)**.
- **Core Architecture & Breakthroughs**:
  - **In-Process Shell XAML Injection**: Hooks `taskbar.dll` symbols (`CTaskBand::GetTaskbarHost`, `TaskbarHost::FrameHeight`, `TrayUI::StartTaskbar`) in `explorer.exe` to mount native WinRT XAML controls within `SystemTrayFrameGrid` across primary and secondary taskbars.
  - **Asynchronous Overlapped Named Pipe IPC**: Listens on `\\.\pipe\CasterTaskbarHud`, ingesting JSON telemetry asynchronously with `<0.5ms` deserialization marshaled to the UI thread via `WH_CALLWNDPROC`.
  - **Unified Single Command Strip Pivot**: Diagnosed horizontal button panel encroachment where multi-pill layouts clipped running application buttons in `TaskListButtonPanel`. Pivoted to a compact, unified command strip (~160px) displaying dynamic contextual telemetry strings (e.g., `Ready (VS Code)`, `Terminal | VS Code`).
  - **In-Situ Context Menu & Registry Persistence**: Hooked XAML `RightTapped` on the taskbar container to render a native Win32 popup menu (`TrackPopupMenuEx`), enabling live mode toggling (single strip, rotating carousel, multi-box) persisted to `HKCU\Software\Caster\TaskbarHud`.
  - **Standalone Plugin Catalog (`caster-plugins`)**: Decoupled external plugins from core Caster, establishing `amirf147/caster-plugins` as the independent distribution catalog with automated GitHub Actions CI safety checks and live telemetry showcase animations.
- **Key Documentation**:
  * 🌐 **[Caster Taskbar HUD Repository](https://github.com/amirf147/caster-taskbar-hud)** *(Dedicated Windhawk Mod Distribution)*
  * 📦 **[Caster Plugins Distribution Repository](https://github.com/amirf147/caster-plugins)** *(Independent Plugin Catalog)*
  * 🖥️ **[Taskbar HUD Windhawk Injection & Telemetry Explainer (012)](../caster_hud/012_taskbar_hud_windhawk_mod_and_caster_bridge_explainer.md)** *(Subsystem Architecture & Unified Strip Pivot)*
  * 📋 **[Caster HUD Master Requirements & Specifications (005)](../caster_hud/005_caster_hud_requirements_and_specifications.md)**
  * 📜 **[Status Update History](../../status-update-history.md)**

---

### 10. Active Production: Automated Rule Catalog & Decoupled ADCE Context Resolution
- **Status (Active Production - Deployed & Verified)**: Replaced static process lookup tables and fragile IDE terminal heuristics in `context_resolver.py` with an automated AST-based rule catalog, later expanded in `caster-plugins` (`plugins/common/context_resolver.py`) to prioritize live in-memory Caster runtime rules with AST fallback and two-phase `FuncContext` evaluation. Automatically scans user and core rule directories without initializing the speech engine or executing module code, synchronizing active rule resolution with `rules.toml`.
- **Key Documentation**:
  * 🏛️ **[Automated Rule Catalog & ADCE Context Resolution (016)](../caster_hud/016_automated_rule_catalog_and_adce_context_resolution.md)** *(Active Production Architecture & Canonical Reference)*
  * 🏛️ **[Foundational Plugin System & HUD Modularization (015)](../caster_hud/015_foundational_plugin_system_and_hud_modularization.md)**
  * 🧠 **[Repository Brain (Canonical SSOT)](../context/repository-brain.md)**
  * 📜 **[Status Update History](../../status-update-history.md)**

---

### 11. Active Production: Foundational Plugin Architecture, HUD Modularization, & User Content Separation
- **Status (Active Production - Deployed & Verified)**: Built and deployed the foundational Caster Plugin Architecture (`PluginBase`, `PluginManager`), replacing hardcoded startup hooks in `_caster.py` and eliminating pseudo-rules disguised as voice grammars. Established clean separation between upstream core interfaces (`castervoice/plugins/`) and user space (`caster_user_content/`). *(Note: `themed_hud` was subsequently retired in November 2026 per Section 5, leaving `taskbar_hud`, `adce`, `plugin_manager`, and `dynamic_cursor` as the active plugin stack.)*
- **Core Engineering Breakthroughs**:
  - **Elimination of Pseudo-Rules and Splicing Anti-Patterns**: Diagnosed the architectural limitation of Caster's legacy grammar loader (`ContentLoader`), which recognized only `get_rule`, `get_transformer`, and `get_hook`. Prior to this architecture, non-grammar integrations were forced into dummy `MappingRule` instances (`taskbar_hud_rule.py`) or hardcoded imports in `_caster.py`. The new `PluginManager` discovers, initializes, and starts all optional subsystems cleanly via standard lifecycle phases.
  - **PluginBase Lifecycle Contract**: Implemented `PluginBase` in `castervoice/lib/plugin.py` with deterministic `initialize(nexus, config)`, `start()`, and `stop()` phases. Pre-engine registration hooks print message handlers and microphone listeners; post-engine startup launches background threads, Named Pipe workers, and GUI processes.
  - **Failure Isolation & Non-Fatal Execution**: Hardened `PluginManager` against plugin initialization exceptions. If a third-party or optional plugin raises an unhandled error, `PluginManager` logs a traceback without interrupting Caster core startup or blocking speech recognition.
  - **Repository Boundary Enforcement**: Cleaned up `caster_user_content/util/` by removing redundant bridge drivers (`taskbar_hud_bridge.py`, `taskbar_hud_printer_handler.py`) and deleting `taskbar_hud_rule.py`. Standardized on direct bare module imports (`from adce import ...`) across user rules and tests, completely deleting transitional shims (`adce_bridge.py`).
  - **Automated Regression Testing**: Created `test_plugin_manager.py` (5 unit tests), `test_plugin_cli.py` (3 unit tests), and updated `test_taskbar_hud_decoupled.py` (4 unit tests) and `test_focus_transition_sequence.py`. All 58 tests across 11 modules passed in 3.56 seconds with zero failures and zero regressions.
- **Key Documentation**:
  * 🏛️ **[Foundational Plugin System & HUD Modularization (015)](../caster_hud/015_foundational_plugin_system_and_hud_modularization.md)** *(Active Production Architecture & Canonical Reference)*
  * 🏛️ **[Out-of-Process Desktop Observation & ADCE HUD Realization (014)](../caster_hud/014_out_of_process_desktop_observation_and_adce_hud_realization.md)**
  * 📋 **[Caster HUD Master Requirements & Specifications (005)](../caster_hud/005_caster_hud_requirements_and_specifications.md)**
  * 🧠 **[Repository Brain (Canonical SSOT)](../context/repository-brain.md)**
  * 📜 **[Status Update History](../../status-update-history.md)**

---

### 12. Active Production: WinVDA Zero-Cached-State Virtual Desktop Engine (Published & Caster Production Migration)
- **Status (Active Production - Deployed & Published)**: Following the adversarial audit and 5 failure modes in legacy `pyvda`, designed, built, validated, and published **[WinVDA](https://github.com/amirf147/winvda)** (Apache-2.0) as an independent clean-room library. Deployed `winvda` across Caster production (`custom-setup` branch, commit `85feab8e`), completely replacing `pyvda` across all virtual desktop switching and window pinning workflows, and powering named workspace navigation in Section 3.
- **Core Engineering Breakthroughs**:
  - **Zero-Cached-State COM Invocation**: Eliminated long-lived remote interface proxies. Every operation acquires fresh pointers directly from `explorer.exe` ALPC endpoints, executes via direct `ctypes` vtable offsets, and safely releases pointers inside `finally` blocks, guaranteeing immunity to Explorer crashes.
  - **Apartment Threading Resilience**: Joins MTA (`COINIT_MULTITHREADED`), detects `RPC_E_CHANGED_MODE` (`0x80010106`) if the caller thread is already initialized in STA, executes safely without crashing, and preserves caller apartment state on exit.
  - **Task View Parity Application Pinning**: Normalizes application identities by stripping synthetic `~Wh~w<HEX_HWND>` sub-AUMIDs, registers canonical base package identities via `PinAppID`, and iterates active views to pin sibling windows (`PinView`).
  - **Dual-Mode Automation & Diagnostic CLI**: Extended `python -m winvda` with `pin-window`, `unpin-window`, `pin-app`, and `unpin-app` supporting explicit `--hwnd` for scripts, `--delay` for interactive terminal use, and active foreground window capture for background hotkey daemons.
  - **Cross-Framework Validation**: Empirically verified across heterogeneous application archetypes: Gecko (Waterfox profile-hash AUMIDs), Chromium/Electron (Antigravity IDE), and XAML Islands (Windows Terminal).
  - **HUD Voice Integration**: Bound `([toggle] pin | unpin) window [all work [spaces]]` and `([toggle] pin | unpin) app [all work [spaces]]` in `window_mgmt_rule.py` with immediate visual feedback via `printer.out`.
- **Key Documentation**:
  * 🌐 **[WinVDA Public Repository](https://github.com/amirf147/winvda)** *(Independent Clean-Room Engine)*
  * 🪟 **[WinVDA Realization & Caster Migration (006)](../pyvda/006_winvda_clean_room_engine_realization_and_caster_migration.md)** *(Production Milestone)*
  * 🪟 **[PyVDA Multi-Window & XAML Island Pinning Architecture (003)](../pyvda/003_pyvda_multi_window_xaml_island_pinning_architecture.md)**
  * 🪟 **[Adversarial Audit & Resilient Client Design (004)](../pyvda/004_adversarial_audit_and_hardened_com_architecture.md)**
  * 🪟 **[Task View Pinning Internals & Shell Reverse Engineering (005)](../pyvda/005_task_view_pinning_internals_and_shell_reverse_engineering.md)**
  * 🎙️ **[Virtual Desktop Pinning Architecture, Phonetic Misrecognition & Grammar Ergonomics](../features/virtual_desktop_pinning_and_grammar_ergonomics.md)**
  * 🧠 **[Repository Brain (Canonical SSOT)](../context/repository-brain.md)**
  * 📜 **[Status Update History](../../status-update-history.md)**

---

### 13. Active Production: Upstream VirtualDesktopAccessor COM Hardening, RAII Architecture, & Multi-Window Pinning Engine
- **Status (Active Production - Upstream PR #115 & Branch `fix/xaml-island-multi-window-pinning`)**: Diagnosed and resolved two chronic architectural limitations in `Ciantic/VirtualDesktopAccessor` (`src/comobjects.rs`, `src/interfaces.rs`), the native C-ABI DLL underpinning virtual desktop switching and window pinning across Caster, AutoHotkey, and Windows automation utilities: (1) an unmanaged COM task memory leak in `GetAppUserModelId`, and (2) multi-window application pinning disparity in modern Windows Shell environments.
- **Core Engineering Breakthroughs**:
  - **COM Task Memory Leak Diagnosis & RAII Architecture (PR #115)**: Uncovered unmanaged heap leakage in `IApplicationView::GetAppUserModelId`. The Windows Shell allocates UTF-16 AUMID buffers on the process COM task heap via `CoTaskMemAlloc`. In the upstream library, `get_iapplication_id_for_view` discarded the returned pointer without calling `CoTaskMemFree`, leaking unmanaged memory on every pinning query or modification (`is_pinned_app`, `pin_app`, `unpin_app`). Following architectural alignment with upstream repository owner Jari Pennanen (`Ciantic`), refactored raw pointer aliasing into an idiomatic Rust RAII wrapper: `#[repr(transparent)] struct APPIDPWSTR(pub PWSTR)` with `impl Drop` calling `CoTaskMemFree`. Transferring `APPIDPWSTR` by value across the COM vtable boundary guarantees zero-touch calling site preservation with deterministic cleanup on return and error unwinding.
  - **Multi-Window XAML Island Application Pinning (`fix/xaml-island-multi-window-pinning`)**: Modern packaged applications and WinUI 3 / XAML Island architectures (such as Windows Terminal and tabbed Windows Notepad) generate synthetic sub-AUMIDs suffixed with `~Wh~w<HEX_HWND>`. Naive `pin_app` calls passed these transient sub-AUMIDs directly to `IVirtualDesktopPinnedApps::PinAppID`, pinning only the single active window instance while leaving sibling windows unpinned on other desktops. Resolved by extracting the canonical base package identifier (`split_once("~Wh~")`), registering the base package in the registry, and iterating active shell views to synchronize sibling instances via `IVirtualDesktopPinnedApps::PinView` (achieving 100% parity with native Windows Task View).
  - **FFI Signature Hardening**: Corrected a critical COM FFI signature bug in `IApplicationViewCollection::get_views` and related methods in `src/interfaces.rs` (`*mut IObjectArray` -> `*mut Option<IObjectArray>`), preventing invalid pointer initialization and potential access violations during shell enumeration.
  - **Dynamic Transition Reconciliation (`SyncPinnedApps`)**: Added `sync_pinned_apps()` (exported via C-ABI and Rust wrapper `desktop::sync_pinned_apps`), which dynamically reconciles newly opened or desynchronized sibling windows across virtual desktop switches.
  - **Automated Interactive & Headless Verification Suite**: Authored `tests/test_pinning_suite.py` to empirically validate the distinction between `PinWindow` (individual window isolation) and `PinApp` (application package propagation), testing multi-window propagation, dynamic desktop-switch reconciliation, and clean workspace teardown across live Windows Terminal and Notepad instances.
- **Key Documentation**:
  * 🪟 **[Upstream VirtualDesktopAccessor PR #115](https://github.com/Ciantic/VirtualDesktopAccessor/pull/115)**
  * 🪟 **[VirtualDesktopAccessor COM Heap Hardening & RAII Architecture (008)](../pyvda/008_virtual_desktop_accessor_com_heap_hardening_and_raii_breakdown.md)** *(Active PR #115 & Multi-Window Breakdown)*
  * 🪟 **[WinVDA Engine Realization & Caster Migration (006)](../pyvda/006_winvda_clean_room_engine_realization_and_caster_migration.md)**
  * 🪟 **[Task View Pinning Internals & Shell Reverse Engineering (005)](../pyvda/005_task_view_pinning_internals_and_shell_reverse_engineering.md)**
  * 🪟 **[Adversarial Audit & Hardened COM Architecture (004)](../pyvda/004_adversarial_audit_and_hardened_com_architecture.md)**
  * 🧠 **[Repository Brain (Canonical SSOT)](../context/repository-brain.md)**

---

### 14. Active Production: Out-of-Process Desktop Context Observation & ADCE Sub-Window Context Authority
- **Status (Active Production - Deployed, Operational, & Expanded in November 2026)**: The out-of-process .NET 10 Active Desktop Context Engine (ADCE) remains the active production authority for sub-window desktop context across Caster. An exploratory Phase 0 concept for an embedded pure-Python UIA backend (October 2026, archived in [Status Update History](../../status-update-history.md)) was not implemented; instead, ADCE was retained and expanded in November 2026 with native virtual desktop awareness (`2470fa0`), Notepad editor buffer extraction, leaf-level web document perception (`e152141`), and optional retention pruning control (`c5500ad`).
- **Core Architecture & Breakthroughs**:
  - **Elimination of In-Process Win32 Window Hooks in Caster Core**: Removed duplicate `window_tracker.py` hooks from Caster core so speech recognition loops incur zero foreground scraping overhead.
  - **Out-of-Process ADCE Authority**: Streams HWND, window titles, process names, active files, virtual desktop context, and sub-window semantic zones asynchronously over Server-Sent Events (`http://127.0.0.1:8424/sse`) into `caster_user_content/plugins/adce/` and `plugins/common/desktop_context.py`.
  - **Production Consumers Across the Stack**: Powers `powershell_context.py` integrated terminal gating (`is_ide_terminal_focused()`), Windows 11 Taskbar HUD (`taskbar_hud`), hardware cursor semantic badges (`dynamic_cursor`), and ADCE-first IDE file capture (`IdeFileExtractor`) in the Unified Resource Registry.
  - **Authoritative Configuration Filtering**: Validates matching rules against `_enabled_ordered` and `rules.toml`, preventing disabled companion rules from appearing active in HUD telemetry.
- **Key Documentation**:
  * 🚀 **[Active Desktop Context Engine Repository](https://github.com/amirf147/active-desktop-context-engine)**
  * 🏛️ **[Out-of-Process Desktop Observation & ADCE HUD Realization (014)](../caster_hud/014_out_of_process_desktop_observation_and_adce_hud_realization.md)** *(Active Production Architecture)*
  * 📖 **[ADCE Dynamic IDE Terminal Context Guide](../features/adce_dynamic_terminal_context_guide.md)**
  * 🖥️ **[Taskbar HUD Windhawk Injection & Telemetry Explainer (012)](../caster_hud/012_taskbar_hud_windhawk_mod_and_caster_bridge_explainer.md)**
  * 🏛️ **[Multi-Process Topology, ADCE Gating, & Unified Telemetry ADR (013)](../caster_hud/013_multiprocess_topology_adce_gating_and_unified_telemetry_architecture.md)**
  * 📜 **[Caster HUD Continuous Lessons Learned Timeline (007)](../caster_hud/007_caster_hud_lessons_learned_timeline.md)** *(Milestone 17)*

---

### 15. Sub-Millisecond Native Win32 App Switcher Refactor (Active Production v3.1)
- **Active Production Status**: Running the **v3.1 production architecture** in [`caster_user_content/util/app_switcher.py`](../../caster_user_content/util/app_switcher.py), updated in December 2026 to match standalone Antigravity windows by executable name (`3cfe927`) and read application alias projections directly from `resource_registry` (`eed94a6`).
- **Core Engineering Breakthroughs**:
  - **4-Tier Progressive Focus Escalation**: Fast path operates on direct Win32 APIs (Tier 1 `SetForegroundWindow` in 0–10ms), escalating upon `ForegroundLockTimeout` to guarded `_alt_key_bypass()` (Tier 2 in 80–120ms), dual-thread input queue synchronization via `_attached_threads()` (Tier 3 in 120–200ms), and finally Tier 4 taskbar hotkeys (50–150ms).
  - **Tier 4 Taskbar Shell Hotkey Traversal**: Pure read-only inspection of Windows 11 XAML Island taskbar buttons (`TaskListButton` in `Shell_TrayWnd`) and Windows 10 Toolbars (`MSTaskListWClass`) resolves the target application's 1-based slot index `K`, dispatching native shell hotkeys `Win+<K % 10>` or `Win+T` traversal directly through `explorer.exe`.
  - **UIPI Security Boundaries & HUD Airlock Pattern**: Codified the strict security boundary where elevated windows (High Integrity Level / Administrator) block programmatic focus and cause the Windows raw input thread to silently discard synthetic keystrokes from unprivileged callers. Demonstrated that a physical click on the Medium-Integrity taskbar acts as an integrity airlock, resetting foreground ownership and enabling instant Tier 1 switching in 25ms.
  - **Retirement of Legacy UIA Mouse Clicks**: Formally deprecated and retired invasive taskbar UIA mouse-click fallbacks in favor of deterministic shell hotkey delegation.
  - **Guarded Keystate Context Managers**: Eliminated sticky modifier keys and thread deadlocks using `_alt_key_bypass()` (with guaranteed nested `finally` release of `VK_NONE` 0xFF and `VK_MENU` 0x12) and `_attached_threads(target_hwnd)` for deterministic `AttachThreadInput` queue pairing and detachment.
  - **Encapsulated Persistence**: Refactored alias dictionary mutations and JSON serialization into a clean, thread-safe `AliasRegistry` class.
  - **Micro-Polling Verification**: Replaced coarse sleep intervals with non-blocking 10ms micro-polling loops in `verify_focus(target_hwnd)`.
- **Key Documentation**:
  - 🏗️ **[App Switcher Architectural Blueprint (v3.1)](../architecture/app_switcher_architectural_blueprint.md)**
  - 📜 **[App Switcher Evolution Timeline (2-Year Retrospective)](app_switcher_timeline.md)**
  - 📖 **[App Switcher Feature Guide](../features/app_switcher.md)**
  - 🛠️ **[App Switcher Findings & UIPI Post-Mortem](../troubleshooting/app_switcher_findings.md)**

---

### 16. Wayfinder Session: App Switching & UIA Threading Investigation
- **Condensed Summary**: Investigated perceived freezes in `app_switcher.py` and UIA/COM threading performance across speech stacks. Discovered through empirical telemetry (`ca5dc70`) that apparent hangs were caused by Windows PowerShell QuickEdit mode pausing standard output (`stdout`) during console logging.
- **Key Docs & Code**:
  - Feature Guide: **[App Switcher Documentation](../features/app_switcher.md)**
  - Session Index: **[Wayfinder UIA & Threading Directory](../wayfinder-uia-threading/map.md)**
  - Rule & Utility Code: **[window_switching.py](../../caster_user_content/rules/global/window_switching.py)** & **[app_switcher.py](../../caster_user_content/util/app_switcher.py)**

---

### 17. Historical Status & Archived Investigations
- Archive of past status updates with deep dives into the October 2026 In-Process UIA Phase 0 exploration, Dynamic Sub-Window Grammar Activation, LexiconCode PR #881 investigation, the Dragonfly BPC Fork Kaldi race condition fixes, and UIA threading synthesis:
  👉 **[Status Update History](../../status-update-history.md)**

---

### 18. Git Evolution & Subsystem Timelines
For complete historical retrospectives spanning our 27-month, 969-commit repository evolution:
- 📜 **[App Switcher Evolution Timeline](app_switcher_timeline.md)**: 2-year journey across 6 eras of window switching.
- 📜 **[Caster Printer & HUD Timeline](caster_printer_hud_timeline.md)**: Evolution of status messaging and async HUD overlays.
- 📜 **[Repository Master Timeline](repository_timeline.md)**: Comprehensive 4-era narrative covering 27 months of hands-free Voice OS engineering.
- 🌐 **[Interactive Timeline Visualizer](timeline.html)**: Interactive web timeline application.
