---
name: mse-local-tools
description: MSE test tools run from the local Tools\ folder in this workarea; recorder runs until MSE closes
metadata:
  node_type: memory
  type: project
  originSessionId: 47de2545-602a-462e-a9d8-2c42cac37d26
  modified: 2026-11-25T08:39:47.356Z
---

Since 2026-11-25 the MSE test tools (Mse.ps1, Recorder.ps1, Check-Findings.ps1) are copied into `Tools\` of this workarea and started from there, not from the shared TestingFeedback\Tools.
Local changes: Mse.ps1 also finds the per-user exe (so `Mse.ps1 start` works here), Check-Findings.ps1 defaults to the shared Findings folder, Recorder.ps1 has no time limit by default and stops when the MSE process closes.

**Why:** on 2026-11-24 the recorder stopped after 3 h (`-Hours 3`); Bart wants monitoring to last until he closes MSE.
**How to apply:** start with `Tools\Mse.ps1 start`, then launch Recorder.ps1 as a detached hidden powershell process (Start-Process) with `-Out Sessions\Session_<date>_transcript.md`, without -Hours. If the shared Tools change, re-sync the local copies and keep these changes.
