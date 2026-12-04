[ 🏠 Docs Home ](../README.md) › [ 📁 Future Ideas ](001_caster_help_rule_and_context_aware_assist_architecture.md) › **005: Cross-Workspace App Switching (`go app`)**

---

# Future To-Do: Cross-Workspace App Switching (`005`)

**Status:** Future To-Do / Idea  
**Related Notes:** [`docs/legacy_notes/ideas.md`](../legacy_notes/ideas.md) (App Switching & Aliasing; Workspace-Aware Cross-Navigation), [`caster_user_content/rules/global/workspace_names.py`](../../caster_user_content/rules/global/workspace_names.py) (`go work`)

---

## 1. Motivation

Currently, [`workspace_names.py`](../../caster_user_content/rules/global/workspace_names.py) provides `go work [space] <workspace>` to switch directly to a named Windows Virtual Desktop. In practice, context switches often start with a specific application in mind rather than the workspace containing it. Requiring the user to first recall and navigate to the workspace before switching to the target window adds unnecessary friction.

## 2. Core Idea

Introduce an application-targeted voice command (for example, `go app <target>`) that switches directly to a matching application or window across all Windows Virtual Desktops, flying across workspaces automatically when the target window resides on a different desktop.

Example behavior:
- Saying `go app caster` locates a window associated with `caster` (such as a window whose title contains the word `caster`), switches to its virtual desktop if needed, and focuses that window.

## 3. Open Questions & Quirks to Resolve Later

This entry is a placeholder to-do only; architecture and implementation details are intentionally deferred. Known areas that will need design work include:
1. **Target Naming & Matching:** Determining how spoken app names map to windows (window title substring matching, process names, or explicit aliases) and handling shifting window titles.
2. **Disambiguation:** Handling cases where multiple windows or workspaces match the same spoken name.
3. **Cross-Workspace Focus Reliability:** Ensuring focus lands reliably on the target window after flying across virtual desktops.
4. **Integration Location:** Deciding where this command belongs relative to existing workspace navigation (`workspace_names.py`) and app switching utilities (`app_switcher.py`).
