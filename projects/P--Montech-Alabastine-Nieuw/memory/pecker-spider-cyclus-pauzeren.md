---
name: pecker-spider-cyclus-pauzeren
description: Spider-traject pauzeren = fbSpiderRobot.i_xPause; in Pecker gekoppeld aan PROJ_Pecker.xPauzeCyclus via Trajectory_Spider_1
metadata: 
  node_type: memory
  type: project
  originSessionId: d124b827-ab16-4edd-bfcc-68ba6b6d3465
---

De lopende spider-trajectory pauzeren gebeurt via de Automotion-robot-pauze `stTrajectory[ENUM_Manipulator.Spider].fbSpiderRobot.i_xPause` (TRUE = hold op het pad, FALSE = hervatten). Het framework zet die bit zelf: `FB_Trajectory_Montech.ExecuteBreakpoint` op breaks, en `FB_Cyclus` op stap 0/9000/60010 (telkens FALSE). Tussen breaks schrijft niets die bit.

**Why:** er bestaat geen kant-en-klare "pauze cyclus"-ingang; `FB_Cyclus.in_bStepByStep/in_bNextStep` zijn niet bedraad (stap 1140 wordt nooit aangesprongen).

**How to apply:** in dit project toegevoegd: `PROJ_Pecker.xPauzeCyclus` (BOOL) + een OR-regel bovenaan actie `Trajectory_Spider_1` (draait ná `Cyclus_Spider_1`, vóór `fbTrajectory[1]`):
`IF xPauzeCyclus AND q_bStartCyclus AND NOT q_bStopCyclus THEN i_xPause:=TRUE; END_IF`. Enkel OR-en (nooit FALSE forceren) zodat break-/stoplogica pauze kan opheffen; niet tijdens stoppen, anders blokkeert het bewegen naar de stoppositie. Het is een hold, GEEN veilige stop (gebruik daarvoor stop/`EmergencyStopAllAxes`). Er is bewust géén HMI-knop toegevoegd.

Vacuum bij opname (`Q_VacuumAan = fbGrijper[1].out_Q_KamerActief[1,1]`) komt enkel via een trajectory-bit `KamerGrenzen[1,1].wBitNr`, gezet tijdens opname (gate: `in_bSimulatieActief=FALSE` én `dwOpnameConfig_Outputs`). Zie [[codesys-mcp-edit-tools]].
