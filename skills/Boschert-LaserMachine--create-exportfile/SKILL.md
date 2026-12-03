---
name: Boschert-LaserMachine--create-exportfile
description: Hoe BoschertCNC (C#) een cyclus opstart - ProcessMotionClass.CreateExportFile() (1_Classes/Subs/PathExecution_CreateExportFile.cs), de orchestrator die vanuit "Start" (Frm_RunForm via ExecuteCycle.cs) de klemmenpopup-wizard doorloopt (Popup_Clamps, herpositionering, plaatrotatie/-flip), de executionlist samenstelt tot typed stappen (ClampsPositionClass/FiguresClass/PunchingClass/ContourClass/StudWeldingClass), en pas op het einde executeExecutionList() aanroept om het echte exportbestand te schrijven. Gebruik deze skill zodra je moet uitzoeken waarom de klemmenpopup verschijnt/niet verschijnt, waarom figuren als "out of reach" geweigerd worden, hoe Restart/Recover verschillen van een nieuwe start, of waar het exportbestand/de executionlist op schijf terechtkomt (LastExecutionListFile/BackupExecutionListFile/BackupExportFile).
---

# BoschertCNC - CreateExportFile (cyclus-orchestrator)

## Plaats in de pipeline

Zie ook [[Boschert-LaserMachine--process-figures]] (stap ervóór) en [[Boschert-LaserMachine--executionlist-to-exportfile]] (stap erna, effectief tekstbestand schrijven).

```
Frm_RunForm → ExecuteCycle.cs (ExecutionType.newStart / reStart / recover / automatic_recover)
        │
        ▼  (newStart)
ProcessMotionClass.CreateExportFile()          ← DEZE SKILL: orchestrator, geen figuurtransformatie zelf
        │
        ├─ CreateExportFileFigures() → GetGripperPositions → Popup_Clamps.ShowClamps
        │        └─ OnPopupClampsClosed(...)   ← bouwt de typed executionList.List, evt. meerdere rondes
        │             (reposition/rotate/flip-popups → terug naar CreateExportFileFigures, wizard-lus)
        │
        └─ End_CreateExportFile() → executeExecutionList()  (schrijft het letterlijke exportbestand)
                                   → executionList.SaveAsync() + Backup()
```

**Belangrijk — dit is GEEN middenstap tussen "figuren" en "executionlist".** `Data.Execution.Figures` (de executionlist in de zin van [[Boschert-LaserMachine--process-figures]]) bestaat al vóór `CreateExportFile()` draait. Deze methode is de **top-level orchestrator voor één volledige cyclusstart**: ze neemt die klaarstaande figurenlijst, laat de bediener via popups de klemposities/plaatrotatie/-flip bevestigen, verpakt het resultaat in een eigen `ExecutionClass`-object (met andere velden dan `Data.Execution`!), en roept pas daarna `executeExecutionList()` aan om het echte tekstbestand te schrijven.

De README-pijplijnkaart van de auteur zelf (`_ReadMe\ReadMe.txt`) noemt deze methode niet apart bij naam — enkel `ProcessFigures()` ("executionlist") en `ExecuteExecutionList() → CreateExportFileFigures()` ("naar GCode-bestand"). `CreateExportFile()` is de buitenste laag die beide aan elkaar knoopt plus alle operator-interactie en backup/restart-boekhouding errond.

## Signatuur en aanroeppad

`CreateExportFile(clsData Data, string filename, delegateOnCreateExportFileFinished OnFinished, List<clsData_ClampsInfo> clampsInfo, bool show)` — `1_Classes/Subs/PathExecution_CreateExportFile.cs:467`.

Aanroeper: `Frm_RunForm.ExecuteCycle(ExecutionType, ...)` (`1_Classes/Subs/ExecuteCycle.cs:34-90`), met 4 varianten:

| `ExecutionType` | Aanroep | Gedrag |
|---|---|---|
| `newStart` | `ProcessMotion.CreateExportFile(Data, filename, OnExportFileFinished, clampsInfo, show)` (`:62`) | **deze skill** — volledige heropbouw |
| `reStart` | `ProcessMotion.Restart(OnExportFileFinished)` (`:83`) | zelfde bestand/executionList als de vorige run, géén heropbouw (aparte methode, zelfde klasse) |
| `recover` / `automatic_recover` | `ProcessMotion.Recover(filename, ..., OnExportFileFinished)` (`:69,76`) | herstel na tiptouch/crash (aparte methode, niet in detail onderzocht) |

Vóór `newStart` roept `ExecuteCycle` eerst `ProcessMotion.RestoreExecutionList()` (`:56`) aan om de vorige `executionList` te herladen (`FILES.BackupExecutionListFile`) — dat is waarom `CreateExportFile()` de klem-/oriëntatiekeuzes van de vorige run als standaardsuggestie kan tonen (`prevExecutionListData`, zie hieronder).

## Verwerking, in volgorde

1. **Init & snapshot** (`:467-497`) — kopieert `Data`/`filename`/`clampsInfo`/`show` naar instantievelden, reset klem-/rotatie-/flip-tellers, leest `Bolt1`/`Bolt2`-referentiepositie uit `MachineSettings.stMechanics.stPlateReference_BoltX`, detecteert CadCam/Metalix-import (`Data.UseMetalixClampsInfo`, `Data.ClampsInfo.Any()`), en roept `GetPrevExecutionListData()` (`:1744-1825`) om klem-/herpositioneringsstappen uit de zonet herladen `executionList.List` te halen als standaardsuggestie (zodat de bediener niet elke run dezelfde popup opnieuw hoeft te beantwoorden bij een ongewijzigde plaat).
2. **Nieuwe `ExecutionClass` + Metalix-voorstel** (`:499-602`) — start een verse `executionList = new ExecutionClass()` met `.Plate` gekloond van `Data.Plate.Figure`; bij gewijzigde plaatafmeting t.o.v. de vorige lijst wordt de hergebruikcache geleegd. Bij CadCam/Metalix-import wordt een volledige reeks `ClampsPositionClass`/`FiguresClass`/`ClampRepositionClass`/`RotatePlate`-suggesties vooraf opgebouwd in `executionListDataMetalix` uit `Data.ClampsInfo` (zie ook [[reference_cadcam_loader_records]]) — dit zijn latere standaardsuggesties, ze worden niet rechtstreeks in `executionList.List` geschreven.
3. **Figuur-triage** (`:604-641`) — kloont `Data.Execution.Figures` naar `newFigList`; verplaatst figuren wiens plaatrotatie-tag niet bij de huidige rotatie past, en alles wat `CheckOutOfReach()` (`:1833+`) als fysiek onbereikbaar markeert bij de huidige klem-/plaatstand, naar `outOfReachList`. Blijft er niets over, dan toont het een "geen figuren"/"alles onbereikbaar"-messagebox en breekt af via `End_CreateExportFile(new ErrorItem(...))`.
4. **`CreateExportFileFigures(Data.Plate, newFigList, oldFigList, onlyVisuList, outOfReachList)`** (`:641`, body `:694-826`) — hier begint de eigenlijke, **asynchrone, UI-gestuurde** lijstopbouw:
   - Berekent voorgestelde klem-/grijperposities (`GetGripperPositions`), verzoent die met `prevExecutionListData`/Metalix-suggesties, en toont dan de **`Popup_Clamps`-dialoog** (`popup_Clamps.ShowClamps(inputInfo, OnPopupClampsClosed)`) om de klempositie te laten bevestigen/aanpassen. De methode **keert meteen terug** na het tonen van de popup; alles hierna gebeurt in de callback.
   - **`OnPopupClampsClosed(ShowClampsOutputInfo outputInfo)`** (`:872-1531`) is de echte lijstbouwer:
     - Annuleren → `End_CreateExportFile(Canceled_by_user)`; "herstart" → routeert naar `ProcessMotion.Restart(onFinished)` (`:913`).
     - Valideert de bevestigde klemposities, voegt een `ClampsPositionClass`- of `ClampRepositionClass`-stap toe aan `executionList.List` voor de bevestigde klemopstelling.
     - **Groepeert opeenvolgende figuren van hetzelfde type tot één typed "stap"**, in volgorde toegevoegd aan `executionList.List` (`:1030-1180`):
       - geen pons-/lasbout-/contourpunt → `FiguresClass` (lasersnijden — groep breekt en wordt geflusht bij elke klempositiewijziging).
       - `fig.PunchingPoint != null` → `PunchingClass` (gegroepeerd per `ToolId`; breekt bij toolwissel of klempositiewijziging).
       - `tag.ContourTool != null` → `ContourClass`.
       - `fig.StudWeldingPoint != null` → `StudWeldingClass`.
       - Figuurvolgorde kan vooraf gesorteerd worden ("ponsen eerst"/"voorponsen eerst") via `Program.ExecutePunchingFirst` (`SortExecutePunchingFirst`/`SortExecutePrepunchFirst`, `:1533-1559`).
     - Bepaalt dan de **volgende nodige stap** — herpositioneren (klemconflict), plaat draaien, plaat flippen, of (portalloader-machines) skelet-verwijdering — en toont zo nodig een volgende `Popup_Clamps`-variant, waarna een andere callback (`OnPopupRepositionClosed`, `OnPopupClampsClosedAfterRepositioningForSkeletonRemoval`, `OnPopupClampsClosedAfterClampSettingForSkeletonRemoval`) terug in `CreateExportFileFigures` lust. **Dit is een meerronde-wizard**, geen enkele doorloop — één ronde per klemopstelling/plaatoriëntatie die de job nodig heeft.
     - Geen volgende stap meer nodig → start `CreateExportFile_Final()` op een nieuwe thread (`:1528-1530`), die enkel `End_CreateExportFile(null)` aanroept.
5. **`End_CreateExportFile(ErrorItem errorItem)`** (`:650-685`) — enig exitpunt, zowel bij succes als bij elke faalroute: bij succes roept het **`executeExecutionList(out errorItem)`** aan (zie [[Boschert-LaserMachine--executionlist-to-exportfile]] — dít schrijft pas het letterlijke exportbestand). Daarna, hoe dan ook: `executionList.SaveAsync()` (bewaart de opgebouwde lijst als JSON) en `Backup()` (`:1930-1954`: herbewaart de lijst naar `FILES.BackupExecutionListFile`, kopieert het net geschreven exportbestand naar `FILES.BackupExportFile`, en `SaveCuttingList()`), gevolgd door de `OnFinished`-callback terug naar `Frm_RunForm`.

## Kernstructuren (alle genest in `ProcessMotionClass`, dit bestand)

- **`ExecutionClass`** (`:285-439`) — `Figure Plate` + `List<object> List`. Eigen `LoadAsync()/SaveAsync()/Load()/Save()` via `LoadSaveDataJSON<loadSaveDataClass>` — dit is de JSON-persistentielaag; `executionList` komt overeen met een JSON-bestand in de settingsmap (`FILES.LastExecutionListFile`/`FILES.BackupExecutionListFile`), **los van** het platte-tekst-exportbestand. **`ExecutionClass.List` is niet hetzelfde als `Data.Execution.Figures`** uit [[Boschert-LaserMachine--process-figures]] — het is een lijst van typed *stappen* (klemmen/rotatie/flip/figuurgroepen), niet een platte figurenlijst. `FILES.*`-constanten zelf staan niet in dit repo (externe `Boschert_Functions`/`CommonToolsLibrary`-referentie).
- **`.List`-elementtypes** — het "recept" dat `executeExecutionList()` stap voor stap consumeert, elk met `PlateRotationAngle`/`FlipH`/`FlipV`-context:
  - `ClampsPositionClass { ClampPositions positions; bool intermediate; int id; ... }` — klemmen vanaf nul zetten.
  - `ClampRepositionClass { ClampPositions newPositions, prevPositions; double repositionPosition; ... }` — klemmen herpositioneren terwijl de plaat onder de herpositioneringscilinders vastgehouden wordt.
  - `RotatePlate { double angle }`, `FlipPlate { bool horizontal; double flipPosition; ... }` — manuele herorientatiestappen (met operatorhulp).
  - `FiguresClass : baseFiguresClass` — een reeks lasersnijfiguren.
  - `PunchingClass { Guid ToolId; List<PunchingInfo.PointR> Positions; List<StandardFigureInformation> Figures; ... }` — een reeks ponsposities voor één tool.
  - `ContourClass : baseFiguresClass` — contourtool-figuren.
  - `StudWeldingClass { int Program; List<PunchingInfo.PointR> Positions; ... }` — lasboutposities.
  - `ClampPositions { double offsetX; List<double> positions; double boltY; }` — de effectieve X-posities per klem + referentie-offsets.
- **`delegateOnCreateExportFileFinished(bool success, ErrorItem errorMsg)`** — async-afsluitsignatuur; de hele methode is fire-and-forget vanuit `ExecuteCycle`'s standpunt.

## Usercodes: niet hier

Er staan **geen** usercodenummers, geen `writer.WriteLine`, niets tekstbestand-vormigs in `PathExecution_CreateExportFile.cs` (geverifieerd: enkel de header-commentaarblokken en onvermelde `Console.WriteLine`-debugregels in dode `ShowTools()`-helpers, `:840,862`). `CreateExportFile()`/`CreateExportFileFigures()`/`OnPopupClampsClosed()` bouwen uitsluitend typed C#-objecten. De vertaling naar letterlijke usercoderegels (`313;BOLT2;x=0`, `200;nozzle=...`, ...) gebeurt volledig in `executeExecutionList()` — zie [[Boschert-LaserMachine--executionlist-to-exportfile]].

## Aandachtspunten / te verifiëren

1. **Header-commentaarblok `:39-62`** is verouderd — noemt enkel usercodes `101-120,130,200,201,300-306,309-313,400,500-502`, mist o.a. `202-206,307,315,316,410/810,411/811,412/812,503-506,510,520,900` (zie de volledige tabel in [[Personal-Boschert-LaserMachine--usercodes]]).
2. Het **tweede** commentaarblok (`:64-77`) is wél accuraat en bevestigt het aanroeppad: `CreateExportFile → CreateExportFileFigures → GetGripperPositions → popup_Clamps.ShowClamps → OnPopupClampsClosed`.
3. Decimale-puntgotcha, expliciet in commentaar vermeld: *"De PD3 controller heeft '.' nodig als decimaal getal. Alle double-to-string converties in de exportfile moeten daarom de functie ToString(double) gebruiken en NIET double.ToString('0.00')"* — geïmplementeerd als de private `ToString(double value)`-helper (`:1738-1742`, `F{Resolution}`-formaat + locale-onafhankelijke `.Replace(",", ".")`).
4. `Restart()` en `Recover()` zijn **aparte methoden**, zelfde bestand/klasse, niet diepgaand onderzocht — `Restart()` hergebruikt aantoonbaar het gebackupte exportbestand/cuttinglist zonder heropbouw (`RestoreExecutionList()`/`Backup()`/`ResetBackup()`, `:1913-1984`).
5. `0_ReleaseNotes/Doc_Logging_Overzicht.md` §2.9 documenteert de logregels van dit bestand: `Save lastexecutionlistdata` (`:354`), `Load data` (`:401`), restart-/backupfouten rond `:1825-1918` (`No exportfile available to restart`, `Error retreiving exportfile/listfile for restart`).

## Waar zoeken bij een concrete vraag

- "Waarom verschijnt de klemmenpopup (niet)?" → `CreateExportFileFigures`/`OnPopupClampsClosed`, `:694-1531`.
- "Waarom wordt figuur X geweigerd als onbereikbaar?" → `CheckOutOfReach()`, `:1833+`.
- "Waar staat de laatste executionlist/het laatste exportbestand op schijf?" → `FILES.LastExecutionListFile`/`BackupExecutionListFile`/`BackupExportFile` (extern, zoek in `Boschert_Functions`/`CommonToolsLibrary`); zie ook [[Personal-Boschert-LaserMachine--settings-files]] (let op: deze bestanden staan **niet** in die skill's tabel, ze horen niet bij `1_Classes/Settings/`).
- "Restart vs. nieuwe start vs. recover — wat is het verschil?" → tabel hierboven + `ExecuteCycle.cs:34-90`.

## Methods/files geanalyseerd (skill hergenereren indien gewijzigd)

- `R:\Projects\Boschert\BOSHERT_LaserMachine\1_Classes\Subs\PathExecution_CreateExportFile.cs` — volledig bestand (1988 regels): `CreateExportFile` (`:467`), `CreateExportFileFigures` (`:694`), `OnPopupClampsClosed` (`:872`), `OnPopupRepositionClosed` (`:1684`), `OnPopupClampsClosedAfterRepositioningForSkeletonRemoval` (`:1562`), `End_CreateExportFile` (`:650`), `CreateExportFile_Final` (`:1675`), `GetPrevExecutionListData` (`:1744`), `CheckOutOfReach` (`:1833`), `SortExecutePunchingFirst`/`SortExecutePrepunchFirst` (`:1533/1547`), `ToString(double)` (`:1738`), `ExecutionClass` + geneste types (`:285-439`), `Backup`/`RestoreExecutionList`/`ResetBackup` (`:1913-1984`), headercommentaar (`:39-77`).
- `R:\Projects\Boschert\BOSHERT_LaserMachine\1_Classes\Subs\ExecuteCycle.cs` (`:1-90`) — aanroepcontext, `ExecutionType`-enum.
- `_ReadMe\ReadMe.txt` (volledig, 46 regels) — pijplijnkaart van de auteur zelf.
- Repo: enkel `R:\Projects\Boschert\BOSHERT_LaserMachine`.
