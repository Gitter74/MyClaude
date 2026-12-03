---
name: feedback-no-save-project
description: "Don't call SaveProject after CODESYS code changes in this session — just applying the change via MCP (WriteCode/ChangeCode + Compile) is enough"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 9a9f52da-faae-4491-ba5b-4d3871da4380
  modified: 2026-09-09T06:58:11.196Z
---

Do not call `mcp__CodesysServer__SaveProject` after making CODESYS code changes, unless the user explicitly asks for it.

**Why:** The user explicitly said (2026-09-09): "In deze sessie: vraag niet om project op te slaan. Juist aanpassingen doen is voldoende" — i.e. applying the correct edit in the running LogicBuilder instance (and confirming it compiles) is sufficient; saving to disk is a separate, deliberate step the user wants to control themselves.

**How to apply:** After using `WriteCode`/`ChangeCode` to edit a POU and verifying with `Compile`, stop there. Do not call `SaveProject` proactively. If the user wants the project saved, they will ask.
