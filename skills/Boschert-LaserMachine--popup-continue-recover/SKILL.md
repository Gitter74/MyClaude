---
name: Boschert-LaserMachine--popup-continue-recover
description: De recover-popup Popup_Continue van BoschertCNC (9_Main/Popup/Cycle/Popup_Continue.cs) - cyclus voortzetten na een fout of stop, gestart via de knop Continue in Frm_RunForm; figuur kiezen (actual, previous, next, pick figure, eerste figuur na rotatie), startpunt (positie/begin), "continue with loader pick" (chk_ContinueWithPick, pickFigureIds), en het label lbl_Tool dat toont met welk gereedschap de gekozen figuur verder gaat (Laser / naam pons-tool / Loader). Gebruik bij vragen of wijzigingen aan de recover/continue-popup, PathExecution_ExecuteList.Recover/onRecoverPopupClosed, "portal loader has not finished his last cycle" bij Continue, of wanneer de tool bij een figuur getoond moet worden.
---

# Popup_Continue (recover-popup)

Verwant: [[Boschert-LaserMachine--executionlist-to-exportfile]] (Recover() schrijft de ingekorte lijst met `;RECOVER`), [[Boschert-LaserMachine--joblist-automatisch-doorlopen]] (stop/herstel), [[Boschert-LaserMachine--usercodes]].

## Wanneer verschijnt hij
Na een fout of Stop kan de operator in `Frm_RunForm` op **Continue** (`Cmd_Continue`) drukken (naast Start). Eerst volgt eventueel de vraag "The portal loader has not finished his last cycle. Press Cancel if you want to finish this first." (Continue/Cancel; `CheckRecoverPortalBeforeRestart`). Bij Continue opent `Popup_Continue`. `Cmd_Start` start een nieuwe cyclus.

## Wie roept hem op
`PathExecution_ExecuteList.cs` (Recover, rond de bouw van `figureList`): doorloopt `executionList.List` en maakt:
- `figureList`: alle figuren (uit `FiguresClass.newFigures`, `PunchingClass.Figures`, `StudWeldingClass.Figures`), evt. geroteerd.
- `pickFigureIds`: figuur-id's met een loaderpick erna (`tag.LoaderInfo != null` en loader `xEnable`).
- `figureToolNames` (`Dictionary<int,string>`): ponsfiguren -> naam van `Program.ToolSettings.FindToolByID(punch.ToolId)?.Name` (anders "Unknown tool"), studfiguren -> "Stud welding". Laserfiguren staan er niet in.
- `actualFigureNr` (uit `stStatus.stGCode.diFigNr`; > 0 bezig, < 0 laatst afgewerkte -> volgende figuur gezocht), `actualPointNr`, `firstFigIDAfterPlateRotation`.
Daarna `popup_Continue.Show(plate, figureList, actualFigureNr, actualPointNr, firstFigIDAfterPlateRotation, MachineVisualistion.GetActualPositionOnPlate(), pickFigureIds, figureToolNames, onRecoverPopupClosed)`. Bij `automatic` (geen popup) roept de code `onRecoverPopupClosed` rechtstreeks aan met de actuele figuur.

## Bediening
| Knop | Effect |
|---|---|
| `Cmd_ActualFig` | terug naar de actuele (laatst bezig zijnde) figuur |
| `Cmd_PreviousFig` / `Cmd_NextFig` | vorige/volgende figuur in `figureList`; vorige niet toegestaan als `tag.ClampID` kleiner is dan `iClampsID` (andere klemposities; `tNoPreviousFigure` toont melding) |
| `Chk_GetFigure` | figuur kiezen door in de tekening te klikken (dichtstbijzijnde) |
| `Chk_GetPosition` / `Cmd_TakeActPos` / `Cmd_StartFromStop` / `opt_UseStartPoint` / `opt_FromBegin` | startpunt op de figuur |
| `cmd_FirstFigureAfterRotation` | springt naar de eerste figuur na een plaatrotatie (zichtbaar als `firstFigIDAfterPlateRotation > 0`) |
| `chk_ContinueWithPick` (+ `label3` "(no figure cutting)") | alleen zichtbaar als de gekozen figuur in `pickFigureIds` zit; aangevinkt = de figuur niet snijden maar enkel de loaderpick uitvoeren (`pickOnly`) |
| `Cmd_Continue` / `Cmd_Stop` | verwerken via `doContinue`/`TriggerTimer` (CyclicSR); callback `delegateOnPopupClosed(Continue, FigID, PointID, usePoint, X, Y, pickOnly)` |

## lbl_Tool (toegevoegd)
`UpdateToolLabel()` (aangeroepen in `RefreshDrawing()` en bij `chk_ContinueWithPick.CheckedChanged`):
- `chk_ContinueWithPick.Visible && Checked` -> "Loader"
- anders `figureToolNames[newFigureNr]` (pons-toolnaam of "Stud welding")
- anders "Laser".
Het label staat in de designer; de gebruiker heeft het zelf verplaatst naar `tableLayoutPanel2` (rij 2, kleur LightCoral). De designer-bestanden (`*.Designer.cs`) zijn Latin-1 met CRLF (zie [[Boschert-LaserMachine--ontwikkelomgeving-valkuilen]]).
Getest met een laserjob: "Laser" bij gewone figuren, "Loader" bij aangevinkte pick. Het pons-pad is niet getest (geen ponsjob beschikbaar).

## Testen via MCP
Run starten, tijdens het snijden `Frm_RunForm.Cmd_Stop`, dan `Frm_RunForm.Cmd_Continue`, eventueel `Cmd_Continue2` in de loader-vraag, daarna `Popup_Continue.*` (zie [[Boschert-LaserMachine--simulatie-testen-via-mcp]]). Het eerste figuur met pick lag rond figuur 46 (~46 keer `Cmd_NextFig`). Stop met `Popup_Continue.Cmd_Stop`.

## Geanalyseerd
`9_Main/Popup/Cycle/Popup_Continue.cs` en `.Designer.cs`, `1_Classes/Subs/PathExecution_ExecuteList.cs` (Recover, onRecoverPopupClosed), `1_Classes/Subs/GenerateFigures.cs` (TagInfo.LoaderInfo/ClampID). Toestand: november 2026.
