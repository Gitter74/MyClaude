---
name: as-infinite-swlimit-en-velocityjog
description: Oneindige as (bInfinite) schakelt SW-limieten NIET uit; manuele velocity-jog ontbrak in FB_AxeMontech_Sercos_LMC
metadata: 
  node_type: memory
  type: project
  originSessionId: 0c8ad487-eaa7-44a7-946c-b296e3d73744
---

Montech-motion (Pecker_ME21_20/21), twee samenhangende feiten over de stAxeMontech-assen:

**1. "infinite" ≠ "geen software-limieten."** `stConfig.stScaling.bInfinite` → enkel `xInfinite` (modulo/endless positieweergave). De SW-eindlimieten `rMinimumPosition`/`rMaximumPosition` worden in `FB_AxeMontech_Sercos_LMC.AxisSettings_To_Config` + `Config_Montech_To_Automotion` ONVOORWAARDELIJK doorgegeven naar `stMotion.lrMin/lrMaxPosition` en door de AXM bewaakt. Een relatieve beweging voorbij rMaxPosition geeft dus in automaat een SW-limit fout (16#A302 pos / 16#A303 neg), ook al staat de as op infinite. Endless geldt enkel in manual mode (`xEndLessInManualOPmode:=TRUE` in Init). Workaround die werkt in automaat: `rMinimumPosition = rMaximumPosition = 0` (nul-venster = limieten uit; `Check_rMinMaxPosition` keurt enkel min>max af).

**2. Manuele jog met min=max: velocity-jog.** `FB_AssenManueel` stap 100/200 doet bij min≠max een absolute move naar rMax/rMin (`bStartAbs`), maar bij min=max een continue velocity-jog via `stCmd.sintStartVel:=1/-1` (stop via `bStop`, stap 900). `sintStartVel`↔`etStartVel` werd echter NIET omgezet in `FB_AxeMontech_Sercos_LMC` (wel in CAN-LMC/LXM62). Op 2026-06-26 toegevoegd in beide Convert-methodes (mirror CAN-LMC), zodat manueel bewegen werkt met min=max=0. Geldt voor alle Sercos-LMC-assen; assen met min<max ongewijzigd.

Zie [[codesys-mcp-edit-tools]] voor de GetCode-storing waardoor code via RunScript gelezen/bewerkt moest worden.
