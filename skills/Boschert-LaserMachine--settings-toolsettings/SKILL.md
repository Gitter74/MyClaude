---
name: Boschert-LaserMachine--settings-toolsettings
description: Alle instellingen van ToolSettings in het BoschertCNC PC-programma (Tools.json, ToolsData.xml, ToolsDefault.xml) - de toolbibliotheek voor de ponsunit van Combi-machines - ToolParameters met ActionType (Punching, ThreadCutting, Wheel, Cutting, Marking, Embossing, Engraving), Holder (CombiSingle, Revo3..Revo8, InsertRev*), ToolShape, Revo-tools met inserts, en per veld de betekenis, eenheid en hoe het in het exportbestand terechtkomt (500;TOOL=..., 503;p2;p3). Gebruik deze skill zodra je moet weten wat een toolveld betekent (ToolLength, WorkingHeight, PunchInDie, PU, ToolGrindingLength, SafeDistance, PositionAngles, DieClearance, ActiveDie, UseStripper, PunchingVelocity, Pitch, RunIn, MinimumOverlap, MountedAngle, PositionX/Y, Revo), hoe stempelposities p2/p3 berekend worden, waarom een tool "Safedistance / Workingheight / Punch in die = 0" meldt, of waar tools en teller (NumberOfPunches) bewaard worden. De ToolPost (welke tool in welke revolverpositie zit) en de PLC-structuren staan hier niet.
---

# BoschertCNC - ToolSettings (toolbibliotheek)

`ToolSettings` (`BOSCHERT_Common/1_Classes/Settings/ToolSettings.cs`, namespace `Boschert_Functions._1_Classes.Settings`, `Program.ToolSettings`) is de **bibliotheek van alle pons-/bewerkingstools** van de machine. Het leeft in het **gedeelde project `BOSCHERT_Common`** (`../BOSCHERT_Common/`), niet in de repo van de laser-HMI; de datamodellen staan in `BOSCHERT_Common/1_Classes/Settings/Tools/`.

Verwante skills: [[Boschert-LaserMachine--settings-programsettings]] (o.a. `MachineType`), [[Boschert-LaserMachine--executionlist-to-exportfile]] (de `500`/`503`-regels), en de usercode-skill.

## Wanneer is dit relevant

- Tools worden **enkel geladen als `Program.MachineType.IsCombi()`** (CombiLaser of MPL4020; `BaseForm.cs`). Op `MachineType.LaserMachine` en dus zonder ponsunit is de bibliotheek niet geladen en zijn in `MachineToolConfiguration.Initialise()` alle toolvormen, -typen en -houders uitgeschakeld.
- `CU_Profi`/`CU_Master` hebben eigen toolconfiguraties (A/B/C/D-stations); hier niet uitgewerkt.

## Bestanden en opslag

| Bestand (`<ApplicationPath>\Settings\`) | Inhoud | Klasse | Laden / opslaan |
|---|---|---|---|
| `Tools.json` (`FILES.ToolParameters`) | de toolbibliotheek: `{ "toolParameters": [ ToolParameters, ... ] }` (klasse `AllToolData`) | `ToolSettings.ToolParameters` | `Load()` bij opstart (Combi); valt terug op `Tools.xml` als het JSON-bestand ontbreekt. `Save()` schrijft JSON en logt wijzigingen t.o.v. `LastToolParameters` naar `Program.Log` |
| `ToolsData.xml` (`FILES.ToolParameterData`) | gebruiksdata per tool: `ToolData { Id, NumberOfPunches, NumberUsed, DateTimeUsed }` | `ToolSettings.ToolParameterData` | `LoadData()` bij opstart; `SaveData()` bij elke `IncrementTool`/`ResetTool` |
| `ToolsDefault.xml` (`FILES.DefaultToolParameters`) | sjabloon-tools per (holder, actietype) voor nieuwe tools | `ToolSettings.DefaultToolParameters.DefaultTools` | `LoadDefaultParameters()` (maakt het bestand aan als het ontbreekt en vult ontbrekende combinaties aan) |
| `<ApplicationPath>\ToolPictures\<Id>.png` | pictogram per tool (gegenereerd) | `ToolParameters.GetPicture()` | wordt weggegooid met `ResetPicture()` |

- `ToolParameters.Id` (Guid) is de **sleutel**; de toolpost (zie de ToolPost-klasse) en `RevoToolItem.InsertId` verwijzen ernaar. `Copy()` maakt een kloon met nieuwe `Id`.
- `ToolData` is niet deel van `Tools.json`: de `ToolParameters.ToolData`-property zoekt de rij op `Id` in `ToolsData.xml` (of geeft een lege `ToolData`).
- **Tellers**: `BaseForm.cs` leest de PLC-slagtellers `stStrokeCounters.astCounters[1..10]` en roept bij `xDone` `ToolSettings.IncrementTool(id, diCounter)` aan: `NumberOfPunches += diCounter`, `NumberUsed++`, `DateTimeUsed = nu`. `ResetTool(id)` zet `NumberOfPunches` op 0 (na slijpen/vervangen). `UpdateToolParameterData()` sorteert de bibliotheek op laatst gebruikt, dan op meest gebruikt.
- Bij `Load()` wordt elke tool gecontroleerd: `Check()`, `CheckValues()`, vormfiguur omgekeerd als de omloopzin -1 is, en bij multitools wordt `MountedAngle` van een insert op 0 gezet als die hoek niet in de `PositionAngles` van de insert voorkomt.
- Hulpfuncties: `FindToolByID`, `FindToolByNumber`, `FindToolByDescription`, `FindRevoTool(insertId, out index)`, `CalcNextFreeToolNumber()` (kleinste vrije nummer vanaf 1), `CalcNextFreeToolName(name)`.

## `ToolParameters` (één tool)

| Property | Betekenis |
|---|---|
| `Id` | Guid, unieke sleutel |
| `Name` | Naam. In het exportbestand worden spaties `_`, en de naam `N` wordt `_N` |
| `Number` | Toolnummer (uniek bedoeld; > 0 telt mee voor `CalcNextFreeToolNumber`) |
| `ActionType` | `ET_ToolActionType`: `Unknown=0, Punching=1, ThreadCutting=2, Wheel=3, Cutting=4, Marking=5, Embossing=6, Engraving=7` |
| `Holder` | `ET_HolderType`: `Unknown, A_Station, B_Station, C_Station, D_Station, CombiSingle, Cutting, [StartRevoTools], Revo3, Revo4, Revo6, Revo7, Revo7_Slitter, Revo8, [EndRevoTools], [StartInsert], InsertRev3, InsertRev4, InsertRev6, InsertRev7, InsertRev7_Slitter, InsertRev8, [EndInsert], Special` |
| `IsRevo` / `HasRevo` | `IsRevo` = houder is een Revo-kop (multitool); `HasRevo` = houder is een **insert** (past in een Revo-kop) |
| `LubricationMode` | `ET_ToolLubicationMode_PC`: `None, Outside, Inside` (smering). Bij `CU_Profi` wordt `Inside` naar `Outside` gezet |
| `Description` | Afgeleid uit de vorm (zie ToolShape), of `Name` in hoofdletters; niet bewaard |
| `InMachine` | Niet bewaard: `CheckToolsInMachine()` zet dit op basis van de toolpost (voor het machine-filter) |

**Precies één** van de volgende sub-objecten is ingevuld, naar gelang het type; de andere zijn `null`:

| Sub-object | Wanneer |
|---|---|
| `SinglePunchingTool` (`SingleTool_Punching_Parameters`) | ponstool (`Punching`) |
| `SingleCuttingTool` (`SingleTool_Cutting_Parameters`) | snij-ponstool (`Cutting`, met `Holder = Cutting`) |
| `SingleEmbossingTool` | `Embossing` |
| `SingleThreadCuttingTool` | `ThreadCutting` (tappen) |
| `SingleWheelTool` | `Wheel` |
| `SingleEngravingTool` | `Engraving` |
| `SingleMarkingTool` | `Marking` |
| `RevoTool` (`RevoToolParameters`) | de Revo-kop zelf (multitool) |

Een **insert** is een gewone single tool (Holder `InsertRev*`) die door een Revo-kop via `RevoToolItem.InsertId` wordt aangeduid.

## Velden die (bijna) alle single tools hebben

Eenheden: lengtes in mm, hoeken in graden. De helptekst komt uit `Descriptions.cs`.

| Veld | Helptekst / betekenis |
|---|---|
| `Shape` | `ToolShape`, zie verder |
| `ToolLength` | Originele lengte van een nieuwe tool |
| `ToolGrindingLength` | Verschil tussen werkelijke lengte en originele lengte (slijten/slijpen); 0 voor nieuwe tools. Veld bij ponstool, snij-ponstool en embossing; enkel bij de enkele ponstool wordt het in de stempelpositie gebruikt: effectieve lengte = `ToolLength - ToolGrindingLength` |
| `WorkingHeight` | Afstand tussen tool en materiaaloppervlak na het ponsen, tussen 2 opeenvolgende slagen |
| `PunchInDie` | Extra afstand na het doorponsen van het oppervlak (de tool gaat zo ver in de matrijs, voor afvoer van afval) |
| `SafeDistance` | Veiligheidszone van de tool, opgegeven als **diameter**. Bij `SafeDistance2 >= 0,1` is de zone een rechthoek `SafeDistance × SafeDistance2`, geroteerd over de oriëntatiehoek. `GetSafeDistance(hoek)` geeft de halve waarde (straal/max-X); voor een insert de waarde van zijn Revo-kop (130 als de Revo niet gevonden wordt), zonder interface 100 |
| `HolderDiameter` | Diameter van de houder (bij Revo-koppen: van de inserthouder). **Verouderd bij single tools**: bij Combi wordt hij bij `Check()` naar `SafeDistance` verplaatst en op 0 gezet |
| `MinimumOverlap` | Minimale overlap bij nibbelen (aaneenrijgen van slagen). In `PunchingFunctions.cs` wordt `Math.Max(MinimumOverlap, 1)` gebruikt |
| `PositionAngles` | Mogelijke hoeken waarin de tool in de houder/machine gemonteerd kan worden |
| `DieClearance` | Lijst beschikbare matrijzen met verschillende speling (clearance = afstand tussen matrijs en toolmaat) |
| `AllowForce60T` | Tool mag gebruikt worden met de 60-tons cilinder |
| `PunchingVelocity` | Slagsnelheid in %, 1..100; buiten dat bereik of niet aanwezig = 100. Gaat als `F=` in `503;...` |
| `UseStripper` | Gebruik van de afstrijker. Bitmask in `500;...;S=`: **1** = gebruiken, +**2** `StripperUpBeforeLaserMode`, +**4** `StripperUpBeforeRepositioning`, +**8** `StripperUpAtEndProgram`; `S=0` als `UseStripper` uit staat |
| `Embossing` (op ponstool en insert) | markeert dat deze tool ook embossen kan (betekenis niet nader uitgezocht) |
| `H1`, `H2` | ponstool: `H1` = "Original length of a new tool (see image)"; `H2` niet uitgewerkt |
| `PU` | Dikte van het rubber ("gummy") onder de tool; wordt bij een enkele ponstool van `p2` afgetrokken |

### Extra velden per type

| Type | Extra velden |
|---|---|
| Ponstool | `ActiveDie`, `ActiveDieMethod` (int), `ActiveDieDistance` (maximale afstand die de matrijs omhoog in het materiaal kan), `ActiveDieVelocity`, `ActiveDieZeroOffset` (verschil matrijshoogte t.o.v. standaardmatrijs = extra afstand naar beneden om het materiaal te verplaatsen), `ActiveDieWithOpenXpull` (klemmen open tijdens de active-die-sequentie). `GetActiveDieWorkingHeight()` = `-ActiveDieDistance - ActiveDieZeroOffset` (0 zonder active die) |
| Snij-ponstool | `BlockMultiCut` (snede in 1 slag), `MinCutOutOfBorder` (minimale afstand buiten het profiel), `ToolShapeWidth`, `ToolShapeLength`, `PositionAngles`, `DieClearance`, `MinimumOverlap` |
| Embossing | `EmbosDistance` (maximale diepte in het materiaal), `PunchingTime` (ms dat de tool in het materiaal blijft), `PrePunchTool` (Guid voorponstool), `MinCutOutOfBorder`, `MinCutOverlay`, active-die-velden; `ActiveDieMethod`: 1 = bovenste omlaag, onderste omhoog, onderste omlaag, bovenste omhoog; 2 = onderste omhoog, bovenste omlaag, bovenste omhoog, onderste omlaag |
| Tappen | `Pitch` (verplaatsing per omwenteling), `RunIn` (extra afstand het materiaal in vóór de volle tapdiameter bereikt is), `RunOut`, `RotationSpeed` (rpm bij in/uit het materiaal), `SprayTime` (olie-spuittijd), `SprayPauseTime`, `SprayFlushTime` (blaastijd na het spuiten vóór het tappen), `FlushTime` (blaastijd na het tappen), `PrePunchTool` (Guid). `GetTapRotations(dikte) = (RunIn + dikte) / Pitch` (0 als `Pitch < 0,01`). Eenheid van de tijden niet in de UI-tekst vermeld |
| Wheel, Engraving | `MaximumVelocity`, `MaximumAcceleration` (eenheid niet nagekeken), `PunchingVelocity` (alleen Engraving); Wheel heeft ook `ToolLength`, `MinimumOverlap` |
| Marking | alleen `Shape`, `SafeDistance`, `SafeDistance2` |

## Meervoudige tools: `RevoToolParameters` en `RevoToolItem`

Een **Revo-kop** (`RevoToolParameters`, `Holder = Revo3/4/6/7/7_Slitter/8`) draagt 3..8 posities. Velden van de kop: `HolderDiameter`/`ToolDiameter` (alias), `ToolLength`, `WorkingHeight`, `PU`, `PosCilinderDown`, `SafeDistance`/`SafeDistance2`, `AllowForce60T`, stripper-vlaggen, `ToolPositionRadius` en `Tools` (lijst `RevoToolItem`, één per positie, namen "Position n"). `CheckValues` eist `SafeDistance` en `WorkingHeight` ≠ 0.

Een `RevoToolItem` (positie op de kop):

| Veld | Betekenis |
|---|---|
| `InsertId` | Guid van de insert-tool (`ToolParameters`) in deze positie; leeg = nieuwe Guid |
| `Enabled` | positie actief |
| `PositionX`, `PositionY` | Middelpunt van de insert **t.o.v. het middelpunt van de kop**, in mm (de helper `SetDefaultValues_Combi`, in de code uitgecommentarieerd, bevat voorbeeldwaarden: Revo8 = 8 posities op een cirkel met straal 35 mm; Revo4/6/7 idem met eigen waarden) |
| `MountedAngle` | Hoek waarmee de insert gemonteerd is (moet in de `PositionAngles` van de insert zitten, anders 0 bij het laden) |
| `PositionAngles`, `MinimumOverlap`, `Embossing`, `ActiveDie` | overgenomen/gekopieerde eigenschappen van de positie |
| `HeadX`, `HeadY`, `HexAngle` | niet nader uitgezocht |

`GetPositionAngle()` = `atan2(PositionY, PositionX)` in graden (enkel voor Combi; anders 0); `GetOffset(hoek)` = de verschuiving die nodig is om positie *n* onder het ponscentrum te brengen (`-(PositionX, PositionY)` geroteerd over `hoek - MountedAngle - GetPositionAngle()`).

## `ToolShape` (vorm)

`Shape` = `ET_ToolShape`: `Unknown, Circle=1, Rectangle=2, Obround=3, Complex=4`. Velden: `Diameter` (rond), `Width`, `Height`, `Radius` (afronding), `Angle` (draaihoek van de vorm, graden), `WidthDXF`, `RefPointUseCenter`/`RefPointX`/`RefPointY` (referentiepunt van de vorm: midden van de figuur of vrij punt), `Fig` (de eigenlijke figuur, `DXFConversion.Entities.Figure`, bij `Complex` uit een DXF) en `figAngle`. `UpdateShape()` herbouwt `Fig` uit de parameters.

`GetDescription()` geeft de korte beschrijving die als `Tool.Description` dient: `RO <d>` (rond), `SQ <w>` (vierkant), `RE <w> <h> [hoek]`, `OB <w> <h> [hoek]` (obround), `RR <w> <h> <r> [hoek]` (afgeronde rechthoek), `Complex [hoek]`; `FromDescription()` doet het omgekeerde.

## Hoe de stempelposities berekend worden (`PathExecution_ExecuteList.CalculateStampPositions`)

Voor elke ponstool schrijft het exportbestand: `500;TOOL=<naam>;Rp=<hoek>;S=<stripper>;ID=<guid>` en `503;p2=<p2>;p3=<p3>;t=<ms>;F=<snelheid%>`. `p2` = startpositie boven de plaat, `p3` = positie waar de tool door de plaat is. Formule (PLC-waarden `lrStampPositionZero`, `..._ToolLength`, `lrStampOffsetAbovePlate`, `lrStampPositionHigh/Low`, `stTools.lrHeight*` zijn PLC-machine-instellingen uit de communicatieklassen):

```
platePosition = lrStampPositionZero + lrStampPositionZero_ToolLength
```

| Toolsoort | `platePosition` | `p2` (voor optelling) | `p3` (voor optelling) |
|---|---|---|---|
| Insert in Revo | `- Revo.ToolLength` | `- Revo.WorkingHeight` | `+ lrHeightInsertInRevoTool - insert.ToolLength + insert.PunchInDie` |
| Enkele ponstool | `- lrHeightSingleToolHolder + lrHeightOfToolInSingleTool - (ToolLength - ToolGrindingLength)` | `- PU - WorkingHeight` | met `ActiveDie`: `- plaatdikte`; anders `+ PunchInDie` |
| Tappen | `- lrHeightSingleToolHolder + lrHeightOfToolInSingleTool - ToolLength` | `- WorkingHeight` | `- plaatdikte` |
| Embossing | idem | `- WorkingHeight` | `- plaatdikte`; `t = PunchingTime` |
| Wheel / Engraving | idem | `- 6` (vaste 6 mm) | `- plaatdikte - 6` |

Daarna: `p2 += platePosition`, `p3 += platePosition`, `p2 -= plaatdikte`, `p2 -= lrStampOffsetAbovePlate`, `p2 = min(p2, p3 - 4)`. Fout `Illegal_stamp_positions` als `p2` of `p3` buiten `lrStampPositionHigh..lrStampPositionLow` valt of `p3 < p2`. Een tooltype zonder tak geeft `Tool_0_not_supported`; een insert zonder Revo geeft `Cannot_find_revo_tool_for_0`.

## Validatie (`CheckValues`)

Voor ponstool, tappen (en niet-insert) moeten `SafeDistance`, `WorkingHeight` en (ponsen) `PunchInDie` ≥ 0,1 in absolute waarde zijn; snij-ponstool: `SafeDistance`, `WorkingHeight`, `PunchInDie`; Embossing: `SafeDistance`, `WorkingHeight`; Marking: `SafeDistance`; Revo: `SafeDistance`, `WorkingHeight`; Wheel/Engraving en `RevoToolItem`: geen controle. Voor inserts (`Holder` tussen `StartInsert` en `EndInsert`) vervalt de controle omdat de waarden van de Revo-kop gelden. Foutmelding: `<Naam> : Safedistance = 0` / `Workingheight = 0` / `Punch in die = 0`.

## Machine- en toolfilter

`MachineToolConfiguration.Initialise()` bepaalt welke vormen, typen en houders in de UI beschikbaar zijn (Combi/MPL4020: cirkel/rechthoek/obround/complex; houders `CombiSingle`, `Revo4/6/7/7_Slitter/8` en `InsertRev*`, niet de A..D-stations en niet `Revo3` als kop; typen Punching, ThreadCutting, Wheel, Cutting, Embossing, Engraving - **niet Marking**). `ToolFilter`/`FilterSingleTools` filtert de lijst op `InMachine`, soort (single/multi/insert), houder, type, vorm en tekst; de filterinstellingen staan niet in `Tools.json` (waar ze wel bewaard worden is niet uitgezocht).

## Waar past de gebruiker ze aan

`Frm_ToolParameters_new` (`BOSHERT_LaserMachine/9_Main/`) en de controls in `BOSCHERT_Common/2_UserControls/PunchingTools/` (`UC_ToolParameters`, `UC_ToolShape`, `UC_MultiToolItem`, `UC_ToolList`, `UC_ToolFilter`, ...) en `ToolDetails/`. Tools importeren via `Popup_ImportTools`; dialogen starten in `Program.Settings.DataDirectory`. De hoogten `lrHeightOfToolInSingleTool`, `lrHeightSingleToolHolder`, `lrStrokeSingleTool`, `lrHeightInsertInRevoTool`, `lrHeightRevoToolHolder` (tags in `UC_ToolParameters`) zijn PLC-instellingen, geen `ToolSettings`.

## Valkuilen

1. Tools bestaan niet als `MachineType.LaserMachine`; controleer `Program.MachineType.IsCombi()` voor je iets verwacht.
2. `ToolData` (tellers) staat in een ander bestand dan de tool zelf; bij het kopiëren van `Tools.json` naar een andere machine gaan de tellers niet mee.
3. `HolderDiameter` is bij single tools een erfenis: bij Combi wordt hij naar `SafeDistance` gekopieerd en op 0 gezet.
4. `ToolSettings.CalcNextFreeToolName` geeft bij een bestaande naam `name + "_0"` terug (niet het eerste vrije volgnummer), zodat namen nog steeds kunnen botsen.
5. Bij `Load()` wordt elk `ToolParameters` gecontroleerd op `null` en `CheckValues` gedraaid, maar de foutmelding daarvan wordt weggegooid; fouten zie je pas bij het gebruiken.
6. Enkel `Punching` en `Cutting` worden in `FilterSingleTools` op vorm gefilterd.
7. Eenheden van tappen-tijden en van de snelheden/versnellingen van Wheel en Engraving staan niet in de code; kijk in het toolscherm of vraag het na voor je ze gebruikt.

## Niet nagekeken

`H2`, `PosCilinderDown`, `ToolPositionRadius`, `HeadX/HeadY/HexAngle`, `ActiveDieMethod` voor ponstools, `Embossing`-vlag, `Marking` als bewerkingstool op de Combi, de inhoud van `ToolsDefault.xml`, de ToolPost-klasse (`ToolPost.json`).

## Geanalyseerd

Bestanden: `BOSCHERT_Common/1_Classes/Settings/ToolSettings.cs`, `.../Tools/ToolParameters.cs`, `ToolParameters - Single - *.cs`, `ToolParameters - Revo.cs`, `Toolparameters - RevoInsert.cs`, `ToolParameters - ToolShape.cs`, `ToolParameterInterfaces.cs`, `ToolData.cs`, `ToolParameters - Extentions.cs`, `ToolFilter.cs`; `BOSCHERT_Common/0_ProgramSettings/Descriptions.cs` en `Files.cs`; `BOSCHERT_Common/0_Machine_Specific/MachineToolConfiguration.cs`; `BOSHERT_LaserMachine/1_Classes/Subs/PathExecution_ExecuteList.cs` (`AddPunchingToolInfo`, `CalculateStampPositions`), `9_Main/BaseForm.cs` (laden, slagtellers). Toestand: branch `develop_4020_Claude`, 2026-09-30.
