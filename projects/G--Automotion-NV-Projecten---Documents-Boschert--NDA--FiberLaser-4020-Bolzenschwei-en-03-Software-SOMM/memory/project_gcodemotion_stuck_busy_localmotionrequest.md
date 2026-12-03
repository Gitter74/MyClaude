---
name: project_gcodemotion_stuck_busy_localmotionrequest
description: "52301 — cycle stays \"busy\" forever after a G-code job (incl. G900) has actually fully finished, because PRG_GCodeMotion.stUserGCodeFeedback.xLocalMotionRequest reads TRUE and is never cleared"
metadata: 
  node_type: memory
  type: project
  originSessionId: 3a7f0e34-0987-498b-85da-160c5627273d
  modified: 2026-09-21T07:59:20.780Z
---

Diagnosed live on 52301, 2026-09-21: user reported "the GCode does not finish".

**Confirmed chain (all read live via ReadVariables on 52301):**
- `PRG_FileParser.q_sStatus = 'JobDone'` — file fully read.
- `G_fbUserCodes.q_stFeedback.sStatus = "Usercode G900 on Line N1400 done"`,
  `xExecutedCompletely=TRUE` — the loaded job's own G900 end-of-program usercode fully
  completed.
- `G_fbUserCodes.udiStepNr=0`, `iNrOfExecuteUserGCodes=0` — usercode state machine fully idle.
- `G_fbLaser.q_sStatus = "Enabled, waiting for command"` — nothing left to cut.
- No error/halt/messagebox/popup anywhere; axes (STAT[1..3] = X/Y/Z) static for 8+ min.
- Yet `PRG_GCodeMotion.q_xBusy` / `PRG_CNC.q_xBusy` stay TRUE forever, `i_xExecute` stays TRUE.

**Root cause, found by opening the library source** (see
[[reference_open_library_source_via_second_instance]]): `PRG_GCodeMotion` (in
`AUT_PD3Control_V1.2.1.5_ME222.library`, action `Cycle_active`, step `40`) only arms the
"finished" detection (`tNoMotion` timer → step `1000` → `q_xBusy:=FALSE`) when
`xStartRobot=TRUE`. That in turn requires
`stUserGCodeFeedback.xLocalMotionRequest=FALSE` (a field of `G_fbUserCodes.stFeedback`,
read through the `IF_UserGCode` interface). Confirmed live:
`PRG_GCodeMotion.stUserGCodeFeedback.xLocalMotionRequest = TRUE` while stuck — this alone
blocks the exit path indefinitely, regardless of everything else being done.

**Unresolved — why it's stuck TRUE:** `FindInCode` across the whole 52301 project for the
literal `LocalMotionRequest` (case-insensitive) finds it ONLY inside the *different*,
FB_UserCode-local flag `xLocalMotionRequestWasActive` (set once at G900's CAM-Y step, never
reset) — the actual struct field `q_stFeedback.xLocalMotionRequest` that `PRG_GCodeMotion`
reads is **never written anywhere in the visible ST source**. It's returned via a raw
pointer-cast property getter (`FB_UserCode.stFeedback.Get`:
`pUserFeedback:=ADR(q_stFeedback); stFeedback:=pUserFeedback^;`) — the cast itself is safe
(`ST_UserGCodeFeedback_Ext EXTENDS ST_UserGCodeFeedback`, so field order/offsets line up), so
this isn't a struct-layout bug. Two live hypotheses, not yet distinguished:
1. A stale runtime value left over from an online change (code that used to set/clear this
   flag was edited/removed, but the live non-RETAIN global kept its last runtime value since
   there's been no cold reset/fresh download) — plausible given how much of this project's
   active work is "compileert, nog niet gedownload" (see other `project_*` entries).
2. The variable is **forced** in LogicBuilder's watch/force list from earlier debugging
   (couldn't confirm programmatically — `RunScript`/IronPython didn't expose an obvious
   force-list API in a quick probe; check the Watch window / right-click "Force values" in the
   LogicBuilder GUI on 52301 directly).

**Not yet done:** clearing `G_fbUserCodes.q_stFeedback.xLocalMotionRequest` via
`WriteVariables` was identified as the likely fix/proof (would let `xEnableRobot`/`xStartRobot`
go TRUE again, let `tNoMotion` latch, and drop `q_xBusy`) but intentionally NOT executed
without the user's confirmation, since it re-enables the robot/motion controller on a live
machine. Ask before doing this, or check for an active force on that variable first.
