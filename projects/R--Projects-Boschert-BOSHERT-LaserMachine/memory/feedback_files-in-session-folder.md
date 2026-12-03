---
name: files-in-session-folder
description: "When asked to create a file, put it in the folder the session was started in (unless told otherwise), not the scratchpad/temp dir"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 113f42ec-d7db-40aa-8b00-b76cfec38169
  modified: 2026-10-26T10:03:07.207Z
---

Always create requested files in the folder the session was started in (the project root, e.g. R:\Projects\Boschert\BOSHERT_LaserMachine), unless the user instructs otherwise. Do not put them in the scratchpad/temp directory.

**Why:** User had to ask me to move a review document out of the temp scratchpad because they couldn't easily find it, and then asked to store this rule explicitly.
**How to apply:** Whenever the user asks for a document/file as deliverable, write it directly in the working directory unless they name another location; use scratchpad only for throwaway intermediates.
