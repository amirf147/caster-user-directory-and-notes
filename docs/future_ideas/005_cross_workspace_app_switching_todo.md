[ 🏠 Docs Home ](../README.md) › [ 📁 Future Ideas ](001_caster_help_rule_and_context_aware_assist_architecture.md) › **005: Cross-Workspace App Switching (`go app`)**

---

# Future To-Do: Cross-Workspace App Switching (`go app`) (005)

**Status:** Future To-Do / Idea (Not Yet Planned)  
**Related Notes:** [Workspace Names Rule](../../caster_user_content/rules/global/workspace_names.py), [Legacy Ideas Note](../legacy_notes/ideas.md)

---

## Summary

Add a voice command to switch directly to a target application or window across Windows Virtual Desktops, analogous to the existing `go work <workspace>` command.

- **Proposed Phrase Pattern:** `go app <target>` (e.g., `go app caster`).
- **Motivation:** When switching context, the target is often a specific application already open in another workspace rather than the workspace itself. Navigating directly by application removes the extra step of recalling which virtual desktop holds that window.
- **Expected Scope:** Must be able to fly across virtual workspaces/desktops to focus the matching application window.

## Open Questions & Quirks to Resolve Later

1. **Integration Point:** Determine where this belongs in the grammar and whether it extends or sits alongside existing app switching and workspace navigation rules.
2. **Naming & Matching Semantics:** Decide how targets are named and matched (e.g., matching substrings in window titles such as `caster`, process names, or explicit aliases).
3. **Disambiguation & Edge Cases:** Handle quirks such as multiple matching windows across workspaces, title drift, and focus handoff when crossing virtual desktop boundaries.
