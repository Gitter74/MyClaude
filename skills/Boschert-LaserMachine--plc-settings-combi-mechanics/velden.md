# Veldtabellen G_stMachineCombi.stSettings (Mechanics, Homing, Scraper, ToolChange, overige)

Lees dit bestand wanneer je een concreet veld moet uitleggen. Basispad: `G_stMachineCombi.stSettings.` (type `ST_MachineSettings_CL`).
"Default" = initialisatie in de declaratie; ontbreekt die, dan 0/FALSE. Eenheden zijn niet in de declaraties vastgelegd: het zijn de gebruikerseenheden van
de assen (waarschijnlijk mm, mm/s, mm/s² voor lineaire assen en graden voor de roterende assen Die/C, Stamp/D, Changer/G en Revo; afgeleid uit
`PRG_ToolChange`, dat `360.0 / iNrOfToolsInToolpost` rekent, en uit de declaratiecommentaar van `lrRefPosRevo` "angle"; niet bevestigd).
"Schrijft" = wie de waarde verandert in het PLC-programma; de waarden komen verder uit het recipe-bestand en het PC-programma (niet nagekeken).

## 1. stMechanics (`ST_MachineSettings_Mechanics_CL`)

| Veld | Type / default | Wat het doet en hoe het gebruikt wordt |
|---|---|---|
| `iNrOfToolsInToolpost` | INT, 8 | Aantal gereedschapsplaatsen in de toolpost. `PRG_ToolChange`: is het > 0 dan wordt `dAngle := 360 / iNrOfToolsInToolpost` (hoekstap per positie van de roterende toolpost) berekend; ook opgenomen in de diagnoselog bij "HOME toolpost". |
| `iDummy` | INT | Opvulling (Dummy). Nergens gebruikt (gecontroleerd). |
| `stX.lrLength`, `stX.lrWidth` | LREAL | Afmetingen van de X-as ("Mechanical data of the X-axis"). Enkel gebruikt in **uitgecommentarieerde** code in `PRG_Main.Safety_Action` (een vroeger crash-object voor de X-balk); momenteel geen effect. |
| `stLaser.lrPosX`, `.lrPosY` | LREAL | Positie van de laserkop in X en Y. Gebruikt in: `PRG_Main.Safety_Action` (crash-object "Laser head": x,y), `FB_UserCode.GetPositionBetweenGrippers` (referentiepositie bij laser-modus, vergeleken met de klempositie), `FB_UserCode.ExecuteCode` (bij pick: `pstCmd^.stPick.lrPositionX` wordt gecorrigeerd met `+ lrPosX`). Schrijft: `PRG_TeachMode.Teach_XY` trekt er de teach-correctie `lrNulPos` van af als `xApplyCorrection_ToAll` aan staat (X resp. Y). |
| `stLaser.lrDiameter` | LREAL | Diameter van de laserkop. Nergens gelezen (gecontroleerd). |
| `stLaser.lrBrushesWidth`, `.lrBrushesLength` | LREAL | Afmeting van de borstels rond de laserkop in X (breedte) en Y (lengte). `PRG_Main.Safety_Action`: breedte/hoogte van het crash-object "Laser head" = waarde + `G_stMachine.stSettings.stSafety.lrSafetyDistance`. |
| `stPunch.lrPosX`, `.lrPosY` | LREAL | Positie van de stempelkop in X en Y. Gebruikt in `Safety_Action` (crash-object "Punch head", cirkel), `GetPositionBetweenGrippers` (referentie bij punch-modus), `FB_UserCode.ExecuteCode` (`lrMinY := stPunch.lrPosY + lrDiameter/2 + SafetyDistance + lrClampHeightOnPiece + SafetyDistance`: minimum Y om rond klemmen te rijden wanneer begin- en eindpositie in een andere klemzone liggen). |
| `stPunch.lrDiameter` | LREAL | Diameter van de stempelkop. Crash-object breedte = `lrDiameter + lrSafetyDistance`; ook in de `lrMinY`-berekening (halve diameter). |
| `stPunch.lrToolPostWidth`, `.lrToolPostHeight` | LREAL, 1600 / 1200 | Afmetingen van de toolpost. Nergens gelezen in het PLC-project (gecontroleerd); mogelijk enkel voor het PC-programma (niet nagekeken). |
| `stStudWelding.lrPosX`, `.lrPosY`, `.lrWidth`, `.lrLength` | LREAL | Positie en afmeting van de stud-welding-eenheid. Nergens gelezen (gecontroleerd). De eigenlijke stud-welding-instellingen zitten in `stSettings.stStudWelding` (andere skill). |
| `lrDist_Y1_Y2` | LREAL | Afstand tussen 2 Y-assen. Nergens gelezen (gecontroleerd). |

## 2. stHoming (`ST_MachineSettings_Homing_CL`)

Eén `ST_MachineSettingsAxisHoming_CL` per as, behalve `Y` (`ST_MachineSettingsAxisHomingY_CL`). Commentaar in de declaratie geeft de machinevariant: "Combi & 4020" of enkel "Combi" / "4020".

| Veld | Variant | Aan welke as / POU gekoppeld |
|---|---|---|
| `X` | Combi & 4020 | `ax.X`, `PRG_HomingCombi_X` (limit-switch-homing via `G_astAxisModuleItf[iAxis].stHome.stLimitSwitch`) |
| `Y` | Combi | Bron voor de Y-assen, zie hieronder |
| `Y_Stamp` | 4020 | `ax.RealY` (fysieke Y-stempel), `PRG_HomingCombi_Y_Stamp` -> `FB_HomeOnSensorAndMotorEncoder` (sensor `Gi_xLimY1n`); logische `ax.Y` krijgt `lrPositionAfterHoming` van `Y_Stamp` als home-positie |
| `Y_Die` | 4020 | `ax.RealY2`, `PRG_HomingCombi_Y_Die` (sensor `Gi_xLimY2n`) |
| `Y_Laser` | 4020 | `ax.LaserY`, `PRG_HomingCombi_Y_Laser` (sensor `NOT Gi_xLimLaserYn`) |
| `Z` | Combi & 4020 | `ax.Z`, `PRG_HomingCombi_Z` (limit-switch-homing) |
| `RotLow_C` | Combi & 4020 | `ax.Die` (onderste rotatie C), `PRG_HomingCombi_Die_C` (sensor `Gi_xRefC`) |
| `RotUp_D` | Combi & 4020 | `ax.Stamp` (bovenste rotatie D), `PRG_HomingCombi_Stamp_D` (sensor `Gi_xRefD`) |
| `ChangerRot_G` | Combi & 4020 | `ax.Crot` (wisselaar-rotatie G), `PRG_HomingCombi_ChangerRot_G` (sensor `Gi_xRefG`) |
| `ChangerXY_E`, `ChangerZ_F`, `Brush_H` | Combi | Nergens gelezen of geschreven (gecontroleerd): ongebruikt in dit project. |

### Velden van `ST_MachineSettingsAxisHoming_CL` (voor elke as hierboven behalve Y)

| Veld | Type | Wat het doet en hoe het gebruikt wordt |
|---|---|---|
| `lrSetPosAfterHoming` | LREAL | Positie die de as **toegekend krijgt** op het referentiepunt (nulpuntinstelling). X en Z: naar `stLimitSwitch.i_lrHomePosition`. Sensor-homing (Y_*, C, D, G): `CMD.SetPosition(lrSetPosAfterHoming - lrDiff)` (of zonder `lrDiff` als `diMotorPositionAtHomingSensor = 0`). Ook `ExecuteSingleHomings` zet er de positie mee bij een losse homing. Schrijft: teach (`Teach_XY` X; `Teach_ROT` C en D; `Teach_Changer` G) door de nulpuntcorrectie. |
| `lrPositionAfterHoming` | LREAL | Positie waar de as **na de homing naartoe rijdt** (rustpositie). Wordt alleen verplaatst als het verschil met de werkelijke positie > 0,01 (X, Z) resp. 0,001 (sensor-FB) is. `PRG_Main.Input_Action` kopieert hem in `CONFIG[as].stHoming.lrHomePosition` en in `G_apPCConfigInit[as]^.rZero` (assen X, Y=Y_Stamp, LaserY=Y_Laser, Z, Die=RotLow_C, Stamp=RotUp_D, Crot=ChangerRot_G). Schrijft: `Teach_XY` verschuift hem voor X samen met `lrSetPosAfterHoming`. |
| `diMotorPositionAtHomingSensor` | DINT | Motorencoderwaarde op het moment dat de as op de referentiesensor stond (referentie voor de homing met motorencoder). Bij homing wordt de nu gemeten waarde ermee vergeleken; het verschil x omrekenfactor (`FeedConstant * GearIn/GearOut / 131072`) is `lrDiff`, dat van `lrSetPosAfterHoming` wordt afgetrokken (rotatie Die: opgeteld, omdat de draairichting verschilt) zodat de as elke keer op dezelfde mechanische plaats nulpunt krijgt, ook al heeft de sensor enige speling. Als `i_xCalcMotorPositions = TRUE` wordt de gemeten waarde als nieuwe referentie opgeslagen (gebeurt via `Teach_ROT` voor C en D: `PRG_HomingCombi_*.i_xCalcMotorPositions := TRUE`). Waarde 0 = niet ingesteld: dan wordt de correctie niet toegepast. |
| `diMotorPositionAfterHoming` | DINT | Motorencoderwaarde aan het einde van de homingprocedure (na de rustpositie). Wordt gebruikt om `q_lPositionDeviationafterHoming` te berekenen (afwijking t.o.v. de vorige keer). Schrijft: `Teach_ROT` (C en D) zet hem op de actuele motorpositie. |
| `rVelocityFast` | REAL | Snelle homing-snelheid (op sensor toe). Sensor-FB: `MIN(rVelocityFast, CONFIG[as].stMotion.lrMaxVelocity)`; X/Z/C/D: rechtstreeks. |
| `rVelocitySlow` | REAL | Trage homing-snelheid (van de sensor af / laatste stuk). Zelfde begrenzing. |
| `rAcceleration`, `rDeceleration` | REAL | Versnelling en vertraging tijdens homing; in de sensor-FB begrensd op `CONFIG[as].stMotion.lrMaxRamping`. |

De jerk, richting, time-outs en sensor per as staan **vast in de code** (zie `PRG_HomingCombi_*` / `ST_HomeOnSensorAndMotorEncoderSettings`), niet in de settings.

### `stHoming.Y` (`ST_MachineSettingsAxisHomingY_CL`)

| Veld | Type | Wat het doet |
|---|---|---|
| `diMotorOffset` | DINT | Verschil in motorencoderwaarde tussen de twee Y-assen (stempel en matrijs). `PRG_Homing` berekent daaruit `Y_Die.diMotorPositionAtHomingSensor := Y_Stamp.diMotorPositionAtHomingSensor + Y.diMotorOffset`. |
| `lrSetPosAfterHoming` | LREAL | Gemeenschappelijke waarde: `PRG_Homing` kopieert hem elke cyclus in `Y_Stamp` en `Y_Die`. Ook `ExecuteSingleHomings` gebruikt de `Y_Stamp`-kopie. `Teach_XY` (Y) toont hem in de log. |
| `lrPositionAfterHoming` | LREAL | Gemeenschappelijke rustpositie: gekopieerd naar `Y_Stamp` en `Y_Die`. `FB_UserCode.ExecuteCode` (stap 200200, rustpositie na cyclus): `lrStartPositionY := stHoming.Y.lrPositionAfterHoming`. |
| `rVelocityFast`, `rVelocitySlow`, `rAcceleration`, `rDeceleration` | REAL | Aanwezig maar **nergens gelezen** (gecontroleerd); de Y-homingsnelheden komen uit `Y_Stamp` / `Y_Die`. |

**Vaste overschrijving in `PRG_Homing` (elke cyclus):** `Y_Stamp.diMotorPositionAtHomingSensor := 10000`;
`Y_Die.diMotorPositionAtHomingSensor := Y_Stamp... + Y.diMotorOffset`; `Y_Die/Y_Stamp.lrSetPosAfterHoming := Y.lrSetPosAfterHoming`; `Y_Die/Y_Stamp.lrPositionAfterHoming := Y.lrPositionAfterHoming`.
Gevolg: bij `Y_Stamp` en `Y_Die` zijn deze vier velden geen instelling; alleen `Y.*`, `diMotorOffset` en de snelheden/versnellingen van `Y_Stamp`/`Y_Die` blijven bewerkbaar. `Y_Laser` wordt niet overschreven.

## 3. stScraper (`ST_MachineSettings_Scraper_CL`) - afstrijker/stripper

| Veld | Type | Wat het doet en hoe het gebruikt wordt |
|---|---|---|
| `lrMinimumPosition` | LREAL | Laagste toegelaten positie van de stripper. `FB_UserCode.ExecuteCode`: doelpositie stripper = `MAX(plaatdikte + stPositions.lrScraperDistanceAbovePlate, lrMinimumPosition)`. `PRG_PositionStripper_old`: begrenzing van gevraagde positie (niet aangeroepen). |
| `lrMaximumPosition` | LREAL | Hoogste positie (stripper helemaal boven). `PRG_Homing` (einde homing): `G_stStripperStatus.lrMaxPosistionAtHoming` en `.lrPosition` worden hierop gezet. `PRG_PositionStripper_old`: begrenzing en controle. |
| `lrMaxVelocity`, `lrMaxAcceleration` | LREAL | Snelheid / versnelling van de stripper (`ax.Stamp`-commando's). Alleen gebruikt in `PRG_PositionStripper_old` (`SetVelocity`, `SetAcceleration`, `SetDeceleration`); die POU wordt nergens aangeroepen -> momenteel geen effect. |

## 4. stToolChange (`ST_MachineSettings_ToolChange_CL`) - gereedschapswissel

`PRG_ToolChange` en `PRG_ToolChange_Revo` kopiëren de struct in een lokale `stSettings` (`stSettings := G_stMachineCombi.stSettings.stToolChange`).

| Veld | Type / default | Wat het doet en hoe het gebruikt wordt |
|---|---|---|
| `lrPos_ChangerVertical` | LREAL | Nergens gelezen (gecontroleerd). |
| `lrPos_ChangerHorizontal` | LREAL | Y-positie waarnaar de stempel-Y-as rijdt bij de wissel in de wisselaar: `PRG_ToolChange` `StartAbs(ax.Y, lrPos_ChangerHorizontal, lrVel_MoveInDie_Slow_XY)`. |
| `lrVel_MoveInDie_Slow_XY` | LREAL, 80 | Trage snelheid in de matrijs/wisselaar: Y-verplaatsingen in `PRG_ToolChange` (naar `lrPos_ChangerHorizontal`, en naar `G_apPCConfigInit[ax.Y]^.rMin + 1`); de helft ervan wordt gebruikt voor een `StartAbs` van `ax.RealY` en `ax.RealY2` naar dezelfde `rMin + 1` (regel ~591 van `PRG_ToolChange`; context niet verder uitgezocht). |
| `lrOffset_MoveInDie_Slow_MachineToToolpost`, `..._ToolpostToMachine` | LREAL, 100 / 180 | Afstand vóór `lrPos_ChangerHorizontal` waarop van snel naar traag geschakeld wordt (machine -> toolpost resp. toolpost -> machine). Nergens gelezen (gecontroleerd). |
| `lrVel_HomeToolpost_Z` | LREAL, 100 | Snelheid waarmee de Z-as naar beneden gaat tijdens "HomeToolpost" (na een blokkering). Nergens gelezen (gecontroleerd). |
| `lrRefPosRevo` | LREAL | Hoek waarbij de cilinder in een tand van het tandwiel van een revo-gereedschap kan. `PRG_ToolChange_Revo`: uitgangspunt bij het bepalen van de startpositie (`lrNewPosStart := lrRefPosRevo + (lrCorrectedPos - lrStartPos)`); moet tussen `lrMinPosRevo` en `lrMaxPosRevo` liggen, anders fout "Reference revo position out of revo position limits". |
| `lrMinPosRevo`, `lrMaxPosRevo` | LREAL | Minimum en maximum hoek voor het herpositioneren van een revo-gereedschap. `lrMaxPosRevo <= lrMinPosRevo + 1` geeft fout "Illegal revo position settings"; begrenzen daarnaast de berekende startpositie en de maximumstap. |
| `lrScraperPosition` | LREAL | Stripperpositie voor de gereedschapswissel = "stripper omhoog". Vergelijking: `PRG_PositionStripper.q_lrActualPosition < lrScraperPosition - 0.1` -> stripper eerst omhoog (`FB_UserCode.ExecuteCode`: vóór laser-modus, vóór herpositioneren); `PRG_Main.Safety_Action`: stempelkop-bewaking (crash) uit als de stripper > `lrScraperPosition - 2` staat (samen met andere voorwaarden). |
| `lrStampPositionToolLocked` | LREAL, 6.0 | Stempelpositie waarbij het gereedschap vergrendeld is ("Stamp close position = Voith position 1"). `PRG_OpenCloseStamp`: doelpositie voor sluiten en onderdeel van `q_xIsClosed` (tolerantie 0,1). |
| `lrMinimumYForToolChange` | LREAL | Y-minimum tijdens gereedschapswissel/homing. `PRG_Main.Motion_Action` zet `CONFIG[ax.Y].stMotion.lrMinPosition` op deze waarde zolang `PRG_HomingCombi_Y_Stamp`/`_Y_Die`/`PRG_ToolChange` bezig zijn of `G_xAllowMoveIntoToolChanger` / `xDebugAllowMoveIntoToolChanger` actief is (commentaar: "MPL 4020"). |

## 5. Losse velden

| Veld | Type | Wat het doet |
|---|---|---|
| `xPunchScratchFree` | BOOL | "Move die down during displacement": bij TRUE gaat de matrijs tijdens verplaatsen naar `stPositions.lrPositionSctratchFree` (default 2) om krassen op de plaat te vermijden. Gelezen in `FB_UserCode.SetDieHigh` (bovenpositie matrijs; anders `G_stActualTool.stTool.rActiveDieLength` of 0) en in `ExecuteCode` (roept `SetDieHigh()` op). |
| `xSpray` | BOOL | Spuitfunctie aan (settings onder `stOptions`: `iNrOfPunches`, `iDuration`, `_ActiveDie`). `FB_UserCode.ExecuteCode_Spray`: bij FALSE worden de spuittellers (`iNrOfPunchCommands_Spray`, `..._ActiveDie`) op 0 gehouden. |
| `dwCheckWord` | DWORD | Bewaar-sentinel, 123456; zie `SKILL.md`. Geen echte instelling. |
