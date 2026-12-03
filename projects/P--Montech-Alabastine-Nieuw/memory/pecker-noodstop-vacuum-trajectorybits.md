---
name: pecker-noodstop-vacuum-trajectorybits
description: Bij noodstop het vacuum/grijper-kleppen afzetten via q_dwTrajectoryBits in Grijper_Spider_1
metadata: 
  node_type: memory
  type: project
  originSessionId: 83b697c6-6340-4fbe-af06-6f744b7c9ac1
---

Vacuum uitzetten bij noodstop op de Pecker (Spider). Noodstop-signaal = `I_EMCY_OK` (TRUE = OK / niet ingedrukt; gebruikt in `StartenEnStoppen_Spider_1` als `in_I_Noodstop_OK`).

In `PROJ_Pecker → Grijper_Spider_1` staat vóór de `fbGrijper`-aanroep:
```
IF NOT I_EMCY_OK THEN
    stTrajectory[ENUM_Manipulator.Spider].stTraj_Automotion.q_dwTrajectoryBits := 0;
END_IF
```
`fbGrijper` leest die trajectory-bits (via `in_pfbTrajectory`) en zet daaruit `out_Q_KamerActief[r,c]`; `Q_VacuumAan := out_Q_KamerActief[1,1]`. Bits op 0 → alle kamers af → vacuum uit. Elke scan herhaald zolang noodstop actief. Toegevoegd juni 2026.

Trajectory-bits worden normaal gezet via `...stTraj_Automotion.SetTrajectoryBits(i_iBitNr,i_xStatus)` (o.a. in `FB_Cyclus.Breaks`). Zie ook [[pecker-meerlagig-stapelpatroon]].
