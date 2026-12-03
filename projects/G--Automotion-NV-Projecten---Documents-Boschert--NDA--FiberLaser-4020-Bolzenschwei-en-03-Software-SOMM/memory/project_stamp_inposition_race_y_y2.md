---
name: project_stamp_inposition_race_y_y2
description: "Stop \"position difference Y-Y2\" 17-11-2026 = stempel nog in plaat door race q_xInPosition tussen CNC_Task (ExecuteCode) en Main_TASK (PRG_PositionStamp); fix compileert + opgeslagen, nog downloaden/testen"
metadata:
  node_type: memory
  type: project
  originSessionId: d1ea4f88-2564-4a56-b6c3-6d748fb8d6af
  modified: 2026-11-17T10:15:58.860Z
---

17-11-2026 Machine1 11:03:41 lokaal: EMCY "position difference Y-Y2" bij G505 (actieve matrijs) N1820→N1840.
Log: "Redraw stamp" (505035, Execute(5) naar 10,15) en één cyclus later al "done" (505040), maar PRG_PositionStamp is nooit gestart → Y vertrok terwijl de stempel nog op 42,15 stond (in de plaat).

Oorzaak: Execute() zet q_iExecuteNr meteen, q_xInPosition was nog TRUE van de vorige positie. ExecuteCode draait (vermoedelijk) in CNC_Task (5 ms, prio 5), PRG_PositionStamp/Die in Main_TASK (5 ms, prio 10, via PRG_Main.Proc_active) → niet synchroon.

Fix (compileert, SaveProject gedaan, nog NIET gedownload/getest):
- PRG_PositionStamp.Execute: bij nieuwe opdracht q_xInPosition:=FALSE, q_xDone:=FALSE
- PRG_PositionDie.Execute: q_xInPosition:=FALSE
- ExecuteCode 505035/505040: extra controle werkelijke positie vs doel (lrStampPos2 / PRG_PositionDie.i_lrPosition)

**Why:** door preemptie (CNC prio hoger) kan Main na Execute toch nog een oude q_xInPosition schrijven → alleen de positiecontrole is sluitend.
**How to apply:** andere usercodes in ExecuteCode gebruiken hetzelfde patroon (bv. regels ~390, 1062, 3885, 4175); die zijn enkel door de Execute-fix gedekt.
