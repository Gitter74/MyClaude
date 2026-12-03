---
name: Boschert-LaserMachine--usercodes
description: Volledig overzicht van alle "usercodes" (G-codes >100) tussen BoschertCNC (C#) en de CODESYS PLC (FB_UserCode.CheckCode / FB_UserCode.ExecuteCode) - per code de parameters, wie ze genereert/valideert/uitvoert, en bekende inconsistenties. Gebruik deze skill zodra je moet uitzoeken wat een usercode (bv. G200, G304, G502, G810, ...) doet, welke parameters verplicht/optioneel zijn, waar hij in het exportbestand geschreven wordt (C#) of hoe de PLC erop reageert (CODESYS-stap).
---

# BoschertCNC - Usercodes (G-codes > 100)

## Architectuur

Naast de standaard bewegings-G-codes (`G0/G1/G2/G3/G90/G91`, met echte `G`-prefix, gegenereerd door de embedded `DXFConversion.dll`-motion-segmenten) gebruikt het exportbestand **numerieke usercodes > 100** voor alles wat geen kale beweging is (init, plaatinfo, klemmen, ponsen, lasbouten, loader, ...).

- **Genereren (C#)**: `1_Classes/Subs/PathExecution_ExecuteList.cs` (hoofdbestand) en `1_Classes/Subs/PathExecution_FlyCut.cs` schrijven regels zoals `writer.WriteLine("304;P=2")` — **zonder `G`-prefix** in het huidige formaat. Het commentaarblok "Usercodes" bovenaan `1_Classes/Subs/PathExecution_CreateExportFile.cs` geeft een actueel overzicht van alle usercodes uit de codetabel hieronder.
- **Valideren (PLC)**: `FB_UserCode.CheckCode` (CODESYS, project `CombiLaser4020_ME2.2.2_V2.23.0.2_temp`, poort 52301) leest elke regel, herkent het numerieke codegetal (`iGCode`), parst de `key=value`-parameters via `FindValue(...)`/`FindValueChar(...)`, en bouwt bij geldigheid een record `ST_ExecuteUserGCode` dat in de buffer `stExecuteUserGCodes[1..5000]` terechtkomt. Een code die niet in CheckCode's `CASE` voorkomt → hard error "Unsupported codes": `q_xIsDefined:=FALSE` en de cyclus wordt afgebroken. **CheckCode's ondersteunde lijst is dus de volledige, uitputtende lijst van geldige usercodes**: 101-120, 130, 200-206, 300-307, 309-313, 315-316, 400, 410/810, 411/811, 412/812, 500-506, 510, 520, 900.
- **Uitvoeren (PLC)**: `FB_UserCode.ExecuteCode` is een `udiStepNr`-gestuurde state machine. De dispatch-`CASE` (regels 64-229) zet per usercode `udiStepNr` meestal op `<Gcode>*1000` (bv. G302 → stap `302000`), waarna de eigenlijke logica loopt tot de gedeelde "done"-afhandeling op stap `990000` (of `800000`→`900000` voor G900, of foutafhandeling `999000`). Komt een code wel door CheckCode maar niet voor in de dispatch-`CASE`, dan komt hij in de `CASE-ELSE` terecht (`udiStepNr=0`) en wordt de cyclus ook daar afgebroken.
- **Codes die enkel in CheckCode leven**: sommige usercodes geven enkel informatie door tijdens CheckCode (parse-tijd) en doen in ExecuteCode niets meer — ze routeren meteen naar `990000`. Dit zijn **G204** (plaatafmetingen), **G300/G301** (fly-cut punten) en **G400** (afvalbakprogramma-definitie); zie de codetabel. Zoek bij die codes de logica dus in CheckCode, niet in ExecuteCode.
- **Parameterstruct** `ST_ExecuteUserGCode` (`BOS_Common;7_NC`):
  ```
  udiId, udiLine, UserGCode:INT, iMode:INT
  lrRefX1, lrRefX2, lrRefY, lrOffsetX : LREAL
  lrPos      : ARRAY[1..8] OF REAL      (Gc_MaxNrOfAxes_GCode = 8)
  uiConfig   : UINT   (bitmask, betekenis verschilt per code)
  lrVel, lrAcc, lrDec : REAL
  sData      : ARRAY[1..8] OF STRING(79)
  diData     : ARRAY[1..8] OF DINT
  iNrOfStringData, iNrOfDintData : INT
  xWaitTillDone, xOn : BOOL
  ```
- **Legacy**: er bestond ooit een formaat met letterlijke `G`-prefix (`G300`/`G301`, dode code in `9_Main/Frm_RunForm.cs:432-433`). De huidige export gebruikt die prefix niet meer, behalve binnen de DXFConversion-embedded motion-segmenten en in de **aparte** GCode-terug-lees/visualisatiepijplijn (zie "Niet verwarren" onderaan).

## Volledige codetabel

| Code | Naam | Vereiste parameters | Optionele parameters | C#-generatie (bestand:regel) | PLC-stap (ExecuteCode) |
|---|---|---|---|---|---|
| **101-120** | Wijzig snijmodus | — | `x=`,`y=`,`z=` (nieuw startpunt/Z-offset) | `GenerateFigures`/`PathExecution_ExecuteList.cs` via `figure.mode` (1,2,3,4,20 zijn de enige in gebruik zijnde; ingelezen terug als `G101`=mode1, `G102`=mode2, `G120`=mode20→display 2, zie `GCodeToFigureInformation.cs:95-97`) | `iMode:=code-100`; bij mode 2/20 → stap 140/150 (combi-rotatiekop), mode 3 → 316010 (contour/wielsync, gebruikt `lrStartAngle` van G510), mode 4 → 316200 (gravure), overige (incl. mode 1) → 110/120 (standaard laser-stopsequentie); daarna Z-positionering (clamp-collision check of Z-offset) en laser-start/lead-in tot 990000 |
| **130** | Wacht tot stilstand | — | — | wordt in C# niet gegenereerd (geen writeLine); de PLC voorziet zowel `130` als `G04 L1` voor hetzelfde doel, beide bruikbaar | stap 130000: wacht `ifFeedback.xInMotion=FALSE` |
| **200** | Init / start programma | — | `nozzle=`, `RECOVER`, `S=` (stripperconfig), `R=` (plaatrotatie), `FLIPH`/`FLIPV`/`FLIPHV`, `LASER`/`PUNCH` | `PathExecution_ExecuteList.cs:167` | grootste blok (200000-200300): plaat-configlogica (`etPlateConfig`: manual_load/get_plate_by_loader/continue_with_loaded_plate/remove_plate_and_get_new_by_loader) met messagebox-interactie, Y-camming uit, toolpost-home-check, nozzlewissel, loader-commando's, stamp/stripper naar voor |
| **201** | Figuurnummer | `ID=` | `CP=` (snijparametertype 1-5), `CT=` | `PathExecution_ExecuteList.cs:693,1087,1279,1386`; `PathExecution_FlyCut.cs:89` | stap 201000: `q_stMachineStatus_GCode.diFigNr`, `q_stFeedback.iCuttingParameterType` |
| **202** | Programma-/jobnaam | naam (string) | — | `PathExecution_ExecuteList.cs:186` | stap 202000: `q_stFeedback.sName`, I4.0-programmastart, historieklijst; **hier worden ook preloaded loader-commando's (G810/811/812) doorgestuurd naar `PRG_PortalLoader`** |
| **203** | Werkmodus (laser/pons/stud) | `LASER`/`PUNCH`/`STUD` (keyword) | — | `PathExecution_ExecuteList.cs:655,696,927,1254,1310,1390` | stap 203000: `xLaserMode/xPunchingMode/xStudWeldingMode`, `etSetCAMY`, stripper/LaserY positionering |
| **204** | Plaatafmetingen | `w=`,`h=`,`th=` (bij ontbreken → REJECT "Wrong plate data") | — | `PathExecution_ExecuteList.cs:154` | **volledig afgehandeld in CheckCode** (schrijft direct naar `G_stActualPlate`); ExecuteCode routeert meteen naar 990000 |
| **205** | Plaat roteren | `a=` (anders REJECT) | — | `PathExecution_ExecuteList.cs:1467` | stap 205000: messagebox "plaat manueel draaien, Continue/Cancel", dan `q_stMachineStatus_GCode.lrPlateRotation` |
| **206** | Plaat flippen | `FLIPH` en/of `FLIPV` | — | `PathExecution_ExecuteList.cs:1497` (⚠ op de geziene call-site wordt enkel `FLIPH` geëmit, zie "Aandachtspunten") | stap 206000: messagebox per vlag, `q_stMachineStatus_GCode.xFlippedHorizontal/xFlippedVertical` |
| **300 / 301** | Fly-cut laser AAN / UIT | `x=`,`y=` | `d=` (afstand) | `PathExecution_FlyCut.cs:146-147,163-166` (`;x{X};y{Y} $NB`) | **volledig afgehandeld in CheckCode**: bouwt `ST_FlyCutPoint`, pusht naar scrollbuffer `G_fbScrollBufferFlyCutPoints` (de buffer wordt gelezen door `PRG_SercosTask` en uitgevoerd door `PRG_FastTask`, cyclustijd 50 µs, parallel aan de gewone cyclus); ExecuteCode routeert meteen naar 990000 |
| **302** | Beweeg Z (MZ) | `P=` (doelpositie) | `WAIT` (vlag → wacht tot klaar), `F=`/`E=`/`E-=` (snelheid/versn./vertr., gedeeld met andere codes) | `PathExecution_ExecuteList.cs:2247-2256` (`AddMoveZ()`) | stap 302000: `CMD[ax.Z].SetTargetPosition/Velocity/Acceleration/Deceleration` + `StartAbs`; zonder WAIT direct klaar, anders door naar 303000 |
| **303** | Wacht tot Z klaar | — | — | wordt in C# niet gegenereerd (geen writeLine); wel voorzien in de PLC | stap 303000: wacht `CMD[ax.Z].xStartAbs=FALSE AND STAT[ax.Z].xAbsmoveReady`; fout 209 bij `STAT[ax.Z].xError` |
| **304** | Afvalbak | `P=` (bakprogrammanr., optioneel) | — | `PathExecution_ExecuteList.cs:888,1173,1296` (`304;P={binnr}`) | 304000-304130: `P` binnen `1..Gc_iMaxNrOfBinPrograms` → automatisch bakprogramma (wacht `xBinBusy=FALSE`); anders manuele afvoer (tafel kantelen, Z omhoog, deur open, messagebox "verwijder stuk") |
| **305** | Hoogtesensor kalibratie | — | — | `PathExecution_ExecuteList.cs:510-511` (⚠ **inline commentaar bij de call is verwisseld met 306** — zie "Aandachtspunten") | 305000-305050: overgeslagen indien `xEnableHeightCalibration=FALSE`; anders naar `stHeightCalibrationPosition`, kalibratiecyclus, wacht `Calibration_Successfull` |
| **306** | Nozzle reinigen | — | — | `PathExecution_ExecuteList.cs:510-511` (idem, zie hierboven) | 306000-306050: overgeslagen indien `xEnableNozzleCleaning=FALSE`; anders naar `stNozzleCleaningPosition`, `xExecuteNozzleCleaning`, Z terug omhoog |
| **307** | Dikte-meting trigger | — | — | `PathExecution_ExecuteList.cs:526` (na verplaatsen naar meetpositie, alleen CombiLaser); niet vermeld in het header-commentaarblok | **Niet geïntegreerd in deze machine**: G307 is een dikte-meting ("thickness measurement") die CheckCode wel accepteert (in de buffer gezet), maar ExecuteCode heeft geen stap voor (geen 307xxx). Dat is bewust, geen bug; de code is bedoeld voor een andere machine en de skill kan later voor die machine aangevuld worden. |
| **309** | Klemmen herpositioneren (zelfde plaat) | `X1=`,`X2=`,`ID=`, klempos. via tokens 3..N+2 | — | `PathExecution_ExecuteList.cs:583,601` | lange sequentie 309000-309100: stripper omhoog, X naar `lrRefX1`, klemmen open, `PRG_SetAllClamps` naar nieuwe posities, X naar `lrRefX2` (±0,3mm), klemmen dicht |
| **310** | Klemmen plaatsen (nieuwe plaat) | `ID=`,`x=` (→`lrOffsetX`), klempos. | — | `PathExecution_ExecuteList.cs:465` | 310000-310060: nozzlewissel-Z indien nodig, vergelijkt met `G_stClampPositions_WhenClamped` (messagebox "open klemmen" bij afwijking), `PRG_SetAllClamps` |
| **311** | Assen koppelen (transformatie aan) | — | `x=`,`y=` | `PathExecution_ExecuteList.cs:539,546,614,632,669,684,943,958,1270,1323,1336` | stap 311000/311010: stamp omhoog, `ChangeTransformation(TRUE, x+extra, y)`, `xPlateCoupled:=TRUE` |
| **312** | Assen ontkoppelen (transformatie uit) | — | — | `PathExecution_ExecuteList.cs:451,560,1447,1477,1522` | stap 312000/312010: stamp omhoog, `ChangeTransformation(FALSE,0,0)` |
| **313** | Bevestig klemmen sluiten (combi, plaatoverdracht) | — | `BOLT1`/`BOLT2`, `x=`, `a=` | `PathExecution_ExecuteList.cs:506-507` | zeer groot blok (313000-313210+), spiegelt de plaat-configlogica van G200 voor een volgende plaat mid-programma (loader-scenario's, messageboxen) |
| **315** | Autoregulatie Z bevriezen bij start | — | — | was een test en staat enkel nog als **uitgecommentarieerde code** in C# (`PathExecution_ExecuteList.cs:2191`), dus momenteel niet geëmit; kan later mogelijk toch gebruikt worden | stap 315000: `G_fbLaser.i_xFreezeAutoRegulationAtStart:=TRUE` |
| **316** | Autoregulatie Z aan/uit-zone | `X1=`,`Y1=`,`X2=`,`Y2=`,`ON=` (ontbreekt er één, dan is `uiConfig<>31` (bit0=`X1`, bit1=`Y1`, bit2=`X2`, bit3=`Y2`, bit4=`ON`): CheckCode logt een diagnose-regel en roept `fbError.SetError(7,'Incomplete message G316')` op, maar zet toch `q_xIsDefined:=TRUE` en het record blijft geldig en wordt uitgevoerd) | — | `PathExecution_ExecuteList.cs:2213,2231` (`AddAutoRegulationOnOffPoints()`) | stap 316000: thread-safe insert in ringbuffer `astAutoRegulationOnOff[1..50]` (lock gedeeld met CheckCode) |
| **400** | Afvalbakprogramma definiëren | `P=`,`CMD=`,`V=` | `TimeOut=`, `Msg={...}` | `PathExecution_ExecuteList.cs:356-377` | **volledig afgehandeld in CheckCode** — bouwt `astBinPrograms[P].astLines[]` regel per regel op (later uitgevoerd via G304's `P=`); ExecuteCode routeert meteen naar 990000 |
| **410 / 810** | Loader: stuk oppikken/vasthouden | `X1=`,`S1..S4=`,`C1..C4=`,`n=` (preload-ID); ontbrekend → zachte reject | — | `PathExecution_ExecuteList.cs:1145` (`410;n=...;X1=...;S1..S4=...;C1..C4=...`) | alleen 410000 is bedraad (410000-410080): deur open, `ax.CNC_Y` naar min, nieuw loader-commando óf matcht preload-ID (G810 vooraf ingelezen), corrigeert pick-X, wacht op fysieke pick, optionele kwaliteitscheck. **G810 zelf heeft geen aparte stap** — enkel look-ahead parse-tijd constructie in CheckCode (buffer `stPreloadedLoaderUserGCodes`) |
| **411 / 811** | Loader: stuk plaatsen/stapelen | `X1=`,`Y1=`,`Z1=`,`D1=`,`D2=`,`P=`,`ID=`,`n=`,`A=` | — | `PathExecution_ExecuteList.cs:1150` (`411;n=...;X1=...;Y1=...;Z1=...;P=...;D1=...;D2=...;ID=...;A=[...]`) | 411000-411040: `PRG_PortalLoader`-commando (nieuw of matched preload), wacht "Ready", deur dicht |
| **412 / 812** | Loader: skelet verwijderen | `X1=`,`n=` | — | `PathExecution_ExecuteList.cs:1566,1570` (`412;n=...;X1=...`) | 412000-412050: wacht loader ready/paused, `x_i_StartRemovingSkeleton:=TRUE`, wacht "Ready" |
| **500** | Pons-/contourtool wisselen | `ID=`,`TOOL=` | `Rp=` (hoek), `S=` (stripperconfig) | `PathExecution_ExecuteList.cs:1987` (`500;TOOL=...;Rp=...;S=...;ID=...`); ook `500;ID=0` om tool te deselecteren vóór stud welding (`:1258`) | 500000-500080: skip indien reeds actief; anders `PRG_ToolChange.LoadToolIntoMachine_by_ID`, `PRG_PositionDie`, wacht stamp/die-sync |
| **501** | Poinstool roteren | `Rp=` (doelhoek) | — | `PathExecution_ExecuteList.cs:798` | 501000/501010: `CMD[ax.Stamp].SetTargetPosition/...` + `StartAbs`, wacht klaar |
| **502** | Ponsen (met stamp) | `ID=`,`X=`,`Y=` | — | `PathExecution_ExecuteList.cs:823` | grootste mechanisme (502000-502140, ~300 regels): stampconfig uit G503-globals, `PRG_PositionStamp`, `PRG_Voith_Hydraulic`, `PRG_PositionDie`/`PRG_PositionStripper`, pons-trigger, wacht ponstellerbevestiging (retry bij timeout) |
| **503** | Stampinstellingen | `p2=`,`p3=`,`t=` | `F=` (snelheid %, default 100) | `PathExecution_ExecuteList.cs:2001` | **volledig in de dispatch zelf**: kopieert naar `lrStampPos2/3`, `diStampTime`, `byPunchVelocity` → direct 990000 (zet enkel globals voor volgende G502) |
| **504** | Tussenpunt (geen pons) | — | — | `PathExecution_ExecuteList.cs:746` (enkel wanneer geen tool geselecteerd) | dispatch springt naar stap 502140 (staart van G502-mechanisme): wacht stilstand, klaar |
| **505** | Ponsen met actieve matrijs | `ID=`,`X=`,`Y=`,` D=` | `F=` (snelheid, default 100) | `PathExecution_ExecuteList.cs:818` | zelfde mechanisme als G502, met eigen staart 505000-505040: matrijs zelf naar `lrPos[3]`, dan terugtrekken |
| **506** | Draadtappen | `ID=`,`SON=`,`SOFF=`,`X=`,`Y=`,`FW=`,`BW=`,`SP=` | — | `PathExecution_ExecuteList.cs:878` | 506000-506090: stripper positioneren, stamp op plaat (die-CAM uit), voorwaarts/achterwaarts relatief draaien met sproei, terug omhoog |
| **510** | Starthoek (rotatiekop/contour) | `a=` | — | `PathExecution_ExecuteList.cs:1409` | dispatch slaat `lrStartAngle:=a` op → direct 990000; effectief gebruikt bij latere mode-3-activering (stap 316010) |
| **520** | Lasbout (stud welding) | `P=` (programmanr.) | — | `PathExecution_ExecuteList.cs:1287` | 520000-520030: valideert `P` binnen 1..15 (fout 181 indien niet), start `PRG_StudWelding`, wacht Busy→Ready |
| **900** | Einde programma | — | `OC` (klemmen openen bij einde) | `PathExecution_ExecuteList.cs:1575-1576` | eigen staart (800000→900000): stilstand, `SetMode(1)`, `xExecutedCompletely:=TRUE`, klemmen open indien `OC`, stamp/stripper omhoog, volgende plaat voorbereiden indien loader actief, dan gedeelde afsluitlogica |

## Gebruikte structuren en variabelen

Nagekeken in project `CombiLaser4020_ME2.2.2_V2.23.0.4` (poort 52302); niet in het 52301-project.

| Naam | Type / grootte | Betekenis |
|---|---|---|
| `stExecuteUserGCodes` (in `FB_UserCode`) | `ARRAY[1..c_iMaxUserCodes(5000)] OF ST_ExecuteUserGCode` | Buffer van gevalideerde usercodes, door CheckCode gevuld, door ExecuteCode leeggemaakt (zie stap 990000) |
| `stPreloadedLoaderUserGCodes` (in `FB_UserCode`) | `ARRAY[1..c_iMaxPreloadedLoaderUserCodes(500)] OF ST_ExecuteUserGCode` | Vooraf ingelezen loader-codes (G810/811/812) |
| `astAutoRegulationOnOff` (in `FB_UserCode`) | `ARRAY[1..c_iNrOfAutoRegulationOnOff(50)] OF ST_AutoregulationZ_OnOff` | Ringbuffer van G316-zones; `astAutoRegulationOnOffLog` is een aparte logbuffer |
| `astBinPrograms` (in `FB_UserCode`) | `ARRAY[2..10] OF ST_BinProgram`; `ST_BinProgram` = `astLines : ARRAY[1..Gc_iMaxNrOfBinProgramLines(30)]` + `iNrOfLines` | Afvalbakprogramma's (G400 bouwt ze, G304 voert ze uit). `Gc_iMaxNrOfBinPrograms` = 20. Opmerking: CheckCode aanvaardt `P` van 1 tot 20, terwijl de array enkel 2..10 is |
| `G_fbScrollBufferFlyCutPoints` (`GVL_Program_Variables`) | `FB_ScrollBufferFlyCutPoints` | Buffer met fly-cut punten uit het CAM-bestand (gevuld in CheckCode, zie G300/G301) |
| `ST_FlyCutPoint` | `xOn : BOOL`, `lrX`, `lrY`, `lrDist : LREAL`, `udiLineNr : UDINT` | Eén fly-cut punt |
| `G_stActualPlate` (`GVL_Program_Variables`) | `ST_Plate`: `lrWidth`, `lrHeight`, `lrThickness : LREAL` | Afmetingen van de huidige plaat, gezet door G204, gebruikt voor loader (`PRG_PortalLoader.CalcPlate`) en stripperpositie |
| `G_stClampPositions_WhenClamped` (`GVL_Program_Variables`) | `ST_ClampPositions`: `lrOffsetX`, `iNrOfClamps : INT`, `alrClampPosition : ARRAY[1..Gc_iNrOfGrippers] OF LREAL`, `xValid : BOOL` | Momentopname van `G_stClampPositions` waarbij `alrClampPosition[i]` wordt overschreven met de werkelijke gripperpositie `G_stMachine.stStatus.alrGripperPosition[i]`; G310 vergelijkt hiermee (verschil groter dan `stClamps.lrStep` = klemmen zijn verplaatst) |
| `stHeightCalibrationPosition`, `stNozzleCleaningPosition` (`G_stMachine.stSettings.stMechanics`) | `ST_Point3D` (`lrX`, `lrY`, `lrZ`) | Doelposities voor G305 (hoogtesensor kalibratie) en G306 (nozzle reinigen) |
| `Gc_MaxNrOfAxes_GCode`, `Gc_MaxNrOfData_Gcode` | beide 8 | Groottes van `lrPos` en `sData`/`diData` in `ST_ExecuteUserGCode` |

Niet zelf doorgelezen: de declaraties van `G_stClampPositions` (de live-waarde waarvan de momentopname gemaakt wordt), `ST_AutoregulationZ_OnOff` en `ST_BinProgramLine`.

## Gedeelde afsluitstappen (geen eigen G-codes)

- **990000 / 900000**: CAM-Y-modus herstellen, log "Usercode G{n} done", buffer `stExecuteUserGCodes[]` één plaats opschuiven, per-cyclus feedbackvlaggen resetten, `BeforeMotion()`, dan `q_xDone:=TRUE`.
- **999000**: foutverzamelpunt — logt een uitgebreide diagnostische dump (laatste G-code, regel, klemmen/loader/tiptouch/halt/laserfout-status, actieve tool) en roept `fbError.SetError(149,'GCode error')`.

## Aandachtspunten / te verifiëren
1. **G810-819 (bereik voor latere uitbreiding)**: het volledige bereik 810-819 is gereserveerd voor latere uitbreiding. Deze codes zijn bedoeld om data door te geven via `CheckCode` en niet om uitgevoerd te worden in `ExecuteCode` (daarom heeft G810 geen eigen stap). Nu herkent `CheckCode` enkel 810/811/812; 813-819 worden daar nog geweigerd ("Unsupported codes") tot ze effectief in gebruik genomen worden.
2. **G206 flip**: C# genereert in de geziene call-site enkel `FLIPH`, terwijl zowel de C#-klasse als CODESYS (CheckCode/stap 206000) ook `FLIPV`/`FLIPHV` ondersteunen. Verticaal en gecombineerd flippen zijn dus voorbereid voor toekomstige cycli, maar worden nu niet gebruikt.

## Niet verwarren met usercodes (aparte, botsende naamruimte)

- `GCodeToPunchingInformation.cs` (regels 87-236) herleest het exportbestand voor **visualisatie** en gebruikt daarbij zélf pseudo-codes met letterlijke `G`-prefix (`"G500"`, `"G502"`, `"G505"`, `"G520"`) — dit zijn **niet dezelfde** als de PD3Control-usercodes hierboven, ook al botsen de nummers. Aparte parseerpas, andere betekenis (bv. `"G500"` daar = toolgegevens met GUID, niet "tool wisselen").
- `Q100`/`Q101` in `CadCamPunchLaser.cs`/`CadCamFiberLaser.cs` horen bij de Metalix CAD/CAM-import, niets met dit protocol te maken.

## Waar zoeken bij een concrete vraag

- "Wat doet usercode Gxxx / welke parameters heeft hij?" → zoek de rij in de codetabel hierboven.
- "Waar/hoe wordt Gxxx in het exportbestand geschreven (C#)?" → volg de kolom "C#-generatie" naar `1_Classes/Subs/PathExecution_ExecuteList.cs` (of `PathExecution_FlyCut.cs`).
- "Wat doet de PLC ermee?" → CODESYS-project `CombiLaser4020_ME2.2.2_V2.23.0.2_temp` (poort 52301, via `mcp__CodesysServer__*`), `FB_UserCode;CheckCode` (parsing/validatie) en `FB_UserCode;ExecuteCode` (uitvoering, stap = code×1000).
- "Is deze code wel echt geldig?" → de **enige** bron van waarheid is `FB_UserCode.CheckCode`'s `CASE`-structuur; alles daarbuiten wordt geweigerd als "Unsupported codes".

## Geanalyseerd

- CODESYS-project `CombiLaser4020_ME2.2.2_V2.23.0.2_temp`: `FB_UserCode.CheckCode`, `FB_UserCode.ExecuteCode`, struct `ST_ExecuteUserGCode`.
- C# BoschertCNC: `PathExecution_ExecuteList.cs`, `PathExecution_FlyCut.cs`, `PathExecution_CreateExportFile.cs`, `GCodeToPunchingInformation.cs`, `GCodeToFigureInformation.cs`.
- Wijzigt een van deze, bekijk dan de codetabel opnieuw.
