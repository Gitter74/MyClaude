---
name: Boschert-LaserMachine--plc-settings-loader
description: Alle instellingen van de PortalLoader in het CODESYS-programma - G_stMachineLoader.stSettings (ST_MachineSettings_PL) veld voor veld - wat elk veld doet, eenheid, default, waar het in de PLC gelezen wordt, en hoe de instellingen geladen/bewaard worden (PRG_LoadSaveMachineSettingsLoader, checkword 123456, auto-save, bestand Loader_Left/Loader_Right). Bevat ook de verhouding tot G_stMachine.stSettings en G_stMachineCombi.stSettings, xEnable/xVirtual, PRG_CheckLoaderSettings.
when_to_use: Gebruik bij elke vraag over een loader-instelling - lrLoadPositionX, lrRefSortingTableX/Y/Z, lrBolt1_PositionX, lrSuctionCupPositionAtLoad, alrVacuumPositions, iNumberOfVacuumPositions, stSeparatePlate, lrMaxThicknessDeviation, diMaxTimeVacuumDetection, diBlowOffTime, lrMinimumXWhenDoorClose, lrDropOffOnPushingTable*, lrSkeleton*, snelheden lr*Velocity*, xVirtual (loader virtueel), xEnable, dwCheckWord, stMechanics, stPlateThickness - of "waar komt deze waarde vandaan / welke instelling bepaalt dit / waarom wordt mijn instelling niet bewaard / welk bestand".
---

# Instellingen van de PortalLoader (`G_stMachineLoader.stSettings`)

De loader-instellingen zitten in **één structuur** `ST_MachineSettings_PL` (bibliotheek `PortalLoader`, map `DataTypes;PortalLoader;Settings`). Ze staat op twee plaatsen in het geheugen: de globale `G_stMachineLoader.stSettings` en, in `PRG_PortalLoader`, de lokale kopie `stSettings` die aan het begin van elke cyclus wordt bijgewerkt met `stSettings:=G_stMachineLoader.stSettings`. Beide zijn dus altijd gelijk; een wijziging in de global werkt de volgende cyclus door.

Voor de werking van de loader zelf (welke as beweegt wanneer, stapnummers) zie `Boschert-LaserMachine--portalloader-kinematics` - deze skill beschrijft alleen de **instellingen**. Alle X-waarden staan in wereldcoordinaten (X positief van links naar rechts, hetzelfde assenstelsel als de PortalX-as); alleen de richting "weg van de machine" hangt af van loader links/rechts (`FC_PortalXAway`, zie kinematics-skill).

## 1. De drie instellings-globals

| Global | Type | `stSettings`-type | Wat |
|---|---|---|---|
| `G_stMachine` | `ST_MACHINE` (BOS_Common) | `ST_MachineSettings` | Algemene lasermachine-instellingen (mechanica, joystick, cyclus, backlash, laser-onderdelen, veiligheid, opties, timings, `xEnableIOT`, `xLogStepNrs`, checkword). Bevat `stOptions.xPortalLoader` (loader aanwezig) en `stOptions.etLoaderConfig` (`ET_LoaderConfiguration.loader_left_side` of de andere waarde = loader rechts). |
| `G_stMachineCombi` | `ST_MACHINE_CL` (Application) | `ST_MachineSettings_CL` | Extra instellingen van de combi-machine (mechanica, homing, scraper, stud welding, gereedschapswissel, meetsysteem, posities, tools, opties, timings, `xPunchScratchFree`, `xSpray`, checkword). |
| `G_stMachineLoader` | `ST_Machine_PL` (PortalLoader) | `ST_MachineSettings_PL` | **Deze skill.** Naast `stSettings` bevat het type `stStatus`, `stCommand`, `stTeachMode`, `stLoaderData` en de PC-controlevelden `uiStartCheck=12345` / `uiEndCheck=54321` (zodat de PC kan controleren of hij de structuur op de juiste plaats/grootte leest). |

Deze skill gaat enkel over `G_stMachineLoader.stSettings`. De instellingen van `G_stMachine` en `G_stMachineCombi` zijn hier niet uitgewerkt (raadpleeg indien aanwezig hun eigen skills in `Skills\`). Twee velden van `G_stMachine` sturen de loader wel rechtstreeks:
- `G_stMachine.stSettings.stOptions.xPortalLoader`: FALSE = geen loader. `PRG_Main;Motion_Action` zet dan elke cyclus `G_stMachineLoader.stSettings.xEnable:=FALSE`; `HWCopy_Inputs` en `PRG_FileHandling` behandelen de loader dan als virtueel/afwezig (zie `xVirtual`).
- `G_stMachine.stSettings.stOptions.etLoaderConfig`: loader links of rechts. Bepaalt (a) de richting van `FC_PortalXAway`, (b) welke van de twee loader-bestanden geladen/bewaard wordt (zie 2), (c) de bout waartegen de plaat aanligt bij `pick_in_machine` (zie `lrBolt1_PositionX`).

## 2. Laden en bewaren - `PRG_LoadSaveMachineSettingsLoader`

Programma in `Application;9_Main;Sub programs;Load_Save`, aangeroepen vanuit `PRG_FileHandling` (aanroep op twee plaatsen; `q_xBusy` telt mee in `xBusy`).

- **Recipe:** `FB_RecipeManager` met recipe-definitie `'recipe_MachineSettingsLoader'` (hoofdlettergevoelig). Welke velden de recipe-definitie precies bevat is **niet nagekeken** (de definitie is niet in de POU-code te zien).
- **Map en bestand:** `FILES.sSettingsDirectory` + bestandsnaam `FILES.sLoaderMachineSettings` (`'Loader'`) + suffix **`_Left`** als `etLoaderConfig=loader_left_side`, anders **`_Right`**. De map is `'Settings_CL'` voor machinetype `CombiLaser` en `'Settings_4020'` voor `Combi4020` (gezet in `PRG_FileHandling` stap voor 10 op basis van `G_etMachineType`; default bij `Laser` is `'Settings'`). Het commentaar in `FILES` zegt dat `'.DAT'` automatisch wordt toegevoegd; niet zelf geverifieerd bij de recipe-manager.
- **Zijwissel:** wanneer `etLoaderConfig` wijzigt, wordt bestandsnaam en configuratie opnieuw ingesteld (`xInit`). Dit start zelf **geen** load - de data in het geheugen blijft die van de vorige zijde totdat een load wordt gevraagd. Bewaart men daarna (bv. via auto-save na een wijziging), dan komt de hele structuur in het bestand van de nieuwe zijde terecht (afgeleid uit de code).
- **Opstart:** `PRG_FileHandling` stap 10 zet `PRG_LoadSaveMachineSettingsLoader.i_xLoadData:=TRUE` (altijd, ook zonder loader); stap 20 wacht tot de load klaar is (samen met Machine-settings en ToolPost) voor de axis-inits en modes geladen worden.
- **Checkword `dwCheckWord`:** vaste waarde **123456**. Bij `i_xSaveData` schrijft het programma 123456 in `G_stMachineLoader.stSettings.dwCheckWord` (dus ook in het bestand). Na een load is `q_xDataOk = (dwCheckWord=123456)`; een bestand zonder/met ander checkword geeft `q_xDataOk=FALSE`. Er is geen aparte foutuitgang; `fbRecipeManager.q_xError` verhoogt enkel de interne teller `iError` en reset de load/save-aanvragen.
- **Auto-save:** zolang `q_xDataOk=TRUE` en `dwCheckWord=123456` vergelijkt `FC_MemoryCmp` de live structuur met de buffer `stPrevMachineSettings` (kopie na de laatste load/save). Bij een verschil (en `fbRecipeManager.i_xLoad=FALSE`) wordt `xAutoSaveData` gezet en de buffer bijgewerkt; de save volgt met `i_xSave := i_xSaveData OR xAutoSaveData`. Een wijziging van een instelling wordt dus automatisch bewaard. De timer `tCheckData` heeft in de code geen `PT` (default 0) - er is geen extra vertraging (afgeleid).
- **Bij `q_xSaveDone` / `q_xLoadDone`:** buffer bijwerken, `iSave`/`iLoad` verhogen; na een save `q_xDataOk:=TRUE`.

## 3. Wie schrijft de instellingen

- **PC/HMI (C#):** de bediener past de waarden aan via de PC; de PLC-code schrijft de meeste velden nooit (gecontroleerd: geen toewijzingen behalve hieronder). De PC-kant is niet doorgelicht.
- **PLC-schrijvers (gevonden):**
  - `PRG_Main;Motion_Action`: `xEnable:=FALSE` als `xPortalLoader=FALSE`.
  - `PRG_PortalLoader;InitSettings` / `OffsetSettings` (debug): via de debugvariabele `PRG_PortalLoader.xInitSettings:=TRUE`. Met `lrOffsetCups` > 0,01 wordt `OffsetSettings(lrOffsetCups)` uitgevoerd (telt de offset op bij **alle** `alrVacuumPositions[1..4, 1..iNumberOfVacuumPositions]`), anders `InitSettings()`: vult voor elke balk de cups 1..13 met 1750; 1660; 1570; 1480; 1390; 1177,5; 917,5; 402,5; -112,5; -627,5; -1142,5; -1657,5; -2122,5 en zet `iNumberOfVacuumPositions:=13` ("Loader Machine 2"). In commentaar staat een oudere tabel ("Braun & Hees", 11 posities, afstanden via `FC_PortalXAway`).
  - `PRG_LoadSaveMachineSettingsLoader`: `dwCheckWord:=123456` en de recipe-load.
- **Controle:** `PRG_CheckLoaderSettings` (PortalLoader) toetst alle eenvoudige velden op plausibele waarden, zie 5.

## 4. Alle velden

Eenheden: posities/afstanden in **mm**; snelheden in de eenheid van de as (`CONFIG[ax.X].stMotion.lrMaxVelocity`, hier mm/s - afgeleid, niet expliciet in de code); tijden in **ms**. "Default" = de initialisatie in de declaratie; het runtime-resultaat is de geladen waarde uit het bestand (de PLC stond bij het schrijven van deze skill niet online, dus huidige waarden zijn niet uitgelezen). Overal waar `PRG_PortalLoader` staat: via de lokale kopie `stSettings`. Rechterkolom = **wie leest het en met welk effect**.

### 4.1 Algemeen

| Veld | Type / default | Betekenis en gebruik |
|---|---|---|
| `xEnable` | BOOL, FALSE | Hoofdschakelaar "loader gebruikt". (a) `FB_UserCode.CheckCode`: `q_xLoaderEnabled:=xEnable`; alleen als TRUE worden de G-codes 410/810 (HOLD_PART) en 411/811 (STACK_PART) in de voorgeladen lijst `stPreloadedLoaderUserGCodes` opgenomen en de loader-info van het bestand doorgegeven. (b) `PRG_Main;Motion_Action`: valt `xEnable` van TRUE naar FALSE terwijl `PRG_CNC` bezig is, dan wordt `G_fbUserCodes.i_xDisableLoader:=TRUE` (loader uitschakelen mid-programma); wordt elke cyclus op FALSE gedwongen als `stOptions.xPortalLoader=FALSE`. (c) `PRG_Main;ResetNaLichtscherm_Loader`: na lichtscherm/noodstop-reset start alleen loader-recovery (`PRG_PortalLoader.i_xRecover`) als `xEnable=TRUE` en `q_xRecoverable`. Het schrijven van `xEnable=TRUE` gebeurt niet in de PLC (PC/HMI - niet nagekeken). |
| `xVirtual` | BOOL, FALSE | Loader in simulatie/virtuele mode. Effecten: `HWCopy_Inputs` (`Virtual_Portal`) simuleert i.p.v. de echte loader-ingangen (cilinder- en skeletgrijper-sensoren volgen hun uitgang; `Gi_xPortalInMachine` volgt de positie); `PRG_FileHandling`: `diRealPortal:=0` (loader-assen niet als echte hardware) als `xVirtual` of `xPortalLoader=FALSE`; `PRG_Homing` (stap 40) schakelt de loader-assen dan zelf in (normaal doet `PRG_Homing_PortalLoader` dat); `PRG_Homing_PortalLoader` springt naar stap 900 (geen fysieke homing, posities gezet) en `ExecuteSingleHomings` start geen homing; `Place_in_machine_6000` slaat het plaatrand-zoeken over (stap 6030 -> 6038); `PRG_SetGripperPL.q_xVacuumOk` volgt `xPlateTaken OR xPieceTaken` i.p.v. de vacuumsensoren SL1..SL4. |
| `dwCheckWord` | DWORD, 0 | Geen machine-instelling. Sentinel 123456, zie 2. Niet gevalideerd door `PRG_CheckLoaderSettings`. |

### 4.2 Stapel, pick en vacuum

| Veld | Type / default | Betekenis en gebruik |
|---|---|---|
| `lrLoadPositionX` | LREAL, 0 | PortalX-positie boven de plaatstapel. `pick_plate` en `place_on_plate_stack` overschrijven `stPick.lrPositionX` in stap 1000 met deze waarde; ook het X-doel van `home_position`; en de rand van venster 2 in `Limits_PortalXZ` (handbediening). |
| `lrLoadPositionZ_Fast` | LREAL, 0 | Z-hoogte boven de stapel tot waar (en vanaf waar) de loader snel mag rijden. `Pick_Plate_2000`: eerst snel naar deze Z op `c_lrMAXVELOCITY`, daarna traag/zoekend verder; na het oppakken terug tot deze Z met `lrMoveWithPlateVelocity_Z`. |
| `lrSuctionCupPositionAtLoad` | LREAL, 0 | Afstand tussen de eerste cup (cup 1) en de plaatrand aan de aanslag (cuppositie = het midden van de cup). Twee toepassingen: (1) `CalcPlate`: bepaalt welke cups nog op de plaat vallen (zie `alrVacuumPositions`); (2) `Place_in_machine_6000`: de portal-X waar de eerste cup op de Bolt1-aanslag ligt is `lrBolt1_PositionX + FC_PortalXAway(lrSuctionCupPositionAtLoad)`; ook de zoekbereiken (+50, -30) en de rand-correctie gebruiken hem. |
| `alrVacuumPositions` | `ARRAY[1..4,1..16] OF LREAL`, 0 | Positie van elke cup, rij = zuigbalk 1..4, kolom = cup 1..16. `CalcPlate` gebruikt enkel de **verschillen** `pos[i,1] - pos[i,j]` (afstand van cup j tot cup 1 langs de plaat); absolute waarden hebben geen effect behalve via `OffsetSettings`. Cup j komt in het bitmasker `awSuction[i]` (bit j-1, dus cup 1 = bit 0) als `lrSuctionCupPositionAtLoad + (pos[i,1]-pos[i,j]) < plaatbreedte - lrSuctionCupPositionAtLoad`. Balk i krijgt bovendien alleen cups als `(i-1)*balkafstand < plaathoogte - 200`. Cup 1 moet dus de cup zijn die het dichtst bij de aanslag zit; de rest volgt in oplopende afstand. |
| `iNumberOfVacuumPositions` | INT, 11 | Aantal actieve cuppositie per balk (1..16 toegelaten door `PRG_CheckLoaderSettings`). Loop-bovengrens in `CalcPlate` en `OffsetSettings`. `InitSettings` zet 13. |
| `stSeparatePlate` | `ST_MachineSettings_SeparatePlate_PL` | Plaatscheiding (blazen/scheider omhoog) direct na het oppakken, in `Pick_Plate_2000`: |
| `stSeparatePlate.rMaximumPlateThickness` | REAL, 0 | Scheiden gebeurt alleen als de verwachte dikte `stPick.lrPlateThickness < rMaximumPlateThickness + 0,01` (dikke platen niet). |
| `stSeparatePlate.iNrOfTries` | INT, 0 | Aantal cycli scheider-omhoog + blazen (stap 2060 vergelijkt teller `iSeparatePlate >= iNrOfTries`). |
| `stSeparatePlate.iTimeSeperatorUp` | INT, 0 | Tijd (ms) dat de scheider omhoog blijft (`INT_TO_TIME`). |
| `stSeparatePlate.iTimeBetweenTries` | INT, 0 | Tijd (ms) tussen scheider omlaag en opnieuw omhoog. |
| `lrDistanceUpForThicknessMeasurement` | LREAL, 150 | Afstand die Z na het oppakken naar boven gaat (op `lrSlowVelocity_Z_Pick`) waar de diktemeting gebeurt (`Pick_Plate_2000`). Moet > 0. |
| `stPlateThickness` | `ST_MachineSettings_AnalogMeasurement` | Kalibratietabel (12 punten) analoog -> dikte. Zie `referentie-mechanics-en-dikte.md` sectie 2. |
| `lrMaxThicknessDeviation` | LREAL, 0 | Toegelaten verschil tussen gemeten en verwachte dikte. `Pick_Plate_2000`: `ABS(gemeten - stPick.lrPlateThickness) > lrMaxThicknessDeviation` = plaat wordt afgekeurd (terug op de stapel, nieuwe poging; details in kinematics 4.2 stap 8). |
| `diMaxTimeVacuumDetection` | DINT, 0 | Max. wachttijd (ms) op `PRG_SetGripperPL.q_xVacuumOk` nadat de cups de plaat raken (`DINT_TO_TIME`); daarna foutmelding "VACUUM TIMEOUT" (`Pick_Plate_2000`, stap 2040). |
| `diBlowOffTime` | DINT, 0 | Tijd (ms) dat afblazen (`Gq_xBlowOffVacuum`) actief blijft na het loslaten; daarna worden alle vacuum-uitgangen (`q_awSuction`) gewist (`PRG_SetGripperPL`, timer `tAfblazen`). |

### 4.3 Snelheden

| Veld | Default | Gebruik |
|---|---|---|
| `lrFastVelocity_Z_Pick` | 0 | Snelle Z-beweging: naar beneden in `Pick_Plate_2000` (naar `PortalZ.lrMinPosition`, tot de stapel gevonden wordt), 100 mm omhoog in hoofd-CASE stap 1125, 30 mm omhoog na het oppakken in `Pick_from_machine_7000`. Wordt begrensd op `PortalZ.lrMaxVelocity` en geschaald met `i_lrVelocityPercent`. |
| `lrSlowVelocity_Z_Pick` | 0 | Voorzichtige Z: laatste nadering tot cups op de plaat, plaat omhoog voor de diktemeting (`lrDistanceUpForThicknessMeasurement`), terugleggen (`Place_plate_on_plate_stack_3000`), diverse kleine Z-verplaatsingen (+/-50, -200 mm) in de hoofd-CASE en na het plaatinleggen. In handbediening (`Joystick_PortalXZ`) is dit ook de maximale Z-snelheid zolang `Gi_xMaterialDetection=FALSE` en `q_xVacuumOk=FALSE`. |
| `lrMoveWithPlateVelocity_X` | 0 | Declaratie: max. X-snelheid met plaat op de grijper. **Nergens in de bewegingscode gebruikt** (gecontroleerd); alleen gevalideerd in `PRG_CheckLoaderSettings`. |
| `lrMoveWithPlateVelocity_Z` | 0 | Z-snelheid met plaat: omhoog na het oppakken (naar `lrLoadPositionZ_Fast`, `lrPlatePortalZPosition+5/+100`, `PortalZ.lrMaxPosition`) en in `Place_plate_on_plate_stack_3000`. |
| `lrSlowVelocityX` | 100 | Langzame PortalX: in `Place_in_machine_6000` bij het zoeken naar de plaatrand met `Gi_xZeroBoltsSensor` en de laatste correctiebeweging voor de klemmen sluiten; ook twee kleine X-bewegingen (+1000 mm, +10 mm via `FC_PortalXAway`) in de hoofd-CASE. |
| `lrMoveInMachineVelocityX` | 400 | Max. PortalX-snelheid **naar de machine toe** als `Gi_xPortalInMachine=TRUE` of `xMoveInMachine=TRUE`. Toegepast in `PRG_PortalLoader.StartAbs` nadat de snelheid al met `i_lrVelocityPercent` geschaald is (een lagere snelheid blijft behouden). |
| `lrMoveOutMachineVelocityX` | 700 | PortalX-snelheid bij het terugtrekken uit de machine na het oppakken van een stuk (`Pick_from_machine_7000`). |

### 4.4 Machinezijde: inleggen, uithalen en veiligheid

| Veld | Default | Gebruik |
|---|---|---|
| `lrMinimumXWhenDoorClose` | 0 | PortalX-positie die de dichtste toegelaten nadering tot de machine aangeeft zolang de deur dicht is (of Z boven `lrMaximumZUnderDoor`). `Limits_PortalXZ`: loader links = **bovengrens** van X (`lrMaxX`), loader rechts = **ondergrens** (`lrMinX`); en Z wordt beperkt tot `lrMaximumZUnderDoor` zolang het portaal nog voorbij deze positie moet (`FC_PortalXAway(pos - waarde) < -5`). `PRG_Main;Safety_Action` logt de waarde bij "portal inside machine, door forced open". |
| `lrMaximumZUnderDoor` | 440 | Max. Z waarbij de grijper nog vrij onder de deuropening blijft. Gebruikt in `Limits_PortalXZ` (zie boven; deur dicht of Z hoger dan deze waarde activeert de deurbeperking). |
| `lrBolt1_PositionX` | 0 | PortalX-positie waarbij de eerste cup tegen de aanslagbout ligt (kalibratiepunt). Basis van alle machine-bewegingen: 200 mm voor de machine = `lrBolt1_PositionX + FC_PortalXAway(200)`; inleggen: `... + FC_PortalXAway(lrSuctionCupPositionAtLoad)`; terugtrekken: `... + FC_PortalXAway(lrMAchineDistanceXPullBackAfterGettingPiece)`. Ook in `FB_UserCode.UserCodeToLoaderCommand` (G410/810, `pick_in_machine`): `stPick.lrPositionX = (lrBolt1_PositionX - lrDistBoltLaser) + G-code-X`, met `lrDistBoltLaser = stPlateReference_Bolt1.lrX - stYBridge.lrPosX` (loader rechts) of `stPlateReference_Bolt2.lrX` (loader links, plaat ligt dan tegen bout 2; de veldnaam blijft "Bolt1"). |
| `lrBolt1_SensorPositionX` | 0 | Offset tussen de montagepositie van de "zero bolts"-plaatrandsensor en de ideale referentie: `lrDiffZeroBolts = FC_PortalXAway(randpositie - lrBolt1_PositionX) - lrSuctionCupPositionAtLoad - lrBolt1_SensorPositionX` (`Place_in_machine_6000`, uit `G_lrPosZeroBolts_n/_p`). |
| `lrBolt1_MaxPositionCorrection` | 40 | Max. toegestane X-correctie uit de plaatrandsensor; is `ABS(lrDiffZeroBolts)` groter, dan wordt de correctie niet toegepast. |
| `lrMachinePositionZ_loadPlate` | 0 | Z waarop de plaat in de machine (klemmen) wordt neergelegd; plaatdikte komt erbij (`+ q_stFeedback.lrPlateThickness`), en `+100` als opstapel-/veilige hoogte. Ook ondergrens Z in venster 3 van `Limits_PortalXZ`. |
| `lrMachinePositionZ_getPiece` | 0 | Z waarop een uitgesneden stuk in de machine wordt opgepakt (`Pick_from_machine_7000`: nadering `+30`, dan in kleine stappen rond deze waarde, 30 mm omhoog met `lrFastVelocity_Z_Pick`). |
| `lrMAchineDistanceXPullBackAfterGettingPiece` | 350 | Afstand (mm) weg van `lrBolt1_PositionX` waarheen PortalX terugtrekt na het oppakken (op `lrMoveOutMachineVelocityX`). |
| `lrOffsetYSuction1` | 120 | Y-correctie op alle zuigbalken bij `pick_in_machine`: `FB_UserCode.UserCodeToLoaderCommand` zet balk 1 op `G-code-Y[2] + lrOffsetYSuction1`, balken 2..4 op `G-code-Y[3..5] + G-code-Y[2] + lrOffsetYSuction1`, begrensd op `CONFIG[ax.Suction(i)].stMotion.lrMin/MaxPosition`. |
| `lrPositionFirstSuctionBarOnPlate` | 130 | Afstand (mm) tussen zuigbalk 1 en de plaatrand in Y als balk 1 op positie 0 staat. `CalcPlate`: `lrPlateHeightMarge = MAX(lrSuctionCupsHeight, deze waarde) + lrSuctionCupsHeight` = de rand van de plaat waar de cups niet kunnen komen; bepaalt de balkafstand `lrDist = (plaathoogte - marge)/3` (min. `lrMinimumDistanceBetweenSuctionBars`). |

### 4.5 Skelet (push-off) en sorteertafel

| Veld | Default | Gebruik |
|---|---|---|
| `lrTablePushOffPositionY` | REAL, 0 | Y-positie van de push-off tafel (`ax.PushOffTable`) bij aanvang van het skelet-afvoeren (`Skeleton_from_table_to_push_off_5000`). Niet gevalideerd door `PRG_CheckLoaderSettings` (0 is geldig). |
| `lrSkeletonPickPositionX` | 445 | PortalX-positie waar de loader het skelet aan het einde van de machine oppakt (stap 5000). (In `Place_on_sorting_table_4000` staat een midden-positie `(lrBolt1_PositionX+200 + deze waarde)/2`, maar dat staat in uitgecommentarieerde code.) |
| `lrSkeletonPickPositionZ` | 178 | Z waarop het skelet opgepakt wordt (met skeletgrijpers omlaag). |
| `lrSkeletonPickPositionXLaserMachine` | 4000 | Declaratie: lasermachine-X-positie van de skeletgrijper bij het skelet-oppakken (machine op deze waarde +/- plaatbreedte). **Nergens in de bewegingscode gebruikt** (gecontroleerd); alleen gevalideerd door `PRG_CheckLoaderSettings`. |
| `lrSkeletonSensorToGripperDistance` | 0 | Afstand tussen de skeletsensor op de tafel en de plaatpositie in de skeletgrijpers. Doelpositie van machine-X: `sensorpositie +/- deze afstand` (skelet in de grijpers brengen) en `stPick.lrPositionX + laatste-klempositie -/+ deze afstand +/-10` (skelet naar de loader trekken); ook X-bereik van de machine-joystick (`Joystick_XYZ`: `G_lrPosXSkeletonSensor +/- deze afstand`). |
| `lrDropOffOnPushingTableX` | 4180 | PortalX-positie waar het skelet op de push-off tafel wordt afgezet (aanrijden op halve max. snelheid van `PortalX`). |
| `lrDropOffOnPushingTableZ` | 400 | Z-positie bij het afzetten. |
| `lrDropOffOnPushingTableDistanceX2` | 50 | Als > 0: na het openen van de skeletgrijpers trekt PortalX zoveel mm weg van de machine (`FC_PortalXAway`). Bij elke herhaling (skelet nog niet los) komt er weer deze afstand bij. Niet gevalideerd (0 = uitgeschakeld). |
| `lrDropOffOnPushingTableZ2` | 300 | **Doel-Z** (niet een drempel): als > 1 rijdt PortalZ na het openen van de grijpers eerst naar deze Z, vóór het terugtrekken in X (stap 5240). Niet gevalideerd (<= 1 = overslaan). |
| `lrDropOffOnPushingTableMaxPullBackX` | 151 | Limiet op de totale X-terugtrekking bij het loskrijgen van het skelet: is `totaal + DistanceX2 > MaxPullBackX + 0,1`, dan stopt het herhalen (foutmelding "Could not shake off skeleton", zie kinematics 4.7). |
| `lrPushOffDistanceSortingTable` | 300 | Afstand waarover de sorteertafel naar voren beweegt om het skelet van de push-off tafel te duwen: doel = `Config[ax.SortingTable].stMotion.lrMaxPosition - deze waarde` (`PushOffSkeleton`; in `Commands_PL` van de teach-mode `G_apPCConfigInit[ax.SortingTable]^.rMax - deze waarde`). |
| `lrRefSortingTableX` | 4125 | PortalX-positie van de linkeronderhoek van de eerste pallet op de sorteertafel. Doel bij `place_on_sorting_table`: `lrRefSortingTableX + stPlace.lrPositionX` (zonder `FC_PortalXAway`); ook X-doel van `to_position_above_tables` en de veilige tussenpositie vóór het inleggen in de machine (staat het portaal dichter bij de machine dan 10 mm voor deze X, dan eerst hierheen). |
| `lrRefSortingTableY` | 3255 | Sorteertafel-positie (`ax.SortingTable`) waarbij de loader de linkeronderhoek van de eerste pallet bereikt: doel = `lrRefSortingTableY - stPlace.lrPositionY - Suction1.lrPosition`. |
| `lrRefSortingTableZ` | 270 | Z-positie van de eerste pallet op de sorteertafel, **zonder** pallethoogte. Afzet-Z = `lrRefSortingTableZ + stPallet.lrHeight + lrDropOffHeightZ + lrDropOffDistanceAbovePallet` (`lrDropOffHeightZ` komt van de PC via `SendGetDropOffHeight`). |
| `stPallet` | `ST_Size` | Standaardpalletafmeting (`lrLengt` [sic, typfout in de declaratie], `lrWidth`, `lrHeight`; default 0). **Alleen `lrHeight` wordt gelezen** (Z-afzethoogte, hierboven); lengte en breedte nergens gebruikt in de PLC (gecontroleerd). Niet gevalideerd door `PRG_CheckLoaderSettings`. |
| `lrDropOffDistanceAbovePallet` | 50 | Veiligheidshoogte boven de pallet waarvandaan een stuk losgelaten wordt (zie Z-formule hierboven). Moet > 0. |

### 4.6 Mechanica

`stMechanics` (`ST_MachineSettings_Mechanics_PL`): afmetingen van X-balk, grijper, zuigbalken, tafels en stapel. Volledig uitgewerkt in `referentie-mechanics-en-dikte.md` sectie 1 - lees dat bestand voor vragen over `Limits_PortalXZ`, `lrSuctionFingerLength`, `lrSuctionCupsHeight`, `lrMinimumDistanceBetweenSuctionBars`, `stRefPosPlateStack`, `lrVisualisationOffsetY`, `stPlateStack.lrGuide*`.

## 5. `PRG_CheckLoaderSettings` - plausibiliteitscontrole

Programma in `PortalLoader;Programs`, geen stappenmachine, geeft `q_xOk` en `q_sResult` (tekst van de **eerste** ongeldige parameter, leeg als alles goed). Toetst:

- "mag niet 0 zijn" (`ABS(x) < 0,01`): `lrLoadPositionX`, `lrLoadPositionZ_Fast`, `lrSuctionCupPositionAtLoad`, `lrMinimumXWhenDoorClose`, `lrBolt1_PositionX`, `lrBolt1_SensorPositionX`, `lrMachinePositionZ_loadPlate`, `lrMachinePositionZ_getPiece`, `lrOffsetYSuction1`, `lrMaximumZUnderDoor`, `lrSkeletonPickPositionX`, `lrSkeletonPickPositionZ`, `lrSkeletonPickPositionXLaserMachine`, `lrSkeletonSensorToGripperDistance`, `lrDropOffOnPushingTableX`, `lrDropOffOnPushingTableZ`, `lrRefSortingTableX/Y/Z`.
- "moet > 0": `lrDistanceUpForThicknessMeasurement`, `lrMaxThicknessDeviation`, `diMaxTimeVacuumDetection`, `diBlowOffTime`, alle snelheden, `lrBolt1_MaxPositionCorrection`, `lrMAchineDistanceXPullBackAfterGettingPiece`, `lrPositionFirstSuctionBarOnPlate`, `lrDropOffOnPushingTableMaxPullBackX`, `lrPushOffDistanceSortingTable`, `lrDropOffDistanceAbovePallet`, en vier velden van `stSeparatePlate`.
- `iNumberOfVacuumPositions` tussen 1 en 16.
- Snelheden ook niet groter dan `CONFIG[ax.PortalX/PortalZ].stMotion.lrMaxVelocity` (X-snelheden op PortalX, Z-snelheden op PortalZ).
- **Niet getoetst:** `xEnable`, `xVirtual`, `dwCheckWord`, `lrTablePushOffPositionY`, `lrDropOffOnPushingTableDistanceX2`, `lrDropOffOnPushingTableZ2`, de cellen van `alrVacuumPositions`, `stMechanics`, `stPallet`, `stPlateThickness`.
- Een aanroeper is in de PLC-code niet gevonden (zoeken op de naam geeft alleen het programma zelf). Of het als programma in een taak draait, is niet nagekeken; de uitkomst (`q_xOk`/`q_sResult`) wordt dan waarschijnlijk door de PC uitgelezen (niet bevestigd).

## 6. Valkuilen

- **Twee velden zonder effect:** `lrMoveWithPlateVelocity_X` en `lrSkeletonPickPositionXLaserMachine` worden alleen gevalideerd. Aanpassen verandert niets aan de beweging.
- **Twee bestandsvarianten:** per loader-zijde (`_Left`/`_Right`) een eigen bestand; een instelling die bij de ene zijde is afgeregeld staat dus niet in het andere bestand.
- **Loader links: "Bolt1"-velden slaan op bout 2** (zie `lrBolt1_PositionX`); de `Bolt1`-namen zijn historisch.
- **Commentaren in de declaratie kloppen niet altijd met het gebruik:** `lrDropOffOnPushingTableZ2` is een Z-doel, geen drempel; `lrMoveWithPlateVelocity_X` beschrijft een beperking die niet bestaat.
- **`alrVacuumPositions`:** alleen de verschillen tellen (behalve met `OffsetSettings`); `InitSettings` overschrijft bij `xInitSettings` alle balken met dezelfde tabel en `iNumberOfVacuumPositions:=13`, ook al is de declaratie-default 11.
- **`xVirtual` gaat verder dan de loader:** het verandert ook de hardwareconfiguratie (`PRG_FileHandling`, `diRealPortal`) en de ingangen (`HWCopy_Inputs`). Een wijziging tijdens het bedrijf herconfigureert de hardware wanneer `G_xWriteConfiguration` weer actief is.
- **Auto-save schrijft elke wijziging meteen weg**, ook van een half ingevulde tabel - er is geen aparte bevestiging.

## 7. Waar zoeken bij een vraag

| Vraag | Kijk in |
|---|---|
| Waar komt een X/Z-doel van de loader vandaan | 4.2-4.5 (veldnaam opzoeken) |
| Waarom wordt een instelling niet bewaard / na herstart weg | 2 (checkword, `q_xDataOk`, zijwissel `_Left`/`_Right`) |
| Loader links of rechts anders gedrag | 1 (`etLoaderConfig`), `lrBolt1_PositionX`, `lrMinimumXWhenDoorClose` |
| Loader schuift niet meer in handbediening | `Limits_PortalXZ`, `referentie-mechanics-en-dikte.md` sectie 1 |
| Dikte wordt afgekeurd of wijkt af | `stPlateThickness`, `lrMaxThicknessDeviation` |
| Welke cups zijn actief voor een plaat | `alrVacuumPositions`, `CalcPlate` (4.2) |
| Loader werkt niet met G-code | `xEnable` (`FB_UserCode.CheckCode`) |
| Simuleren zonder hardware | `xVirtual` |

## Geanalyseerd

- Declaraties: `ST_Machine_PL`, `ST_MachineSettings_PL`, `ST_MachineSettings_Mechanics_PL`, `..._Rectangle_PL`, `..._PlateStack_PL`, `ST_MachineSettings_SeparatePlate_PL`, `ST_MachineSettings_AnalogMeasurement`, `ST_Size`, `ST_Point`, `ST_Machine`, `ST_Machine_CL`, `FILES`.
- Code: `PRG_LoadSaveMachineSettingsLoader`, `PRG_FileHandling` (stap 10/20), `PRG_CheckLoaderSettings`, `PRG_PortalLoader` (hoofd-CASE, `StartAbs`, `CalcPlate`, `OffsetSettings`, `InitSettings`, acties `Pick_Plate_2000`, `Place_on_sorting_table_4000`, `Skeleton_from_table_to_push_off_5000`, `Place_in_machine_6000`, `Pick_from_machine_7000`, `Place_plate_on_plate_stack_3000`, `PushOffSkeleton`, `ThicknessMeasurement`), `PRG_SetGripperPL`, `PRG_Homing_PortalLoader` (+ `ExecuteSingleHomings`), `PRG_Homing`, `PRG_All_Joysticks` (`Limits_PortalXZ`, `Joystick_PortalXZ`, `Joystick_XYZ`), `PRG_TeachMode;Commands_PL`, `PRG_Main` (`Motion_Action`, `ResetNaLichtscherm_Loader`, `Safety_Action`), `HWCopy_Inputs` (`Virtual_Portal`), `FB_UserCode` (`CheckCode`, `UserCodeToLoaderCommand`), `FC_GetMeasuredValue`.
- Niet doorgelicht: de PC-kant (C#/HMI) die de waarden invult en toont, de recipe-definitie `recipe_MachineSettingsLoader`, en de huidige runtime-waarden (PLC niet online).
- Project `CombiLaser4020_ME2.2.2_V2.23.0.4` (poort 52302), 30-09-2026.
