---
name: project_combi_loader_messagebox_transstrings
description: Loader-messagebox bleef leeg op frontend — ontbrekende sMessage_PL/sStatus_PL kopieerregels in PRG_COMM.TransStrings (Combi 52301)
metadata: 
  node_type: memory
  type: project
  originSessionId: cfd3b514-f881-4fd1-9ddc-54861ef4ba52
---

Op 2026-07-17: in CombiLaser (`CombiLaser4020_ME2.2.2_V2.22.0.9`) toonde de PortalLoader-messagebox geen tekst op de frontend, terwijl de werkende FiberLaser (`FiberLaser_ME2.2.2_V2.21.0.2_temp`) dat wél deed.

**Oorzaak:** `PRG_COMM.TransStrings` mist(te) de twee slotregels die de vertaalde loader-teksten naar de frontend-structs kopiëren. De FOR-lus vertaalt `G_asTransStrings[sMessage_PL]` → `G_asTranslatedStrings[sMessage_PL]`, maar zonder de eindkopie blijft `G_stMachineLoader.stCommand.stMessageBox.sMessage` leeg.

**Keten loader-messagebox:** PRG_PortalLoader (step 8500...) schrijft token in `G_asTransStrings[ET_TransStrings.sMessage_PL]` → TransStrings FOR-lus vertaalt → **eindkopie** `G_stMachineLoader.stCommand.stMessageBox.sMessage := G_asTranslatedStrings[sMessage_PL]` → HMI leest `G_stMachineLoader.stCommand.stMessageBox`.

**Fix (toegevoegd onderaan TransStrings, na PCCOMM_Stat_sError-regel):**
```
IF (G_asTranslatedStrings[ET_TransStrings.sStatus_PL]  <> G_stMachineLoader.stTeachMode.sLoaderStatus)      THEN G_stMachineLoader.stTeachMode.sLoaderStatus      := G_asTranslatedStrings[ET_TransStrings.sStatus_PL];  END_IF
IF (G_asTranslatedStrings[ET_TransStrings.sMessage_PL] <> G_stMachineLoader.stCommand.stMessageBox.sMessage) THEN G_stMachineLoader.stCommand.stMessageBox.sMessage := G_asTranslatedStrings[ET_TransStrings.sMessage_PL]; END_IF
```
Compileert schoon, project opgeslagen. Nog niet gedownload (machine in RUN).

**Let op:** de loader-global heet `G_stMachineLoader` (niet `G_stMachine_PL`). De hoofdmachine-messagebox is `G_stMachine.stMessageBox` + `G_fbMessageBox`; de loader heeft zijn eigen `G_stMachineLoader.stCommand.stMessageBox`. `PRG_StudWelding_*`-transregels zijn Combi-only en horen NIET in de Fiber-versie. Zie [[project_fiber_combi_merge_313xxx]].
