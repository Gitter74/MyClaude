---
name: Boschert-LaserMachine--plc-settings-machine
description: Alle machine-instellingen in G_stMachine.stSettings (ST_MachineSettings) van het CODESYS-programma van de Boschert CombiLaser/FiberLaser 4020 - per veld type, eenheid, default, betekenis en waar de PLC het gebruikt - behalve de laser-substructs (stLaserGenerator, stChillerControl, stAssistGasControl, stProCutterLaserHead, stHeightSensingUnit, stLaser). Bevat stMechanics (Bolt1/Bolt2-referentie, stClamps, stYBridge, stRepositionCilinders, hoogte-/nozzle-positie, iTimeWasteBelt), stJoystick, stCycle, stBackLash, stSafety, stOptions (xPortalLoader, etLoaderConfig, xLaserActive...), stTimings, xEnableIOT, xLogStepNrs, dwCheckWord, en hoe de settings bewaard (Machine.DAT, recipe_MachineSettings) en gewijzigd worden.
when_to_use: Gebruik wanneer je wilt weten wat een instelling uit G_stMachine.stSettings doet, waar ze gelezen of geschreven wordt, waarom een klem-/plaat-/safety-/joystick-/backlash-parameter zich zo gedraagt, of hoe je een optie (PortalLoader, loader links/rechts, laser actief) aan- of uitzet. Niet voor G_stMachineCombi.stSettings (Combi/stans) of G_stMachineLoader.stSettings (PortalLoader) - dat zijn andere structuren.
---

# G_stMachine.stSettings - algemene machine-instellingen

`G_stMachine` (GVL `GVL_Program_Variables`, project `CombiLaser4020_ME2.2.2_V2.23.0.4`, MCP-poort 52302) is de gedeelde datastructuur tussen PLC en PC-programma. `G_stMachine.stSettings` (type `ST_MachineSettings`, in `BOS_Common/2_DataTypes/Machine/LaserMachine/Settings`) bevat de **bewaarde, machine-eigen instellingen** die voor Laser- en Combi-machines gelden. De laser-substructs zijn opgenomen in een aparte skill; hier staat de rest.

Naast deze structuur bestaan `G_stMachineCombi.stSettings` (`ST_MachineSettings_CL`, Combi/stans) en `G_stMachineLoader.stSettings` (`ST_MachineSettings_PL`, PortalLoader) - die vallen buiten deze skill.

## Hoe ze bewaard, geladen en gewijzigd worden (zeker, uit code gelezen)

| Onderwerp | Feit |
|---|---|
| Bestand | `FILES.sMachineSettings = 'Machine'` -> `Machine.DAT` in de map `FILES.sSettingsDirectory` op de PLC (`ide0:`). Mapnaam: `Settings` (default, Laser), `Settings_CL` bij `G_etMachineType = CombiLaser`, `Settings_4020` bij `Combi4020`. De keuze gebeurt in `PRG_FileHandling.Init` (stap 2). |
| Mechanisme | `PRG_LoadSaveMachineSettings` met `FB_RecipeManager`, recipe-definitie `'recipe_MachineSettings'` (hoofdlettergevoelig). Welke variabelen in die recipe-definitie zitten is **niet doorgelezen**. |
| Laden | Bij opstart (`PRG_FileHandling.Init`, stap 10) wordt `i_xLoadData := TRUE` gezet. Na het laden is `q_xDataOk = (dwCheckWord = 123456)`. |
| Auto-save | Zolang `q_xDataOk` en `dwCheckWord = 123456` vergelijkt de PRG periodiek (timer `tCheckData`) `G_stMachine.stSettings` met een kopie (`stPrevMachineSettings`, `FC_MemoryCmp`). Bij verschil: automatisch opslaan en `G_stMachine.stStatus.xUpdateVisu := TRUE` (HMI verversen). Een handmatige save zet `dwCheckWord := 123456`. |
| Wijzigen | Het PC-programma (HMI) leest en schrijft **rechtstreeks in het geheugen** van `G_stMachine`: `PRG_Communication` registreert `G_stMachine` als PD3Control-datapointer 254 (`AddDataPointer(254,'',ADR(G_stMachine),SIZEOF(G_stMachine),...)`). Wijzigt de PC een veld, dan slaat de auto-save het op. Alternatief: teach-functies in de PLC (zie `stMechanics`, `stJoystick`). |
| Default-corrections | `PRG_Main.Input_Action` zet `stTimings.uiTime_Repositioning_CilindersDown_ms` op 1000 en `..._ClampsOpen_ms` op 2000 zodra ze 0 zijn. Verder worden geen defaults afgedwongen; overige defaults komen uit de declaratie (structuurinitialisatie) en gelden alleen als er nog geen `Machine.DAT` geladen is. |
| Offline | Huidige waarden zijn niet uitgelezen (PLC niet online, `ReadVariables`: "Application not logged in"). Alle "default"-waarden hieronder zijn dus de declaratiewaarden, niet de werkelijke waarden op de machine. |

> `dwCheckWord` maakt van een bestand met een andere/oude structuur een "niet ok"-bestand; dan wordt niet auto-opgeslagen (voorkomt het overschrijven van goede data met nul-waarden).

## Wijzigen van de structuur
Voeg je velden toe aan `ST_MachineSettings` of een sub-struct: de grootte van `G_stMachine` verandert, `PRG_Communication` past de datapointer aan (`dwLastSizeMachine <> dwSizeMachine`) en de PC-kant moet dezelfde structuur kennen. Zie ook `dwSize[..]`-offsets in `PRG_Communication` (offset van `stSettings`, `stStatus`, `stCommand`, ... binnen `G_stMachine`).

## Bovenniveau van ST_MachineSettings

| Veld | Type | Betekenis / gebruik |
|---|---|---|
| `sMachineName` | STRING(39) | Naam van de machine. Wordt naar `G_stMachineIOT.stMachineInfo.sMachineName` gekopieerd (`PRG_HandleIOT_Laser`) en in `SystemInfo.txt` geschreven ("Machine : ...", `PRG_WriteSystemInfo`). |
| `sInstallationDate` | STRING(19) | Installatiedatum (vrije tekst). Zelfde gebruik: IOT (`sInstallationDate`) en `SystemInfo.txt`. |
| `stMechanics` | `ST_MachineSettings_Mechanics` | Zie hieronder. |
| `stJoystick` | `ST_MachineSettings_Joystick` | Kalibratie van de joystick, zie hieronder. |
| `stCycle` | `ST_MachineSettings_Cycle` | Cyclus-/bewegingsinstellingen. |
| `stBackLash` | `ST_MachineSettings_BackLash` | Speling-compensatie X en Y. |
| `stLaserGenerator`, `stChillerControl`, `stAssistGasControl`, `stProCutterLaserHead`, `stHeightSensingUnit`, `stLaser` | | **Buiten deze skill** (laserproces). |
| `stSafety` | `ST_MachineSettings_Safety` | Botsingsbeveiliging. |
| `stOptions` | `ST_MachineSettings_Options` | Aanwezige opties/hardware. |
| `stTimings` | `ST_MachineSettings_Time` | Wachttijden klemherpositionering. |
| `xEnableIOT` | BOOL | Zet `i_xEnable` van het IOT-blok in `PRG_Main.Output_Action` (regel ~388): schakelt de IOT-dataverzameling/-verzending in. |
| `xLogStepNrs` | BOOL | In `FB_UserCode.ExecuteCode` (einde): bij TRUE wordt elke wijziging van `udiStepNr` in de diagnoselijst gelogd (`AddToDiagList('Step')`). Debug-optie. |
| `dwCheckWord` | DWORD | Sentinel 123456 (zie hierboven). Geen echte instelling. |

## stMechanics (`ST_MachineSettings_Mechanics`)

Coordinaten in mm in het machine-X/Y-assenstelsel van de laser (X = lengterichting van de plaat / X-as, Y = Y-as). Teach-functie `Teach_XY` (`PRG_TeachMode`, CombiLaser) verschuift bij het "nulpunt leren" alle onderstaande X/Y-posities met dezelfde `lrNulPos` (X-deel: `lrSensorXPosition`, `lrClampXPosition`, `Bolt1.lrX`, `Bolt2.lrX`, `alrPosition[i].lrX`; Y-deel: `lrSensorYPosition`, `lrClampYPosition`, `Bolt1.lrY`, `Bolt2.lrY`, `alrPosition[i].lrY`). Ze horen dus samen bij één machine-nulpunt.

| Veld | Type / default | Betekenis en gebruik |
|---|---|---|
| `stPlateReference_Bolt1` | `ST_Point` (`lrX`, `lrY`) | Referentiepositie van de eerste aanslagbout ("Bolt1", plaataanslag). `lrY` wordt gebruikt voor de Y-hoogte van klem-crashobjecten (`PRG_Main.Safety_Action`) en voor de veilige Y-positie voor `LaserY` in `FB_UserCode.ExecuteCode` (`lrY-500`). `lrX`: verschuift met de plaatsensor-correctie (`lrPlateDetectionCorrectedX := lrPlateDetectionX - (0 - Bolt1.lrX)`) en, bij loader rechts, in de loader-positieberekening (`UserCodeToLoaderCommand`: `lrDistBoltLaser := Bolt1.lrX - stYBridge.lrPosX`). |
| `stPlateReference_Bolt2` | `ST_Point` | Referentie van de tweede bout ("Bolt2"). Enkel gelezen in `UserCodeToLoaderCommand` bij **loader links**: dan legt de loader de plaat tegen bout 2 (`lrDistBoltLaser := Bolt2.lrX`). Wordt door `Teach_XY` mee verschoven. |
| `stPhysicals` | `ST_MachineSettings_Physical` | Fysieke machinegrenzen. Zie sub-tabel. |
| `stYBridge` | `ST_MachineSettings_MechanicsYBridge` | Y-brug/laser. Zie sub-tabel. |
| `stRepositionCilinders` | `ST_MachineSettings_RepositionCilinders` | Herpositioneercilinders. Zie sub-tabel. |
| `stClamps` | `ST_MachineSettings_Clamps` | Klemmen. Zie sub-tabel. |
| `stHeightCalibrationPosition` | `ST_Point3D` (`lrX`,`lrY`,`lrZ`) | Positie waarnaar de machine rijdt voor de kalibratie van de hoogtesensor (usercode-stappen 305010 (XY) en 305020 (Z) in `FB_UserCode.ExecuteCode`). |
| `stNozzleCleaningPosition` | `ST_Point3D` | Positie waar het nozzle gereinigd wordt (XY in stap ~1696-1697, Z in stap ~1705 van `FB_UserCode.ExecuteCode`). |
| `iTimeWasteBelt` | INT, 20 | Looptijd in **seconden** van de afvalband: `FB_Transport` zet de band uit als `tWasteBelt` (PT = `iTimeWasteBelt*1000` ms) na de start afloopt. |

### stPhysicals (`ST_MachineSettings_Physical`)
| Veld | Betekenis / gebruik |
|---|---|
| `lrMinX`, `lrMaxX`, `lrMinY`, `lrMaxY` | Fysiek minimum/maximum van X en Y (mm). Enige gevonden gebruik in de PLC: `PRG_HandleIOT_Laser` berekent hiermee `stMachineInfo.lrMachineWidth := lrMaxX - lrMinX` en `lrMachineHeight := lrMaxY - lrMinY` voor IOT. Geen assenlimieten worden hier van afgeleid (die staan in `CONFIG[..].stMotion`). |
| `lrToolDiameter` | "Virtual tool diameter, used for safety detection" (declaratiecommentaar). **Nergens gelezen in de PLC-code** (gecontroleerd via zoeken over alle POU's); de PC kan het gebruiken (niet nagekeken). |

### stYBridge (`ST_MachineSettings_MechanicsYBridge`)
| Veld | Betekenis / gebruik |
|---|---|
| `lrPosX` | X-positie van de laser (t.o.v. de referentie). Gebruikt in `UserCodeToLoaderCommand` bij loader rechts: `lrDistBoltLaser := Bolt1.lrX - lrPosX`. |
| `lrOffsetN`, `lrOffsetP` | Linker/rechter offset van de Y-brug. **Nergens gelezen in de PLC-code**; PC-gebruik niet nagekeken. |

### stRepositionCilinders (`ST_MachineSettings_RepositionCilinders`)
| Veld | Betekenis / gebruik |
|---|---|
| `iNumber` | Aantal herpositioneercilinders (max. 5). Lus-grens in `Teach_XY`. |
| `alrPosition[1..5]` | `ST_Rectangle` per cilinder: coordinaten van het **midden** van de herpositioneercilinder (`lrX`, `lrY`, plus afmetingen van de rechthoek). Gelezen in `PRG_SetAllClamps`, `FB_UserCode` (`ExecuteCode`, `Transformation.Direct`) en verschoven door `Teach_XY`. |

### stClamps (`ST_MachineSettings_Clamps`)

Concept (uit de projectdocumentatie `PRG_ReadMe` en code): de machine heeft `iNrOfClamps` klemmen op een klemcilinder-/schuifsysteem. Er is één **vaste klem**; de anderen zijn verschuifbaar. Klempositie onder de klemcilinder = `lrClampXPosition - lrClampDistance`; de klemcilinder ligt links van X=0 (dus negatief). Positie van klem 2 onder de cilinder: `X = lrClampXPosition - lrClampDistance + G_stClampPositions.alrClampPosition[2]`. `G_stClampPositions` is de gemeten live-toestand, `stClamps` de configuratie.

| Veld | Default | Betekenis en gebruik |
|---|---|---|
| `iNrOfClamps` | - | Aantal klemmen. Bepaalt lussen voor crashobjecten (`PRG_Main.Safety_Action`), klemdetectie bij homing (`PRG_SercosTask_Homing`: gemeten aantal moet gelijk zijn, anders worden `G_stClampPositions` **niet** bijgewerkt), controle op aantal data in usercodes (`FB_UserCode.CheckCode/ExecuteCode`), `FC_CheckHitClamps`, `PRG_ManualSearchClamps`, IOT (`stMachineInfo.iNrOfClamps`). |
| `lrClampOuterWidth` | - | Breedte van de klem op de plaat (X-richting). Gebruikt voor crashobject-breedte (+`lrSafetyDistance`), `FC_CheckHitClamps`, teach van de klemcilinder, zoekbereik in `PRG_ManualSearchClamps`. |
| `lrClampInnerWidth` | - | Klembreedte ter hoogte van de klemdetectiesensor. Bij het homen van de klemmen (`PRG_SercosTask_Homing`, stap 500) wordt een gedetecteerd stuk als klem geteld als de gemeten breedte binnen `lrClampInnerWidth +/- 10` mm ligt. |
| `lrClampHeightOnPiece` | - | Hoogte (Y-richting) van de klem die op het werkstuk ligt. Gebruikt voor de klem-crashobjecten, `FC_CheckHitClamps`, en het minimum-Y voor omrijden van klemmen (`FB_UserCode.ExecuteCode`, ~regel 534). |
| `lrClampTotalHeight` | - | Totale klemhoogte "voor visualisatie" (declaratiecommentaar). In de PLC ook gebruikt: hoogte van het crashobject (`+lrSafetyDistance`), en in `FB_UserCode.ExecuteCode` (Z-hop over klemmen: `Z + lrClampTotalHeight + 5`). |
| `lrSensorXPosition` | - | X-positie van de klemdetectiesensor. Gebruikt in `PRG_SetAllClamps`, `PRG_ManualSearchClamps`; verschoven door `Teach_XY`. |
| `lrSensorYPosition` | - | Y-positie van dezelfde sensor. Enkel in `Teach_XY`. |
| `lrClampXPosition` | 450.1 | X-referentie van de klemcilinder (zie concept). Gebruikt in `PRG_SetAllClamps`, `PRG_SetSingleClamp` (als `i_lrClampXPosition`), `TeachClampCilinder`, `Teach_XY`. |
| `lrClampYPosition` | 5 | Y-referentie van de klemcilinder. Teach (`TeachClampCilinder`, `Teach_XY`). |
| `lrClampDistance` | 700 | Offset op de klemcilinderpositie (zie concept). Gebruikt in `PRG_SetAllClamps`, `PRG_SetSingleClamp`, `FC_CalcClampRepositionCilinderPos`. |
| `lrMinDistance` | 270 | Minimale afstand tussen de vaste klem en de eerste klem ernaast (de meest linkse "eerste" klem volgens `PRG_ReadMe`). Gebruikt in `PRG_SetAllClamps`, `FC_CalcClampRepositionCilinderPos`, virtuele klemposities bij homing (`PRG_SercosTask_Homing`, virtual mode). |
| `lrMaxDistance` | 845 | Maximale afstand tussen de vaste klem en de laatste (meest linkse) klem. Gebruikt in `PRG_SetAllClamps`, `PRG_SetSingleClamp`, `PRG_ManualSearchClamps` (zoekbereik), virtuele klemposities. |
| `lrStep` | 6 | Stapafstand van het klemverstelmechanisme (positie-rasterresolutie): klemposities worden op veelvouden hiervan gezet (`PRG_SetAllClamps`, `PRG_SetSingleClamp`, `FC_CalcClampRepositionCilinderPos`); `CheckChange` beschouwt een klem pas verplaatst bij een verschil > `lrStep/2`; `FB_UserCode.ExecuteCode` (usercode voor klempositie) beslist "klempositie gewijzigd" bij verschil > `lrStep`. |
| `lrVel_Move` | 100 | Snelheid van de X-as terwijl de klemcilinder **omhoog** is (dus tijdens verplaatsen van de machine bij klemherpositionering); `PRG_SetAllClamps` (X-verplaatsing) en `PRG_SetSingleClamp`. |
| `lrVel_Change` | 100 | Snelheid terwijl de klemcilinder **omlaag** is (tijdens het verstellen van een klem); `PRG_SetAllClamps`, `PRG_SetSingleClamp`. |
| `lrMinimumDistanceBetweenClamps` | 100 | Minimale afstand tussen twee klemmen. `PRG_SetAllClamps` markeert een combinatie als niet toegelaten (`xSetOk := FALSE`, diagnostic "CLAMPS: illegal combination") als twee klemmen dichter komen. |
| `lrAcc` | 800 | Versnelling voor klemverplaatsing. **Niet als `stClamps.lrAcc` teruggevonden** in de zoekresultaten (alleen als lokale/andere `lrAcc`-namen); gebruik door de PLC niet bevestigd. |
| `lrOffsetLeftEdgeForMeasuring` | 81 | "Distance middle clamp - left edge (for measuring lint)". Nergens gelezen in de PLC-code; PC-gebruik niet nagekeken. |
| `xDetectPlateSensorWhileLoading` | FALSE | Bij TRUE moet de plaatsensor in de klemmen een plaat zien tijdens het laden: klemmen kunnen niet dicht zonder detectie (`PRG_Main.Logic_active` ~215: `Gq_xClamps` blijft FALSE als `G_xPlateDetectionInClamps = FALSE`) en usercode 313190 toont "No plate detected in clamps. Please insert plate and close clamps". |
| `xDetectPlateSensorWhileMoving` | FALSE | Bij TRUE wordt tijdens de beweging gecontroleerd of de plaat aanwezig is; zo niet: `SAFETY: Plate loss triggered` en `StopAll` (`PRG_Main.Safety_Action` ~345). Ook een startvoorwaarde voor een cyclus: fout 226 "No plate detection in closed clamps!" (`FB_UserCode.ExecuteCode` ~785). |

## stJoystick (`ST_MachineSettings_Joystick`)

Bevat enkel de **kalibratie** van de analoge joystick; snelheden/versnellingen van de joystick zitten niet in deze struct (het runtime-type `ST_Settings_JoystickDirection` heeft er meer, o.a. `lrVel`, `lrAcc`, `lrDec`, `lrJerk`). De PLC kopieert kalibratie heen en weer met `FC_JoystickFromMachineSettings` (bij elke joystickcyclus in `PRG_All_Joysticks`) en `FC_JoystickCalibrationToMachineSettings` (schrijft na kalibratie in `Joystick_XYZ` terug in `stSettings.stJoystick`). Waarden in ruwe analoge eenheden (DINT).

| Veld | Betekenis |
|---|---|
| `stLeftRight`, `stDownUp`, `stRotation` | Kalibratie per joystickrichting (`ST_MachineSettings_JoystickDirection`). |
| `.diNeg` / `.diMiddle` / `.diPos` | Ruwe waarde bij volledige uitwijking negatief / rustpositie / volledige uitwijking positief. Snelheidsfactor = afstand tot `diMiddle` gedeeld door afstand `diNeg`-`diMiddle` (of `diPos`-`diMiddle`), begrensd tussen 0,05 en 1. Is `diNeg > diPos` dan wordt de richting omgedraaid. |
| `.diStandStillWindow` | Dode zone rond `diMiddle`: binnen deze zone is de snelheidsfactor 0. Tijdens een lopende beweging wordt `diGitter` als venster gebruikt. |
| `diGitter` | "Analog difference to send new speed command": een nieuwe snelheid wordt pas berekend als de analoge waarde minstens `diGitter` is veranderd t.o.v. de laatst gebruikte waarde (voorkomt eindeloos hersturen door ruis). |

Andere `stJoystick`-users: `Joystick_PushOffTable`, `_SortingTable`, `_PortalXZ`, `_Lower_ROT`, `_Upper_ROT`, `_XYZ`, `_Changer` (allemaal in `PRG_All_Joysticks`) - ze delen dus één kalibratie-set.

## stCycle (`ST_MachineSettings_Cycle`)

| Veld | Betekenis en gebruik |
|---|---|
| `lrDefaultVel` | Snelheid voor de "idle motion" (mode 1). `PRG_Main.Input_Action`: `PCConfig.Modes[1].Velocity`; ook de Y-snelheid voor het wegrijden in `PRG_ToolChange` (`MAX(20, lrDefaultVel * override/100)`). |
| `lrDefaultAcc` | Versnelling (en deceleratie) voor mode 1: `PCConfig.Modes[1].Acceleration/Deceleration`; `PRG_ToolChange`. |
| `lrMaxCycleVel`, `lrMaxCycleAcc` | Volgens declaratiecommentaar snelheid/versnelling voor de "cutting motion (mode 2)". **Nergens gelezen in de PLC-code** (alleen in de declaratie gevonden); de PC kan ze gebruiken (niet nagekeken). |
| `lrMaxAccelerationResultant` | Maximale resulterende versnelling van de contour. `FB_UserCode.ExecuteCode` (~297) zet `PRG_GCodeMotion.i_stMotion.lrMaxAccelerationResultant` erop bij het starten van de gcode-cyclus (voor mode 3 "contouring/wheel" wordt 0 gezet). Vroeger in `PRG_CNC` gezet (nu uitgecommentarieerd). |
| `astMoveZ[1..3]` | `ST_MachineSettings_Cycle_MoveZ` (`lrMaxDistXY`, `lrMinHeight`): Z-opheffing tussen twee sneden. In `FB_UserCode.ExecuteCode` (~367): voor i=1..3, als `lrMaxDistXY > 1` en `lrMinHeight > 0,1` en de XY-afstand tot het volgende startpunt `<= lrMaxDistXY` is, dan gaat Z naar `huidige Z + lrMinHeight` en stopt de lus (dus de eerste passende regel wint: ordenen van kleine naar grote afstand). Is een klemmen-botsing gevonden (`FC_CheckHitClamps`), dan wordt ipv daarvan `lrClampTotalHeight + 5` gebruikt. |
| `lrHTCFreeze_Margin_Off` | "Afstand voor het verlaten van de plaat, voor het uitschakelen van hoogteregeling Z-as" (`PRG_HeightSensingUnit.i_stCommand.xAutoRegulationZ`). **Nergens gelezen in de PLC-code**. |
| `lrHTCFreeze_Margin_On` | "Afstand na het op de plaat komen, voor het inschakelen van hoogteregeling Z-as". **Nergens gelezen in de PLC-code**. |
| `iDelay_HTCFreeze_Off`, `iDelay_HTCFreeze_On` | Tijd voor het (de)activeren van de hoogteregeling (~50 ms). **Nergens gelezen in de PLC-code**. |
| `lrPlateOffset` | "Offset waarmee de plaat groter gemaakt wordt, om te detecteren of een lijn ernaast gaat". **Nergens gelezen in de PLC-code**. |
| `lrPlateSensorPosX` | X-positie van de plaatsensor (`Gi_xZeroBoltsSensor`, plaatrand-sensor). Gebruikt in usercode-stap 313290: `lrPlateCorrectionX := -(lrPlateSensorPosX - lrPlateDetectionCorrectedX)` = correctie van de plaatpositie t.o.v. verwachte positie. |
| `xUsePlateSensor` | Als FALSE wordt de plaatrandmeting (stappen 313260-313300) overgeslagen (`FB_UserCode.ExecuteCode` ~2736); dan geen X-correctie. Als TRUE beweegt X traag over de sensor en meet de randpositie. |

## stBackLash (`ST_MachineSettings_BackLash`)

Twee identieke sets `X` en `Y` (`ST_MachineSettings_BackLash_Axis`): `lrCompensation` (LREAL, mm), `rVelocity` (REAL), `rAcceleration` (REAL). Toegepast op de drives via de "Y-offset"-functie van de servo (`YOffsetRef...`):

- `PRG_SercosTask` roept `CheckBackLash` aan voor `DRV_MachineX` (met `stBackLash.X`) en voor `DRV_MachineY` en `DRV_MachineY2` (met `stBackLash.Y`, dezelfde set voor beide Y-drives).
- Logica: als `|lrCompensation| > 0,001`: bij drive-referentiesnelheid > 5 wordt de compensatie 0, bij een snelheid < -5 wordt ze `lrCompensation` (dus alleen bij beweging in negatieve richting). De offset wordt via `YOffsetRefPosition` ingesteld, met `rVelocity` en `rAcceleration` (ook als deceleratie).
- `PRG_FileHandling` schrijft `rVelocity`/`rAcceleration` ook rechtstreeks in `YOffsetRefVelocity/Acceleration/Deceleration` van `DRV_MachineX` en `DRV_MachineY` (~regels 250-258).
- `lrCompensation = 0` schakelt de compensatie uit.

## stSafety (`ST_MachineSettings_Safety`)

| Veld | Betekenis en gebruik |
|---|---|
| `lrSafetyDistance` | Veiligheidsmarge (mm) rondom botsingsobjecten. Wordt opgeteld bij de breedte/hoogte van elk crashobject (klemmen, ponskop, borstels; `PRG_Main.Safety_Action`), bij het minimum-Y voor omrijden van klemmen (`FB_UserCode.ExecuteCode`) en gebruikt in `FC_CheckIfObjectsCrash`. |
| `lrMaxRunoutVelocity` | Maximale snelheid waarmee weggereden mag worden uit een botsing. `PRG_Main.Safety_Action` (~285): `xMovingFast` = snelheid van X, Y of LaserY groter dan deze waarde; bij actieve crashdetectie (`G_fbCrashDetection.q_xCrashActive`) en `xMovingFast` volgt een stop (EMCY-stop bij `q_xEMCYStop` of actieve GCodeMotion, anders `StopAll`). Beperkt ook de joystick-snelheid (`Joystick_XYZ`: `lrVel := MIN(lrVel, lrMaxRunoutVelocity)` voor LeftRight en DownUp). |

## stOptions (`ST_MachineSettings_Options`)

Belangrijk: wijziging van `stOptions` (als geheel vergeleken met `stOptions_Fiber` in `PRG_FileHandling`) triggert een **herconfiguratie van de hardware** (`G_xWriteConfiguration`, Sercos-reset). Dat geldt ook voor `G_stMachineCombi.stSettings.stOptions`.

| Veld | Type | Betekenis en gebruik |
|---|---|---|
| `xExtraIOModule` | BOOL | Extra IO-module aanwezig. `PRG_Main.Start_Action`: `G_xExtraIOModule := xExtraIOModule`. |
| `xDoorWithServos` | BOOL | Bedoeld: deur met servo's. **Niet als voorwaarde gelezen in de PLC-code** (alleen in de declaratie gevonden); `PRG_DoorWithServos` leest wel `lrDoorVelocity`/`lrDoorAcceleration`. |
| `lrDoorVelocity` | LREAL | Snelheid van de servodeur (`PRG_DoorWithServos`, `CMD[i].SetVelocity`). |
| `lrDoorAcceleration` | LREAL | Versnelling en deceleratie van de servodeur (`SetAcceleration` en `SetDeceleration`). |
| `xPortalLoader` | BOOL | PortalLoader aanwezig. Grootste schakelaar: `PRG_Main` (Start/Safety/Output/Motion/Proc), `PRG_Homing` (`xHomePortalLoader := i_xHomePortalLoader AND xPortalLoader`), `PRG_TeachMode`, `PRG_PC_Commands`, `HWCopy_Inputs/Outputs`, `PRG_COMM` (`i_xPortalLoader`), `PRG_FileHandling` (portal-drives `WorkingMode`), `PRG_DoorLeft` (deur met 2 sensoren), `PRG_LoadSaveInits` (bestandsnaam), `PRG_Communication`. Bij FALSE zijn de portaalassen uitgeschakeld (`diRealPortal := 0`). |
| `xLaserActive` | BOOL | Lasersubsysteem actief: geeft `i_xEnable` aan de laser-blokken (`PRG_ChillerControl` e.a. in `PRG_Main.Logic_active`) en is voorwaarde in `PRG_PC_Commands` (handbediening van gas, hoogtesensor, generator, laserkop). |
| `xPunchingActive` | BOOL | Ponsfunctie actief. **Nergens gelezen in de PLC-code** (alleen in de declaratie gevonden). |
| `etLoaderConfig` | `ET_LoaderConfiguration` (BYTE): `loader_right_side = 0`, `loader_left_side = 1` | Aan welke kant van de machine de loader staat. Bepaalt: bestandsnaam-suffix van de asinstellingen (`AxisSettings_Left`/`_Right`, `PRG_LoadSaveInits`, enkel als `xPortalLoader`), homing-richting van PortalX (`PRG_Homing_PortalX`), `FC_PortalXAway`/`FC_PortalXAtMachine`, welke deur (`PRG_DoorLeft` of `PRG_DoorRight`) moet dicht zijn (`FB_UserCode`), welke bout (Bolt1 of Bolt2) de aanslag is (`UserCodeToLoaderCommand`), joystickrichting en limieten (`Joystick_XYZ`, `Limits_PortalXZ`), skeleton-uitleg (`Skeleton_from_table_to_push_off_5000`), en herladen van de loader-settings (`PRG_LoadSaveMachineSettingsLoader`). Bij wijziging worden Init-bestanden herladen (`PRG_LoadSaveInits` detecteert de wijziging). |
| `xScissorTable` | BOOL | Schaartafel aanwezig (`PRG_Main.Motion_Action`, `PRG_ScissorTable`, `HWCopy_Outputs/Inputs`). |
| `xMoveablePlatesTable` | BOOL | Verplaatsbare platentafel. **Nergens gelezen in de PLC-code** (alleen in de declaratie gevonden). |

## stTimings (`ST_MachineSettings_Time`)

| Veld | Type / default | Betekenis en gebruik |
|---|---|---|
| `uiTime_Repositioning_CilindersDown_ms` | UINT, 1000 | Wachttijd (ms) nadat de herpositioneercilinders omlaag zijn, voor er verder gegaan wordt. Timer `tReposition.PT` in `FB_UserCode.ExecuteCode` en `PRG_ToolChange`. Wordt op 1000 gezet als 0. |
| `uiTime_Repositioning_ClampsOpen_ms` | UINT, 2000 | Wachttijd (ms) voor het openen/sluiten van de klemmen (timer `tClamps.PT`, zelfde POU's). Wordt op 2000 gezet als 0. |

## Valkuilen
- Een veld dat in de PLC "nergens gelezen" wordt, kan door het PC-programma (C#) gebruikt worden; het PC-programma is voor deze skill niet doorzocht. Controleer eerst de PC-kant voor je zo'n veld weghaalt.
- De bewaarde waarde is de waarde in `Machine.DAT`; de declaratie-default geldt niet zodra dat bestand geladen is.
- `stPlateReference_Bolt1/2`, `stClamps.lrClampXPosition/lrClampYPosition/lrSensorX/YPosition`, `stRepositionCilinders.alrPosition` bewegen samen mee met "nulpunt leren" (`Teach_XY`).
- Loader links: aanslag is Bolt2; loader rechts: Bolt1 minus `stYBridge.lrPosX`. De formule voor de laser-X-richting blijft in beide gevallen gelijk.
- `astMoveZ` wordt in volgorde geëvalueerd; zet de kleinste `lrMaxDistXY` eerst, anders wint een grotere regel.

## Bronnen / geanalyseerd
Project `CombiLaser4020_ME2.2.2_V2.23.0.4` (MCP poort 52302), PLC offline geanalyseerd op 2026-09-30. Declaraties: `ST_MachineSettings`, `ST_MachineSettings_Mechanics`, `_Physical`, `_MechanicsYBridge`, `_RepositionCilinders`, `_Clamps`, `_Joystick`, `_JoystickDirection`, `_Cycle`, `_Cycle_MoveZ`, `_BackLash`, `_BackLash_Axis`, `_Safety`, `_Options`, `_Time`, `ET_LoaderConfiguration`, `FILES`. Gebruik (zoeken in alle POU-implementaties op `G_stMachine.stSettings` en op aliassen): `PRG_Main` (Input/Start/Safety/Logic_active/Output/Motion_Action), `FB_UserCode` (`ExecuteCode`, `CheckCode`, `UserCodeToLoaderCommand`, `GetPositionBetweenGrippers`), `PRG_SetAllClamps`, `PRG_SetSingleClamp`, `FC_CalcClampRepositionCilinderPos`, `PRG_SercosTask_Homing`, `PRG_ManualSearchClamps`, `PRG_TeachMode` (`Teach_XY`, `TeachClampCilinder`), `PRG_All_Joysticks`, `FB_Joystick`, `FB_JoystickDirection`, `FC_JoystickFromMachineSettings`, `FC_JoystickCalibrationToMachineSettings`, `PRG_SercosTask.CheckBackLash`, `PRG_FileHandling` (+`Init`), `PRG_LoadSaveMachineSettings`, `PRG_LoadSaveInits`, `PRG_Communication`, `PRG_HandleIOT_Laser`, `PRG_WriteSystemInfo`, `FB_Transport`, `FC_CheckHitClamps`, `PRG_DoorWithServos`, `PRG_DoorLeft`, `PRG_ToolChange`, `PRG_Homing`, `PRG_PC_Commands`.

Niet nagekeken: de PC-kant (C#), de inhoud van `recipe_MachineSettings`, de werkelijke waarden op de machine, `FC_CheckIfObjectsCrash` in detail, `lrAcc` van `stClamps` (gebruik niet bevestigd).
