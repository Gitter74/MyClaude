---
name: project-combi-stoploader-missing-handler
description: "Combi 52301: stCommand.xStopLoader (+xStopLaser) werkte niet — hele stop-handler ontbrak in PRG_PC_Commands t.o.v. FiberLaser 52302; fix toegevoegd, compileert, NIET opgeslagen (read-only)."
metadata: 
  node_type: memory
  type: project
  originSessionId: c855f6f6-91b5-4126-88c7-28a701bf6ecb
  modified: 2026-07-24T12:03:58.154Z
---

Melding 24-07-2026: `G_stMachineLoader.stCommand.xStopLoader` werkt niet in de **Combi** (CombiLaser4020_ME2.2.2_V2.22.0.12), vergeleken met referentie **FiberLaser_ME2.2.2_V2.16.2_temp**.

**Diagnose:** In FiberLaser eindigt `PRG_PC_Commands` met twee handlers "Stop only laser" (`G_stMachine.stCommand.xStopLaser`→`G_xStopAllLaser`) en "Stop only loader" (`xStopLoader`→`G_xStopAllLoader`). Bij de Combi-merge zijn **beide handlers verdwenen** — `stCommand.xStopLoader/xStopLaser` wordt in heel de Combi nergens gelezen. Enkel `PCComm.Cmd.xStopAll`→`PRG_GlobalCmd.StopAll(All)` bestond nog. Op de stop-loader-knop drukken deed dus niets.

De onderliggende keten bestaat wél in Combi (andere architectuur): `PRG_GlobalCmd.StopAll(ET_GlobalCmdAxes.Portal)` → `G_stGlobalCmd.xStopAll[Portal]` → `PRG_Main;Subs;StopAll` → `PRG_PortalLoader.i_xAbort` + loader-assen stoppen. Zie [[project_stglobalcmd_all_index_fix]].

**Fix (toegepast, compileert schoon):** in `Application;9_Main;Sub programs;PC_PLC_COMM;PRG_PC_Commands`, net ná het `PCComm.Cmd.xStopAll`-blok, twee handlers toegevoegd die `PRG_GlobalCmd.StopAll(ET_GlobalCmdAxes.Laser|Portal,__POUNAME(),__POSITION())` aanroepen en de commandobit resetten. Géén `uiStepNr_PCCommand:=9000` (part-stop mag laser-PC-sequentie niet onderbreken).

**BLOKKADE:** Combi-project is **read-only** open → `SaveProject` faalt (lockfile `.project.~u`, zie [[feedback_project_readonly_lockfile.md]]). Wijziging zit alleen in geheugen van de instance; gaat verloren bij sluiten. Project writable heropenen, dan opnieuw toepassen + SaveProject + downloaden/testen.

Terzijde: `xStopCommandPressed` (guard tegen auto-recover na lichtscherm-reset in `ResetNaLichtscherm_Loader`) wordt nergens op TRUE gezet — geldt in béide projecten, aparte kwestie.
