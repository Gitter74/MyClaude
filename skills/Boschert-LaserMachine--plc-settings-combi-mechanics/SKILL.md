---
name: Boschert-LaserMachine--plc-settings-combi-mechanics
description: Instellingen van het PLC-programma (CombiLaser4020, poort 52302) - de drie settings-globals G_stMachine / G_stMachineCombi / G_stMachineLoader (.stSettings), hun load/save (PRG_LoadSaveMachineSettings*, recipe-bestanden, dwCheckWord 123456) en de velden van G_stMachineCombi.stSettings.stMechanics (ToolPost, X, Laser/brushes, Punch, StudWelding, lrDist_Y1_Y2), .stHoming (X, Y, Y_Stamp, Y_Die, Y_Laser, Z, RotLow_C, RotUp_D, Changer*, Brush_H), .stScraper, .stToolChange (Revo, changer, stripper), xPunchScratchFree, xSpray. Per veld wat het doet en welke POU het gebruikt.
when_to_use: Gebruik wanneer je moet weten wat een Combi-instelling doet of waar ze gebruikt wordt - lrPosX/lrPosY van laser of stempel, lrPositionAfterHoming, lrSetPosAfterHoming, diMotorPositionAtHomingSensor, rVelocityFast, lrScraperPosition, lrMinimumYForToolChange, lrRefPosRevo, iNrOfToolsInToolpost - of in welk bestand de settings bewaard worden of waarom "Combi4020.DAT" niet laadt.
---

# PLC-instellingen CombiLaser: settings-globals + Mechanics / Homing / Scraper / ToolChange

Alle machine-instellingen zitten in drie globals van `GVL_Program_Variables` (Application). Elk heeft een
`stSettings`-struct die bij opstart uit een recipe-bestand geladen wordt en automatisch weggeschreven wordt
zodra iets wijzigt. Deze skill beschrijft de globals zelf en de Combi-velden **stMechanics, stHoming, stScraper,
stToolChange, xPunchScratchFree, xSpray, dwCheckWord**. Niet in deze skill: `stStudWelding`
(`ST_StudWeldingSettings`, zie skill `Boschert-LaserMachine--plc-settings-laser`), `stMeasure`, `stPositions`,
`stTools`, `stOptions`, `stTimings` van Combi (andere skills), en de velden van `G_stMachine` / `G_stMachineLoader`
(zie hun eigen skills).

De veldtabellen staan in [`velden.md`](velden.md): **lees dat bestand zodra je een concreet veld moet uitleggen.**

## De drie settings-globals

| Global | Type | Bevat `stSettings` van type | Load/save-POU | Bestandsnaam (zonder `.DAT`) |
|---|---|---|---|---|
| `G_stMachine` | `ST_MACHINE` (BOS_Common) | `ST_MachineSettings` | `PRG_LoadSaveMachineSettings` | `FILES.sMachineSettings` = `Machine` |
| `G_stMachineCombi` | `ST_Machine_CL` (Application) | `ST_MachineSettings_CL` | `PRG_LoadSaveMachineSettingsCombi` | `FILES.s4020MachineSettings` = `Combi4020` |
| `G_stMachineLoader` | `ST_Machine_PL` (PortalLoader) | `ST_MachineSettings_PL` | `PRG_LoadSaveMachineSettingsLoader` | `FILES.sLoaderMachineSettings` = `Loader` + `_Left` of `_Right` |

- Alle drie staan in `GVL_Program_Variables`. Naast `stSettings` bevat elke struct ook `stStatus`, `stCommand`,
  teach-/andere blokken en `uiStartCheck := 12345` / `uiEndCheck := 54321`. Die twee sentinels staan er volgens de
  declaratiecommentaar om in het PC-programma de start en de grootte van de data te controleren: de struct wordt
  dus rechtstreeks met het PC-programma gedeeld. Wie de instellingen in de HMI bewerkt (PC-kant) is niet in het PLC-project
  na te lezen; zie voor de PC-kant skill `Personal-Boschert-LaserMachine--settings-files`.
- Map: `FILES.sSettingsDirectory`. `PRG_FileHandling.Init` zet ze op `Settings_CL` (machinetype `CombiLaser`) of
  `Settings_4020` (machinetype `Combi4020`); standaardwaarde is `Settings` (FiberLaser). Het machinetype is
  `G_etMachineType` (`ET_MachineType`: Unknown, FiberLaser, CombiLaser, Combi4020), in de declaratie standaard
  `Combi4020`. **Let op:** ook voor machinetype `CombiLaser` gebruikt `PRG_LoadSaveMachineSettingsCombi` de bestandsnaam
  `FILES.s4020MachineSettings` (`Combi4020`); de constante `FILES.sCombiMachineSettings` (`CombiLaser`) wordt door deze POU niet gebruikt.
- Opslag met `FB_RecipeManager`; de recipe-definitie is hoofdlettergevoelig: `recipe_MachineSettings`,
  `recipe_MachineSettingsCombi`, `recipe_MachineSettingsLoader`.
- Bestandsnaam Loader: `_Left` als `G_stMachine.stSettings.stOptions.etLoaderConfig = ET_LoaderConfiguration.loader_left_side`,
  anders `_Right`. Wisselt de config, dan wordt de recipe-naam opnieuw ingesteld (elke kant heeft eigen settings).

### Laad/bewaar-mechanisme (voor alle drie identiek)
1. `PRG_FileHandling.Init` (na 3 s opstartvertraging) zet `i_xLoadData`: `PRG_LoadSaveMachineSettings` altijd;
   `...Combi` = `FC_IsCombi()`; `...Loader` altijd. `PRG_FileHandling` roept ze na elkaar op en laat er telkens maar één tegelijk
   bezig zijn (`xBusy`).
2. **`dwCheckWord`** (DWORD, in elke `stSettings`): bij opslaan wordt het op **123456** gezet. Na laden is `q_xDataOk = (dwCheckWord = 123456)`.
   Is het bestand er niet of past het niet op de struct, dan is het check-woord niet 123456 en blijft `q_xDataOk = FALSE`
   (de auto-save is dan uitgeschakeld). Het is geen echte instelling.
3. **Auto-save**: als `q_xDataOk` en check-woord juist zijn, vergelijkt een timer (`tCheckData`) elke periode `stSettings` met
   een kopie (`stPrevMachineSettings`, `FC_MemoryCmp`). Verschil en niet aan het laden -> `xAutoSaveData` -> opslaan. Elke wijziging
   in de PLC (bv. teach-correcties) of door het PC-programma wordt dus vanzelf bewaard. `PRG_LoadSaveMachineSettings` (G_stMachine)
   zet daarbij ook `G_stMachine.stStatus.xUpdateVisu`.
4. Vermoedelijk (afgeleid uit de check-woord-logica, niet getest): wijzig je de structuur (veld erbij of weg), dan past het oude bestand niet meer
   en blijft `q_xDataOk` FALSE tot opnieuw bewaard wordt.

## Overzicht `G_stMachineCombi.stSettings` (type `ST_MachineSettings_CL`)

| Veld | Type | In deze skill |
|---|---|---|
| `stMechanics` | `ST_MachineSettings_Mechanics_CL` | ja |
| `stHoming` | `ST_MachineSettings_Homing_CL` | ja |
| `stScraper` | `ST_MachineSettings_Scraper_CL` | ja |
| `stStudWelding` | `ST_StudWeldingSettings` | nee -> skill `Boschert-LaserMachine--plc-settings-laser` |
| `stToolChange` | `ST_MachineSettings_ToolChange_CL` | ja |
| `stMeasure` | `ST_MachineSettings_MeasureSystem_CL` | nee (andere skill) |
| `stPositions` | `ST_MachineSettings_Positions_CL` | nee (andere skill) |
| `stTools` | `ST_MachineSettings_Tools_CL` | nee (andere skill) |
| `stOptions` | `ST_MachineSettings_Options_CL` | nee (andere skill) |
| `stTimings` | `ST_MachineSettings_Time_CL` | nee (andere skill) |
| `xPunchScratchFree` | BOOL | ja |
| `xSpray` | BOOL | ja |
| `dwCheckWord` | DWORD | ja (zie boven) |

## Kernpunten (details in `velden.md`)

- **Coördinaten**: `stMechanics.stPunch` en `.stLaser` leggen de X/Y-positie van de stempelkop resp. laserkop vast (ten opzichte van
  het nulpunt van de machine-assen X/Y); ze voeden de crash-detectie (objecten "Punch head" / "Laser head"), de klemmenkeuze
  (`GetPositionBetweenGrippers`) en de minimum-Y-berekening om rond klemmen te rijden. De teach-mode (`Teach_XY`) verschuift `stLaser.lrPosX/Y` mee
  als de gebruiker een nulpuntcorrectie met "toepassen op alles" doet.
- **Homing per as**: elk `stHoming.<as>` is een `ST_MachineSettingsAxisHoming_CL` (Y een aparte `...HomingY_CL`). `lrSetPosAfterHoming` = de positie die
  de as *krijgt* op het referentiepunt (nulpuntverschuiving); `lrPositionAfterHoming` = de positie waar de as *na* de homing naartoe rijdt (en die
  `PRG_Main.Input_Action` als `CONFIG[as].stHoming.lrHomePosition` en `G_apPCConfigInit[as]^.rZero` overneemt). `rVelocityFast/Slow`,
  `rAcceleration`, `rDeceleration` sturen de homingbeweging.
- **Y-as is bijzonder**: `stHoming.Y` (`...HomingY_CL`) is de bron; `PRG_Homing` schrijft **elke cyclus** de afgeleide waarden in `Y_Stamp` en `Y_Die`
  (zie `velden.md`). Wijzig dus `Y_Stamp.lrSetPosAfterHoming` / `.lrPositionAfterHoming` / `Y_Die....` niet: ze worden overschreven.
- **Ongebruikte velden** (gecontroleerd in Application, BOS_Common, PortalLoader): `stMechanics.iDummy`, `stMechanics.lrDist_Y1_Y2`, `stMechanics.stStudWelding.*`,
  `stMechanics.stPunch.lrToolPostWidth/lrToolPostHeight`, `stMechanics.stX.*` (enkel in uitgecommentarieerde code),
  `stHoming.ChangerXY_E`, `.ChangerZ_F`, `.Brush_H`, `stHoming.Y.rVelocity*/rAcceleration/rDeceleration`, `stToolChange.lrPos_ChangerVertical`,
  `lrOffset_MoveInDie_Slow_*`, `lrVel_HomeToolpost_Z`, `stScraper.lrMaxVelocity/lrMaxAcceleration` (enkel in niet-aangeroepen `PRG_PositionStripper_old`). Ze kunnen wel door het PC-programma gelezen/getoond worden (niet nagekeken).

## Valkuilen

- Bestandsnaam voor Combi is `Combi4020` óók bij `G_etMachineType = CombiLaser` (zie boven). De map verschilt wel.
- `stHoming` bevat velden voor twee machinevarianten (commentaar in de declaratie: "Combi", "4020" of "Combi & 4020"): `Y` = Combi (één Y-as met offset), `Y_Stamp/Y_Die/Y_Laser` = 4020.
  In de huidige PLC worden `Y_Stamp` en `Y_Die` toch altijd uit `Y` afgeleid.
- `lrSetPosAfterHoming` is niet hetzelfde als `lrPositionAfterHoming` (zie hierboven). Teach-correcties verschuiven beide gelijk voor X; voor rotaties en Changer-rot enkel `lrSetPosAfterHoming`.
- Wijzig je een waarde in de PLC, dan wordt ze meteen weggeschreven (auto-save) - er is geen "annuleer".
- Online waarden zijn niet uitgelezen (project was niet ingelogd op moment van schrijven); standaardwaarden in `velden.md` zijn die uit de declaratie.

## Waar zoeken bij een vraag
| Vraag | Waar |
|---|---|
| Wat doet veld X van stMechanics/stHoming/stScraper/stToolChange? | `velden.md`, sectie van die struct |
| Waarom laadt/bewaart de machine mijn settings niet? | boven: check-woord, bestandsnaam, `Settings_4020`-map |
| Hoe verplaats ik de nulpunten van X, Z, rotaties? | `velden.md` -> stHoming + teach-methodes `Teach_XY`, `Teach_ROT`, `Teach_Changer` |
| Welke instelling stuurt de crash-detectie (positie stempel/laserkop)? | `velden.md` -> stMechanics.stPunch / stLaser |

## Geanalyseerd
Project `CombiLaser4020_ME2.2.2_V2.23.0.4` (poort 52302, offline gelezen, 30-09-2026). Declaraties:
`GVL_Program_Variables`, `ST_MachineSettings_CL`, `ST_MachineSettings_Mechanics_CL`, `..._MechanicsX_CL`, `..._MechanicsLaser_CL`, `..._MechanicsPunch_CL`,
`..._MechanicsStudWelding_CL`, `ST_MachineSettings_Homing_CL`, `ST_MachineSettingsAxisHoming_CL`, `ST_MachineSettingsAxisHomingY_CL`,
`ST_MachineSettings_Scraper_CL`, `ST_MachineSettings_ToolChange_CL`, `ST_Machine_CL`, `ST_Machine`, `ST_Machine_PL`, `FILES`, `ET_MachineType`.
Gebruik (volledige tekstdoorzoeking van Application/BOS_Common/PortalLoader): `PRG_LoadSaveMachineSettings(Combi/Loader)`, `PRG_FileHandling(+Init)`,
`FB_UserCode` (`ExecuteCode`, `ExecuteCode_Spray`, `GetPositionBetweenGrippers`, `SetDieHigh`), `PRG_Main` (`Safety_Action`, `Motion_Action`, `Input_Action`, `Start_Action`),
`PRG_Homing`, `PRG_HomingCombi_*`, `FB_HomeOnSensorAndMotorEncoder`, `PRG_TeachMode` (`Teach_XY/ROT/Changer`), `PRG_ToolChange`, `PRG_ToolChange_Revo`, `PRG_OpenCloseStamp`, `PRG_PositionStripper_old`.
