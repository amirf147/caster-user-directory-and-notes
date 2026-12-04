# Caster Documentation Hub

Welcome to the Caster documentation repository. This directory contains architectural blueprints, technical deep dives, troubleshooting diagnostics, framework breakdowns, and historical research for this Windows-only personal Caster/Dragonfly voice configuration.

---

## 🧭 Core Navigation & Entry Points

Start here to understand the core architecture, active features, and engineering history:

1. **[Repository Brain](context/repository-brain.md)**: **Current Empirical Baseline & Constraints**. Verified facts, active component mappings, and architectural guardrails.
2. **[Technical Journey](history/technical_journey.md)**: Complete engineering log detailing active focus, milestones, and architectural pivots.
3. **[In-Process Accessibility Backend & Sub-Window Resolver](history/technical_journey.md#1-active-focus--incubation-in-process-ui-automation-accessibility-backend--sub-window-context-resolver)**: Pure Python in-process UIA engine embedded in Dragonfly and Caster, featuring dual-apartment STA/MTA isolation, upward ancestor traversal, and atomic snapshot evaluation.
4. **[WinStasis Two-Pass Window Restoration Engine](https://github.com/amirf147/winstasis)**: Standalone C# CLI tool (`winst`) for multi-monitor window geometry snapshotting, Two-Pass Hybrid Matching, and Virtual Desktop placement.
5. **[Native HUD Process Lifecycle & Plugin Decoupling](caster_hud/017_native_hud_process_lifecycle_and_plugin_decoupling.md)**: Strategy pattern for cross-platform process containment (Win32 Job Objects, Linux process groups), self-healing display auto-recovery, and engine mic listener observer pattern.
6. **[Foundational Plugin System & HUD Modularization](caster_hud/015_foundational_plugin_system_and_hud_modularization.md)**: Architectural blueprint for Caster's Plugin Architecture (`PluginBase`, `PluginManager`), HUD taxonomy (`standard_hud`, `themed_hud`, `taskbar_hud`), and repository boundaries.
7. **[App Switcher Architectural Blueprint (v3.1)](architecture/app_switcher_architectural_blueprint.md)**: Authoritative production blueprint for our sub-millisecond native Win32 window switcher.
8. **[App Switcher Evolution Timeline](history/app_switcher_timeline.md)**: Retrospective tracing window switching across evolution eras (Windhawk taskbar macros to Native Win32 v3 and Tier 4 Shell Hotkeys v3.1).
9. **[Speech Stack Thread Architecture](architecture/Speech_Stack_Thread_Architecture_and_Diagnostic_Report.md)**: Core breakdown of the Dragonfly/Caster threading model and STA/MTA constraints.
10. **[Wayfinder Master Map](wayfinder-uia-threading/map.md)**: Index of research tickets and technical breakdowns on Windows UI Automation and threading.

---

## 📁 Categorized Directory Map

### 🤖 [Antigravity Field of Study](antigravity/)
Emergent research into agentic cognition, context window mechanics, KV cache economics, disposable scaffolding, and hierarchical orchestration.
* **[001: Epistemic Detachment, Disposable Scaffolding, & Memory Mechanics](antigravity/001_ethos_memory_and_disposable_scaffolding.md)** *(Living Foundational Note)*
* [Antigravity Editor Insights & System Prompt Overrides](features/antigravity_editor_insights.md)

### 🗄️ [Historical Incubation Archive: Accessibility MCP (ADCE)](accessibility_mcp/)
Formative research spikes, UIA tree references, and empirical benchmarks conducted during the incubation of the Active Desktop Context Engine within Caster.
> **Note:** Production engine development transitioned to the standalone repository: **[`amirf147/active-desktop-context-engine`](https://github.com/amirf147/active-desktop-context-engine)**. Within Caster, ADCE is currently consumed externally via HUD SSE on port 8424, but is actively transitioning to the in-process pure Python accessibility backend ([Technical Journey](history/technical_journey.md#1-active-focus--incubation-in-process-ui-automation-accessibility-backend--sub-window-context-resolver)).
* **[ADCE Incubation Hub](accessibility_mcp/CONTEXT.md)** *(Historical Archive & Reference)*
* [001: Exploration, Analysis & Planning](accessibility_mcp/001_exploration_analysis_planning.md)
* [002: Epistemology, Patterns & Observability](accessibility_mcp/002_epistemology_patterns_and_observability.md)
* [003: Cross-Platform Strategic Analysis](accessibility_mcp/003_strategic_analysis_cross_platform_and_context.md)
* [004: Deep Research Metaprompt](accessibility_mcp/004_deep_research_metaprompt.md)
* [005: Semantic Index & App SDK Analysis](accessibility_mcp/005_semantic_index_and_app_sdk.md)
* [006: PoC Architecture Specification](accessibility_mcp/006_poc_architecture.md)
* [007: Tab Extraction & Context Representation](accessibility_mcp/007_tab_extraction_and_context_representation.md)
* [008: Real-World Observations & Caching Architecture](accessibility_mcp/008_real_world_observations_and_caching_architecture.md)
* [009: Live Telemetry & Tab Diagnostics](accessibility_mcp/009_live_telemetry_and_tab_diagnostics.md)
* [010: Telemetry Benchmarks & Live Findings](accessibility_mcp/010_telemetry_benchmarks_and_live_findings.md)
* [011: Landscape Review, FlaUI & Dual-Plane Architecture](accessibility_mcp/011_flaui_evaluation_and_dual_plane_architecture.md)
* [012: Live Empirical Tab Extraction Report](accessibility_mcp/012_empirical_tab_extraction_report.md)
* [014: C# Context Daemon Handover & Skill Specification](accessibility_mcp/014_csharp_daemon_handover_and_skill_spec.md) *(Exploratory Blueprint - Paused)*
* [015: Epistemic Recalibration & Adversarial Architecture Review](accessibility_mcp/015_recalibration_and_adversarial_architecture_review.md)

### 🪟 [PyVDA Virtual Desktop Analysis](pyvda/)
Deep dive into Windows Virtual Desktop COM APIs, Explorer crash recovery, and threading.
* [001: RPC Server Unavailability & Stale Proxy Fix Analysis](pyvda/001_pyvda_rpc_and_com_lifecycle_analysis.md)
* [002: PyVDA Core Architecture & Threading Critique](pyvda/002_pyvda_core_architecture_and_threading_critique.md)
* [003: Multi-Window & XAML Island Application Pinning Architecture](pyvda/003_pyvda_multi_window_xaml_island_pinning_architecture.md)
* [007: Virtual Desktop Closure Focus Deadzone & Native API Migration](pyvda/007_virtual_desktop_closure_focus_deadzone_and_native_api_migration.md) *(Backlog)*

### 🖥️ [Caster HUD Architecture](caster_hud/)
Educational primers, specifications, and post-mortems for the Modular Caster HUD overlay.
* **[017: Native HUD Process Lifecycle & Plugin Decoupling](caster_hud/017_native_hud_process_lifecycle_and_plugin_decoupling.md)** *(Active Production Architecture & Living Canonical Reference - NOT SUPERSEDED)*
* **[016: Automated Rule Catalog & ADCE Context Resolution](caster_hud/016_automated_rule_catalog_and_adce_context_resolution.md)** *(Active Production Architecture & Living Canonical Reference - NOT SUPERSEDED)*
* **[015: Foundational Plugin System & HUD Modularization](caster_hud/015_foundational_plugin_system_and_hud_modularization.md)** *(Active Production Architecture & Living Canonical Reference - NOT SUPERSEDED)*
* **[014: Out-of-Process Desktop Observation & ADCE HUD Realization](caster_hud/014_out_of_process_desktop_observation_and_adce_hud_realization.md)** *(Active Production Architecture & Living Canonical Reference - NOT SUPERSEDED)*
* **[005: Master Requirements & Specifications](caster_hud/005_caster_hud_requirements_and_specifications.md)** *(Active UI/UX SSoT - Window tracking REQ-15 superseded by 013, 014; Plugin Lifecycle REQ-16 added)*
* [013: Multi-Process Topology, ADCE Gating, & Unified Telemetry Architecture](caster_hud/013_multiprocess_topology_adce_gating_and_unified_telemetry_architecture.md) *(Active ADR - Foundational Decision for 014)*
* [012: Taskbar HUD Windhawk Injection & Telemetry Explainer](caster_hud/012_taskbar_hud_windhawk_mod_and_caster_bridge_explainer.md) *(Active Taskbar HUD Subsystem Specification - Published in [windhawk-mods](https://github.com/ramensoftware/windhawk-mods) and [caster-taskbar-hud](https://github.com/amirf147/caster-taskbar-hud))*
* **[Standalone Caster Plugins Catalog](https://github.com/amirf147/caster-plugins)** *(Independent distribution repository for themed_hud, taskbar_hud, and dynamic context resolver)*
* [007: Continuous Lessons Learned Timeline](caster_hud/007_caster_hud_lessons_learned_timeline.md) *(Living Engineering Trail - Active)*
* [006: Thread Safety & Compatibility Post-Mortem](caster_hud/006_caster_hud_thread_safety_and_compatibility_postmortem.md) *(Diagnostic Post-Mortem Reference - Active)*
* [002: System Tray Integration & Upstream Evolution Audit](caster_hud/002_caster_hud_system_tray_and_upstream_evolution_audit.md) *(Historical Context & Audit - Active)*
* [001: Baseline Architecture, Threading & IPC Primer](caster_hud/001_caster_hud_architecture_and_threading_primer.md) *(Historical Primer - Superseded by 005, 009, 014)*
* [003: Theming Presets & Layout Persistence Specification](caster_hud/003_caster_hud_modular_theming_and_profiles_architecture.md) *(Initial Theming Spec - Superseded by 005, 014)*
* [004: Next-Iteration Modular Architecture Blueprint](caster_hud/004_caster_hud_nextgen_modular_architecture_and_context_integration.md) *(Exploratory Blueprint - Superseded by 005, 009, 014)*
* [008: Dragonfly & ADCE Active Rules Resolution Deep Dive](caster_hud/008_dragonfly_and_adce_active_rules_resolution_deep_dive.md) *(Early Analysis - Superseded by 013, 014)*
* [009: Architectural Review & Clean Architecture Synthesis](caster_hud/009_caster_hud_architectural_review_and_clean_architecture_synthesis.md) *(Architectural Synthesis - Window observation superseded by 013, 014)*
* [010: Fine-Grained Context: Native OS vs ADCE Explainer](caster_hud/010_fine_grained_context_recognition_native_vs_adce_explainer.md) *(Exploratory Analysis - Superseded by 013, 014)*
* [011: ADCE Realtime Stream & Native Focus Decoupling](caster_hud/011_adce_realtime_stream_and_native_focus_decoupling_deep_dive.md) *(Early Proposal - Superseded by 013, 014)*

### 💡 [Future Ideas & Iterations](future_ideas/)
Conceptual designs and future capability blueprints for upcoming Caster iterations.
* [001: Caster Help Rule & Context-Aware Assistance Architecture](future_ideas/001_caster_help_rule_and_context_aware_assist_architecture.md)
* [003: Variable Changer Teardown & Reliable Editor Navigation Architecture](future_ideas/003_variable_changer_teardown_and_reliable_editor_navigation_architecture.md)
* [004: Phonetic Collision Atlas & Grammar Verification Engine](future_ideas/004_phonetic_collision_atlas_and_grammar_verification_engine.md)
* [005: Cross-Workspace App Switching (`go app`)](future_ideas/005_cross_workspace_app_switching_todo.md) *(Future To-Do)*
* [005: Cross-Workspace App Switching (`go app`)](future_ideas/005_cross_workspace_app_switching.md)

### 🏗️ [Architecture](architecture/)
High-level design documents, threading models, and Architecture Decision Records (ADRs).
* **[App Switcher Architectural Blueprint (v3.1)](architecture/app_switcher_architectural_blueprint.md)** *(Active Production Blueprint)*
* [Speech Stack Thread Architecture & Diagnostic Report](architecture/Speech_Stack_Thread_Architecture_and_Diagnostic_Report.md)
* [Dragonfly Foreground Focus Breakdown](architecture/dragonfly_foreground_focus_breakdown.md)
* [App Switcher Focus Analysis](architecture/app_switcher_focus_analysis.md)
* [App Switcher Code Review & Refactoring Guide](architecture/app_switcher_code_review.md)
* [ADR 001: Background Worker Pool](architecture/ADR_001_Background_Worker_Pool.md) *(Deprecated: See Wayfinder UIA Server)*
* **Archived Blueprints**:
  * [Blueprint v1 (Archived)](architecture/archive/app_switcher_architectural_blueprint_v1.md)
  * [Blueprint v2 (Archived)](architecture/archive/app_switcher_architectural_blueprint_v2.md)

### 🧠 [Context](context/)
Living repository memory and foundational state.
* [Repository Brain](context/repository-brain.md)

### 🚀 [Features](features/)
Feature specifications, implementation notes, and voice workflows.
* [In-Process Accessibility Backend](history/technical_journey.md#1-active-focus--incubation-in-process-ui-automation-accessibility-backend--sub-window-context-resolver)
* [WinStasis Window State Snapshotting & Restoration](https://github.com/amirf147/winstasis)
* [App Switcher](features/app_switcher.md)
* [ADCE Dynamic IDE Terminal Context Guide](features/adce_dynamic_terminal_context_guide.md)
* [Foot Pedal Configuration](features/foot_pedal.md)
* [Top Voice Automations](features/top_voice_automations.md)
* [Antigravity Editor Insights](features/antigravity_editor_insights.md)
* [Lexicon Code Window Switching Functionality](features/lexicon_code_window_switching_functionality.md)
* [Lexicon PR 881 Feedback](features/lexicon_pr_881_feedback.md)
* [Number Series CCR Analysis](features/number-series-ccr-analysis.md)
* [Virtual Desktop Pinning Architecture, Phonetic Misrecognition & Grammar Ergonomics](features/virtual_desktop_pinning_and_grammar_ergonomics.md)

### 🪟 [WinVDA / PyVDA Virtual Desktop Subsystem](pyvda/)
Deep dive into Windows Virtual Desktop COM APIs, Explorer crash recovery, clean-room realization, and multi-window pinning. Powered in production by **[WinVDA](https://github.com/amirf147/winvda)**.
* **[006: WinVDA Engine Realization, Clean-Room Release, & Caster Production Migration](pyvda/006_winvda_clean_room_engine_realization_and_caster_migration.md)** *(Production Milestone - Active)*
* [005: Task View Pinning Internals & Windows Shell Reverse Engineering](pyvda/005_task_view_pinning_internals_and_shell_reverse_engineering.md)
* [004: Adversarial Audit, Native Windows Shell Architecture, & Resilient Client Design](pyvda/004_adversarial_audit_and_hardened_com_architecture.md)
* [003: Multi-Window & XAML Island Application Pinning Architecture](pyvda/003_pyvda_multi_window_xaml_island_pinning_architecture.md)
* **[008: VirtualDesktopAccessor COM Heap Hardening, RAII Wrapper Architecture, & Upstream PR #115](pyvda/008_virtual_desktop_accessor_com_heap_hardening_and_raii_breakdown.md)** *(Upstream Hardening & Multi-Window Pinning - Active PR #115 & Branch `fix/xaml-island-multi-window-pinning`)*
* [007: Virtual Desktop Closure Focus Deadzone & Native API Migration](pyvda/007_virtual_desktop_closure_focus_deadzone_and_native_api_migration.md) *(Backlog)*
* [002: PyVDA Core Architecture & Threading Critique](pyvda/002_pyvda_core_architecture_and_threading_critique.md)
* [001: RPC Server Unavailability & Stale Proxy Fix Analysis](pyvda/001_pyvda_rpc_and_com_lifecycle_analysis.md)

### 🔬 [Framework Explainers](framework_explainers/)
Educational breakdowns of underlying voice engines and Dragonfly internals.
* [NodeRule and TreeRule Architecture (Stateful Command Trees)](framework_explainers/noderule_and_treerule_architecture.md)
* [Caster TreeRule Practical Candidates & Refactoring Guide](framework_explainers/caster_treerule_practical_candidates.md)
* [Dragonfly DictList Analysis](framework_explainers/dragonfly_dictlist_analysis.md)
* [Dragonfly Rule Deep Dive](framework_explainers/dragonfly_rule_deepdive.md)
* [Dragonfly Recognition Observers & Functional Contexts](framework_explainers/dragonfly_recognition_observers_and_functional_contexts.md)

### 📜 [History](history/)
Timelines and evolution of subsystems.
* [App Switcher Evolution Timeline](history/app_switcher_timeline.md) *(2-year window switching evolution)*
* [Repository Timeline (2024–2026)](history/repository_timeline.md) *(27-month, 969-commit repository narrative)*
* [Caster Printer HUD Timeline](history/caster_printer_hud_timeline.md) *(Status messaging & HUD evolution)*
* [Technical Journey](history/technical_journey.md) *(Current focus & milestones)*
* [Interactive Timeline Web App](history/timeline.html) *(Visual timeline application)*

### 🛠️ [Troubleshooting & Diagnostics](troubleshooting/)
Bug post-mortems, crash logs, and diagnostic runbooks.
* [UIA Diagnostic](troubleshooting/uia_diagnostic.md)
* [App Switcher Findings](troubleshooting/app_switcher_findings.md)
* [Virtual Desktop Switching Focus Bug](troubleshooting/virtual_desktop_switching_focus_bug.md)
* [Kaldi Crash Explanation](troubleshooting/kaldi_crash_explanation.md)
* [Kaldi Race Condition Answers](troubleshooting/kaldi_race_condition_answers.md)
* [2026-07-07 Kaldi Compiler Bug](troubleshooting/2026-07-07-kaldi-compiler-bug.md)
* [Fix Comparison](troubleshooting/Fix_Comparison.md)
* [AsynchronousAction Lifecycle Failure & Clipboard Polling Loop](troubleshooting/asynchronous_action_uncancellable_and_clipboard_loop.md)

### 🧭 [Wayfinder UIA & Threading Research](wayfinder-uia-threading/)
Consolidated research session archive from the Wayfinder investigation into Windows UI Automation, COM apartment threading models, and `app_switcher.py` hang mechanisms.
* [Wayfinder Map](wayfinder-uia-threading/map.md)
* [Claude Critique & Verified Takeaways](wayfinder-uia-threading/claude-critique-verified-takeaways.md)
* [Codex Context Extract](wayfinder-uia-threading/codex-context-extract.md)
* [Research Archive (38 tickets)](wayfinder-uia-threading/research/)

### ⚙️ [Kaldi Engine](kaldi_engine/)
Engine-specific static analysis and low-level anatomy.
* [Kaldi Engine Static Anatomy](kaldi_engine/kaldi_engine_static_anatomy.md)

### ⚖️ [Licensing & Attribution](licensing/licensing_and_attribution_guide.md)
Legal architecture, repository multi-licensing strategy, and comprehensive file attribution audit.
* **[Licensing & Attribution Guide](licensing/licensing_and_attribution_guide.md)** *(Authoritative licensing breakdown & compliance matrix)*

### 📤 [Upstream Proposals & Staging](upstream_proposals/)
Draft proposals and staged artifacts for potential upstream contribution to `dictation-toolbox/Caster`.
* [001: Suggested Upstream Caster README](upstream_proposals/001_suggested_caster_master_readme.md) *(Staged README proposal for Foundational Plugin System PR)*

### 📝 [Prompts](prompts/) & 🗄️ [Legacy Notes](legacy_notes/)
* [Architecture Onboarding Prompt](prompts/Architecture-OnBoarding.md)
* [Git Journey Timeline Orchestration](prompts/git-journey-timeline-orchestration.md)
* [Legacy Notes Index](legacy_notes/) (`ideas.md`, `ace-space-transform.md`, `caster-study-notes.md`, `runcommand-system-settings.md`)

---

## 🤖 Agent Guardrails & Operating Standards

If you are an AI agent operating in this repository:
1. **Adhere to [AGENTS.md](../.agents/AGENTS.md)**: Follow all workspace rules (e.g., `py -3.10`, relative links, local state isolation).
2. **Context Window Discipline**: Use relative breadcrumbs at the top of documents and reference the [Repository Brain](context/repository-brain.md) rather than duplicating large file trees.
3. **Verify Links**: Maintain valid relative markdown links across all documentation.


