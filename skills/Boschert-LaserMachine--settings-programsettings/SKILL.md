---
name: Boschert-LaserMachine--settings-programsettings
description: Alle instellingen van ProgramSettings in het BoschertCNC PC-programma (Settings.xml) - algemene programma-instellingen, controller-IP, MachineType, blending, Debug, FlyCut, Cycle, Camera, RemoteIO, afvalbak-programma's (BinPrograms) en snelheid-per-gewicht. Per instelling wat ze doet, eenheid, in welk scherm ze aangepast wordt en welke code ze gebruikt. Gebruik deze skill zodra je moet weten wat een ProgramSettings-veld betekent (BlendingZone, BlendingAngle, EnableFlyCut, ActivateWaste, UseFileStopHeights, LiftZInFlyCut, HeightSensorCalibration, OpenClampsAtEnd, TestMode, CartesianMode, WorkOffline, RemoteIO.Port, BinPrograms, VelocitytByWeight, ...), waar je het instelt of waarom een cyclus zich anders gedraagt door een programma-instelling. De settings uit de communicatieklassen (SOMM_*, stSettings van de PLC) staan hier NIET in.
---

# BoschertCNC - ProgramSettings (`Settings.xml`)

`ProgramSettings` (`1_Classes/Settings/ProgramSettings.cs`, namespace `BoschertCNC._9_Main.Settings`) is de **PC-kant** van de machineconfiguratie: gedrag van het PC-programma en van de cyclus-generatie. Het is één static singleton: `Program.Settings`. De PLC-instellingen (`Program.PlcLaser.G_stMachine.stSettings...`, tags als `stCycle.*`, `stMechanics.*`, `stOptions.*`) horen er **niet** bij - dat zijn communicatieklassen, ergens anders beschreven.

Verwante skills: [[Boschert-LaserMachine--settings-cuttingsettings]], [[Boschert-LaserMachine--settings-studwelding]], [[Boschert-LaserMachine--settings-toolsettings]].

## Opslag en laden

| Wat | Waar |
|---|---|
| Bestand | `<ApplicationPath>\Settings\Settings.xml` (`FILES.SettingsFile`, gedefinieerd in `BOSCHERT_Common/0_ProgramSettings/Files.cs`) |
| Laden | `Program.cs` bij opstart: `LoadSaveObjects.Load(FILES.SettingsFile, Program.Settings)`, daarna `Program.Settings.Check()` en `MachineType = Program.Settings.MachineType` |
| Opslaan | Niet rechtstreeks: code zet `Program.SaveSettings` > 0 (bv. `Frm_Settings.Hide()` zet 2); de timer in `BaseForm.cs` start dan `SaveSettings()` op een thread, die `LoadSaveObjects.Save(FILES.SettingsFile, Program.Settings)` doet en wijzigingen t.o.v. `LastSettings` naar `Program.Log` schrijft |
| Binding aan UI | `ObjectSettings2.PutSettings/GetSettings(controls, Program.Settings)`: het veld `Tag` van een control bevat de propertynaam (bv. `"Cycle.OpenClampsAtEnd"`). Controls met tags als `stCycle...` binden aan de PLC-settings, niet hieraan |
| Interface | `IF_ProgramSettings` (in `BOSCHERT_Common`) bevat enkel het gedeelde deel (BaseDirectory, DataDirectory, MaximizeProgram, LoadLast, TouchScreen, MultiTouchScreen, AutomaticView, DisableLogging, ConvertToInches, LanguageUpdateList, FTP_with_TLS, IPAddress) zodat de gedeelde library er ook bij kan (`Program_Fc.Settings`) |

`Check()` (ook aangeroepen in de constructor) maakt ontbrekende subobjecten aan: `Debug`, `FlyCut`, `Cycle`, `Camera`, `RemoteIO` (nieuw met `Port = 8090`), vult `BinPrograms` aan tot 21 items (index 0 t/m 20) en sorteert `VelocitytByWeight`.

## Waar past de gebruiker ze aan (schermen)

| Scherm (bestand) | Toegang | Bevat |
|---|---|---|
| Algemene instellingen - `UC_FrmSettings_General_General` (Common) | settingsscherm `Frm_Settings` | `IsAzerty`, `MaximizeProgram`, `Debug.WorkOffline`, `TouchScreen`, `MultiTouchScreen`, `LoadLast`, `DataDirectory`, `BaseDirectory`, `IPAddress`, `Camera.*`, `ConvertToInches`, `FTP_with_TLS` |
| Machine settings > General - `UC_MachineSettings_General` | `Frm_Settings` | `BlendingZone`, `BlendingAngle`, `Cycle.RunIn_Radius`, `Cycle.RunIn_Distance`, lijst snelheid-per-gewicht, knop naar de bin-programma's (`Popup_BinPrograms` / `BinConfig`); dezelfde control bevat ook PLC-velden (`stCycle.*`, ...) die niet in dit bestand staan |
| Manufacturer - `UC_MachineSettings_Manufacturer` | `Frm_Settings`, vraagt paswoordniveau *manufacturer* (`MenuChangeRequest`) | `MachineType`, `DisableLogging`, `Debug.TestMode`, `Debug.ConfirmTestMode`, `Debug.CartesianMode`, `RemoteIO.Enable`, `RemoteIO.Port` |
| Paswoorden en licenties - `UC_FrmSettings_Password_and_Licences` (Common) | `Frm_Settings` | tweede checkbox `Debug.TestMode` (naast de Manufacturer-pagina) |
| Expert-popup - `Popup_Expert` | vanuit `Frm_Mainform` en `Frm_RunForm` | `FlyCut.EnableFlyCut`, `FlyCut.ContinuousLines(+_MinRunInDistance)`, `FlyCut.ContinuousFigures(+_MinRunInDistance)`, `Debug.ZoomAsScrollbar`, `Debug.CustomScaling`, `Debug.ZoomMinimum/Maximum` |
| Cyclusmenu in `Frm_RunForm` (paneel `panel_Menu3`) | operator | `Cycle.ActivateWaste`, `Cycle.RetryOnTipTouch`, `Cycle.OpenClampsAtEnd`, `Cycle.AutomaticlyStartNextPlate`, `Cycle.QualityControlForEveryNewPlate`, `Cycle.HeightSensorCalibration`, `Cycle.NozzleCleaning`, `Cycle.LiftZInFlyCut`, `Cycle.UseFileStopHeights`, `AutomaticView` |
| Menu in `Frm_Mainform` (paneel `panel_Menu3`) | operator | `ClearOnLoadData`, `Cycle.ArraySortMethod`, `Cycle.ArraySortDirection` (radioknoppen), checkbox `Chk_ExecutePunchingFirst` |

Bij het verlaten van `Frm_Settings` (`Hide()`): als `Program.EnableDebugMode` niet actief is, worden `Debug.CartesianMode`, `Debug.ZoomAsScrollbar` en `Debug.CustomScaling` automatisch op `false` gezet. Debug-vlaggen overleven een verlaten van het scherm dus alleen in debugmodus.

## Algemene instellingen

| Property | Type | Betekenis / effect | Gebruikt door |
|---|---|---|---|
| `BaseDirectory` | string | Basismap van het programma (instelbaar); geen lezer gevonden buiten het settingsscherm | UI |
| `DataDirectory` | string | Startmap van alle open/opslaan-dialogen voor tekeningen, tools en bin-export (`OpenFileDlg.InitialDirectory`) | `Frm_Mainform`, `UC_DataList`, `BinConfig`, `Frm_ToolParameters_new`, `UC_ToolParameters` |
| `MaximizeProgram` | bool | Bepaalt of het hoofdvenster bij opstart gemaximaliseerd wordt (`if (!MaximizeProgram)` in `BaseForm.cs` ~353; welke tak wat doet niet nagekeken) | `BaseForm.cs` |
| `LoadLast` | bool | Laatst gebruikte data (plaat/figuren) automatisch laden bij opstart van het hoofdscherm | `Frm_Mainform` |
| `TouchScreen` | bool | Touchscreen-modus van de UI (toetsenbord/bediening). Meest gebruikte instelling (20 verwijzingen); de exacte effecten per scherm zijn niet allemaal nagekeken | overal in de UI |
| `MultiTouchScreen` | bool | Multitouch (pinch-zoom) op het tekenvenster | `drawWindow.MultiTouch` in `Frm_Mainform`, `Frm_RunForm` |
| `AutomaticView` | bool | Automatisch schakelen tussen stukweergave en machineweergave tijdens de cyclus | `Frm_RunForm` |
| `DisableLogging` | bool | Zet logging naar DiagViewer uit | `Diagnostics.cs` (Common) |
| `ClearOnLoadData` | bool | Bij het laden van een nieuw bestand (behalve figuurdata) eerst alle figuren wissen | `Frm_Mainform` |
| `IsAzerty` | bool | Azerty-layout voor het on-screen toetsenbord; enkel een instelling, geen andere lezer gevonden | UI |
| `FTP_with_TLS` | bool | FTP naar de controller met TLS (`Pd3Control.SetCredentials(..., FTP_with_TLS, ...)`) | `BaseForm.cs`, `Frm_Home` |
| `IPAddress` | string | IP-adres van de controller (LMC); bij verandering krijgt `Pd3Control.IPAddress` het nieuwe adres | `BaseForm.cs`, `Frm_Home`, `MenuForm` |
| `MachineType` | `ET_MachineType` | `Undefined=0, LaserMachine=1, CombiLaser=2, MPL4020=3, CU_Profi=10, CU_Master=11`. `IsCombi()` = CombiLaser of MPL4020. Bepaalt o.a. of tools en toolpost geladen worden en welke `Frm_RunForm_Machine_*` gebruikt wordt. Wordt bij opstart in `Program.MachineType` gezet | `Program.cs`, overal |
| `ConvertToInches` | bool | Getter geeft altijd `false`, setter doet niets: inches-omzetting is in dit programma uitgeschakeld | - |
| `LanguageUpdateList` | `List<LanguageUpdateData>` | Lijst voor het overzetten van taalbestanden naar de PLC (`Languages.TransferLanguagesToPlc`); inhoud van `LanguageUpdateData` niet zelf doorgelezen | `Popup_Languages` (Common) |

## CNC-blending

| Property | Betekenis |
|---|---|
| `BlendingZone` | Maximale afstand tussen 2 opeenvolgende elementen (lijnen, bogen, ...) om ze zonder stoppen uit te voeren (helptekst in het scherm) |
| `BlendingAngle` | Maximale hoek tussen 2 opeenvolgende elementen om ze zonder stoppen uit te voeren; het scherm zegt dat 0 blending uitschakelt |

Bij het starten van een cyclus (`ExecuteCycle.cs`) wordt `Program.Pd3Control.BlendingAngle/BlendingZone` uit deze twee waarden gezet. Eenheden staan niet in het scherm (afstand: vermoedelijk mm, hoek: vermoedelijk graden - niet bevestigd).

## `Debug` (`ProgramSettings_Debug`)

| Property | Effect |
|---|---|
| `WorkOffline` | Werken zonder controllerverbinding: Startknop in `Frm_RunForm` blijft zichtbaar zonder verbonden assen, `Program.WorkOffline` wordt bij opstart gezet uit deze waarde, `ToolPost` wordt dan uit het lokale bestand geladen |
| `TestMode` | `Pd3Control.VirtualMode = TestMode` (virtuele controller/simulatie) |
| `ConfirmTestMode` | Als `TestMode` aan staat, vraagt het programma bij opstart: doorgaan in testmodus (Ja), doorgaan in echte modus (Nee, zet `TestMode` af) of afsluiten (Annuleren) |
| `CartesianMode` | Cartesische kinematica in plaats van de Boschert-machinekinematica: beïnvloedt figuurgeneratie (`GenerateFigures`), exportbestand (`PathExecution_CreateExportFile/ExecuteList`) en de machine-weergave in de `Frm_RunForm_Machine_*`. Zie [[Boschert-LaserMachine--kinematics]] |
| `ZoomAsScrollbar`, `CustomScaling`, `ZoomMinimum`, `ZoomMaximum` | Weergave-opties van het tekenvenster (Expert-popup); de bijhorende code in `Frm_Mainform` staat in commentaar, dus mogelijk zonder effect |

## `FlyCut` (`ProgramSettings_FlyCut`)

Vliegend snijden: figuren worden uitgevoerd zonder dat de Z-as telkens stopt.

| Property | Effect | Eenheid |
|---|---|---|
| `EnableFlyCut` | Master-schakelaar. `GenerateFigures`: als uit of als `ContinuousFigures` aan staat worden figuren normaal in de lijst gezet; `AddFigureToExecutionList(..., EnableFlyCut)`; `PathExecution_ExecuteList` gedraagt zich anders als het aan staat | - |
| `ContinuousFigures` | "Create continuous figures": opeenvolgende figuren worden aan elkaar gekoppeld via een verbindingslijn (afgeleid uit `GenerateFigures.cs` ~236-460) | - |
| `ContinuousFigures_MinRunInDistance` | Minimale aanloopafstand van de verbindingslijn: het tussenpunt ligt op deze afstand verlengd langs de richting van het einde van figuur 1 en het begin van figuur 2 (`GenerateFigures.cs`) | tekening-eenheid (mm) |
| `ContinuousLines` | "Combine lines": rechte lijnen worden gecombineerd, actief als `EnableFlyCut && ContinuousLines` | - |
| `ContinuousLines_MinRunInDistance` | Aanloop/uitloop: het startpunt wordt `-afstand` in X verschoven en het eindpunt `+afstand` | tekening-eenheid (mm) |

## `Cycle` (`ProgramSettings_Cycle`)

| Property | Effect (bevestigd in code) |
|---|---|
| `ActivateWaste` | Afvalafhandeling actief: `PathExecution_ExecuteList` bepaalt per figuur de afvalbak (`ET_WasteBin`) en schrijft de bin-programma's uit (zie BinPrograms). Niet voor marking en filmburning; niet als de loader gebruikt wordt (`!usedLoader`) |
| `RetryOnTipTouch` | Bij TipTouch tijdens de cyclus: `Frm_RunForm` (regel ~1110) herstelt en probeert opnieuw als dit aan staat; als uit gaat hij niet automatisch opnieuw |
| `UseFileStopHeights` | Na elke figuur naar de Z-hoogte uit het CAD/CAM-bestand gaan: schrijft `SETMODE;1;z<StopHeight>` als `TagInfo.StopHeight > 0.001`. Label: "Activate Z stopheight from CADCAM file" |
| `LiftZInFlyCut` | In flycut: Z tussen figuren omhoog (label "Lift Z between figures in flycut mode"). In `PathExecution_FlyCut`: `mode = (eerste figuur of UseFileStopHeights of LiftZInFlyCut) ? 1 : 20`. Dus `false` = figuren in flycut zonder dat Z omhoog gaat |
| `RunIn_Radius`, `RunIn_Distance` | "Run in/out: radius / distance" in `UC_MachineSettings_General`. In deze repo is geen code gevonden die ze leest (enkel de UI-binding); eenheid niet in het scherm getoond |
| `HeightSensorCalibration` | Schrijft `306` (kalibratie) en `305` (nozzle cleaning) in het exportbestand vlak na de klemmen-usercode `313`, **enkel op `MachineType.LaserMachine`**; `Frm_RunForm` zet ook `stCommand.xEnableHeightCalibration` in de PLC gelijk aan deze waarde |
| `NozzleCleaning` | `Frm_RunForm` zet `stCommand.xEnableNozzleCleaning` in de PLC gelijk aan deze waarde. De controle in het exportbestand (`PathExecution_ExecuteList` ~1208) staat in commentaar |
| `OpenClampsAtEnd` | Klemmen openen als de cyclus klaar is (`PathExecution_ExecuteList` ~1558) |
| `AutomaticlyStartNextPlate` | Bij meerdere platen: volgende cyclus automatisch starten (`Frm_RunForm` ~1339; als `Number_Done >= Number_ToMake` of dit uit staat stopt hij) |
| `QualityControlForEveryNewPlate` | Bij het laden van een nieuw stuk automatisch `stCommand.xQualityControl = true` zetten (`Frm_Mainform` ~458) |
| `ExecutePunchingFirst` | Figuren die in manuele modus voor ponsen zijn toegevoegd worden voor de laserfiguren uitgevoerd. De checkbox `Chk_ExecutePunchingFirst` (tag `Cycle.ExecutePunchingFirst`) bewaart de keuze in `Settings.xml`; `Program.ExecutePunchingFirst` is de runtime-kopie |
| `ArraySortMethod` | `byFigure` (elke figuur volledig, dan volgende) of `byOperation` (per bewerking: laser, pons) bij het sorteren van een array van figuren (`clsData.SortProcessedFigures`) |
| `ArraySortDirection` | `byRow` of `byColumn`: volgorde waarin array-elementen doorlopen worden |

## `Camera`, `RemoteIO`

| Property | Betekenis |
|---|---|
| `Camera.Enable` | Machinecamera gebruiken (in `Frm_RunForm` wordt bij aan een camera-verbinding opgebouwd) |
| `Camera.IPAddress`, `UserName`, `Password`, `CameraNr` | Verbindingsgegevens die in `cameraComm.Settings` gezet worden (`IPAddress`, `Username`, `Password`, `LastChannel = CameraNr`). Het paswoord staat leesbaar in `Settings.xml` |
| `RemoteIO.Enable` | Start bij opstart de RemoteIO-webserver (`Program.RemoteIOServer.Start(Port)`): GSM-toegang tot input/output-status en -bediening |
| `RemoteIO.Port` | TCP-poort van die server; standaard 8090. Het Manufacturer-scherm toont `http://<lokaal adres>:<poort>/` en past wijzigingen meteen toe (`RemoteIOServer.ApplySettings`) |

## `BinPrograms` (afvalbak-sequenties)

- `List<ProgramSettings_BinProgram>` met **21 items**: index 0 is ongebruikt, programma's **1 t/m 20** (`NumberOfBinPrograms = 20`; moet gelijk blijven met `ET_WasteBin` in `clsData`). De UI (`BinConfig`) toont 1..20.
- Een programma heeft `Enable`, `Description` en `Data` = lijst regels (`Cmd` + `Value`). Een programma is enkel selecteerbaar als afvalbak in `UC_CuttingTypes` als `Enable` aan staat; de naam wordt `Description (nr)`.
- Bij het exporteren schrijft `PathExecution_ExecuteList` voor elk **gebruikt** programma per regel `400;P=<nr> CMD=<cmd-nummer> [TimeOut=<ms>] [Msg=[<tekst>]] V=<waarde in kleine letters>  '<cmdnaam>`. Een `TIMEOUT`-regel (en daarna `TIMEOUTMSG`) achter `INP`/`INPINV` wordt niet als aparte regel geschreven maar als `TimeOut=`/`Msg=` aan de vorige regel gehangen.

| Cmd (nummer) | Betekenis van `Value` | Eenheid |
|---|---|---|
| `SPEED`=1 | Snelheid | % |
| `ACC`=2 | Versnelling | % |
| `X_REL`=3, `X_ABS`=4, `Y_REL`=5, `Y_ABS`=6 | Relatieve/absolute verplaatsing van de bin-beweging in X of Y | mm |
| `MSG`=7 | Tekstbericht aan de operator | - |
| `SETOUTP`=8, `RESETOUTP`=9 | Digitale uitgang zetten/resetten (nummer = `byte*8 + bit + 1`, zoals de UI ze opsomt) | - |
| `INP`=10, `INPINV`=11 | Wachten op ingang (of geïnverteerde ingang) | - |
| `DELAY`=12 | Wachttijd | ms |
| `CONTINUE`=13 | Splitspunt: alles erna is de sequentie "na continue" | - |
| `ABORT`=14 | Splitspunt: alles erna is de sequentie "na abort" | - |
| `HEADSUP`=15 | Kop omhoog (waarde in de UI als getal ingevoerd) | eenheid niet getoond |
| `TIMEOUT`=31 | Timeout op de voorgaande `INP`/`INPINV` | ms |
| `TIMEOUTMSG`=32 | Bericht bij timeout (na een `TIMEOUT`) | - |

Codes boven 30 worden niet standaard getoond. `CheckProgram()` valideert: maximaal 1 `CONTINUE` en 1 `ABORT`; na `ABORT` enkel `SETOUTP/RESETOUTP/INP/INPINV/DELAY`; na `CONTINUE` enkel `SETOUTP/RESETOUTP/INP/INPINV/DELAY/ABORT`. Hoe de PLC de `400`-regels uitvoert staat in de usercode-skill, niet hier.

## `VelocitytByWeight` (snelheid per gewicht; let op de schrijfwijze met dubbele t)

- Lijst `ProgramSettings_VelocityByWeight { Weight (kg), VelocityPercent (%) }`, gesorteerd oplopend op gewicht.
- In `Frm_RunForm` wordt het geschatte plaatgewicht berekend als `plaatbreedte * plaathoogte * dikte / 1E9 * SpecificWeight` van het materiaal (mm en kg/m³, zie [[Boschert-LaserMachine--settings-cuttingsettings]]). Van hoog naar laag wordt de lijst doorlopen: de uiteindelijke waarde is het percentage van de **kleinste ingestelde gewichtsgrens die nog groter is dan het geschatte gewicht** (scherm toont "< X kg : Y %"). Is het plaatgewicht groter dan alle grenzen, dan 100 %.
- De cyclus-snelheidsoverride wordt `min(huidige waarde, dat percentage)` (`Pd3Control.VelOverride`).
- Toevoegen krijgt standaard 100 %; dubbele gewichten (verschil < 1 kg) worden verwijderd.

## Valkuilen

1. `SortVelocitytByWeight()` verwijdert dubbels enkel voor index > 1 (de lus stopt bij `i > 1`); de eerste twee items worden niet op duplicaat gecontroleerd.
2. `Settings.xml` wordt op een aparte thread weggeschreven; `Program.SaveSettings` zetten is genoeg, niet zelf `Save` aanroepen.
3. Tag `WorkWithExecutionlist` op een checkbox in `UC_FrmSettings_General_General` verwijst naar een property die niet in `ProgramSettings` bestaat; hoe `ObjectSettings2` daarmee omgaat is niet nagekeken.
4. `CONTINUE`/`ABORT` als "splitspunt" van een bin-programma is afgeleid uit `CheckProgram()` en de keuzelijsten in `BinConfig`; hoe de PLC ze uitvoert is niet nagekeken.

## Waar zoeken bij een concrete vraag

- "Wat doet instelling X?" → tabellen hierboven; zoek daarna `Program.Settings.<X>` in de code voor de exacte plek.
- "Waarom staat de afvalbak niet in de lijst?" → `BinPrograms[nr].Enable` en `Cycle.ActivateWaste`.
- "Cyclus gaat te snel/traag bij zware platen" → `VelocitytByWeight` en `SpecificWeight` van het materiaal.
- "Machine reageert niet, programma draait in simulatie" → `Debug.TestMode` en `Debug.WorkOffline`.
- "PLC-parameter (stCycle, stMechanics, stOptions)" → communicatieklassen, niet deze skill.

## Geanalyseerd

Bestanden: `BOSHERT_LaserMachine/1_Classes/Settings/ProgramSettings.cs`, `BOSCHERT_Common/1_Classes/Settings/ProgramSettings.cs`, `ET_MachineType.cs`, `BOSCHERT_Common/0_ProgramSettings/Files.cs`; bindings in `UC_MachineSettings_General`, `UC_MachineSettings_Manufacturer`, `Popup_Expert`, `Frm_RunForm.Designer.cs`, `Frm_Mainform.Designer.cs`, `UC_FrmSettings_General_General`, `UC_FrmSettings_Password_and_Licences`; gebruik in `PathExecution_ExecuteList.cs`, `PathExecution_FlyCut.cs`, `GenerateFigures.cs`, `ExecuteCycle.cs`, `Frm_RunForm.cs`, `Frm_Mainform.cs`, `BaseForm.cs`, `BinConfig.cs`, `clsData.cs`. Toestand: repo-branch `develop_4020_Claude`, 2026-09-30.
