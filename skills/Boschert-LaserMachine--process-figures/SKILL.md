---
name: Boschert-LaserMachine--process-figures
description: Hoe BoschertCNC (C#) de "executionlist" opbouwt uit de verwerkte figuren van een plaat - ProcessMotionClass.ProcessFigures() (1_Classes/Subs/GenerateFigures.cs). Geeft de volgorde/nummering van figuren (Figure.Id, later gebruikt in usercode G201;ID=), welke snij-/ponsparameters per figuur opgezocht worden, de flycut-varianten, en de validaties die het genereren van een exportbestand laten falen. Gebruik deze skill zodra je moet uitzoeken waarom een figuur een verkeerd snijtype/marking/filmburning krijgt, waarom een figuurnummer niet klopt, waarom "Illegal cutting parameters" of een gelijkaardige foutmelding verschijnt bij het starten van een cyclus, of hoe flycut-modus de figuurvolgorde beïnvloedt.
---

# BoschertCNC - ProcessFigures (figuren → executionlist)

## Plaats in de pipeline

De volledige weg van plaatdata tot een lopende PLC-cyclus loopt over 3 stappen; deze skill behandelt enkel de eerste transformatiestap. Zie ook [[Boschert-LaserMachine--create-exportfile]] (de orchestrator die deze stap aanroept) en [[Boschert-LaserMachine--executionlist-to-exportfile]] (zet de executionlist om in het letterlijke exportbestand/usercodes).

```
clsData.GetAllOriginalFigures()        ruwe tekening/DXF/CadCam/GCode-readback → item.ProcessedFigures
        │                                (run-in/out, arrays/patronen, PunchingPoint/StudWeldingPoint)
        ▼
ProcessMotionClass.ProcessFigures()    ← DEZE SKILL: item.ProcessedFigures → Data.Execution.Figures ("de executionlist")
        │
        ▼
ProcessMotionClass.CreateExportFile()  orchestrator: klemmenpopup-wizard, roept daarna executeExecutionList() aan
        │
        ▼
ProcessMotionClass.executeExecutionList()   → letterlijk exportbestand (usercodes >100 + G0/G1/G2/G3)
```

Dit is de eigen terminologie van de auteur (`_ReadMe\ReadMe.txt`, `BOSHERT_LaserMachine`): *"maken van de uitvoerings sequentie lijst (executionlist) : ProcessMotionClass.ProcessFigures()"*. Er bestaat **geen apart tussenobject** tussen "figuren" en "executionlist" — `Data.Execution.Figures` ís de executionlist.

## Wat ProcessFigures() doet (en niet doet)

`ProcessFigures(clsData Data)` (`1_Classes/Subs/GenerateFigures.cs:52-373`, `partial class ProcessMotionClass`) doet **geen geometrieberekening** — dat gebeurt stroomopwaarts in `clsData.GetAllOriginalFigures()` (`1_Classes/Data/clsData.cs:437-1027`, incl. `SetRunInOut` en `PunchingFunctions.GetPunchingPositions()` voor pons-/lasboutpunten). ProcessFigures consumeert enkel `clsDataItem.ProcessedFigures` en doet:

1. **Validatie** (materiaal/dikte, snijparameters aanwezig, piercing-/snij-/marking-/filmburning-instellingen geldig)
2. **Parameter-resolutie per figuur** (welk snijtype, welke marking/filmburning-naam)
3. **Tag-doorgifte** (pons-/lasboutpunt, loader-info, klemindex, plaatrotatie, ...) van geometrie naar `FigureInformation`
4. **Lijstopbouw + volgorde + nummering** (`Figure.Id`)
5. **Flycut-specifieke figuurvorming** (twee onderling exclusieve varianten)

Retourwaarde is een `string`: leeg = geslaagd, anders een **vertaalde foutmelding** (`UIStrings.*`) die letterlijk is wat de bediener op het scherm ziet. Bij elke validatiefout wordt **niets** opgebouwd — er is geen halfklare `Data.Execution.Figures`, dus de machine ziet nooit een onvolledige job.

## Kernstructuren

| Type | Bestand | Betekenis |
|---|---|---|
| `clsData.OriginalData : List<clsDataItem>` | `clsData.cs` | ruwe ingavedata, één item per getekende/geïmporteerde vorm |
| `clsDataItem.ProcessedFigures : List<FigureInformation>` | `clsData.cs:299` | output van `GetAllOriginalFigures()`, input van ProcessFigures |
| `clsData_Execution` (`Data.Execution`) | `clsData.cs:92-117` | output-container: `Plate`, `Figures` (**= de executionlist**), `FiguresForVisualition`, `NozzleSize`, `ContourTool` |
| `FigureInformation` (extends `FigureInformation_Base : StandardFigureInformation`) | `FigureInformation.cs:69` | één uitvoerbare figuur: `Figure` (geometrie), `Id`, `PunchingPoint`/`StudWeldingPoint` (null ⇒ snijfiguur), `ClampsIndex`, `WasteBin(Translated)`, `PlateRotationAngle`, `LoaderInfo`, `CuttingParameterTypeIndex(Translated)`, `MarkingName`/`FilmBurningName(Translated)`, `ContourTool` |
| `TagInfo` (lokaal aan ProcessFigures) | `GenerateFigures.cs:20-36` | scratch-struct op `Figure.Tag`: draagt bovenstaande metadata mee vóór ze in een echte `FigureInformation` terechtkomt |

## Verwerking, in volgorde

1. **Guard + reset** (`:56-62`) — `Data==null` → `"Data=null"`. `Data.Execution.Figures`/`FiguresForVisualition` geleegd (of `clsData_Execution` aangemaakt).
2. **Materiaal/snijparameter-check** (`:63-77`) — leeg materiaal of dikte < 0.01 → foutmelding. Tenzij `Data.PunchOnly`: `MaterialCuttingParameters` opzoeken op materiaal+gas+dikte, ontbrekend → `Illegal_cutting_parameters`. `Data.Execution.NozzleSize` komt van de eerste gevonden `Info.NozzleSize`.
3. **Plaat kopiëren** (`:84`) — `Data.Execution.Plate = Data.Plate.Clone()`.
4. **Per figuur: tag-pass** (`:88-233`), voor elk enabled item × elke niet-visualisatie-only `ProcessedFigures`-entry:
   - Verzamelt `item.ErrorTxt` (laatste wint) in de terugkeerboodschap.
   - Snijtype-index: figuur → item → plaat als fallback; `index<1` → `Default_plate_CUTTING_type_not_set_`. **Enkel voor gewone snijfiguren** — figuren met `PunchingPoint`/`ContourTool`/`StudWeldingPoint` slaan dit hele blok over (`:144`).
   - Bij "Marking"/"FilmBurning"-snijtype: naam-resolutie (figuur→item→plaat) + deduplicatie via `CheckMarkingUsed`/`CheckFilmburningUsed` (`:375-399`).
   - Bouwt `TagInfo` en zet die op `figInfo.Figure.Tag` (en elk element van `Figures_Array` bij een array-/patroonfiguur).
   - `item.ProcessedFigures == null` → logt `"Internal error : No processed figures"` (`:135`, ook in `Doc_Logging_Overzicht.md`) en `continue`t — defensieve guard, hoort niet normaal te vuren.
5. **Executionlist opbouwen** (`:236-269`), enkel wanneer **niet** flycutten of flycutten-met-continue-figuren (`Program.Settings.FlyCut.EnableFlyCut==false || ContinuousFigures==true`): per enabled item, per enabled niet-visualisatie `ProcessedFigures[].Figure`, in de volgorde van `ProcessedFigures` (dus **item-volgorde in `OriginalData`, dan figuur-volgorde binnen het item** — geen optimalisatie/sortering hier), `AddFigureToExecutionList` (`:403-430`) aanroepen: evt. omzetten naar een continue flycut-figuur (`GetContinuFigure`), inpakken in een nieuwe `FigureInformation`, `TagInfo`-velden overkopiëren, toevoegen aan `Data.Execution.Figures`.
6. **Continue-lijnen flycut-modus** (`:272-280`), het andere (exclusieve) geval (`EnableFlyCut && ContinuousLines`): `ProcessEntitiesInFlyCutMode(Data)` (`:506-591`) — volledig ander algoritme, negeert figuurgrenzen per item en hergroepeert **alle** entiteiten over **alle** items heen per snijhoek, dan per Y-coördinaat, tot doorlopende multi-entiteit-figuren met inloop/uitloop (`ContinuousLines_MinRunInDistance`).
7. **Visualisatiefiguren** (`:283-294`) — alle `VisualisationOnly && !ReferencePoints`-figuren apart in `Data.Execution.FiguresForVisualition` (nooit uitgevoerd, enkel weergave).
8. **Cartesian-robotvertaling** (`:297-304`) — debug/robotconfig-afhankelijke coördinaatverschuiving (`Program.Settings.Debug.CartesianMode`).
9. **Nummering** (`:307-308`) — `fig.Figure.Id = 1,2,3,...` in finale lijstvolgorde. **Dit `Id` is het figuurnummer** dat later in usercode `G201;ID=` verschijnt (zie [[Personal-Boschert-LaserMachine--usercodes]]).
10. **Finale piercing/snij-check** (`:310-370`), overgeslagen bij `Data.PunchOnly`: `param.CheckPiercingValues()` als snijtype 1 of 2 gebruikt is, `param.CheckCuttingValues(i)` per gebruikt snijtype, `CheckValues()` per gebruikte marking/filmburning — falen geeft een rijke, vertaalde meerregelige fout met materiaal/dikte/snijtype. Tot slot `Figure.Simplify(0.1)` op elke niet-pons-, niet-flycut-figuur (`:358-369`).

## Twee flycut-algoritmes — niet verwarren

Stap 5 en stap 6 zijn **wederzijds exclusief** en produceren figuren op fundamenteel verschillende manieren, gestuurd door dezelfde instellingengroep. Bij "waarom ziet mijn flycut-job er anders uit dan verwacht" eerst kijken naar `Program.Settings.FlyCut.EnableFlyCut` / `ContinuousFigures` / `ContinuousLines`.

## Output

`Data.Execution.Figures : List<StandardFigureInformation>` (concreet `FigureInformation`), elk met uniek oplopend `.Figure.Id`, in finale uitvoervolgorde, elk met (via de `TagInfo`-kopie) snijtype, marking/filmburning, pons-/lasboutpunt, loader-info, klemindex, afvalbak, plaatrotatiehoek. `Data.Execution.FiguresForVisualition` is een parallelle, niet-uitgevoerde lijst. `Plate`/`NozzleSize`/`ContourTool` zijn de overige gevulde velden.

## Aandachtspunten / te verifiëren

1. **Regel 219** (`if (Tag.LoaderInfo != null) ;`) is een no-op guard met direct erna een uitgecommentarieerde regel (`//if (Tag.LoaderInfo?.Stack.X<1500) Tag.LoaderInfo.Stack.X +=1500;`) — lijkt uitgeschakelde/verlaten logica, niet als actief gedrag documenteren.
2. `LoaderInfo`, `PunchingPoint`/`StudWeldingPoint`, `PunchingToolInfo` worden hier enkel doorgegeven, niet berekend — die logica leeft (vermoedelijk) in `PunchingFunctions.cs`, niet in deze skill onderzocht.
3. Deze skill dekt niet `clsData.GetAllOriginalFigures()` (de stap ervóór) — dat verdient een eigen skill/onderzoek indien nodig.

## Waar zoeken bij een concrete vraag

- "Waarom krijgt figuur X het verkeerde snijtype/marking/filmburning?" → stap 4 hierboven, `GenerateFigures.cs:88-233`.
- "Waarom klopt figuurnummer N (G201;ID=N) niet?" → stap 9, `GenerateFigures.cs:307-308` — volgorde bepaald door item-/figuurvolgorde in `Data.OriginalData`, niet door positie op de plaat.
- "Illegal cutting parameters / CheckPiercingValues / CheckCuttingValues-foutmelding bij Start" → stap 2 of stap 10.
- "Flycut doet vreemd" → zie sectie hierboven, `Program.Settings.FlyCut.*`.

## Methods/files geanalyseerd (skill hergenereren indien gewijzigd)

- `ProcessMotionClass.ProcessFigures` — `1_Classes/Subs/GenerateFigures.cs:52-373`
- `ProcessMotionClass.CheckMarkingUsed` / `CheckFilmburningUsed` — `GenerateFigures.cs:375-399`
- `ProcessMotionClass.AddFigureToExecutionList` — `GenerateFigures.cs:403-430`
- `ProcessMotionClass.GetContinuFigure` — `GenerateFigures.cs:434-504`
- `ProcessMotionClass.ProcessEntitiesInFlyCutMode` — `GenerateFigures.cs:506-591`
- `ProcessMotionClass.SortByY` / `SortByAngle` — `GenerateFigures.cs:593-617`
- `clsData_Execution` — `1_Classes/Data/clsData.cs:92-117`
- `FigureInformation` / `FigureInformation_Base` — `1_Classes/Data/FigureInformation.cs:55-180`
- `clsDataItem.ProcessedFigures` + omliggende velden — `clsData.cs:299,355-372`
- (Stroomopwaarts, enkel als context, niet volledig geanalyseerd) `clsData.GetAllOriginalFigures` — `clsData.cs:437-1027`
- `_ReadMe\ReadMe.txt` (volledig, 46 regels) — pipelinekaart van de auteur zelf
- Repo: enkel `R:\Projects\Boschert\BOSHERT_LaserMachine` (andere mappen onder `R:\Projects\Boschert\` zijn oude/alternatieve kopieën)
