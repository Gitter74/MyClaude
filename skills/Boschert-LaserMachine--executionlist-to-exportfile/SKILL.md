---
name: Boschert-LaserMachine--executionlist-to-exportfile
description: Hoe BoschertCNC (C#) de opgebouwde executionlist (ExecutionClass.List) omzet in het letterlijke exportbestand (usercodes >100 + ruwe G0/G1/G2/G3-bewegingsregels) - ProcessMotionClass.executeExecutionList() (1_Classes/Subs/PathExecution_ExecuteList.cs). Bevat de volgorde/herkomst van elke usercode per stap-type (klemmen/pons/laser/lasbout/contour/rotatie/flip), hoe loader-commando's (410/411/412 → 810/811/812) achteraf naar voren verplaatst worden, en hoe Recover() (crash-/tiptouch-herstel) een ingekorte lijst met ;RECOVER opnieuw wegschrijft. Gebruik deze skill zodra je een concrete regel in een exportbestand moet verklaren, moet uitzoeken waarom een loader-preload-commando (G8xx) er niet/verkeerd in staat, of moet uitzoeken wat er anders is aan een herstart na tiptouch/crash (Recover) t.o.v. een gewone start.
---

# BoschertCNC - executeExecutionList (executionlist → exportbestand)

## Plaats in de pipeline

Zie [[Boschert-LaserMachine--process-figures]] (bouwt `Data.Execution.Figures`) en [[Boschert-LaserMachine--create-exportfile]] (de orchestrator die de klemmen-/oriëntatiewizard doorloopt en `ExecutionClass.List` samenstelt — **dat is de "executionlist" die deze skill leest**, niet `Data.Execution.Figures`). Deze skill is de laatste stap: `ExecutionClass.List` (typed C#-objecten: `ClampsPositionClass`, `FiguresClass`, `PunchingClass`, ...) → het letterlijke tekstbestand dat de PLC als GCode inleest. Zie [[Personal-Boschert-LaserMachine--usercodes]] voor de volledige, gevalideerde tabel van alle usercode-parameters — deze skill herhaalt die tabel niet, enkel de omliggende schrijflogica en -volgorde.

**Correctie op de eigen README van de repo** (`_ReadMe\ReadMe.txt` zegt *"ExecuteExecutionList() → CreateExportFileFigures()"*): dat pijltje klopt niet als letterlijke aanroep. `CreateExportFileFigures` is gedefinieerd in `PathExecution_CreateExportFile.cs:694` en wordt enkel vanuit datzelfde bestand aangeroepen (`:641,1705`) — nooit vanuit `PathExecution_ExecuteList.cs`. De README-pijl beschrijft vermoedelijk een conceptuele volgorde, geen echte call. Twee onafhankelijke instappunten leiden wél echt naar `executeExecutionList`:

```
Frm_RunForm → ExecuteCycle.cs
   │
   ├─ newStart  → CreateExportFile() (zie [[Boschert-LaserMachine--create-exportfile]])
   │                  └─ End_CreateExportFile() → executeExecutionList(out errorItem)   [:42, 0-arg-overload]
   │                        └─ forwardt naar executeExecutionList(executionList, isRecover:false, new StartConditions(), out errorMsg)  [:90]
   │
   └─ recover/automatic_recover → Recover(filename, automatic, OnFinished)   [PathExecution_ExecuteList.cs:2265, ZELFDE bestand]
                  └─ executeExecutionList(recoverList, isRecover, startConditions, out errorItem)   [:2893]
```

Beide paden komen dus samen in **dezelfde** schrijflus, `executeExecutionList(ExecutionClass execList, bool isRecover, StartConditions startConditions, out ErrorItem errorItem)` (`:90`). Er is ook een **4de, door de gebruiker niet genoemde stap** die hierna volgt: `ProcessMotionClass.CheckGCodeFile` (`GCodeDataCheck.cs`) valideert het geschreven bestand achteraf — niet in deze skill onderzocht.

## Kernstructuren

- **`ExecutionClass`** (`PathExecution_CreateExportFile.cs:285`) — `Plate` (plaatcontour) + `List` (`List<object>`, polymorf — de eigenlijke executionlist). Elk item in `.List` is één van: `ClampsPositionClass`, `ClampRepositionClass`, `TransformationDataClass`, `FiguresClass`, `PunchingClass`, `StudWeldingClass`, `ContourClass`, `RotatePlate`, `FlipPlate` — zie [[Boschert-LaserMachine--create-exportfile]] voor hun velden.
- **`StartConditions`** (geneste klasse, `:52-57`): `AnglePlateRotation`, `FlipH`, `FlipV` — enkel gebruikt om de `G200`-initregel z'n `;R=`/`;FLIPH`/`;FLIPV`/`;FLIPHV`-suffix te seeden (`:160-167`), zodat een herstelde run geen rotatie/flip opnieuw aanvraagt die de machine fysiek al uitgevoerd had.
- **`ErrorItem`** — opgebouwd met een `ET_Error`-enumwaarde + argumenten doorheen de hele methode, teruggegeven via `out` (en soms direct `return false` bij validatiefouten, bv. herpositionerings-Y-offset buiten bereik, `:593-595`).

## Schrijflus, in volgorde (alle regelverwijzingen: `PathExecution_ExecuteList.cs`)

1. **Setup** (`:90-127`) — plaatbreedte/-hoogte uit `data.Plate.Figure`, snapshot van machine-instellingen (`Program.PlcLaser`/`PlcCombiLaser`), reset `crashDetectionObjects`, `lastPos` = actuele motorpositie, initiële `refposX/refposY` per `Program.MachineType`.
2. **Bestand openen** (`:128-148`) — `File.Open(FileName, FileMode.Create)` → `exportFileStream`. Guard logt `"Internal error : writer not null"` als een vorige writer/stream niet opgeruimd was (twee plekken, `:129` en `:147` — goede ankers voor "waar begint het schrijven").
3. **Kopregels**: `204;w=...;h=...;th=...` (plaat) → `200<nozzle>;S=0<R=..><FLIP..><RECOVER><LASER><PUNCH>` (init — `;RECOVER` verschijnt letterlijk enkel wanneer `isRecover=true`, `:157,167`) → `202;"<figuurnamen>"` (programmanaam, kommagescheiden namen van enabled `data.OriginalData`-items, `:169-186`) → `MODE;1;vel;acc;dec` (standaard/snelle modus, `:188-191`).
4. **Voorpas over `execList.List`** (`:193-340`) — berekent afvalbakgebruik per figuur/ponspunt (valideert dat het bakprogramma bestaat/actief is: `Illegal_bin_program_0_data` / `Bin_program_0_has_been_disabled`), en zoekt het meest linksonder-gelegen figuur/punt van de plaat (`minFig`/`minPoint`) — later gebruikt voor de CombiLaser-plaatdiktemeting.
5. **Afvalbakprogramma's schrijven** (`:342-381`) — per gebruikte bakindex: `400;P=<n> CMD=<cmd> [TimeOut=..] [Msg=[..]] V=<waarde>`-regels uit `Program.Settings.BinPrograms[i].Data`.
6. **Lijst-opschoning** (`:383-430`) — zet `.intermediate`-vlaggen op `ClampsPositionClass`/`ClampRepositionClass` (onderdrukt een overbodige `311`-transform tussen opeenvolgende klembewerkingen, `:531,606`); laat bij recover een leidend klemmen-dan-draaien-paar vallen; smelt een `RotatePlate` samen met de volgende `ClampsPositionClass` (`executeRotation:=true`) wanneer klemposities nauwelijks veranderen (tolerantie `<500`/`<1`, `:402-429`).
7. **Hoofdlus** over `execList.List`, één `if (item is X)`-blok per type — hier ontstaan alle usercodes uit de tabel van [[Personal-Boschert-LaserMachine--usercodes]]:

   | Item-type | Geschreven usercodes/regels (in volgorde) |
   |---|---|
   | `ClampsPositionClass` | evt. `312` (ontkoppelen, als een transform actief is) → `310;<posities>;x=<offsetX>;ID=<id>` (grijperposities) → beweging naar refpos → `313;BOLT1\|BOLT2;x=..[;a=<hoek>]` (klemmen sluiten, evt. plaat draaien) → evt. `306`/`305` (nozzle-reiniging/-kalibratie, enkel LaserMachine) → evt. `307` (plaatdiktemeting, enkel CombiLaser, enkel eerste klembewerking, **overgeslagen bij `isRecover`**) → evt. `311`-transform (`:445-552`) |
   | `ClampRepositionClass` | `309;<posities>;X1=..;X2=..[;y=..];ID=<id>` → `MX;<x>;1` (verplichte beweging vóór/na — inline commentaar: *"Na 309/310 en voor 311 moet altijd een beweging liggen!"*) → evt. `311` (`:554-626`) |
   | `TransformationDataClass` | rechtstreeks `311;x=..;y=..` (`:628-633`) |
   | `PunchingClass` | `203;PUNCH` (moduswissel, eenmalig) → evt. `311` → `201;ID=<figId>` → per punt: `501;Rp=<hoek>` bij hoekwijziging, beweging, dan `505;ID=..;X=..;Y=..;D=..;F=..` (actieve matrijs) of `502;ID=..;X=..;Y=..` (stamp) of `506;ID=..;FW=..;BW=..;SP=..;SON=..;SOFF=..;X=..;Y=..` (draadtapgereedschap) → evt. `304;P=<bak>` (`:635-905`) |
   | `FiguresClass` (laser) | `203;LASER` → evt. `311` → per snijtype-groep: `MODE;<2\|20>;vel;acc;dec` → (flycut-pad: `ExecuteFiguresInFlyCutMode`, `:1037`, niet onderzocht) of normaal pad: auto-regulatie-Z-marges → `AddAutoRegulationOnOffPoints` (→ `316`-codes) → tijdelijke DXF-export van het figuur (`dxf.ExportFile(tempFile)`) → `201;ID=..;CP=<idx>;CT=<type>` → `203;LASER` (per figuur) → beweging naar start indien nodig → **de ruwe G0/G1/G2/G3-regels van het tijdelijke DXF-bestand worden rechtstreeks in het exportbestand gekopieerd** (`:1101-1111` — hier komen standaard-bewegingscodes fysiek het bestand binnen; usercodes en bewegingscodes worden simpelweg na elkaar geschreven/gekopieerd, geen aparte merge-stap) → evt. `SETMODE;1;z<stopheight>` → **loader-overdracht**: bij actieve loader (`PlcLoader...xEnable`) en `tagInfo.LoaderInfo` op het figuur: `410;n=..;X1=..;S1..S4=..;C1..C4=..` (oppikken/vasthouden) dan `411;n=..;X1=..;Y1=..;Z1=..;P=..;D1=..;D2=..;ID=..;A=[x,y,w,h]` (plaatsen/stapelen) met oplopende `loaderCmdId` — anders, bij actieve afvalafvoer: `SETMODE` + `304;P=<bak>` (`:1113-1176`) |
   | `StudWeldingClass` | `203;STUD` → `500;ID=0` (tool deselecteren) → evt. `311` → `201;ID=..` → per punt: beweging, `520;ID=..;P=<programma>;X=..;Y=..`, evt. `304` (`:1233-1302`) |
   | `ContourClass` (wiel-/graveertool) | `203;CONTOUR` → evt. `311` → per figuur: `201;ID=..` → `203;CONTOUR` → toolinfo via `AddPunchingToolInfo` bij toolwissel → `510;a=<starthoek>` → `MODE;3\|4;..` (wiel vs. gravure) → ruwe DXF-regelkopie, zelfde mechanisme als laserfiguren (`:1304-1438`) |
   | `RotatePlate` | ontkoppelen indien getransformeerd → beweging naar klem-/refpos → `205;a=<hoek>` (`:1440-1468`) |
   | `FlipPlate` | zelfde positionering → `206;FLIPH` (**hardcoded** — schrijft altijd `FLIPH`, ongeacht de werkelijke flip-as van het item; bevestigt onafhankelijk de twijfel die [[Personal-Boschert-LaserMachine--usercodes]] al had over `G206`'s nooit-effectief-geëmitteerde `FLIPV`/`FLIPHV`, `:1470-1498`) |

8. **Einde cyclus** (`:1509-1582`) — beweging naar eind-/refpositie (Cartesian-debugmodus gebruikt `AddMoveZ` + absolute hoekpunten in plaats daarvan); evt. `412;n=..;X1=..` (skelet-verwijdering) bij actieve portalloader; dan **twee opeenvolgende `900`-regels**: `900{moveTo_900}{;OC indien OpenClampsAtEnd} '<info>` gevolgd meteen door een tweede, kale `900  'The end` (`:1580-1581`).
9. **Sluiten & nabewerking** (`:1584-1614`) — sluit `writer`/`exportFileStream`, enkel `if (result)`: `PreprocessGCodeFileForCombiLaser(FileName)` voor Combi-machines (`:1681`, niet diepgaand gelezen), en — **dit is het mechanisme achter de G810/811/812-"preload" van de usercodes-skill** — `ChangeExportFileToPreloadLoaderCommands(FileName)` wanneer `stOptions.xPortalLoader` actief is (`:1630`, niet volledig gelezen): herleest het net geschreven bestand en verplaatst loader-commando's naar de top, vermoedelijk `410/411/412` → `810/811/812` herschrijvend. **Dit bevestigt exact waar/hoe de PLC's look-ahead-preloadbuffer haar data krijgt: fysiek bovenaan het bestand, geproduceerd door deze nabewerkingspas — niet doordat de PLC zelf vooruit parseert.**

## Bolt1 of Bolt2 — welke kant van de machine, en wat dat met de X-positie doet

`313;BOLT1|BOLT2` en de referentiepositie waar de plaat wordt opgepakt (`refposX`) hangen af van `ProcessMotion.Bolt2` (`Bolt2 ? stPlateReference_Bolt2 : stPlateReference_Bolt1`).

**Regel (bevestigd door de machinebouwer):**

| Loader in gebruik? | Bolt | Kant van de machine |
|---|---|---|
| **Ja** | **altijd Bolt2** | **linker** zijde |
| **Nee** | **altijd Bolt1** | **rechter** zijde |

**Waar dat in de code zit:** `Frm_RunForm.SetBoltNr()` (`9_Main/Frm_RunForm.cs:2006-2016`) zet `SetBolt(true)` als `PlcLaser.G_stMachine.stSettings.stOptions.xPortalLoader` **én** `PlcLoader.G_stMachine.stSettings.xEnable` allebei TRUE zijn, anders `SetBolt(false)`. `SetBolt` schrijft `stCommand.iBoltNr` (1 of 2). Bij de start van een cyclus doet `ExecuteCycle.cs:55` `ProcessMotion.Bolt2 = useBolt2`.
**Uitzondering:** de bediener kan op het bolt-icoon klikken (`pict_Bolt_Click`, `:1999-2003`) en zo de keuze omwisselen, zolang er geen cyclus loopt (`CycleBusy`). Tijdens een cyclus volgt `useBolt2` de PLC (`iBoltNr`, `:818-824`). Een afwijkende keuze is dus mogelijk, en dan geldt de regel hierboven niet meer.

**Referentiepositie per machinetype** (`executeExecutionList`, `ClampsPositionClass`, `PathExecution_ExecuteList.cs:468-492`), met `Bolt` = de gekozen `stPlateReference_BoltX` en `positions.Last()` = de laatste (rechtse) grijper:

| Machinetype | `refposX` | `refposY` |
|---|---|---|
| LaserMachine | `Bolt.lrX + lrClampOuterWidth/2 + positions.Last()` | `Y-max − plaathoogte` |
| CombiLaser | `Bolt.lrX + positions.offsetX` | `Bolt.lrY + positions.boltY`, begrensd op Y-min/Y-max |
| MPL4020, Bolt1 | `Bolt.lrX + positions.Last()` | `100` |
| MPL4020, Bolt2 | `Bolt.lrX − plaatbreedte + positions.Last()` | `100` |

Deze positie wordt met `MoveToXY` (regels `G101` + `G01`) aangereden vóór `313`, dus vóór de `G311`-transformatie. De X-waarde is dan een **echte X-aspositie** (positie van de meest rechtse grijper, zie [[Boschert-LaserMachine--kinematics]]).

**Bijbehorende fout:** `GCode file: X<minimum (x<-1486,01) on 'N....  G01 X...'` op de eerste beweging na `313` (`GCodeDataCheck.cs`, X-limiet uit PD3Control). Bij MPL4020 met Bolt2 komt dat vaak omdat de laatste grijper te ver links op de plaat staat: `X = Bolt2.lrX − plaatbreedte + laatste grijper`. De oplossing voor de bediener: de laatste grijper verder naar rechts zetten in de klemmenpopup, een smallere plaat of (indien fysiek mogelijk) Bolt1.
Voorbeeld uit een echt bestand: plaat 3000 breed, grijpers `543.5 1191.5 1791.5 2547.5`, Bolt2 → `X = -1727.5` (dus `Bolt2.lrX` ≈ -1275); limiet -1486 → overschrijding ≈ 241,5 mm. De waarde `stPlateReference_Bolt2` zelf werd niet uit de PLC gelezen, dit is een terugrekening.

## Recover() — herstart na tiptouch/crash

`Recover(string filename, bool automatic, delegateOnCreateExportFileFinished OnFinished)` (`:2265-2901`, **zelfde bestand** als `executeExecutionList`):

1. `RestoreExecutionList()` (aanroep `:2541`; gedefinieerd in `PathExecution_CreateExportFile.cs`, zie [[Boschert-LaserMachine--create-exportfile]]) → `recoverList = executionList.Clone()`.
2. Leest de **werkelijke live machinestatus** via `Program.PlcLaser.G_stMachine.stStatus.stGCode` (`actStatus`): `diFigNr` (bezig/laatst-klaar figuurnummer, teken-gecodeerd: negatief = klaar), `diPointNr`, `iClampsNr`, `lrPlateRotation`. Dit is de PLC↔C#-terugkoppeling die herstel mogelijk maakt.
3. Bepaalt **waar de uitvoering echt stopte** (`:2372-2483`): als het laatste figuur klaar was, loopt het vooruit naar het volgende figuurnummer in de (platte) figuur-/pons-/lasboutvolgorde; bij een onderbroken herpositionering loopt het terug naar het figuur ervóór. Apart (`:2556-2660`) verzamelt het `startConditions.AnglePlateRotation/FlipH/FlipV` van welk figuur/pons-/lasbout-/positioneringsitem ook actief was op het hervattingspunt.
4. **Kort `recoverList` in** tot het hervattingspunt (`:2738-2792`: `RemoveRange`/`RemoveAt` op figuren/klemitems vóór de hervattingsindex; voegt een gekloonde `ClampRepositionClass` in bij hervatten midden in een herpositionering, `:2750-2754`).
5. Berekent lokale `isRecover` (`:2891-2892`): `true` tenzij de ingekorte lijst leeg is of vers begint met een `ClampsPositionClass` (dan is het effectief een schone herstart zonder crash-context).
6. Roept `executeExecutionList(recoverList, isRecover, startConditions, out errorItem)` aan (`:2893`) — dezelfde schrijflus als een gewone run, enkel met een kortere lijst en recover-bewuste vlaggen. Binnen `executeExecutionList` doet `isRecover` bijkomend: slaat de plaatdiktemeting `307` over (`:514`, `!isRecover`-guard) en zaait, enkel voor het **eerste** `PunchingClass`/`FiguresClass`/`StudWeldingClass`-item, `crashDetectionObjects`/`refposX`/`refposY` uit de eigen opgeslagen velden van dat item i.p.v. ze te herberekenen (`:639-649, 912-921, 1237-1247` — drie bijna-identieke blokken, één per itemtype).

Dit sluit aan bij de PLC-kant (`FB_UserCode.ExecuteCode`'s `isRecoverFile:=(stExecuteUserGCodes[...].diData[1]>0)`-tak bij `G200`) — de `;RECOVER`-vlag die hier op `:157/167` geschreven wordt, is letterlijk wat die PLC-bit zet.

## Aandachtspunten / te verifiëren

1. **Dubbele `900`-regel** (`:1580-1581`) — twee opeenvolgende `900`-regels achter elkaar, waarvan de PLC-kant (`FB_UserCode.ExecuteCode`) volgens [[Personal-Boschert-LaserMachine--usercodes]] telkens een volledige gedeelde afsluitsequentie doorloopt. Vermoedelijk overbodig/onbedoeld — **te verifiëren aan de PLC-kant** of `stExecuteUserGCodes`-buffergedrag een tweede, snel opeenvolgende `G900` gewoon negeert.
2. `FlipPlate` schrijft **altijd** `FLIPH`, ongeacht de werkelijke flip-as van het item (`:1497`).
3. De README-claim *"ExecuteExecutionList() → CreateExportFileFigures()"* is niet bevestigd als echte aanroep — zie sectie hierboven.
4. Groot stuk dode code voor een alternatieve pons-GCode-generatie via `Pd3Control.GenerateGCode` + herparsen (`:699-734`, uitgecommentarieerd) — negeren.
5. `ChangeExportFileToPreloadLoaderCommands` (`:1630`) en `PreprocessGCodeFileForCombiLaser` (`:1681`) zijn enkel op signatuur/aanroepplek geïdentificeerd, niet volledig gelezen — voor de exacte herschrijflogica van de G8xx-preload is een vervolgonderzoek nodig.
6. `RestoreExecutionList()`/`ExecutionClass.SaveAsync()`/`FILES.BackupExecutionListFile` (persistentie van de executionlist zelf) horen thuis in [[Boschert-LaserMachine--create-exportfile]], niet hier verder uitgediept.

## Waar zoeken bij een concrete vraag

- "Waarom staat regel X (een concrete usercode) in het exportbestand?" → de tabel hierboven, zoek het item-type in `execList.List`, dan de bijhorende regel(s) in `PathExecution_ExecuteList.cs`.
- "Waarom staan de loader-commando's (G8xx) niet/verkeerd bovenaan?" → `ChangeExportFileToPreloadLoaderCommands`, `:1630`.
- "Wat is er anders na een tiptouch/crash-herstart?" → sectie "Recover()" hierboven.
- "Waarom BOLT1/BOLT2, of waarom `X<minimum` op de eerste beweging na `313`?" → sectie "Bolt1 of Bolt2" hierboven (`:468-492`, `Frm_RunForm.SetBoltNr`).
- "Welk usercode-parameter betekent wat?" → [[Personal-Boschert-LaserMachine--usercodes]] (niet hier herhaald).

## Methods/files geanalyseerd (skill hergenereren indien gewijzigd)

- `R:\Projects\Boschert\BOSHERT_LaserMachine\1_Classes\Subs\PathExecution_ExecuteList.cs`:
  - `executeExecutionList(out ErrorItem)` — `:42`
  - `executeExecutionList(ExecutionClass, bool, StartConditions, out ErrorItem)` — `:90-1615` (volledig gelezen, de hoofdschrijflus)
  - `StartConditions` (geneste klasse) — `:52-57`
  - `Recover(string, bool, delegateOnCreateExportFileFinished)` — `:2265-2901` (volledig gelezen)
  - Enkel signatuur/aanroepplek (niet diepgaand gelezen): `SetLastPos` `:1617`, `ChangeExportFileToPreloadLoaderCommands` `:1630`, `PreprocessGCodeFileForCombiLaser` `:1681`, `MoveToXY` `:1732`, `CheckMoveToXY` `:1835`, `AddPunchingToolInfo` `:1965`, `AddAutoRegulationOnOffPoints` `:2162`, `ToPointAroundClamps` `:2921`, `AddCuttingParametersToList` `:2976`, `ExecuteFiguresInFlyCutMode` (aanroepplekken enkel, `:1037,1197`)
- `PathExecution_CreateExportFile.cs`: `ExecutionClass`-definitie `:285-320`, bevestiging dat `executeExecutionList` niet vanuit `CreateExportFileFigures` wordt aangeroepen (`:641,694,1705`), aanroepplek van `executeExecutionList(out errorItem)` op `:666`.
- `ExecuteCycle.cs` (`:59-77`) — aanroepcontext: `CreateExportFile` (normaal) vs. `Recover` (manueel/automatisch na tiptouch) als de twee instappunten.
- `_ReadMe\ReadMe.txt` (volledig, 46 regels) — pijplijnkaart van de auteur, gebruikt om de aangenomen stapvolgorde te corrigeren.
- Repo: enkel `R:\Projects\Boschert\BOSHERT_LaserMachine`.
