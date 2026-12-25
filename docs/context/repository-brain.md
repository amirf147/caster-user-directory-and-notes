---
Status: Active
Last verified: 2026-12-22
Canonical/Related code: caster_user_content/
Supersedes: docs/wayfinder-uia-threading/codex-context-extract.md, docs/legacy_notes/*
---

[ 🏠 Docs Home ](../README.md) › [ 📁 Context ](../README.md#context) › **Repository Brain**

---

# Repository Brain: Empirical Baseline & Working Constraints

**Purpose:** This document captures the current working understanding, empirically observed behaviors, verified architectural constraints, and operational boundaries of the repository as of **December 2026**. It serves as an orienting baseline for both human developers and AI agents.

**Epistemic Posture & Falsifiability:**
- **Empirical Baseline, Not Immutable Dogma:** Findings recorded here reflect concrete telemetry and code state at the time of verification. They should guide decisions, but they remain open to falsification whenever new runtime behavior, OS updates, or empirical benchmarks contradict them.
- **Verify Before Concluding:** Future models and contributors should not treat past notes as unquestionable dogma. When an anomaly arises, verify against active code and live OS telemetry rather than assuming past conclusions are permanently infallible.

## 1. Truth Hierarchy

When resolving conflicting information within this repository, adhere to the following order of precedence:

1. **Source Code & Live Empirical Tests** (Highest priority: physical reality always trumps documentation)
2. **Current Baseline & Active Architecture Specs** (This document & living subsystem blueprints)
3. **Canonical Feature Guides & Runbooks**
4. **Research Tickets & Exploratory Logs**
5. **Archived / Incubator Notes** (Lowest priority: e.g., superseded Wayfinder tickets or incubation drafts)

## 2. Mission and Runtime Boundaries

**Mission:** Maintain a reliable, deterministic, Windows-only personal Caster/Dragonfly configuration for voice-driven productivity, paired with low-latency desktop context awareness and live resource management.

**Runtime Boundaries:**
- The active, loadable Caster rules live strictly in `caster_user_content/rules/`.
- Personal voice targets (directories, files, websites, application aliases, commands, projects, and insertable text snippets) live in the untracked `data/resources.toml` store managed by `caster_user_content/resources/`. Remaining machine-local overrides (such as `EDITOR_CLI`, `ADCE_DIRECTORY`, `WINDOW_ALIASES`, and `WORKSPACE_PRONUNCIATION_OVERRIDES`) live in untracked `caster_user_content/environment_variables.py`.
- Official Caster infrastructure, external service bridges, and visual interfaces reside in Caster core (`castervoice/plugins/`, `castervoice/lib/`) or installed external plugins (`caster_user_content/plugins/` synced from `amirf147/caster-plugins`).
- Never place background daemons, Named Pipe bridges, or SSE stream listeners in `caster_user_content/rules/` disguised as Dragonfly `MappingRule` pseudo-rules. All integrations must implement `PluginBase` and be registered in `settings.toml [plugins]`.
- Never commit secrets or absolute file paths; keep `settings/`, `data/`, and `environment_variables.py` untracked.
- Experimental tools or test scripts must not interfere with the deterministic voice execution path.

## 3. Subsystem & Component Map

### A. Active Voice Productivity Stack (Daily Personal Use)

| Feature / Component | Code Location | Canonical Documentation | Status / Role |
| :--- | :--- | :--- | :--- |
| **Unified Live TOML Resource Registry** | [`caster_user_content/resources/`](../../caster_user_content/resources/), [`resource_management.py`](../../caster_user_content/rules/global/resource_management.py) | [`docs/features/resource_registry.md`](../features/resource_registry.md) | Active / Production (`data/resources.toml`, 13 live `DictListRef` projections, 6 capture extractors, PySide2 UI, 17 tests) |
| **CLI Editor Launcher & AST Variable Tracker** | [`editor_launcher.py`](../../caster_user_content/util/editor_launcher.py), [`variable_tracker.py`](../../caster_user_content/util/variable_tracker.py), [`editor_commands.py`](../../caster_user_content/rules/global/editor_commands.py) | [`docs/future_ideas/003`](../future_ideas/003_variable_changer_teardown_and_reliable_editor_navigation_architecture.md) | Active / Production (Console-free `--goto` subprocess spawning + mtime-checked `ast` tracking) |
| **Named Virtual Desktop Navigation** | [`workspace_names.py`](../../caster_user_content/rules/global/workspace_names.py) | [`docs/history/technical_journey.md`](../history/technical_journey.md#3-active-production-named-virtual-desktop-navigation-via-winvda) | Active / Production (Live `DictListRef` synced every 5s via `winvda.get_desktops()`) |
| **Plugin Infrastructure** | [`castervoice/lib/plugin.py`](https://github.com/dictation-toolbox/Caster), [`castervoice/lib/ctrl/mgr/plugin_manager.py`](https://github.com/dictation-toolbox/Caster) | [`docs/caster_hud/015`](../caster_hud/015_foundational_plugin_system_and_hud_modularization.md) | Active / Production (`PluginBase`, `PluginManager`, Failure Isolation) |
| **Global Rules** | [`caster_user_content/rules/global/`](../../caster_user_content/rules/global/) | - | Active / Production |
| **App-Specific Rules** | [`caster_user_content/rules/apps/`](../../caster_user_content/rules/apps/) | - | Evolving / Active |
| **App Switcher & Window Focus** | [`caster_user_content/util/app_switcher.py`](../../caster_user_content/util/app_switcher.py) | [`docs/features/app_switcher.md`](../features/app_switcher.md) | Active / Production v3.1 (Sub-millisecond Win32, Tier 4 Shell Hotkey Fail-Safe, Antigravity exe matching, `resource_registry` integration) |
| **Virtual Desktop Management & Pinning** | `castervoice/lib/windows_virtual_desktops.py` & `window_mgmt_rule.py` | [`docs/pyvda/006`](../pyvda/006_winvda_clean_room_engine_realization_and_caster_migration.md), [`docs/features`](../features/virtual_desktop_pinning_and_grammar_ergonomics.md) | Active / Production (Migrated to **WinVDA**) |
| **Visual Feedback & Plugin Runtime** | `caster_user_content/plugins/` (`taskbar_hud`, `dynamic_cursor`, `plugin_manager`, `adce`, `common`) & `castervoice/plugins/standard_hud/` | [`docs/caster_hud/012`](../caster_hud/012_taskbar_hud_windhawk_mod_and_caster_bridge_explainer.md), [`docs/caster_hud/015`](../caster_hud/015_foundational_plugin_system_and_hud_modularization.md), [`docs/caster_hud/016`](../caster_hud/016_automated_rule_catalog_and_adce_context_resolution.md) | Active / Production (`themed_hud` retired Nov 2026; shared `DesktopContextProvider` & `NamedPipeTransport` in `plugins/common/`) |
| **Native HUD Process Lifecycle** | `castervoice/asynch/hud_support.py`, `castervoice/asynch/process_lifecycle.py` | [`docs/caster_hud/017`](../caster_hud/017_native_hud_process_lifecycle_and_plugin_decoupling.md) | Active / Production (`ProcessStrategy`, Win32 Job Objects, Auto-Recovery) |
| **Engine Mic Observer Pattern** | `castervoice/lib/ctrl/mgr/engine_manager.py` | [`docs/caster_hud/017`](../caster_hud/017_native_hud_process_lifecycle_and_plugin_decoupling.md) | Active / Production (`register_mic_mode_listener` observer callbacks) |
| **Foot Pedal Integration** | [`caster_user_content/plugins/foot_pedal_ipc.py`](../../caster_user_content/plugins/foot_pedal_ipc.py) | [`docs/features/foot_pedal.md`](../features/foot_pedal.md) | Active / Production (`PluginBase` XML-RPC IPC bridge) |

### B. External Subsystem Integrations

| Subsystem | Integration Point in Caster | External Authority / Repository | Status / Relationship |
| :--- | :--- | :--- | :--- |
| **Active Desktop Context Engine (ADCE)** | `caster_user_content/plugins/adce/` (`AdcePlugin`, SSE client on port 8424), `plugins/common/desktop_context.py`, `powershell_context.py`, `IdeFileExtractor` | [`amirf147/active-desktop-context-engine`](https://github.com/amirf147/active-desktop-context-engine) | Active Production External Authority for Window Focus, Virtual Desktops, Web/Notepad Extraction, & Sub-Window Zones |
| **Dynamic Cursor (`dynamic-cursor`)** | `caster_user_content/plugins/dynamic_cursor/` (`DynamicCursorPlugin`, Named Pipe `\\.\pipe\dynamic_cursor`) | [`amirf147/dynamic-cursor`](https://github.com/amirf147/dynamic-cursor) | Active Production Native C++20 Hardware Cursor Compositor (mic tints & ADCE semantic focus badges) |
| **WinStasis (`winst`)** | External CLI invocation / profiles in `%LOCALAPPDATA%\WinStasis\` | [`amirf147/winstasis`](https://github.com/amirf147/winstasis) ([`CONTEXT.md`](https://github.com/amirf147/winstasis/blob/master/CONTEXT.md), ADRs [0001](https://github.com/amirf147/winstasis/blob/master/docs/adr/0001-hybrid-window-matching.md), [0009](https://github.com/amirf147/winstasis/blob/master/docs/adr/0009-two-pass-window-matching.md)) | Active Production Companion Tool (Omniscient Window State Snapshot, Two-Pass Hybrid Matching, Virtual Desktop Tracking) |
| **Taskbar HUD Windhawk Mod** | `caster_user_content/plugins/taskbar_hud/` (`TaskbarHudPlugin`, Named Pipe `\\.\pipe\CasterTaskbarHud`) | [`amirf147/caster-taskbar-hud`](https://github.com/amirf147/caster-taskbar-hud) (`caster-taskbar-hud.wh.cpp`) | Published Native Taskbar XAML In-Process Shell Mod |
| **Modular Plugin Distribution** | `caster_user_content/plugins/` | [`amirf147/caster-plugins`](https://github.com/amirf147/caster-plugins) | Standalone Plugin Distribution Catalog (`taskbar_hud`, `adce`, `plugin_manager`, `dynamic_cursor`, `common`; `themed_hud` retired Nov 2026) |
| **WinVDA Engine** | `winvda` package import in Caster Virtual Desktops & `workspace_names.py` | [`amirf147/winvda`](https://github.com/amirf147/winvda) | Upstream Clean-Room Engine |
| **VirtualDesktopAccessor Hardening & Pinning Engine** | Underlying C-ABI DLL for Windows Virtual Desktop automation | [`Ciantic/VirtualDesktopAccessor`](https://github.com/Ciantic/VirtualDesktopAccessor) (PR [#115](https://github.com/Ciantic/VirtualDesktopAccessor/pull/115) & `fix/xaml-island-multi-window-pinning`) | Upstream COM Hardening & Modern Pinning Engine (`APPIDPWSTR` RAII wrapper, sub-AUMID normalization, Task View parity, `SyncPinnedApps`) |

### C. Evaluated Experiments & In-Flight Research

| Feature / Exploration | Code Location | Documentation | Status / Note |
| :--- | :--- | :--- | :--- |
| **In-Process UIA Accessibility Backend (Oct 2026 Exploration)** | None implemented (upstream Dragonfly PR #407 closed unmerged) | [`status-update-history.md`](../../status-update-history.md) | Archived Phase 0 design exploration (not built out; ADCE remained active production sub-window context authority) |
| **LexiconCode Window Switching** | [`caster_user_content/rules/global/window_switching.py`](../../caster_user_content/rules/global/window_switching.py) | [`docs/features/lexicon_code_window_switching_functionality.md`](../features/lexicon_code_window_switching_functionality.md) | Evaluated / Alternative switcher experiment |
| **Numeric CCR Integration** | `castervoice/rules/core/numbers_rules/numeric.py` | [`docs/features/number-series-ccr-analysis.md`](../features/number-series-ccr-analysis.md) | Custom Setup Fork / Upstream PR evaluation |
| **ADCE Python PoC & Spikes** | `attic/adce_spikes/` | [`docs/accessibility_mcp/CONTEXT.md`](../accessibility_mcp/CONTEXT.md) | Archived incubation research |

## 4. Current Empirical Baseline & Architectural Facts

### A. Window Management & App Switching (Production v3.1)
- Production window switching is actively performed by [`app_switcher.py`](../../caster_user_content/util/app_switcher.py) using the **v3.1 progressive 4-tier focus architecture** ([Blueprint v3.1](../architecture/app_switcher_architectural_blueprint.md), [Evolution Timeline](../history/app_switcher_timeline.md)):
  1. **Tier 1 (Direct Win32)**: Sub-millisecond hot path (0-10ms) executing `SetForegroundWindow` and `BringWindowToTop`.
  2. **Tier 2 (Alt-Key Bypass)**: Overcomes `ForegroundLockTimeout` via the guarded `_alt_key_bypass()` context manager with `VK_NONE` (`0xFF`) dummy key injection (80-120ms).
  3. **Tier 3 (Thread Attachment)**: Synchronizes calling and foreground input queues via `_attached_threads()` with shell `SwitchToThisWindow` (120-200ms).
  4. **Tier 4 (Taskbar Shell Hotkey Navigation)**: Resolves the target application's slot index via read-only Windows 11 XAML Island discovery (`TaskListButton` in `Shell_TrayWnd`) and delegates window activation to `explorer.exe` via `Win+<N>` or `Win+T` traversal, completely replacing obsolete Windows 10 UIA mouse clicks.
- December 2026 updates added executable-name matching for standalone Antigravity windows (`3cfe927`) and live application alias projection lookups from `resource_registry` (`eed94a6`).
- **UIPI Security Boundaries & Elevation Delineation**:
  - When an elevated process (High Integrity Level / Administrator, such as Windhawk, Task Manager, or elevated terminals) holds foreground focus, Windows User Interface Privilege Isolation (UIPI) blocks unprivileged processes (Caster, Medium Integrity) from calling `SetForegroundWindow` (Error 5) or `AttachThreadInput` (Error 5).
  - Windows UIPI silently drops all synthetic keyboard events (`keybd_event`, `SendInput`) emitted while an elevated window has focus. Under pure Medium Integrity execution without user interaction, Tiers 1 through 4 are dropped by the OS kernel.
  - A physical hardware mouse click on a Medium-Integrity surface (such as the Windows Taskbar `Shell_TrayWnd`) acts as an "integrity airlock", releasing the elevated foreground lock so subsequent voice commands succeed immediately on Tier 1 in 25ms.
  - Hands-free voice operation against elevated windows without physical mouse intervention requires running the speech recognition host elevated (Run as Administrator) or compiling with `uiAccess="true"` in a signed application manifest installed in `Program Files`.
  - Detailed telemetry and post-mortems are maintained in [`docs/troubleshooting/app_switcher_findings.md`](../troubleshooting/app_switcher_findings.md) and [`docs/architecture/app_switcher_focus_analysis.md`](../architecture/app_switcher_focus_analysis.md).
- Alias persistence is encapsulated within the `AliasRegistry` class managing `caster_user_content/window_aliases.json`.
- Focus confirmation uses a 10ms micro-polling loop (`verify_focus`), eliminating coarse static sleep delays.
- Observed hard freezes during past testing were traced to Windows PowerShell QuickEdit mode pausing console `stdout` when Caster logged messages.
- A Python COM deadlock hypothesis was disproven by empirical logs; avoid re-attributing console pauses to COM deadlocks.
- `win32gui.GetForegroundWindow()` is the preferred lightweight way to read the active HWND. Avoid heavy UIA active-window traversal when only the HWND is needed.
- Browser tabs are not top-level windows; tab switching is handled via hotkey cycling (`Ctrl+Tab`, `Ctrl+PgDn`).

### B. Virtual Desktop Subsystem (WinVDA, Named Workspaces, & Upstream Hardening)
- Windows Virtual Desktop tracking and application pinning run on the clean-room native engine **[WinVDA](https://github.com/amirf147/winvda)** ([`docs/pyvda/006`](../pyvda/006_winvda_clean_room_engine_realization_and_caster_migration.md)), resolving upstream PyVDA COM proxy invalidation and multi-window Sub-AUMID blind spots.
- Caster provides pinning voice grammars `([toggle] pin | unpin) window [all work [spaces]]` and `([toggle] pin | unpin) app [all work [spaces]]` in `window_mgmt_rule.py`, plus named workspace navigation (`go/send/move work [space] <workspace>`) in [`workspace_names.py`](../../caster_user_content/rules/global/workspace_names.py) via a 5-second background `WorkspaceSyncManager` updating a live `DictListRef`.
- **Upstream VirtualDesktopAccessor Hardening & RAII Architecture**:
  - Diagnosed unmanaged COM heap leakage in `IApplicationView::GetAppUserModelId` within `Ciantic/VirtualDesktopAccessor` (PR [#115](https://github.com/Ciantic/VirtualDesktopAccessor/pull/115), [`docs/pyvda/008`](../pyvda/008_virtual_desktop_accessor_com_heap_hardening_and_raii_breakdown.md)).
  - Refactored raw pointer aliasing into an idiomatic Rust RAII wrapper: `#[repr(transparent)] struct APPIDPWSTR(pub PWSTR)` with `impl Drop` calling `CoTaskMemFree`. Consuming `APPIDPWSTR` by value across the COM vtable guarantees zero-touch calling site preservation with deterministic cleanup on return and error unwinding.
  - Resolved modern multi-window XAML Island pinning disparity (branch `fix/xaml-island-multi-window-pinning`) by correcting `IApplicationViewCollection::get_views` FFI signatures, normalizing synthetic sub-AUMIDs (`split_once("~Wh~")`), synchronizing sibling views via `pin_view` for Task View parity, implementing dynamic desktop switch reconciliation (`SyncPinnedApps`), and validating with `tests/test_pinning_suite.py`.

### C. Unified Live TOML Resource Registry & CLI Editor Tooling (Active Production)
- **Resource Registry (`caster_user_content/resources/`)**: Consolidates paths, files, websites, application aliases, shell commands, projects, and insertable snippets into untracked `data/resources.toml` via `ResourceStore` (atomic `tomlkit` writes) and `ResourceRegistry` (13 named projections, per-rule `DictListRef` subscriptions, `st_mtime_ns` polling). See [`docs/features/resource_registry.md`](../features/resource_registry.md).
- **Foreground Context Capture (`capture/`)**: Six ordered `ContextExtractor` strategies (selected text, active app, lazy COM File Explorer with Windows 11 `ShellTabWindowClass`, clipboard-preserving browser URLs, 3-tier PowerShell/Windows Terminal `$PROFILE` hook + Win32 PEB + clipboard fallback, and ADCE-first IDE files) feed isolated out-of-process PySide2 Quick-Add and Manager dialogs (`gui/runner_bridge.py`).
- **Kaldi Compatibility & CCR Constraints**: `_install_kaldi_update_list_compat()` in `registry.py` patches `KaldiCompiler.update_list` so rules combining `IntegerRef` with `DictListRef` recompile against `kaldi_rule.parent_grammar`. `WindowSwitchingCCRRule` (`CCRType.GLOBAL`) intentionally stays on `Choice` backed by `resource_registry` so merged CCR grammars never share one mutable `DictList`.
- **CLI Editor Launcher & AST Variable Tracker (`editor_launcher.py`, `variable_tracker.py`)**: Replaces `Win+R` keystrokes and `.var_positions.json` with console-free `--goto` subprocess spawning (`CREATE_NO_WINDOW`, `AllowSetForegroundWindow(ASFW_ANY)`) and `st_mtime`-checked Python `ast` symbol lookup with a regex fallback on `SyntaxError`.

### D. Active Desktop Context Engine (ADCE) Production Authority
- Active engine architecture, .NET 10 background daemons, SQLite persistence, and MCP server streaming reside in [`amirf147/active-desktop-context-engine`](https://github.com/amirf147/active-desktop-context-engine).
- ADCE remains the active production desktop and sub-window context authority on port 8424 (SSE). November 2026 commits added native virtual desktop awareness (`2470fa0`), Notepad editor buffer extraction, leaf-level web document perception (`e152141`), and optional snapshot retention pruning control (`c5500ad`).
- In Caster, `caster_user_content/plugins/adce/` streams ADCE events into `plugins/common/desktop_context.py`, driving `powershell_context.py` integrated terminal gating, `taskbar_hud`, `dynamic_cursor`, and `IdeFileExtractor`.
- Incubation research tickets (`001`–`018` in [`docs/accessibility_mcp/`](../accessibility_mcp/CONTEXT.md)) are preserved in Caster as historical research references.

### E. Visual Feedback, Plugin Runtime Consolidation, & Core HUD Lifecycle
- Active plugin configuration in `settings/settings.toml [plugins]` runs `taskbar_hud`, `adce`, `plugin_manager`, and `dynamic_cursor`, with `[hud] enabled = false`. The standalone PySide2 `themed_hud` plugin was retired in November 2026 (`caster-plugins` `43175f8`) to eliminate core `hud_support` monkey-patching and dual TCP IPC overhead.
- **Shared Plugin Runtime (`caster_user_content/plugins/common/`)**: Consolidates `DesktopContextProvider` (single Win32 foreground hook, 40 ms debouncer, ADCE SSE ingestion retaining active window state across disconnects, immutable `ContextSnapshot`, canonical `SemanticZone`), `NamedPipeTransport` (64-bit ctypes declarations, drop-oldest queue, state replay on connect), and two-phase `context_resolver.py` (in-memory Caster rule inspection with AST fallback and Windows Shell overlay exclusions).
- **Taskbar HUD (`taskbar_hud`)**: Projects speech telemetry, active rules, and ADCE zones into the Windows 11 taskbar via Named Pipe `\\.\pipe\CasterTaskbarHud` ([`012`](../caster_hud/012_taskbar_hud_windhawk_mod_and_caster_bridge_explainer.md), [`016`](../caster_hud/016_automated_rule_catalog_and_adce_context_resolution.md)).
- **Dynamic Cursor (`dynamic_cursor`)**: Streams mic state tints and ADCE semantic focus badges over `\\.\pipe\dynamic_cursor` to the native C++20 compositor ([`amirf147/dynamic-cursor`](https://github.com/amirf147/dynamic-cursor)).
- **Plugin Manager (`plugin_manager`)**: Schema-driven PySide2 GUI and headless registry engine with `SettingsTomlStore` guarded by a single `threading.RLock`, orphan plugin directory pruning, and companion voice rules.
- **Standard HUD & Core Process Containment**: Upstream `standard_hud` remains available as a core fallback. Core `hud_support.py` uses `process_lifecycle.py` (Win32 Job Objects, Linux `PR_SET_PDEATHSIG`, macOS session isolation) and asynchronous queuing in `HudPrintMessageHandler` ([`017`](../caster_hud/017_native_hud_process_lifecycle_and_plugin_decoupling.md)).
- **Engine Microphone Listener Observer Pattern**: `EngineModesManager` (`engine_manager.py`) exposes synchronous observer callbacks (`register_mic_mode_listener`, `unregister_mic_mode_listener`), eliminating polling and monkey-patching for mic status indicators.

### F. Foundational Plugin Architecture & Repository Boundaries
- Caster Core provides a first-class plugin system driven by `PluginBase` (`castervoice/lib/plugin.py`) and `PluginManager` (`castervoice/lib/ctrl/mgr/plugin_manager.py`).
- **Lifecycle Phases**:
  1. `initialize(nexus, config)`: Pre-engine phase for registering print message handlers and microphone listeners.
  2. `start()`: Post-engine phase for launching background threads, Named Pipe workers, and GUI processes.
  3. `stop()`: Termination phase for releasing system resources in reverse initialization order.
- **Failure Isolation**: `PluginManager` wraps plugin initialization in try-except handlers. A failure in an individual plugin logs a traceback without crashing Caster core or preventing speech engine startup.
- **Elimination of Pseudo-Rules**: Background daemons and IPC bridges are not wrapped in dummy `MappingRule` instances. All service lifecycles are governed by `PluginManager`.
- **Repository Boundaries**: Core fallback plugins reside in `castervoice/plugins/`; installed external plugins live in `caster_user_content/plugins/` (managed by `plugin_manager` / `plugin_cli`); personal voice grammars, resource registry code, and local utilities reside in `caster_user_content/`.

### G. WinStasis (`winst`) Window State Snapshotting & Two-Pass Hybrid Restoration
- Standalone C# CLI tool (`winst`) managing multi-monitor window layouts, geometry, and Virtual Desktop placement across all workspaces globally.
- **Two-Pass Hybrid Matching Resolution**: Solves intra-session window drift where window titles alter dynamically during execution:
  - *Pass 1 (Exact Match)*: Matches active `HWND`s and exact `Process Name` + `Window Title`.
  - *Pass 2 (Process Fallback)*: Matches unallocated candidate windows by `Process Name` alone, enforcing non-empty title filtering to safeguard Windows Shell surfaces (`Shell_TrayWnd`).
- **Exclusive Allocation (`claimedHwnds`)**: In-memory registry tracking claimed window handles during restore passes, preventing multiple profile records from binding to the same physical OS window.
- **Boundary Clamping**: Shifting coordinates to nearest visible monitor edges if active displays disconnect or alter resolutions.

### H. Exploratory Research (Wayfinder Archive)
- Wayfinder was an AI agent research session investigating whether an out-of-process C#/.NET Micro MCP Server using FlaUI.UIA3 could offload accessibility and UIA queries.
- The tickets and findings are archived in [`docs/wayfinder-uia-threading/`](../wayfinder-uia-threading/map.md).

## 5. "Do Not Regress" Constraints

- **Python Version:** Always use `py -3.10`.
- **Plugin Architecture Enforcement:** All background bridges, Named Pipe clients, external IPC listeners, and visual overlays must implement `PluginBase` and be managed by `PluginManager`. Do not create dummy `MappingRule` voice grammars or hardcode service initialization into `_caster.py`.
- **Out-of-Process Sub-Window Context Isolation (ADCE):** Do not execute synchronous UIA tree crawls or heavy COM queries on the speech recognition loop. Consume ADCE SSE updates asynchronously via `caster_user_content/plugins/adce/` and `plugins/common/desktop_context.py` so `FuncContext` predicates evaluate from in-memory snapshots in sub-millisecond time.
- **Kaldi `DictListRef` & CCR Grammar Isolation:** Preserve `_install_kaldi_update_list_compat()` in `caster_user_content/resources/registry.py` for rules combining `IntegerRef` with `DictListRef`, and never share a single mutable `DictList` across merged `CCRType.GLOBAL` grammars (`WindowSwitchingCCRRule` must remain on `Choice` backed by `resource_registry`).
- **Local Privacy & Personal Data Isolation:** Keep personal paths, aliases, URLs, and snippets in untracked `data/resources.toml` (or machine-local overrides in untracked `environment_variables.py`); never commit secrets or host absolute paths.
- **Authoritative Rule Resolution:** Do not determine active CCR rules based solely on executable regex matches or naive capitalized process names. Rule activity must be validated against `_enabled_ordered` and the user's `rules.toml`.
- **Relative Markdown Links:** All documentation links must be relative to prevent local metadata leaks.
- **Epistemic Discipline & Falsification Spikes:** Do not propose multi-file architectural rewrites or cross-runtime pivots based on theoretical advantages alone. Every major proposal must pass the 4-gate protocol (Telemetry -> Adversarial Red-Team -> <50-line Micro-Spike -> Blueprint).
- **Synchronous Focus Execution:** Brief synchronous blocking during a focus command is correct. Later voice input must not be sent to a window whose focus transition is still in flight. Execution must be bounded, observable, and recoverable.
- **UIA Traversal:** Do not add unbounded UIA traversals, busy waits, or unsafely shared COM objects. Use `CacheRequest` for narrow properties.
- **Focus Verification:** After every focus attempt, verify that the target became foreground within a finite timeout. Return a clear failure rather than spinning or sleeping indefinitely.
