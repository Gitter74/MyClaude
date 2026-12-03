---
name: Boschert-LaserMachine--joblist-automatisch-doorlopen
description: Hoe BoschertCNC (C#) een joblist (meerdere platen, .JOB) automatisch uitvoert - Frm_Joblist Start -> Frm_RunForm, ExecuteCycle met show=false (Popup_Clamps/ShowRepositionPosition in "process"-modus die zichzelf bevestigen), Frm_RunForm.CheckExecutedCompletely (step_ec 0/10/20/30/40, volgende plaat laden, ProcessFigures, Done-teller IncrementExecutionDone), xAutomaticNextCycle, met en zonder PortalLoader (xEnable), en de PLC-vragen die een operator-ingreep vragen (UC stap 200005-200070 "No plate on the machine detected", "Clamps are closed. Continue with the actual plate?", "Please close clamps and press continue"). Gebruik bij: joblist blijft hangen op "Generating execution data", popup blijft staan in automatische modus, Done-teller klopt niet of loopt op, volgende plaat start niet, "Execute next plate", "portal loader has not finished his last cycle".
---

# Joblist automatisch doorlopen (BoschertCNC)

Doel: een job met N platen (elke plaat een item in `Program.JobData.JobItems`) volledig uitvoeren zonder dat de operator iets bevestigt. Met loader (`PlcLoader...stSettings.xEnable`) lukt dat volledig (getest in simulatie, 5 platen, ~2 uur, geen enkele popup). Zonder loader moet de operator per plaat de klemmen met het voetpedaal openen/sluiten (zie hieronder).

Verwant: [[Boschert-LaserMachine--create-exportfile]] (wizard die de klemmenpopup aanroept), [[Boschert-LaserMachine--metalix-klemmen]] (data die de popup automatisch moet kunnen bevestigen), [[Boschert-LaserMachine--simulatie-testen-via-mcp]] (hoe je dit test).

## Het model

```
Frm_Joblist (Cmd_Start)  ->  Frm_RunForm.CmdStartClicked
   -> ExecuteCycle(newStart, ..., show = !JoblistActive)         // joblist => show=false
   -> ProcessMotion.CreateExportFile -> CreateExportFileFigures
        -> Popup_Clamps.ShowClamps(inputInfo.Action = process)   // popup NIET getoond
        -> OnPopupClampsClosed -> (reposition nodig?) ShowRepositionPosition(Action = process)
        -> ... -> End_CreateExportFile -> OnExportFileFinished -> PLC voert uit
Frm_RunForm.CheckExecutedCompletely()  (timer)  -> volgende plaat laden en opnieuw ExecuteCycle
```

`show` is `!JoblistActive`; `Action = showClampsInfo ? ET_PopupAction.show : ET_PopupAction.process` (zowel in `ShowClampsInputInfo` als `ShowRepositioningInputInfo`; `Action` staat in de basisklasse `ShowInputInfoBase`).

### Popup_Clamps in "process"-modus
- Een popup die niet met `Show()` getoond is, is **niet geregistreerd in `Program.CyclicSR`** -> `TriggerTimer` loopt nooit -> de Continue-klik wordt nooit verwerkt. Dat was de oorspronkelijke hang op "Generating execution data...". Daarom roept `ShowClamps` in process-modus `ExecuteContinueClicked()` rechtstreeks aan.
- Automatisch bevestigen gebeurt **alleen** als `conflictFigures.Count == 0` (alle figuren uitvoerbaar met deze klemmen) en `CheckClampPositions()` slaagt. Anders `Show()` (registreert in CyclicSR) en de popup wordt interactief voor de operator (anders eindeloze reposition-lus met dezelfde klemmen).
- `Close()` leegt `input`; na een verwerkte continue moet `ShowClamps` direct `return`-en (anders NullReferenceException op `input.PlateRotation`). Veld `xContinueFinished` (gezet in `Close()`) zegt of de popup echt gesloten is; `xExit = true` alleen dan.
- `ShowRepositionPosition` doet hetzelfde: bij `Action == process` en `CheckRepositionPosition()` ok -> `ExecuteContinueClicked()` zonder popup; anders `Show()`.
- `chk_Metalix.Visible` is `false` zolang de popup niet getoond is. Gebruik het veld `hasMetalixInfo` (gezet in de constructor) om `_continue.useMetalix` te bepalen, anders wordt Metalix stilzwijgend uitgezet (en de Metalix-reposition genegeerd).

### Volgende plaat: Frm_RunForm.CheckExecutedCompletely
Toestandsmachine `step_ec`:

| step | doet |
|---|---|
| 0 | Wacht tot `stStatus.iExecutedCompletely > iExecutedCompletely_ACK`. Dan: `Data.Number_Done++`, bij joblist `JobData.IncrementExecutionDone()` (verhoogt `NumberOfSheetsDone` van `SelectedSheet`). Is `GetFirstSheetToExecute() < 0` -> `ShowExecutedCompletely()` (klaar), anders ACK zetten en `step_ec = 10`. |
| 10 | Zonder loader en klemmen dicht: MessageBox "Open clamps and remove plate" (Ok/Cancel, `ContinueWithNextPlate`) -> step 11. Anders: `xCycleStarted = true`, `xAutomaticNextCycle = true`, volgende plaat bepalen (`GetFirstSheetToExecute`), `JobData.LoadSheet(next)`, **`ProcessMotion.ProcessFigures(Data)`** (zonder dit: "No figures to execute"/"Start aborted" voor plaat 2), step 20. |
| 11 | wacht op de MessageBox; Ok -> **step 10** (niet 20; anders wordt de vorige plaat opnieuw gestart i.p.v. de volgende geladen). |
| 20-40 | wacht `tNextCycle`, `ExecuteCycle(newStart/reStart)`, wacht tot de cyclus loopt. |

Valkuilen die hier gevonden en opgelost zijn:
- `StackInfo.Analyse` (alleen bij `xPortalLoader`) laadde alle platen met `job.LoadSheet(i)` en liet daardoor `SelectedSheet` op de laatste plaat staan -> Done werd bij de verkeerde plaat opgeteld. Moet `LoadSheet(i, true)` (preview) zijn.
- Na de laatste plaat moet `iExecutedCompletely_ACK` ook in de joblist-tak gezet worden, anders blijft de voorwaarde in stap 0 elke timer-tik waar en loopt `Done` op (947 gezien).
- `JobData.LoadSheet(index, preview)`: bij `preview=true` blijft `SelectedSheet` ongewijzigd.

## xAutomaticNextCycle en de PLC-vragen (FB_UserCode.ExecuteCode, stap 200000-200070)

De PLC kiest bij elke cyclus hoe de plaat in de machine komt (`etPlateConfig`):

| Situatie | PLC-gedrag |
|---|---|
| Loader uit (`q_xLoaderEnabled=FALSE`) | oude cyclus: operator sluit klemmen met voetpedaal; melding "Please close clamps and press continue" |
| Loader aan, klemmen dicht (`Gq_xClamps`) | vraagt Yes/No/Cancel "Clamps are closed. Continue with the actual plate?" |
| Loader aan, klemmen open, `G_stMachine.stCommand.xAutomaticNextCycle = TRUE` | haalt automatisch een plaat (`get_plate_by_loader`) |
| Loader aan, klemmen open, `xAutomaticNextCycle = FALSE` en geen vacuum | vraagt "No plate on the machine detected. Can the loader get a new one?" |

`Frm_RunForm.CmdStartClicked` zet `xAutomaticNextCycle = JoblistActive && PlcLoader...stSettings.xEnable` (was altijd `false`; de eerste plaat vroeg dus telkens bevestiging). Plaat 2..N krijgt `true` in `CheckExecutedCompletely` stap 10. Dit is een bewuste keuze: de operator heeft de job gestart; een plaat die al in de gesloten klemmen zit wordt nog steeds gevraagd.

## Loader aanzetten
- Knop `cmd_EnableLoader` op het runscherm zet `PlcLoader.G_stMachine.stSettings.xEnable = true`; blijft bewaard (ook na herstart van de app). `xVirtual` staat in simulatie op `true`.
- Met de loader gelden andere klemgrenzen (zie [[Boschert-LaserMachine--metalix-klemmen]]).

## Stop en herstel
- Stop tijdens een lopende loader-actie laat de portal "niet afgewerkt": volgende Start toont "The portal loader has not finished his last cycle. Press Cancel if you want to finish this first." (Continue/Cancel). Herstel via knop `cmd_RecoverPortal` ("P") op het runscherm.
- Stop terwijl een PLC-MessageBox open staat gaf eenmalig fout `200:163 <779> CNC error` (niet onderzocht). Reset: klik op `lbl_Footer_Status`.
- Na herstart van de app kan "axis not enabled" verschijnen: `Cmd_ResetErrors` + `Cmd_Enable` op het runscherm.
- Recover-popup: zie [[Boschert-LaserMachine--popup-continue-recover]].

## Jobscherm vanuit runscherm
`cmd_ShowStack` opent `Frm_Joblist` met `FrmJoblistComm.RunMode = true`. Dan zijn menuknoppen (`HideMenu`) en werkbalk (xIsBusy) bewust verborgen; de terugknop `cmd_Close` ("Back") is daarom ook zichtbaar in RunMode (`cmd_Close.Visible = !JoblistActive || RunMode`).

## Logging (DiagViewer-bron `m4020`)
Toegevoegd: `ExecuteCycle : type=..., show=..., JoblistActive=...`, `Popup_Clamps.ShowClamps : Action=..., clamps=[...], calculated=[...], metalix=[...]`, `Popup_Clamps.ExecuteContinueClicked : illegal clamp position ...`, `CheckExecutedCompletely : next sheet=...`, `JobData.IncrementExecutionDone : item ...`, `CmdStartClicked : ... xAutomaticNextCycle=...`. Zie [[Boschert-LaserMachine--ontwikkelomgeving-valkuilen]] voor de DiagViewer-valkuilen.

## Niet bevestigd / open
- Zonder loader is de volledige keten niet automatisch (operator opent/sluit klemmen); alleen platen 1-2 zijn zo getest.
- Metalix-data waarvan de klemmen na de reposition buiten de plaat vallen wordt door de app geaccepteerd.
- Er is geen detectie als een cyclus geen voortgang maakt (kan lussen).

## Geanalyseerd
`9_Main/Frm_RunForm.cs` (CmdStartClicked, CheckExecutedCompletely, ContinueWithNextPlate, cmd_ShowStack_Click), `9_Main/Frm_Joblist.cs` (Show, TriggerTimer), `9_Main/Popup/Cycle/Popup_Clamps.cs` (ShowClamps, ShowRepositionPosition, ExecuteContinueClicked, TriggerTimer), `1_Classes/Subs/PathExecution_CreateExportFile.cs`, `1_Classes/Subs/ExecuteCycle.cs`, `1_Classes/Data/JobData.cs`, `1_Classes/Subs/StackingInfoClass_Calculation.cs`; PLC `FB_UserCode.ExecuteCode` (200000-200070). Toestand: november 2026, branch develop.
