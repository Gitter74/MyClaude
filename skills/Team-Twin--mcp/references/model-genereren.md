# Model genereren — specvelden van `twin_generate`

Stap 1 van werkwijze 1 (daarna: [machinecyclus-draaien.md](machinecyclus-draaien.md)). Relatieve paden (`gen\…`,
`scripts\…`) staan onder `Programs\TwinMCP\` in AUT_Claude.

## `twin_generate`

`twin_generate {name, conveyors:[…], …}`. Het model komt in `TWIN_OUT` (standaard `%USERPROFILE%\Twin MCP\Gegenereerd`).

- Maten zijn in **meter**, hoeken in **graden**. De positie van een band is zijn **beginpunt**, `yaw` 0 is +X.
- Het antwoord geeft per band `end`/`endYaw` (om de volgende band aan te sluiten) en de signaalnamen
  (inputs = PLC→Twin, outputs = Twin→PLC).
- Voorbeelden: `Programs\TwinMCP\gen\voorbeelden\*.json`.
- **Eigen CAD (zonder import)**: `cad:[{part, position}]` (vast) of `gantries[].cad:[{on:"z", part, offset}]`.
  `part` is een pad naar een .json of het object zelf: `{name, color, shapes:[…]}` in **mm**, z omhoog, met de vormen
  `box` (size, at = midden), `cylinder` (r, h, axis), `sphere` (r, at = midden), `tray` (size, wall, floor, at = midden
  onderkant) en `stl` (file, bv. uit FreeCAD). Het antwoord geeft `bbox_mm`; reken daarmee hoogtes en vrije banen uit.
  Op een portaal eindigt de Z-kolom (slag Z − 0,05) m onder de railhoogte: hang een gripper met oorsprong bovenaan op
  offset z = −(slag Z − 0,05), bv. −0,65 bij slag 0,7.
  Voorbeeld: `gen\voorbeelden\portaal_eigen_cad.json`. Gaten, afrondingen en STEP rechtstreeks kunnen nog niet.
- **Gripper die de PLC bedient** (sinds 30-10-2026): `gantries[].gripper: {name, offset, size, signals, paths}` zet de
  Load Handling-gripper van Twin op de slede van Z. Ingang `<name> Vacuum` (PLC→Twin) zet het pakket in de sensordoos
  vast, `<name> Load Gripped` en `<name> Detected` gaan terug naar de PLC. Grijpen loopt dan zonder `twin_grip`: in
  `twin_run` `{set:{"Gripper Vacuum":true}}` + `{wait:"Gripper Load Gripped", value:true, timeout:1}`. Zet de doos
  (standaard 80 × 80 × 30 mm) met `offset` net onder het gripvlak, zodat ze het pakket raakt op grijphoogte; staat er niets
  onder, dan blijft `Load Gripped` false (grijpen mislukt). Getoetst op `D:\Werk\Twin\proeven\cad-eigen\Gen_machine_gripper`
  (offset z −0,73 onder de CAD-gripper op −0,65): 12/12, 0 time-outs.
- **Gewone band aan de PLC** (sinds 02-11-2026, met `opcua`): `conveyors[].paths: {forward, backward, alternativeSpeed}` (BOOL),
  `conveyors[].sensors[].path` (Blocked, **Twin → PLC**) en `conveyors[].feeder.paths: {feed, delete}`. Voorbeeld met een
  volledig custom communicatieblok (`Application.GVL_Twin.*`): `D:\Werk\Twin\proeven\cad-eigen\Gen_machine_A2_twin.json`
  (6 ingangen, 9 uitgangen met pad = schrijvende twin).
- **Botsen**: CAD is standaard bodiless (pakketten vallen erdoor). `collision:true` op een vast `cad[]`-onderdeel
  maakt het Rigid met triangle mesh, ook voor een holle bak.
- **Losse as** (flipbar, cilinder, lift): `axes:[{name, drive:"position"|"cylinder", axis:"x|y|z", stroke, position,
  yaw, speed, cad:[{part, on:"slide"}]}]`. Een position-as springt naar de LREAL in mm. Een cylinder krijgt één BOOL
  (true = uit, false = in) en beweegt met `speed` m/s; `<signal> Min./Max. Limit` zijn de eindstandsensoren.
  Een slede of lichaam in de boom lees je met `twin_assembly_inspect {name:"<lichaam>", path:"Position"}` (wereld, m).
- **Pakketten met een CAD-vorm** (filet, doos): `loadFeeders:[{name, part|from+body, position}]`; voeden met
  `<name> Feed`. Een pakket is altijd convex: een filet blijft niet *in* een doos liggen. Drie manieren (27-10-2026):
  - **meerijden** (standaard voor een bewegende doos): laag 2 `POST /carry?parent=<doos>&child=<filet>&dx=0&dy=0&dz=<m>`,
    of bij het loslaten `/release?body=…&into=nearest&mode=carry&dz=`. De filet volgt de doos zonder botsing en
    verdwijnt mee als de doos opgegeten wordt. `dx/dy/dz` gelden in het assenstelsel van de doos; draait de doos,
    dan draait de filet mee.
  - **vaste holle houder**: een CAD-onderdeel met `collision:true` (vast, of op de slede van een `axes[]`-as). Daarin
    valt een filet echt, maar zo'n houder is geen pakket (geen feeder of eater).
  - **verdwijnen**: `load/{i}/invoke/Dispose`, plus de doos een kleur geven met `load/{i}/set?path=Part&prop=Color&value=#AARRGGBB`.

  `/group` (Load.Group) niet gebruiken: zo'n groep rijdt niet meer op een band.
- **Eigen gereedschap op een robot**: `robots:[{series:"P6", position, tool:{name, cad:[{part|from+body, offset}]}}]`
  geeft een KinematizedTool op de flens: de CAD volgt de TCP en draait mee met Joint D. Er zijn dan geen
  vacuümsignalen; grijpen gaat met `twin_grip {body:"<lichaam van het gereedschap>"}`. Grip en carry volgen positie
  én draaiing: een gegrepen filet draait mee met J4 (ook naast de as, rond de TCP) en houdt die draaiing na `twin_release`.
- **P1-robot**: `robots:[{series:"P1", position}]` (sinds 28-10-2026; Type 11 = P1CompactRotAx). **Cobot**:
  `cobots:[{model:"LXMRL03S", position, yaw, paths:{j1..j6}}]`: zes gewrichten "Joint 1".."Joint 6" in graden (REAL)
  plus "Power ON"/"Enabled"/"E-Stop" (WORD); geen vacuüm; eigen gereedschap op de flens met `cobots[].tool` (zoals
  `robots[].tool`; z van het gereedschap = flensas, rondgang 28-10-2026). **Eerst `Power ON` en `Enabled` op 1, dan de
  gewrichten**, anders beweegt de arm niet.
- **T-robots** (sinds 29-10-2026): `trobots:[{series:"T1"|"T2"|"T3"|"T5", position:{x,y,z}}]`, twee ingangen
  "Axis A"/"Axis B" (graden), hangend (z standaard 1,5), zonder gereedschap. **Scara's**:
  `scaras:[{model:"P0660200", position}]` (P0650200..P0670300), op de vloer, ingangen "Joint 1".."Joint 4" (J3 in mm).
  **Robotvariant**: `robots[].variant` (`Compact`, `CompactRotAx`, `Standard`, `StandardRotAx`, `Flat`, `FlatRotAx`)
  kiest de uitvoering; standaard CompactRotAx. **MC12-modules**: `multicarrier.tracks[].modules:true` tekent de
  motormodules onder de baan (anders rijden de carriers op de plaat en pikt een robot te laag).
  Voorbeeld: `gen\voorbeelden\p1_cobot_track.json`.
- **Opzetstuk op elke carrier** (houder): `carriers[].tool.cad` (KinematizedTool, zoals `cobots[].tool`; `offset.z: 0.028`
  zet het op de bovenplaat; een grote STL eerst decimeren; hetzelfde onderdeel op alle carriers deelt één COLLADA).
- **Doorzichtig**: `alpha` (0..1) op een `part` of een vorm, bv. 0,35 voor panelen.
- **Pakketgrootte**: `feeder:{size:0.1}` (m). `minDimension`/`maxDimension` doen niets, want de feeder staat op Fixed.
- **CAD (STEP)**: een STEP gaat niet rechtstreeks. De gebruiker importeert hem één keer in Twin (*Kinematization* →
  *CAD/Convex* → *Import*, als één assembly) en bewaart het model. Dan `cad:[{from, body, position, yaw}]` (vast) of
  `gantries[].cad:[{on:"z", from, body, offset}]` (beweegt met die slede; `tool:false` laat de cilinder weg). Een
  foute `body` geeft de lijst van wat er wel in het bronmodel zit. Een opgesplitste import (groep met
  `Node_`-onderdelen) kan nog niet.
- **Lees `controle` in het antwoord** voor je Twin start: `waarschuwingen` (onderdelen die in elkaar steken, dubbele
  signaalnamen, maten in de verkeerde eenheid, `SCHRIJFT NAAR DE PLC`), `uitgangen_met_pad` (moet leeg zijn voor een
  twin die alleen leest), `signalen` (alle namen, om er een cyclus mee te schrijven) en `indeling_m`. Met `dryRun:true`
  wordt er niets bewaard: handig om een spec bij te werken tot hij klopt.
- Een bestaand model met een ouder laag2-script (of zonder): `twin_upgrade_script {model}` zet het nieuwste erin,
  als kopie `<naam>_laag2-0.12.Experior`. Een eigen script van iemand anders enkel met `force`, na akkoord.

## Een nieuw catalogusobject in de generator krijgen

Vraag de referentie-XML aan Twin zelf, niet aan een handmatige sessie: `twin_open {model:<klein model>, gui:true, autostart:false}`, dan
`twin_l2 {method:"POST", path:"/catalog/create?type=Experior.Catalog.SchneiderElectric.<Catalogus>.Create&method=<Object>&args=<code>&position=(x,y,z)"}`
(laag2-0.13; `GET /catalog/types?filter=Create` toont de Create-klassen en hun methodes; de Type-codes staan in TECHNISCH), dan `twin_save`.
Bouw het blok na in `gen\build-model.mjs` en toets met `node gen\rondgang.mjs <model>`: Twin herbewaart het model en het script toont elk
verschil per blok. Pas als dat "gelijk" zegt, is het object af. Daarna `gen\regressie.mjs` en een voorbeeldspec.
