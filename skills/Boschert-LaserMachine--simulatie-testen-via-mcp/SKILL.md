---
name: Boschert-LaserMachine--simulatie-testen-via-mcp
description: BoschertCNC2.exe (HMI) en de CODESYS-PLC in simulatie zelfstandig testen met de MCP-tools PcApp (UI-automatisering), boschert (GetState/GetCommStruct), CodesysServer (ReadVariables/WriteVariables/ChangeCode/Compile/LoginToPLC op poort 52301) en DiagViewer (bron m4020) - app starten/afsluiten/bouwen, job laden en starten, voetpedaal simuleren (Gi_xFootPedal), PLC-stappen en G-codevoortgang volgen, Virtual_Portal-sensor (skeletsensor, loader links) in de simulatie, en alle valkuilen (pipe bezet door achtergrondtaak, popups niet in screenshots, wait_for-ruis, lange ReadVariables als timer). Gebruik bij elke testrun van een cyclus/joblist/loader via MCP of als een MCP-tool vreemd gedrag toont.
---

# BoschertCNC + PLC-simulatie testen via MCP

Verwant: [[Boschert-LaserMachine--joblist-automatisch-doorlopen]], [[Boschert-LaserMachine--portalloader-kinematics]] (skeletstappen 5000-5200), [[Boschert-LaserMachine--ontwikkelomgeving-valkuilen]].

De machine draait in **simulatie** (header "VIRTUAL MODE - CMPL 4020", PLC virtueel via `Virtual_*` acties in `HWCopy_Inputs`): alles is veilig om te starten/stoppen. Een plaat van ~100 figuren duurt ~22-28 minuten (G-code ~18000-35000 regels); 5 platen ~2 uur.

## App starten, bouwen, afsluiten
- Afsluiten: runscherm/jobscherm -> `pict_Home` (menu, bovenste icoon) -> `pict_Exit`. De exe moet dicht zijn voor een build (anders MSB3027/MSB3021 "locked by BoschertCNC").
- Bouwen: `"C:\Program Files\Microsoft Visual Studio\2022\Professional\MSBuild\Current\Bin\MSBuild.exe" "BoschertCNC - WithLib.csproj" -p:Configuration=Debug -v:m -nologo` (zie ontwikkelomgeving-skill; filter op `error`, niet op `" error "`).
- Starten: `Start-Process .\BoschertCNC2.exe -WorkingDirectory <bin\Debug>` en ~25 s wachten. De app blijft ingelogd.
- Job laden: `pict_Open` (jobscherm) -> modale `Frm_Dialog` -> `set_text touchEditBox_FileName <pad>.JOB` -> `press btn_Open` -> `press Cmd_Start`. Opnieuw laden zet alle Done-tellers op 0.

## PcApp-tool (UI van BoschertCNC2.exe)
- `press` voor `UC_Button`/`Button`/`MyButton`; `click` voor PictureBox; `check` voor checkbox/radio (`UC_CheckBox`, `UC_RadioButton`, niet `click`); `set_text` op `MyTouchEditBox` (parameter heet `value`, niet `text`).
- Dubbele namen: gebruik `Form.control` (bv. `Popup_Clamps.Cmd_Stop`, `Frm_RunForm.Cmd_Stop`, `Frm_RunForm.pict_Home`).
- `forms` toont open formulieren. Er staat **altijd** een verborgen `Frm_MessageBox` met tekst " test" in de lijst (ook als niets zichtbaar is) -> niet als stopconditie gebruiken in `wait_for`.
- **Popups verschijnen niet in screenshots**; gebruik `forms`, `get_text`, `find`, `controls`. `find <tekst>` zoekt in labels (bv. `lbl_Msg` van een MessageBox). `message_box` toont alleen echte Windows-dialogen.
- `wait_for control=lbl_Footer_Status pattern=... timeoutSeconds=... stopOnForms=...` volgt de statustekst. Het geeft de **volledige history** terug (veel tokens) en logt elke poll als `TestHook:` in het DiagViewer-log. Gebruik zo weinig mogelijk en met een precies patroon.
- **Wordt een PcApp-call na ~120 s naar de achtergrond verplaatst** (taak-id in het bericht), dan blijft de TestHook-pipe bezet: alle volgende PcApp-calls geven "pipe 'Laser_TestHook' does not answer ... another client". Stop zo'n taak met `TaskStop`. Houd `timeoutSeconds` daarom < 120.
- Footerfout wissen: `mouse lbl_Footer_Status`. Grid "Done"-kolom: modale `Frm_Numeric` (`cell`, `Cmd_Button_Clear`, cijfers, `Cmd_Button_Accept`).
- `sequence` met regels als `press Popup_Continue.Cmd_NextFig` (parameter `steps`, `arrowMs=0`) voert snel een reeks uit.
- Opgelet: PcApp stuurt de app aan die op dat moment draait. Draait de app in een sessie van de gebruiker (bv. in Visual Studio), druk dan niet zelf op knoppen en sluit hem niet af zonder te vragen.

## boschert-MCP
`GetState`: scherm, status, `loaderActive`, `chosenBolt`, `stStatus` (o.a. `xClampsClosed`, `xPlateCoupled`, `iExecutedCompletely(_ACK)`, `stGCode.diFigNr`), `exportFile`/`gcodeFile` paden. `GetCommStruct name="Machine Loader Comm" path="stSettings"` toont loaderinstellingen (`xEnable`, `xVirtual`, `stOptions.xLoaderLeft`).

## CODESYS-MCP (poort 52301, project `CombiLaser4020_ME2.2.2_V2.26.0.1_Temp`, application `Boschert_CNC.Application`)
- `ReadVariables`: `applicationName=""`, `variables` = komma-gescheiden string (`"STAT[1].lrPosition,PRG_PortalLoader.uiStepNr"`), `count`, `intervalMs`. `WriteVariables`: `variables` = JSON-array `[{"name":"GVL_IO.Gi_xFootPedal","value":"TRUE"}]`.
- **Timer-truc:** `ReadVariables` met `count=2`, `intervalMs=800000` blokkeert ~13 min en geeft daarna 2 metingen; na 120 s wordt het een achtergrondtaak en komt er een melding. HttpClient-timeout 900 s (>~14 min werkt niet).
- Bruikbare variabelen: `GVL_Motion_Variables.G_fbUserCodes.udiStepNr` (UC-stap, bv. 200050 = wacht op loader-vraag, 410070 = loaderstap), `G_stMachine.stStatus.stGCode.diFigNr / udiLineNr`, `PRG_PortalLoader.uiStepNr` (8510 = wacht op MessageBox-antwoord), `PRG_PortalLoader.lrPosX_Skeleton`, `STAT[1].lrPosition` (as X = index 1; `CONFIG[1].stMotion.lrMinPosition` = -1486,47, `lrMaxPosition` = 4216,53), `CMD[1].q_asDiag[]` (diagnostische lijst van as X: elke StartAbs met positie en bron-POU/regel - zeer nuttig), `GVL_IO.Gq_xClamps`, `GVL_IO.Gi_xSensorSkeletonDetection`.
- **Voetpedaal simuleren** (klemmen open/dicht): `GVL_IO.Gi_xFootPedal = TRUE`, daarna `FALSE` (korte puls = toggle `Gq_xClamps` in `PRG_Main.Logic_active`; >= 3 s = alles uit). Gebruik dit om een plaat uit de klemmen te halen voor een schone start.
- **PLC aanpassen:** `ChangeCode` (pad zoals `Application;9_Main;IO;HWCopy_Inputs;Virtual_Portal`) -> `Compile` -> `LoginToPLC` (doet online change, PLC blijft draaien) -> `SaveProject`. Veel code staat > 15 KB: `GetCode` schrijft dan een JSON-bestand weg (lees `[0]["Code"]`).

## Simulatie van de skeletsensor (Virtual_Portal)
`Gi_xSensorSkeletonDetection` was alleen `TRUE` voor `X > Xmax-150` (loader rechts). Bij loader links trekt de loader het skelet naar lagere X; `PRG_PortalLoader` stap 5005 rijdt X naar `lrPosX_Skeleton` (= `cmdX + gripperPos + sensorToGripper - 10`, gezien -1143,96) en nudget bij "missed plate" 20 mm terug. Aangepast (online, opgeslagen in het CODESYS-project, niet in de C#-repo):

```
Gi_xSensorSkeletonDetection := ((NOT G_stMachineLoader.stSettings.stOptions.xLoaderLeft) AND (STAT[ax.X].lrPosition>CONFIG[ax.X].stMotion.lrMaxPosition-150))
  OR (G_stMachineLoader.stSettings.stOptions.xLoaderLeft AND (PRG_PortalLoader.uiStepNr>=5000) AND (PRG_PortalLoader.uiStepNr<5100)
      AND (STAT[ax.X].lrPosition<PRG_PortalLoader.lrPosX_Skeleton+150));
```
Loader links: sensor wordt gepasseerd 150 mm voor de doelpositie (spiegel van rechts); alleen actief tijdens de zoekstappen zodat hij in rust nooit waar is. De 150 mm is een keuze naar analogie met rechts, niet uit een tekening. Zie de code in stap 5005: bij `Gi_xSensorSkeletonDetection=TRUE` bij start trekt de loader `X-200` terug ook bij loader links (mogelijk een fout voor links; niet nagegaan).

## Schone teststart (na een afgebroken run)
1. `Cmd_ResetErrors`, `Cmd_Enable` (runscherm); `cmd_RecoverPortal` ("P") of in de loader-MessageBox `cmd_Abort`.
2. Klemmen open via voetpedaalpuls.
3. Job opnieuw laden en starten.
Oude toestanden na een gedode app: "axis not enabled", "portal waiting for recovery", loader-melding "Cannot place piece from machine : no piece on gripper".

## DiagViewer
`fetch_diagviewer_data connection="local" source="m4020"` (UTC; **niet realtime**: logregels komen vertraagd; `expression` leeg = alles, parameters `start`/`end`, `limit`). De HMI schrijft via `Program.Log.Add`. Bron `realtime` gaf geen PLC-regels terug; later gaf `get_diagviewer_sources` een fout (Lucene-map ontbreekt). Zoek-expressies op losse woorden vinden lange logregels met punten niet altijd (`Popup_Clamps.ExecuteContinueClicked` zocht ik via lege expressie + tijdvenster).

## Geanalyseerd
PcApp/boschert/CodesysServer/DiagViewer MCP-gedrag zoals gebruikt in november 2026; PLC: `Application;9_Main;IO;HWCopy_Inputs;Virtual_Portal`, `PRG_FastTask` (skeletsensor-capture), `PRG_PortalLoader` (stap 5000-5200, 8500-8520), `FB_UserCode.ExecuteCode` (200000-200070).
