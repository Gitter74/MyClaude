---
name: Personal-Boschert-LaserMachine--portalloader-kinematics
description: Kinematica en werking van de Boschert PortalLoader (gantry loader bij de FiberLaser/CombiLaser) - opbouw (PortalX, PortalZ, 4 zuigbalken Suction1-4, sorteertafel, push-off tafel, plateneentafel/stapel, skeletgrijpers), assenstelsel en richtingen (loader links/rechts, FC_PortalXAway), en per commando (pick_plate, place_on_plate_stack, place_on_sorting_table, skeleton_to_push_off_table, plate_to_machine, pick_in_machine, home_position) de bewegingsvolgorde met de stapnummers van PRG_PortalLoader.
when_to_use: Gebruik bij elke vraag of wijziging rond PRG_PortalLoader, PRG_SetGripperPL, PRG_Homing_PortalLoader of de cyclus-acties (Pick_Plate_2000 ... Pick_from_machine_7000) - "welke as beweegt wanneer", "waarom staat de loader stil in stap 6016/7060/5005", "hoe werkt het skelet afvoeren / plaat in de machine leggen / stuk uit de machine halen / dikte meten", "waar staat de loader links of rechts", "wat betekent Suction1..4, sorteertafel, push-off tafel", zuigbalken positioneren, vacuum/cups, sync met de lasermachine (x_i_AllowToMoveIntoMachine_Pick, x_i_AllowPlateDisposalInMachine).
---

# PortalLoader - kinematica en cyclus

De PortalLoader is een portaal met een **horizontale X-as** en een **verticale Z-as** waaraan een **grijper met 4 zuigbalken** hangt. Naast het portaal zijn er drie tafels/stapels: de **plateneenstapel** (ruwe platen), de **sorteertafel** (uitgesneden stukken) en de **push-off tafel** (plaatskelet/afval). Het portaal heeft geen Y-as: de Y-positie wordt bereikt door de **zuigbalken** (over de grijper) en door de **tafels** (haaks op X) te verplaatsen.

Taken van de loader:
1. een plaat van de stapel halen en in de machine leggen (klemmen),
2. een uitgesneden stuk uit de machine halen en op de sorteertafel leggen,
3. het skelet (plaat zonder de uitgesneden stukken) uit de machine halen en op de push-off tafel leggen.

De autoriteit is de PLC-code `PRG_PortalLoader` (+ acties in map `Cycle`). Deze skill beschrijft die code; waar de code en de oorspronkelijke procesbeschrijving verschillen staat dat onder "Afwijkingen / onzeker".

## 1. Opbouw en tekening in tekst

Er bestaan twee aanzichten van dezelfde machine. In beide loopt X horizontaal, links naar rechts. De tekening toont de loader **links** van de lasermachine.

Elementen en kleuren (in de tekening):

| Kleur | Betekenis |
|---|---|
| Blauw, lange horizontale balk | X-as van het portaal (PortalX). Loopt van boven de plateneenstapel, over de tafels tot ver in de machine |
| Geel, verticale balk | Z-as (PortalZ). Glijdt langs de X-balk; steekt in het zijaanzicht boven de X-balk uit |
| Donkerrood/bruin blok | De grijper (zuigframe), hangt onder de Z-as |
| 4 oranje lange balken onder de grijper | De 4 zuigbalken (Suction1..4) met de cups (kleine zwarte stippen) |
| Korte oranje "vingers" aan de machinekant-uiteinde (rechts) van elke balk | Vinger met extra cups |
| Roze rechthoek | Sorteertafel |
| Zwarte rechthoek | Push-off tafel (in zijaanzicht direct onder de sorteertafel, in bovenaanzicht een eind naar achteren) |
| Groen blok met grijze zijstukken (uiterst links) | Plateneenstapel met pallet |
| Grote witte vlakken rechts | De lasermachine met de machinetafel |
| Grijze balk + 4 kleine lichtblauwe blokjes op de machine (bovenaanzicht) | Machinebalk met de 4 klemmen (collets) |
| Cirkel op de machine-arm | Laserkop |
| Grijze verticale balken links en rechts van de tafels | Geleiders/kader van sorteer- en push-off tafel |
| Donker groenblauw verticaal streepje tussen stapel en tafels | Niet geidentificeerd (afgeleid: wand/lichtscherm van de stapelzone) |

Verhoudingen langs X (van links naar rechts, bovenaanzicht): plateneenstapel - (tussenruimte) - sorteertafel/push-off tafel - lasermachinetafel. De X-balk overspant alles: hij begint boven de stapel en eindigt ver in de machinetafel.

Bovenaanzicht (schema, Y loopt verticaal; boven = "achter", de kant waar de zuigbalken na homing staan):

```
 Y-achter (boven in bovenaanzicht)
   ^                 sorteer-/push-off tafels                 machine
   |            +------------------------------+   +---------------------------
   |            | push-off tafel (zwart)       |   |  machinebalk + 4 klemmen
   |            +------------------------------+   |
   |    grijper:  ====== Suction1 (na homing bovenaan)
   |              ====== Suction2         ---- Z/X blauw = PortalX loopt hier
   |  stapel      ====== Suction3               horizontaal door alles heen
   |  (groen)     ====== Suction4  (elke balk kan naar "onder" schuiven)
   |            +------------------------------+
   |            | sorteertafel (roze)          |   machinetafel (wit)
   v            +------------------------------+
 Y-voor
   X-> (positief naar rechts, hier richting machine)
```

Zijaanzicht: de X-balk (blauw) boven; de Z-as (geel) staat er loodrecht op en gaat naar beneden; de grijper hangt onderaan de Z-as; de zuigbalken (dunne oranje lijn) onder de grijper. Op tafelhoogte, van links naar rechts: plateneenstapel (grijze balk, laag), tafels (roze boven zwart) en de machinetafel (wit, rechts).

### Beweegbare en vaste delen

| Deel | PLC-as (`ax.`) | Beweging |
|---|---|---|
| Portaal X | `PortalX` | Horizontaal, hele lengte stapel - tafels - machine |
| Portaal Z | `PortalZ` | Verticaal; "boven" = `CONFIG[ax.PortalZ].stMotion.lrMaxPosition`, "beneden" = `lrMinPosition` (stapelniveau) |
| Zuigbalk 1..4 | `Suction1`..`Suction4` | Haaks op X (Y-richting) over de grijper; positie 0 = bij elkaar aan de achterkant, positieve richting = naar voren (naar onder in het bovenaanzicht). Elke balk servo-aangedreven |
| Sorteertafel | `SortingTable` | Haaks op X; doelpositie bij afzetten = `lrRefSortingTableY - stPlace.lrPositionY - Suction1` (zie 4.4); `Max` = achterste rustpositie (afgeleid) |
| Push-off tafel | `PushOffTable` | Haaks op X; positie 0 = "voor" (ontvangstpositie skelet), `Max` = achter (rustpositie) |
| Plateneentafel | `PlateTable` | Heeft homing (`PRG_Homing_PlatesTable`); niet aangestuurd door `PRG_PortalLoader` zelf |
| Lasermachine X | `ax.X` | Machineas van de laser (niet van de loader) - trekt het skelet naar de loader toe |

`G_aetAxisFunctions[i]=ET_AxisFunction.portalLoader` markeert de as-indexen die bij de loader horen (gebruikt voor stop-alles, "beweegt het portaal", error-check op PortalX, PortalZ, Suction1-4, SortingTable, PushOffTable).

### Zuigbalken en cups

- Volgorde: Suction1 is de bovenste (achterste) balk, dan 2, 3, 4 naar voren.
- Na homing staan de balken bij elkaar (positie 0/achter). Ze kunnen elkaar niet voorbijsteken en blijven **minimaal 120 mm** uit elkaar (`PRG_SetGripperPL.lrDistanceBetweenBars=120`): positie[n] wordt begrensd op `positie[n-1]+120 .. Max`.
- Per balk zitten cups (bij de PLC-instellingen standaard 11 posities per balk, `iNumberOfVacuumPositions`; de beschrijving spreekt van 7 cups op de balk + 6 op de vinger). Cups zijn vacuumcups of magneten, afhankelijk van uitvoering.
- Actieve cups worden per balk als een `WORD`-bitmasker gekozen (`awSuction[1..4]`, komt uit de CAM-jobdata). Cupsnummering van de beschrijving: SL1 = 1-11, SL2 = 21-31, SL3 = 41-51, SL4 = 61-71 (uitbreidbaar tot 20 per balk).
- Vacuum: `Gq_xVacuumPump_On`, `_Pre`, `_Post`; `PRG_SetGripperPL.SwitchOnSuction()/SwitchOffSuction()`; `q_xVacuumOk` (vacuum-sensor SL1..SL4 aanwezig en minstens een cup actief), `q_xSomeVacuum`. Afblazen duurt `diBlowOffTime`. Pomp valt na 5 min stilstand uit, pre/post na 10 s zonder vacuum.

### Overige onderdelen op de grijper (uit beschrijving + PLC-variabelen)

| Onderdeel | PLC-variabele(n) | Functie |
|---|---|---|
| Cilinder "zuigframe geheel voor/achter" | `Gq_xCilinderMoveGripperY` | Schuift de plaat ~80 mm (Y) in de klemmen |
| Cilinder "vrijheidsgraad rotatie" | `Gq_xCilinderUnBlockRotation` | Ontgrendelt +-5 graden rotatie van het zuigframe enkel bij overdracht aan de klemmen |
| Scheidingscilinder / afblazen | `Gq_xSeperatePlate`, `Gq_xBlowToSeperatePlates` | Platen van de stapel losmaken (dunne platen) |
| Diktemeting | `Gq_xRotationCilinderMeasurePlateThickness`, `Gq_xCilinderMeasurePlateThickness`, sensors `Gi_xMeasureCilinderOut/IN`, analoog `G_lrAnalogMeasuringSystem` | Draaicilinder brengt meetcilinder onder de plaat; wegmeetsysteem levert dikte |
| Skeletgrijpers (2 traliegrijpers links op de grijper) | `Gq_xGrippersSkeletonDown` (Z1: naar beneden), `Gq_xCloseGrippersSkeleton` (Z2: klemmen); sensors `Gi_xSkeletonGrippersDown/Open/Closed` | Klemmen het skelet |
| Materiaaldetectie stapel | `Gi_xMaterialDetection` (mechanisch), `Gi_xSuctionCupsOnPlate` | Stapel gevonden / cups op plaat |
| Sensor "portaal in machine" | `Gi_xPortalInMachine` | Portaal bevindt zich in het machinegebied (veiligheidszone) |
| Plaatrand-sensor in de machine | `Gi_xZeroBoltsSensor` | Randdetectie bij het inleggen (zie 4.5) |
| Klemsensoren machine | `Gi_xMaterialDetectionLeft/Right`, `Gi_xMaterialDetectionInClamps` | Plaat in de klemmen? |
| Klemmen machine | `Gq_xClamps` | TRUE = klemmen dicht |
| Skeletsensor op de machinetafel | `Gi_xSensorSkeletonDetection`, teller `G_iPosXSkeletonSensorCounter`, positie `G_lrPosXSkeletonSensor` | Legt de machine-X-positie vast waar het skelet de sensor passeert |
| Schaarlifttafel | `PRG_ScissorTable.q_xTableHigh` | Ontvangt het skelet achter de push-off tafel; moet laag staan |

## 2. Assenstelsel, richtingen, links/rechts

- Alle loaderinstellingen (`ST_MachineSettings_PL`: `lrLoadPositionX`, `lrRefSortingTableX`, `lrDropOffOnPushingTableX`, `lrBolt1_PositionX`, ...) staan in **wereldcoordinaten** = het assenstelsel van de PortalX-as zelf, X positief van links naar rechts. De cyclus vermenigvuldigt/spiegelt dus nergens nog.
- De loader kan **links of rechts** van de machine gebouwd zijn (`G_stMachine.stSettings.stOptions.etLoaderConfig = ET_LoaderConfiguration.loader_left_side / loader_right_side`). Enkel de **richting weg van de machine** verschilt.
- `FC_PortalXAway(afstand)`: geeft `-afstand` bij loader links, `+afstand` bij loader rechts. Gebruik het overal waar de cyclus een relatieve afstand "weg van de machine" bij een positie optelt (bv. `lrBolt1_PositionX+FC_PortalXAway(200)` = 200 mm voor de machine).
- `FC_PortalXAtMachine()` = einde van het asbereik aan de machinezijde (in beide opstellingen); wordt gebruikt om de X-positie voorlopig te zetten na verlies van homing.
- De tekening toont loader **links**: de machine ligt rechts (grotere X), weg van de machine is dus -X. De procesbeschrijving beschrijft de spiegelbeeldvariant (loader rechts); de bewegingen zijn hetzelfde, enkel de X-richting is omgekeerd.
- Op de zijde van de laser-X-as hangt hetzelfde af: bij het skelet trekt de lasermachine-X naar `Xmax` bij loader rechts, naar `Xmin` bij loader links (zie 4.4).
- Z: hoger getal = hoger. "Z boven" = `ZIsUp()` = `PortalZ.lrPosition > lrMaxPosition-10`. Elke cyclus die Z eerst boven moet hebben springt naar stap **1100** (naar boven en zonodig X uit de machine) en keert daarna terug.

## 3. Commandostructuur van `PRG_PortalLoader`

- Opdrachten komen in een buffer (`afbCommandBuffer`, `AddCommand`, elk commando krijgt `uiID`). Stap 100 haalt het volgende commando (`pstCmd`), stap 1000 verdeelt naar het startstapnummer, stap 8000 = commando klaar.
- Commandostruct `ST_LoaderCommand`: `etCmd`, `uiID`, `xNoSynchro`, `stPick` (`lrPositionX`, `lrPlateThickness`, `lrPlateWidth`, `lrPlateHeight`, `alrSuctionPositions[1..4]`, `etSuctionConfig`, `awSuction[1..4]`), `stPlace` (`lrPositionX`, `lrPositionY`, `diPieceID`, `sArea`), `stPushOff` (`lrGripperPosY2`).
- Stapbereiken:

| Commando (`ET_LoaderCommand`) | Startstap | Actie (map `Cycle`) |
|---|---|---|
| `move_Z_up` | 1100 | (in hoofd-CASE) Z omhoog, zonodig X uit de machine |
| `home_position`, `to_position_above_tables` | 1300 | X naar `lrLoadPositionX` resp. `lrRefSortingTableX`, Z boven |
| `pick_plate` | 2000 | `Pick_Plate_2000` |
| `place_on_plate_stack` | 3000 | `Place_plate_on_plate_stack_3000` |
| `place_on_sorting_table` | 4000 | `Place_on_sorting_table_4000` |
| `skeleton_to_push_off_table`, `manual_skeleton_to_push_off_table` | 5000 | `Skeleton_from_table_to_push_off_5000` |
| `plate_to_machine`, `plate_to_machine_prepare`, `manual_plate_to_machine` | 6000 | `Place_in_machine_6000` |
| `pick_in_machine` | 7000 | `Pick_from_machine_7000` |
| Fout-messagebox (Retry / Skip / Abort) | 8500-8520 | zie onder |
| Fout | 9000-9120 | recover/reset |

- Voor een `plate_to_machine*`-commando zonder plaat op de grijper (`q_xVacuumOk` of `Gq_xVacuumPump_Post` FALSE) wordt automatisch een `pick_plate` ingevoegd (stap 100).
- Bij `pick_plate` en `place_on_plate_stack` wordt `stPick.lrPositionX` in stap 1000 overschreven door `stSettings.lrLoadPositionX`.
- `xNoSynchro` in het commando slaat de handshakes met de lasermachine over.
- **Foutafhandeling:** de meeste "niet gelukt"-situaties zetten `sMsg` en springen naar 8500: een messagebox met Retry (terug naar `uiStepNrAfterMsg_Retry`), Skip (buffer wissen, `move_Z_up`) en Abort (`PCComm.Cmd.xStopAll`). Motorfout van een loader-as tijdens 100<stap<8000 gaat naar 9000. Herstel: `MarkRecovery()` legt `uiRecover` vast; `q_xRecoverable` blijft TRUE zolang alle loader-assen binnen 2 mm van de foutpositie staan; met `i_xRecover` gaat de loader terug naar die stap.
- Snelheid: `i_lrVelocityPercent` schaalt snelheid (`lrVel_p`) en versnelling (`lrVel_a`, tussen 50 % en 100 %). Rounding tussen opeenvolgende assen via `SetRoundDistance` (default 200 mm). `StartAbs` van het programma beperkt PortalX **naar de machine toe** tot `lrMoveInMachineVelocityX` als de loader in de machine is of `xMoveInMachine=TRUE`.
- Stap-voor-stap: `CheckStepByStep()` staat voor elke beweging.

## 4. Bewegingen per commando

### 4.1 Referentiëren (`PRG_Homing_PortalLoader`)

1. Aandrijvingen enable + errors resetten.
2. Als de gripper niet "safe" is (cups op plaat of portaal in machine): eerst `move_Z_up` uitvoeren.
3. **Z** referentieert eerst (positief tot initiator).
4. Daarna tegelijk **PortalX**, sorteertafel, push-off tafel en plateneentafel; PortalX referentieert positief tot initiator. Als PortalX in de veiligheidszone (machine) staat: Z 20 mm omhoog, X positief in kruipgang tot de zone vrij is, opnieuw.
5. Zuigbalken **na elkaar** (1, 2, 3, 4, met 3 s tussen). Bij een fout en niet eerder gedaan: "Try to separate suction bars" (stap 800-890: alle balken disable, dan van balk 4 naar 1 een relatieve beweging `100-(4-n)*20` mm, opnieuw enable en herbeginnen). Als er vacuum gedetecteerd is (plaat op de grijper) worden de zuigbalken niet gehomed.
6. Sorteertafel naar `Max-100` ("forward"), daarna controle dat `Gi_xPortalInMachine` FALSE is.
7. Virtuele loader (`stSettings.xVirtual`): geen fysieke homing, posities worden gezet.
Alle assen blijven in hun eindpositie tot een programma start.

### 4.2 Plaat van de stapel halen (`pick_plate`, 2000-2540)

1. Skeletgrijpers moeten open zijn; er mag geen plaat op de grijper zijn (`q_xVacuumOk` + `Gq_xVacuumPump_Post` = fout "Plate already present"). Z naar boven (1100) indien nodig.
2. Vacuumpomp aan (`On`, `Pre`); zuigbalken naar de positie uit het commando (`alrSuctionPositions`, `awSuction`) en **PortalX tegelijk naar de stapel** (`lrLoadPositionX`). Z blijft boven.
3. Bij aankomst en gripper klaar: sensor `Gi_xMaterialDetection` moet TRUE zijn en `Gi_xSuctionCupsOnPlate` FALSE, anders foutbox.
4. Z snel naar `lrLoadPositionZ_Fast` (rounding 200 mm), daarna verder naar beneden (`lrMinPosition`) op `lrFastVelocity_Z_Pick` tot `Gi_xMaterialDetection` FALSE wordt (stapel gevonden). Geen detectie tot het einde = "Error finding plate".
5. Z verder met `lrSlowVelocity_Z_Pick` (kruipgang) tot `Gi_xSuctionCupsOnPlate`; dan `SetExtraCups`, `Gq_xVacuumPump_Post`, `SwitchOnSuction`, Z stop.
6. Wacht op `q_xVacuumOk` (max `diMaxTimeVacuumDetection`); daarna: als de verwachte dikte < `stSeparatePlate.rMaximumPlateThickness` (+0,01): platen scheiden (blaas/scheidingscilinder `iNrOfTries` keer met `iTimeSeperatorUp`/`iTimeBetweenTries`). Dikke platen (>= ca. 4 mm) worden niet gescheiden.
7. Z traag omhoog over `lrDistanceUpForThicknessMeasurement` (150 mm), **diktemeting** (draaicilinder omlaag, meetcilinder omlaag, na 1 s analoge waarde -> `FC_GetMeasuredValue`, terug). Resultaat in `q_stFeedback.lrPlateThickness`.
8. Afwijking > `lrMaxThicknessDeviation` van de verwachte dikte: plaat terugleggen (Z terug naar de plaatpositie+5, vacuum uit, Z omhoog) en opnieuw proberen, max `iMaxNrOfTriesPickPlate=3`; daarna messagebox ("Wrong thickness measured ... press Retry to continue with this plate").
9. Goed: `q_stFeedback.xPlateTaken:=TRUE`, breedte/hoogte in de feedback; Z omhoog (eerst traag tot `lrLoadPositionZ_Fast` met `lrMoveWithPlateVelocity_Z`, dan volledig naar boven); meetcilinder moet boven zijn (5 s time-out).

### 4.3 Plaat terug op de stapel (`place_on_plate_stack`, 3000-3050)

X naar de stapel (`lrLoadPositionX`), Z traag naar beneden tot `Gi_xSuctionCupsOnPlate` (niet gevonden -> "Error finding plate stack"), stop, pompen uit, 2 s wachten, afblazen (`SwitchOffSuction`), 2 s, Z omhoog.

### 4.4 Stuk op de sorteertafel leggen (`place_on_sorting_table`, 4000-4120)

1. Vacuum moet OK zijn (behalve in lasersimulatie: `xOnlyLaserGuide`, `xFullCycleLaserGuideNoEmission`, `xNoEmissionNoGas`), Z boven.
2. Aan de PC de **afzethoogte** vragen (`SendGetDropOffHeight` met pieceID, X, Y en de 4 balkposities; antwoord `lrDropOffHeightZ`).
3. Tegelijk: **sorteertafel** naar `lrRefSortingTableY - stPlace.lrPositionY - Suction1.lrPosition` en **PortalX** naar `lrRefSortingTableX + stPlace.lrPositionX`. (`lrRef...` = linkeronderhoek van de eerste pallet op de sorteertafel.)
4. Z naar `lrRefSortingTableZ + stPallet.lrHeight + lrDropOffHeightZ + lrDropOffDistanceAbovePallet` (rounding 10 mm).
5. `Gq_xVacuumPump_Post` uit, `SwitchOffSuction` (afblazen), 100 ms, Z omhoog.
6. `SendExecutedPiece` (stuk als uitgevoerd melden), eventueel kwaliteitscontrole (`xDoQualityControl` wacht op `xContinueAfterQualityCheck`), klaar.

### 4.5 Plaat in de machine leggen (`plate_to_machine`, `_prepare`, `manual_`, 6000-6060)

Voorwaarden (anders messagebox): portaal niet in de machine, vacuum OK, klemmen leeg (`Gi_xMaterialDetectionInClamps`) en open (`Gq_xClamps`), Z boven.
1. **Nozzlewissel:** wacht tot `G_fbUserCodes.q_stFeedback.lrRequiredNozzle` = `Gr_rActualNozzleSize` (+-0,1). Staat het portaal dichter bij de machine dan 10 mm voor de sorteertafel-X, dan eerst naar `lrRefSortingTableX` om de machine ruimte te geven.
2. PortalX naar **200 mm voor de machine**: `lrBolt1_PositionX + FC_PortalXAway(200)`.
3. Handshake: `G_stPortalLoaderComm.x_q_WaitWithPlateToMoveIntoMachine:=TRUE`, wacht op `x_i_AllowPlateDisposalInMachine` (of `xNoSynchro`). 10 min zonder draaiende G-code (`x_i_GCodeIsRunning=FALSE`) = fout "no sync with laser machine".
4. Klemsensoren links/rechts moeten vrij zijn; Z naar `lrMachinePositionZ_loadPlate+100`.
5. PortalX naar `lrBolt1_PositionX + FC_PortalXAway(lrSuctionCupPositionAtLoad)` (eerste cup op de Bolt1-aanslag) en Z naar `lrMachinePositionZ_loadPlate + gemeten plaatdikte`. Bij `_prepare` stopt het commando hier (alleen positioneren voor de volgende cyclus).
6. **Plaatrand zoeken** (`plate_to_machine`, niet virtueel): met `Gi_xZeroBoltsSensor` langzaam (`lrSlowVelocityX`, versnelling 0,3) over 30-50 mm heen en weer, de rand wordt vastgelegd in `G_lrPosZeroBolts_n/_p` (uit `PRG_SercosTask`). Correctie `lrDiffZeroBolts = FC_PortalXAway(rand - lrBolt1_PositionX) - lrSuctionCupPositionAtLoad - lrBolt1_SensorPositionX`, alleen toegepast als `|diff| < lrBolt1_MaxPositionCorrection` (40 mm); geeft `q_stFeedback.lrZeroBoltsCorrection`. Niet gevonden -> foutbox "Plate sensor not found".
7. `Gq_xCilinderMoveGripperY` + `Gq_xCilinderUnBlockRotation`: plaat de klemmen in; wacht op beide klemsensoren; `Gq_xClamps:=TRUE`.
8. Na 50 ms: `Gq_xVacuumPump_Post` uit, cilinder terug, afblazen; na 3 s Z naar `loadPlate+100`; rotatie blokkeren; X terug naar 200 mm voor de machine en Z naar boven.

### 4.6 Stuk uit de machine halen (`pick_in_machine`, 7000-7120)

1. Er mag nog geen plaat op de grijper zijn. Is PortalX meer dan 100 mm van `lrBolt1_PositionX` verwijderd, dan eerst Z boven (1100).
2. Pomp aan; PortalX naar `lrBolt1_PositionX + FC_PortalXAway(200)`; zuigbalken naar `stPick.alrSuctionPositions` (cups nog uit); Z naar `lrMachinePositionZ_getPiece+30` (rounding 25).
3. Handshake met de G-code: `iq_stComm.x_q_WaitToGoIntoMachine_Pick:=TRUE`; wacht op gripper klaar, deur open (`Gi_xSensorLeftDoorOpen1`) en `x_i_AllowToMoveIntoMachine_Pick` (of `xNoSynchro`). Time-outs: G-code stopt (1 min) of 10 min wachten = fout "no sync with laser machine". Deze bewaking is er omdat de G-code haar 410-handshake kan laten vallen.
4. PortalX naar `stPick.lrPositionX` (boven het stuk, uit de CAM/G-code; snelheid beperkt in de machine).
5. Cups aan (`awSuction`), Z naar beneden in kleine stappen rond `lrMachinePositionZ_getPiece` (offsets 0,10,8,10,8 mm, afgeleid: laat de cups aanzuigen), tot 3 pogingen op `q_xVacuumOk` (1 s vacuum, 6 s time-out).
6. Z 30 mm omhoog; vacuum moet 2 s aanhouden, anders herhalen, na 3 pogingen foutbox.
7. PortalX terug uit de machine naar `lrBolt1_PositionX + FC_PortalXAway(lrMAchineDistanceXPullBackAfterGettingPiece)` (default 350 mm, snelheid `lrMoveOutMachineVelocityX`), `x_q_Picked_PL_out_of_machine_Pick:=TRUE` (de G-code mag verder), Z naar boven.

### 4.7 Skelet naar de push-off tafel (`skeleton_to_push_off_table`, 5000-5280)

Hier beweegt de **lasermachine-X (`ax.X`)** mee; de loader heeft aan zijn kant twee grijpers voor het skelet.
1. Grijpers open, Z boven, portaal naar `lrSkeletonPickPositionX`. Tabellen: sorteertafel -> `Max`, push-off tafel -> `lrTablePushOffPositionY`.
2. Handshake: `iq_stComm.x_q_WaitingToStartRemovingSkeleton:=TRUE`, wacht op `x_i_StartRemovingSkeleton` (of `xNoSynchro`) en op **schaarlifttafel laag** (`PRG_ScissorTable.q_xTableHigh=FALSE`). Is de skeletsensor al actief, dan trekt de machine-X 200 mm terug en begint opnieuw.
3. Machine-X trekt het skelet in de richting van de loader: `xTarget = pick.lrPositionX + machineGripperPosition[laatste klem] -/+ lrSkeletonSensorToGripperDistance +/-10` (loader rechts: naar `Xmax`, links: naar `Xmin`); zonder positie in het commando tot het asbereik-einde bij `rManuVel`. Zodra `G_iPosXSkeletonSensorCounter` verandert: stop, positie in `G_lrPosXSkeletonSensor`. Niet gezien: tot 3 keer 20 mm voortduwen, dan foutbox "Skeleton sensor has not been activated (missed plate)".
4. Machine-X terug tot ~30 mm voorbij de sensor.
5. **Z naar `lrSkeletonPickPositionZ`** met `Gq_xGrippersSkeletonDown:=TRUE` (Z1 omlaag); zuigbalken uit de weg: balk 1 op 0, balk 3 op `stPushOff.lrGripperPosY2`, balk 2 <= `Y2-120`, balk 4 >= `Y2+120` (afgeleid: de balken staan ter hoogte van de skeletgrijper vrij).
6. Machine-X brengt het skelet in de grijpers: `sensorpositie +/- lrSkeletonSensorToGripperDistance`. Bij `manual_skeleton...` vraagt de loader de operator het skelet in de grijpers te schuiven (messagebox "Continue").
7. `Gq_xCloseGrippersSkeleton:=TRUE` (Z2 klemmen). Als de sluitsensor `Gi_xSkeletonGrippersClosed` actief is heeft de grijper niets gepakt -> foutbox. Anders: **machineklemmen open** (`Gq_xClamps:=FALSE`).
8. Z naar `lrDropOffOnPushingTableZ` (default 400), wacht tot sorteertafel en push-off tafel klaar zijn, PortalX naar `lrDropOffOnPushingTableX` (op halve maximumsnelheid; bij nog "in machine" wachten en herstarten). Sluitsensor tijdens de beweging actief = skelet verloren.
9. Grijpers open, evt. Z naar `lrDropOffOnPushingTableZ2`, PortalX `lrDropOffOnPushingTableDistanceX2` (default 50 mm) weg van de machine, grijpers dicht ter controle: gaan ze helemaal dicht (=leeg) dan is het skelet los, anders opnieuw meer terugtrekken tot maximaal `lrDropOffOnPushingTableMaxPullBackX` (151 mm), daarna fout "Could not shake off skeleton from gripper".
10. Z omhoog, `Gq_xGrippersSkeletonDown:=FALSE`, dan `xPushOffSkeleton:=TRUE` -> `PushOffSkeleton`: push-off tafel naar `Max` (achter) en sorteertafel naar `Max - lrPushOffDistanceSortingTable` (300 mm naar voren). Het skelet wordt zo van de push-off tafel op de schaarlifttafel geduwd. Werkt parallel aan de rest (`q_stFeedback.xSkeletonPushOffBusy`).

## 5. Afwijkingen / onzeker

- **Zuigbalk 1:** de procesbeschrijving zegt SL1 niet aangedreven (vaste positie), maar de PLC heeft `ax.Suction1` als servoas met homing; `PRG_SetGripperPL` verplaatst hem gewoon. De code is leidend.
- **Cups per balk:** beschrijving 11 per balk (44 in totaal), gebruikersbeschrijving 7 + 6 op de vinger, PLC-default `iNumberOfVacuumPositions=11`. Machine-afhankelijk.
- **Skeletbeweging:** de procesbeschrijving laat het portaal het skelet zelf grijpen en `X` de tafel op trekken; de PLC laat het skelet door de **machine-X** naar het portaal toe brengen, de machineklemmen openen en het portaal het skelet dan over de push-off tafel trekken.
- **Richtingslabels van de tafels:** commentaar in code (`'Sorting table to the back...'`) en de homing-tekst ('Sorting table forward' op `Max-100`) zijn niet consistent; de gebruikersbeschrijving zegt: push-off tafel naar boven (achter), sorteertafel naar onder (voor) om het skelet af te duwen. `Max` van `PushOffTable` = achter, positie 0 = voor is afgeleid uit de code.
- `stPlace.lrPositionX` in stap 4014 wordt **zonder** `FC_PortalXAway` opgeteld (`RefX + cmdX`), hoewel het commentaar richtingsafhankelijke omzetting suggereert. Niet nagegaan voor de linker uitvoering.
- `PRG_SetGripperPL.q_xVacuumOk` is TRUE zodra minstens een vacuum-sensor SL1..SL4 aanspreekt en er cups actief zijn (het commentaar zegt "alle sensoren").
- In stap 5100 wordt de maximale positie van balk 4 begrensd met `CONFIG[ax.Suction2]` in plaats van `Suction4` (waarschijnlijk copy-paste; beperkt effect als de bereiken gelijk zijn).
- Wordt de deur-sensor `Gi_xSensorLeftDoorOpen1` in 7060 gecontroleerd, dan geldt dat voor de linkerdeur; bij een loader rechts moet de juiste deur-sensor gebruikt worden (niet nagegaan).
- Positie/betekenis van de schaarlifttafel op de tekening is niet aangeduid (afgeleid: achter de push-off tafel).

## 6. Waar zoeken bij een vraag

| Vraag | Kijk in |
|---|---|
| Waarom wacht de loader op de machine | 4.5 stap 3 (6016), 4.6 stap 3 (7060), 4.7 stap 2 (5005): `iq_stComm.*` / `G_stPortalLoaderComm.*` handshakes |
| Waar komt een X/Z-doelpositie vandaan | `ST_MachineSettings_PL` (`G_stMachineLoader.stSettings`, stSettings in het programma) |
| Loader links/rechts | `FC_PortalXAway`, `FC_PortalXAtMachine`, `etLoaderConfig` |
| Zuigbalken/cups | `PRG_SetGripperPL`, `PRG_PortalLoader.MoveSuctionBars`/`doMoveSuctionBars` (zet alle 4 balken +afstand, alleen als alle doelposities binnen het bereik liggen) |
| Diktemeting | `ThicknessMeasurement` (action) + 2080-2110 |
| Skelet afduwen | `PushOffSkeleton` (action) |
| Herstel na fout | `MarkRecovery`, `uiRecover`, `ActualRecoverySituation`, stap 100 |

## Geanalyseerd

- `PRG_PortalLoader` (declaratie, hoofd-CASE stappen 0-9120, acties `Pick_Plate_2000`, `Place_plate_on_plate_stack_3000`, `Place_on_sorting_table_4000`, `Skeleton_from_table_to_push_off_5000`, `Place_in_machine_6000`, `Pick_from_machine_7000`, `PushOffSkeleton`, `ThicknessMeasurement`, `doMoveSuctionBars`, methods `StartAbs`, `SetRoundDistance`, `ZisUp`, `MoveSuctionBars`)
- `PRG_SetGripperPL`, `PRG_Homing_PortalLoader`, `FC_PortalXAway`, `ST_MachineSettings_PL`
- Projectversie: CombiLaser4020_ME2.2.2_V2.23.0.3 (poort 52301), 29-09-2026. De uitvoering voor 52302 (loader rechts) is niet apart doorgelicht.
