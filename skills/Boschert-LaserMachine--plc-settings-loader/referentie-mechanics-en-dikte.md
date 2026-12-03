# Referentie - `stMechanics` en `stPlateThickness` van `G_stMachineLoader.stSettings`

Hoort bij `SKILL.md` (zelfde map). Lees dit bestand enkel wanneer je een vraag hebt over de loader-mechanica-rechthoeken (`stMechanics`, gebruikt voor de handbedienings-veiligheidsvensters van het portaal) of over de dikteschaling (`stPlateThickness`).

## 1. `stMechanics` (`ST_MachineSettings_Mechanics_PL`)

Alle X-waarden staan in wereldcoordinaten (zie hoofdskill); alle afmetingen in mm.

### 1.1 Rechthoek-type `ST_MachineSettings_Mechanics_Rectangle_PL`

Zes `LREAL` (default 0): `lrX1`, `lrY1`, `lrX2`, `lrY2`, `lrZ1`, `lrZ2`. Declaratiecommentaar: `lrX1` = links, `lrY1` = onder, `lrX2` = rechts, `lrY2` = boven; voor Z is geen commentaar aanwezig (`lrZ1`/`lrZ2` zijn de twee Z-grenzen; welke onder/boven is volgt uit het gebruik hieronder). `stPlateStack` is een uitbreiding (`EXTENDS`) van dit type met `lrGuideThickness` en `lrGuideHeight`.

Referentie van elke rechthoek volgens de declaratiecommentaren:

| Veld | Type | Referentie volgens commentaar |
|---|---|---|
| `stX` | rechthoek | X-as (het portaalbalk) t.o.v. linksonder van de X-as |
| `stGripper` | rechthoek | grijper, t.o.v. de PortalX-positie in X en de onderkant van de X-as in Y |
| `stSortTable` | rechthoek | sorteertafel, t.o.v. linksonder van de X-as |
| `stPushOff` | rechthoek | push-off tafel, t.o.v. linksonder van de X-as |
| `astSuction[1..4]` | 4 rechthoeken | zuigbalken, t.o.v. de PortalX-positie in X en de onderkant van de X-as in Y |
| `stPlateStack` | rechthoek + 2 velden | plaatstapel, t.o.v. linksonder van de X-as |

### 1.2 Losse velden

| Veld | Type / default | Betekenis | Gebruik |
|---|---|---|---|
| `stRefPosPlateStack` | `ST_Point` (`lrX`, `lrY`), default 0 | "Referentiepunt voor elke plaat op de stapel (linksboven van een nieuwe plaat)". | Enkel `lrX` wordt gelezen: in `Pick_Plate_2000` (stap 2100) wordt `lrPosXPlateAfterTaken:=stRefPosPlateStack.lrX`; daarna is `q_stFeedback.lrPos = lrPosXPlateAfterTaken + PortalX.lrPosition - lrPosXAfterTaken`, de positie van de meegenomen plaat voor de feedback naar de PC/visualisatie. `lrY` niet gelezen in de PLC. |
| `lrSuctionFingerLength` | LREAL, 540 | Lengte waarmee de "vingers" (extra cups) van elke zuigbalk aan de machinekant uitsteken buiten de balk. | `Limits_PortalXZ`: `lrBarLow`/`lrBarHigh` = balkrand +/- deze lengte aan de machinekant. |
| `lrSuctionCupsHeight` | LREAL, 30 | Hoogte van de cups (hoe ver ze onder de balk uitsteken). | `Limits_PortalXZ` (`z_max`-berekening) en `CalcPlate` (plaatmarge). |
| `lrVisualisationOffsetY` | LREAL, 650 | Verschuift de volledige visualisatie in Y. | Nergens gelezen in de PLC-code (gecontroleerd). Bedoeld voor de PC-visualisatie (niet nagekeken). |
| `lrMinimumDistanceBetweenSuctionBars` | LREAL, 130 | Minimaal positieverschil tussen twee opeenvolgende zuigbalken. | `CalcPlate`: ondergrens voor de balkafstand `lrDist`. (Let op: `PRG_SetGripperPL` gebruikt intern een eigen constante 120 mm - zie `Boschert-LaserMachine--portalloader-kinematics`.) |

### 1.3 Waar de rechthoeken in de PLC gelezen worden

Enkel in `PRG_All_Joysticks;Limits_PortalXZ` (de PLC leest `stMechanics` via een lokale kopie `stMech:=G_stMachineLoader.stSettings.stMechanics` bovenaan `PRG_All_Joysticks`). Daar bouwt het de **veiligheidsvensters voor het portaal in handbediening** (joystick). Alleen deze velden worden gelezen:

| Veld | Rol in `Limits_PortalXZ` |
|---|---|
| `astSuction[1].lrX1`, `.lrX2` | X-uiteinden van de grijper/zuigbalk. Loader links: `lrBarLow=lrX1`, `lrBarHigh=lrX2+lrSuctionFingerLength`, `lrBarNear=lrBarHigh`, `lrBarFar=lrX1`. Loader rechts: `lrBarLow=lrX1-lrSuctionFingerLength`, `lrBarHigh=lrX2`, `lrBarNear=lrBarLow`, `lrBarFar=lrX2`. (De vingers zitten aan de machinekant.) |
| `astSuction[1].lrZ2` | in `z_max`: `z_max = stX.lrZ1 - stGripper.lrZ2 - astSuction[1].lrZ2 - lrSuctionCupsHeight + 10` = de bovenste Z-positie van de cups (schatting van de vrije hoogte onder de X-balk). |
| `stX.lrZ1`, `stGripper.lrZ2` | idem `z_max`. |
| `stSortTable.lrX1/.lrX2` | `lrTableNear`/`lrTableFar` (loader links: Near=lrX2, Far=lrX1; rechts omgekeerd); venster 1 (grijper volledig boven de sorteertafel) loopt van `lrX1-lrBarLow` tot `lrX2-lrBarHigh`. |
| `stSortTable.lrZ2` | `dz = z_max - stSortTable.lrZ2` als de sorteertafel niet volledig op haar `lrMaxPosition-1` staat; anders `dz = z_max - stPushOff.lrZ2`. Minimale Z in venster 1 = `PortalZ.lrMaxPosition - dz` (niet lager dan `PortalZ.lrMinPosition`). |
| `stPushOff.lrZ2` | zie hierboven. |
| `stPlateStack.lrX1/.lrX2` | `lrStackNear` (loader links `lrX2`, rechts `lrX1`); venster 2 loopt van `lrStackNear - lrBarNear + FC_PortalXAway(20)` tot `lrLoadPositionX`. |
| `stPlateStack.lrZ2` | `dz = z_max - stPlateStack.lrZ2`; in venster 2 is de minimale Z `PortalZ.lrMaxPosition - dz` als `Suction1.lrPosition < 10`, anders vast 475 (of `PortalZ.lrMinPosition` als die hoger is). |

De venster-mechaniek zelf (3 vensters, `astPortalLimits`, deurbeperking met `lrMinimumXWhenDoorClose`/`lrMaximumZUnderDoor`) is: venster 3 = machinezijde tot net voor de sorteertafel, met minimale Z = `lrMachinePositionZ_loadPlate`. Wordt het joystick-Z-bereik beperkt (`xLimitZ`), dan geldt het venster waarin `PortalX` (+/-20 mm) valt.

**Niet gelezen in de PLC** (gecontroleerd via zoeken op `stMech.`/`stMechanics.`): `stX` behalve `lrZ1`, `stGripper` behalve `lrZ2`, `astSuction[2..4]`, alle `lrY1/lrY2`-velden, `stPlateStack.lrGuideThickness/lrGuideHeight`, `stRefPosPlateStack.lrY`, `lrVisualisationOffsetY`. Ze staan er vermoedelijk voor de PC-visualisatie (niet nagekeken - de PC-code is niet doorgelicht).

## 2. `stPlateThickness` (`ST_MachineSettings_AnalogMeasurement`)

Twee arrays van 12 `REAL`: `alrAnalogValue[1..12]` (ruwe analoge waarde van het wegmeetsysteem) en `alrValue[1..12]` (bijbehorende echte dikte, mm). Samen vormen ze een **kalibratietabel van maximaal 12 punten**. Default 0.

Gebruik: `FC_GetMeasuredValue(i_lrAnalogValue:=G_lrAnalogMeasuringSystem, i_stSettings:=G_stMachineLoader.stSettings.stPlateThickness)`, aangeroepen in `PRG_PortalLoader;ThicknessMeasurement` (diktemeting na het oppakken van een plaat) en in `PRG_TeachMode;Commands_PL` (`iq_stTeachMode_PL.lrMeasuredValue`, toon de gemeten waarde in teach-mode). De tabel wordt door de bediener/servicemonteur ingesteld (schrijver: PC/HMI - niet nagekeken).

Algoritme van `FC_GetMeasuredValue` (gelezen):
1. Enkel tabelpunten met `alrAnalogValue[i] > 0.001` tellen mee (0 = ongebruikte rij; punten hoeven niet gesorteerd te zijn).
2. Het grootste punt **onder** de gemeten analoge waarde wordt de onderste ankerplaats (`lrAnalogMin`, `lrValueMin`), het kleinste punt **op of boven** de meting de bovenste (`lrAnalogMax`, `lrValueMax`).
3. Binnen twee ankers: lineaire interpolatie `lrValueMin + (lrValueMax-lrValueMin)/(lrAnalogMax-lrAnalogMin)*(meting-lrAnalogMin)`.
4. Geen bovenste anker (meting boven het grootste punt; `lrAnalogMax` blijft 9999): resultaat = `lrValueMin` van het grootste punt (vlak doortrekken), tenzij ook het onderste anker >= 1000 is; dan 0. De drempel 1000 is vast in de code (aanname van het analoge bereik; eenheid van `G_lrAnalogMeasuringSystem` niet nagekeken).
5. Geen onderste anker (meting onder het kleinste punt; `lrAnalogMin` blijft -9999 en `lrValueMin` 0): de else-tak interpoleert vanuit (-9999; 0) naar het kleinste punt - een niet zinvolle uitkomst. Afgeleid uit de code, niet online getest. Houd het kleinste tabelpunt dus onder de laagst mogelijke meting.

Wie een dikte-afwijking onderzoekt: eerst de tabel, dan `lrMaxThicknessDeviation` (in de hoofdskill) en het verwachte `stPick.lrPlateThickness` uit de CAM/G-code.
