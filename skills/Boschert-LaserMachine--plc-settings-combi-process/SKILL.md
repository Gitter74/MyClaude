---
name: Boschert-LaserMachine--plc-settings-combi-process
description: Referentie van de Combi-instellingen G_stMachineCombi.stSettings.stMeasure, .stPositions, .stTools, .stOptions en .stTimings (ST_MachineSettings_Measure/Positions/Tools/Options/Time_CL) in het CODESYS-project CombiLaser4020 - per veld type, eenheid, default, wat het doet en welke POU het leest (stempel/strippers/die-posities, lrStampPositionHigh, lrMaxPositionStripper, lrMaxPositionDie, spray-opties iNrOfPunches/iDuration, xActiveDie, xStudWelding, hydrauliek-timeouts uiHydraulics_TimeOut_s, uiTimeOut_Inactivity, plaatmeetsysteem). Gebruik bij vragen over deze instellingen, "waar wordt lrX gebruikt", "wat doet setting Y", of bij het debuggen van stempel-, stripper-, die-, spray- of hydrauliekgedrag.
---

# Combi-instellingen: meetsysteem, posities, tools, opties, timings

`G_stMachineCombi.stSettings` (type `ST_MachineSettings_CL`, GVL `GVL_Program_Variables`) bevat de instellingen die enkel voor de Combi-machine (ponsen + laser, 4020) gelden. Deze skill beschrijft vijf substructuren; de overige (`stMechanics`, `stHoming`, `stScraper`, `stStudWelding`, `stToolChange`, `xPunchScratchFree`, `xSpray`) staan in `Boschert-LaserMachine--plc-settings-combi-mechanics` (zusterskill, niet hier herhaald).

## Hoe de instellingen leven

- **Bewaren/laden**: `PRG_LoadSaveMachineSettingsCombi` (recipe `recipe_MachineSettingsCombi`, bestand `FILES.s4020MachineSettings`) laadt/bewaart de hele struct; auto-save bij wijziging (via `FC_MemoryCmp`). `PRG_FileHandling` vergelijkt daarnaast `stOptions` apart met een kopie (`stOptions_Combi`) om te weten of opties veranderd zijn (bepaalt o.a. een herstart-/wijzigingscheck; verdere betekenis niet uitgezocht).
- **Wie schrijft de waarden**: de operator/service via het PC-programma (BoschertCNC, HMI) – de C#-broncode was bij het opstellen niet beschikbaar en is dus **niet nagekeken**. In de PLC zelf schrijven enkel `PRG_Main;Input_Action` (defaults en nulstelling) en `PRG_TeachMode;CombiLaser;Teach_XY` (stMeasure.rPosX/Y) naar deze structs.
- **Live waarden**: niet gelezen (applicatie was niet ingelogd, `ReadVariables` gaf "Application not logged in"). Genoemde defaults zijn de declaratie-initwaarden; de werkelijke machinewaarden komen uit het bestand.
- Alle zoekresultaten hieronder komen uit een doorzoeking van alle POU's/acties/methodes van het project (poort 52302, versie V2.23.0.4). "Nergens gelezen" = geen enkele PLC-regel verwijst naar het veld (buiten de declaratie). Zo'n veld kan wel door het PC-programma gebruikt worden – **niet bevestigd**.

Eenheid: alle `lr…` positie/afstandsvelden zijn mm (afgeleid uit gebruik als asposities/afstanden; niet expliciet in de declaratie vermeld).

---

## `stMeasure` (`ST_MachineSettings_MeasureSystem_CL`) – plaatmeetsysteem

Positie en kalibratie van het meetsysteem voor plaatmeting/-dikte. Declaraties hebben geen commentaar.

| Veld | Type | Default | Betekenis / gebruik |
|---|---|---|---|
| `rPosX` | REAL | 0 | X-positie van het meetsysteem in machinecoördinaten. **Wordt in de PLC enkel aangepast** door `Teach_XY`: bij een X-nulpuntcorrectie met `xApplyCorrection_ToAll` wordt `rPosX := rPosX - lrNulPos` (mee verschoven met alle andere X-referenties zoals `stMechanics.stLaser.lrPosX`, klemmen en bouten). Verder door de PLC nergens gelezen. |
| `rPosY` | REAL | 0 | Idem voor Y: `Teach_XY` doet `rPosY := rPosY - lrNulPos` bij Y-correctie met `xApplyCorrection_ToAll`. |
| `stValues` | `ST_MachineSettings_AnalogMeasurement` | 0 | Schalingstabel voor een analoog meetsignaal: `alrAnalogValue[1..12]` (REAL, ruwe analoge waarden) en `alrValue[1..12]` (REAL, bijbehorende echte waarden) – tot 12 kalibratiepunten. In de PLC nergens gelezen voor `stMeasure` (gecontroleerd). Hetzelfde type wordt bij de loader gebruikt voor de plaatdikte-sensor (`stPlateThickness`, zie loader-skill). Hoe het PC-programma dit gebruikt: niet bevestigd. |
| `rMaxDeviation` | REAL | 0 | Maximaal toegelaten afwijking van de meting. Nergens gelezen in de PLC (gecontroleerd); gebruik niet bevestigd. |

Valkuil: door de correctie in `Teach_XY` verschuift `rPosX/rPosY` alleen mee als de teach-correctie "toepassen op alles" (`xApplyCorrection_ToAll`) aan staat, en enkel na een homing (`xHomingExecutedX/Y`; anders foutmelding "Correction is only possible after homing").

---

## `stPositions` (`ST_MachineSettings_Positions_CL`) – stempel-, stripper-, die- en plaatposities

### Stempel (asgroep `PRG_PositionStamp`, Voith-hydrauliek)

| Veld | Type/default | Betekenis | Gebruikt door |
|---|---|---|---|
| `lrStampPositionHigh` | LREAL, 6.0 | Bovenste/gesloten stempelpositie = "Voith positie 1" (rustpositie waarin de machine mag verplaatsen). Het meest gebruikte veld. | Veiligheidsvoorwaarde "punch up" in `PRG_Main;Safety_Action` (stempel < High+2), `EnableAllWithoutCam_Laser` (mag pas laser/assen vrijgeven als stempel < High+0.1), `Logic_active` (High+0.1), `PRG_Homing` (stempel homen en terug naar High; niet-gehomed of > High+0.2 → naar High), `PRG_PositionStamp` (default `stConfig.lrPos2` als `i_lrPosition` ≤ 0.1; `q_xSafeToRotate` zodra positie > High-0.2), `PRG_ToolChange` en `PRG_ToolChange_Revo` (stempel eerst naar High voor wissel), `FB_UserCode` (`Execute_Procs`, `ExecuteCode`: stempel terug naar High na punch/rondom G-codes), `PRG_All_Joysticks` (draadsnijgereedschap: geen XYZ-beweging toegelaten als stempel > High+0.1), `PRG_TeachMode` (`SwitchIO`, `Teach_Stamp`: `lrPos5`), `PRG_PC_Commands` (stempelcommando's beweegt naar High; check < High+0.2). |
| `lrStampPositionLow` | LREAL, 0 | Maximale onderste stempelpositie. | Nergens gelezen (gecontroleerd). |
| `lrStampPositionZero` | LREAL, 0 | Stempelpositie op de die (= plaatdikte 0). | Nergens gelezen (gecontroleerd). |
| `lrStampPositionZero_ToolLength` | LREAL, 0 | Gereedschapslengte waarmee `lrStampPositionZero` bepaald werd. | Nergens gelezen (gecontroleerd). |
| `lrStampOffsetAbovePlate` | LREAL, 0 | Offset boven de plaat voor het ponsen. | Nergens gelezen (gecontroleerd). |
| `lrPushDistanceThreadCutting` | LREAL, 0 | Extra afstand die een draadsnijgereedschap op de plaat moet duwen vóór het draadsnijden start. | Nergens gelezen (gecontroleerd). |

Reden om `lrStampPositionHigh` niet te laag/hoog te zetten: veel veiligheids- en vrijgavevoorwaarden vergelijken de actuele stempelpositie met `High + kleine marge (0.1 … 2)`; een verkeerde waarde blokkeert bewegingen of homing.

### Stripper (`PRG_PositionStripper`)

| Veld | Type/default | Betekenis | Gebruikt door |
|---|---|---|---|
| `lrMaxPositionStripper` | LREAL, 25 | Maximale (open) stripperpositie. | `PRG_PositionStripper` (bovengrens voor `i_lrPosition`: > Max+0.05 wordt geweigerd; homing-setpoint `Max + lrHomingOffset`; virtuele positie = Max-DistForMoving; clamp van `lrLastPosition`; `q_lrSafePosition = Max - DistForMoving`), `PRG_OpenCloseStamp` (open/dicht-logica: stripper naar Max; `q_xIsOpen` als stripper > Max-0.5), `PRG_TeachMode` (`Teach_ToolChange`, `SwitchIO`: stripper naar Max). |
| `lrDistForMovingStripper` | LREAL, 5 | Afstand onder de maximumpositie waarbij de stempel mag bewegen. Bepaalt `q_lrSafePosition = Max - Dist`. **Moet ≥ 3 zijn**: bij < 3 gooit `PRG_PositionStripper` fout `Illegal_distance_for_moving_stamp` ("Illegal distance for moving stamp"). | `PRG_PositionStripper` |

### Die (`PRG_PositionDie`, actieve die)

| Veld | Type/default | Betekenis | Gebruikt door |
|---|---|---|---|
| `lrMaxPositionDie` | LREAL, 25 | Maximale slag van de hydraulische die = positie waar de die na homing staat. | `PRG_PositionDie` (weigert `i_lrPosition` > Max+0.05; homing controleert `|positie − Max| < 0.2`, anders fout `Homing_failed` met tekst "position {1} <> settings MaxPositionDie {2}"; virtuele mode zet positie op Max; `lrLastPosition > Max-0.1`), `PRG_TeachMode;SwitchIO` (Die-down beweegt naar Max; Die-up naar 0). |
| `lrPositionSctratchFree` (sic) | LREAL, 2 | Diepositie om naartoe te gaan "tijdens het verplaatsen" (kraslijnvrij). | `FB_UserCode;Private;SetDieHigh`: enkel als `G_stMachineCombi.stSettings.xPunchScratchFree = TRUE`; anders geldt `G_stActualTool.stTool.rActiveDieLength` (>0.01) of 0. |

### Stripper-afstand tot plaat

| Veld | Type/default | Betekenis | Gebruikt door |
|---|---|---|---|
| `lrScraperDistanceAbovePlate` | LREAL, 1 | Afstand van de stripper boven de plaat. Stripperdoelpositie = `MAX(plaatdikte + lrScraperDistanceAbovePlate, stScraper.lrMinimumPosition)`. | `FB_UserCode;ExecuteCode` (drie plaatsen, zelfde formule met `G_stActualPlate.lrThickness`). |

### Plaat laden en herpositioneren

| Veld | Type/default | Betekenis | Gebruikt door |
|---|---|---|---|
| `lrPlateLoadPositionY` | LREAL, 0 | Y-positie waar de machine in automatische cyclus een plaat laadt (X = bout-positie). | Nergens gelezen in PLC (gecontroleerd). |
| `lrPlateMinLoadPositionYWithBalls` | LREAL, 0 | Ligt de Y-positie van de machine **onder** deze waarde, dan worden de tafelballen (plaatlift) niet opgetild. | `PRG_Main;Logic_active`: `Gq_xSheetLift := (Bolt1 OR Bolt2) AND (Y > waarde OR machinetype <> CombiLaser)`. |
| `lrPlateLoadMaximumPlateLength` | LREAL, 0 | Maximale plaatlengte voor `lrPlateLoadPositionY`; bij langere plaat groeit de pickpositie. | Nergens gelezen in PLC (gecontroleerd). |
| `lrPlateRepositionOffsetY` | LREAL, 0 | Offset waarover de plaat in de klemmen naar voren geschoven wordt na de eerste herpositionering. | **Wordt elke cyclus op 0 gezet** in `PRG_Main;Input_Action` (comment "Disable offsetY for 4020"): instelling is dus effectief uitgeschakeld en niet te wijzigen. |
| `lrPlateRepositionOffsetYForClampingPlate` | LREAL, 0 | Offset in Y waar herpositionering gebeurt (echte Y = klem-cilinder-Y + offset). | Idem: elke cyclus op 0 gezet in `Input_Action`. |
| `lrPlateReposition_YPosition` | LREAL, 0 | Y-positie waar de stempelas moet staan om de herpositioneercilinders te kunnen activeren. | `FB_UserCode;ExecuteCode` (~regels 1802-1837): Y-as wordt hierheen gestuurd (`lrPos`) en gecontroleerd (|Y − waarde| > 1 → nog niet klaar). |

---

## `stTools` (`ST_MachineSettings_Tools_CL`) – gereedschapsafmetingen

Vijf LREAL-velden (default 0), mm. **Geen enkel veld wordt in de PLC gelezen** (gecontroleerd); ze worden dus (voor zover bekend) door het PC-programma gebruikt bij het berekenen van gereedschapsdiepten – niet bevestigd.

| Veld | Betekenis (uit declaratiecommentaar) |
|---|---|
| `lrHeightRevoToolHolder` | Totale hoogte van de revolver-gereedschapshouder. |
| `lrHeightInsertInRevoTool` | Diepte van de insert in het revolvergereedschap. |
| `lrHeightSingleToolHolder` | Totale hoogte van de enkelvoudige gereedschapshouder. |
| `lrHeightOfToolInSingleTool` | Diepte van een enkel gereedschap in de enkelvoudige houder. |
| `lrStrokeSingleTool` | Maximale ponsdiepte. |

---

## `stOptions` (`ST_MachineSettings_Options_CL`) – opties en spray

| Veld | Type | Default | Betekenis | Gebruikt door |
|---|---|---|---|---|
| `iNrOfPunches` | INT | 0 | Spray na x punches (gewone die). | `FB_UserCode;ExecuteCode_Spray`: als teller `iNrOfPunchCommands_Spray ≥ iNrOfPunches` start `tSpray`; teller +1 per punch via `IncrementNrOfPunches` (in `ExecuteCode`). Werkt enkel als `G_stMachineCombi.stSettings.xSpray = TRUE` (anders teller op 0). Opgelet: bij waarde 0 is de voorwaarde altijd waar → spray zodra `xSpray` aan staat (afgeleid uit code, niet in praktijk getest). |
| `iDuration` | INT | 0 | Spuittijd in ms (gewone die). | `ExecuteCode_Spray`: `PT := INT_TO_TIME(iDuration)`. |
| `iNrOfPunches_ActiveDie` | INT | 0 | Idem, maar bij actieve die. | `ExecuteCode_Spray`; teller wordt in `ExecuteCode` (~regel 3547) opgehoogd. Ook in `GVL_Program_Variables` genoemd (niet uitgezocht hoe). |
| `iDuration_ActiveDie` | INT | 0 | Spuittijd in ms bij actieve die. | `ExecuteCode_Spray` → stuurt `Gq_xSprayUnder` (spray onderaan) via `tSpray_ActiveDie`. |
| `xActiveDie` | BOOL | FALSE | TRUE als de combi een actieve (hydraulisch verstelbare) die heeft. | `PRG_Main;Proc_active`: `PRG_PositionDie.i_xVirtual := G_xVirtualModeActive OR (xActiveDie = FALSE)` – zonder actieve die draait de die-as virtueel; `Start_Action` (logt "BOOT cfg"). |
| `xStudWelding` | BOOL | FALSE | TRUE als de combi een stud-welding-eenheid heeft. | `PRG_Main;Logic_active` (`PRG_StudWelding.i_xEnable`), `FB_UserCode;BeforeMotion` (bij TRUE moet eenheid boven staan vóór beweging – "Wait for stud welding unit up"), `Start_Action` (logt). Opmerking: in `BeforeMotion` staan beide voorwaarden op dezelfde input `xUnitUp`, de tweede tak (stripper-melding 1032) is dus onbereikbaar (codeobservatie). |

De gewone spray (`Gq_xSpray`) wordt ook aangestuurd door draadsnijden en het handmatig commando `G_stMachineCombi.stCommand.xSpray` (10 s, dan automatisch uit) – niet uit deze struct.

---

## `stTimings` (`ST_MachineSettings_Time_CL`)

| Veld | Type | Default | Betekenis | Gebruikt door |
|---|---|---|---|---|
| `uiHydraulics_TimeOut_s` | UINT | 20 | Seconden waarbinnen de hydrauliek/positie-cyclus klaar moet zijn (time-out van de positioneerstappen). Wordt in `PRG_Main;Input_Action` op 20 gezet als de waarde 0 is. | `tTimeOut.PT = waarde*1000 ms` in `PRG_ToolChange` (2×), `PRG_PositionStamp`, `PRG_PositionStripper` (2×), `PRG_PositionDie` (2×). Bij overschrijding volgt een positioneerfout van de betreffende FB (foutcode per FB, niet uitgezocht). |
| `uiTimeOut_Inactivity` | UINT | 480 | Seconden inactiviteit waarna de hydrauliek uitgeschakeld wordt. Default 480 (8 min) bij waarde 0 via `Input_Action`. | `PRG_Hydraulic`: `tSwitchOff.PT = waarde*1000`; bij afloop (en `uiStepNr_LO ≤ 20`) status "Switch off because of inactivity" en stap 20 (uitschakelen). Timer wordt via `i_xReset` herstart (o.a. gezet door positioneer-FB's als er beweging is). |

Merk op: `uiHydraulics_TimeOut_s` en `uiTimeOut_Inactivity` kunnen niet effectief op 0 blijven: `Input_Action` herstelt 0 telkens naar de default.

---

## Valkuilen

- `lrPlateRepositionOffsetY` en `…ForClampingPlate` worden elke cyclus op 0 geforceerd – wijzigen via HMI heeft geen effect.
- `lrDistForMovingStripper < 3` blokkeert de stripper met een fout.
- `lrPositionSctratchFree` heet zo (typfout in de bron); zoek er letterlijk op.
- Veel velden (`stTools.*`, `lrStampPositionLow/Zero/…`, `lrPlateLoadPositionY`, `lrPlateLoadMaximumPlateLength`, `lrPushDistanceThreadCutting`, `stMeasure.stValues/rMaxDeviation`) worden door de PLC niet gelezen: wijzigen ervan verandert PLC-gedrag niet.

## Te verifiëren / niet onderzocht

- Werkelijke machinewaarden (niet online gelezen).
- Gebruik van de PLC-onbenutte velden door het PC-programma (C#-bron niet beschikbaar).
- Eenheden zijn afgeleid, niet in de declaratie vermeld.
- Precieze foutcodes per time-out bij `uiHydraulics_TimeOut_s`.

## Geanalyseerd

- DUT's: `ST_MachineSettings_CL`, `ST_MachineSettings_MeasureSystem_CL`, `ST_MachineSettings_Positions_CL`, `ST_MachineSettings_Tools_CL`, `ST_MachineSettings_Options_CL`, `ST_MachineSettings_Time_CL`, `ST_MachineSettings_AnalogMeasurement`.
- POU's/acties/methodes: `FB_UserCode` (`ExecuteCode`, `Execute_Procs`, `ExecuteCode_Spray`, `BeforeMotion`, `Private.SetDieHigh`), `PRG_Main` (`Input_Action`, `Logic_active`, `Proc_active`, `Start_Action`, `Safety_Action`, `Subs.EnableAllWithoutCam_Laser`), `PRG_Homing`, `PRG_PositionStamp`, `PRG_PositionStripper`, `PRG_PositionDie`, `PRG_Hydraulic`, `PRG_OpenCloseStamp`, `PRG_ToolChange`, `PRG_ToolChange_Revo`, `PRG_All_Joysticks`, `PRG_TeachMode` (`Teach_XY`, `Teach_Stamp`, `Teach_ToolChange`, `SwitchIO`), `PRG_PC_Commands`, `PRG_FileHandling`, `PRG_LoadSaveMachineSettingsCombi`.
- Project `CombiLaser4020_ME2.2.2_V2.23.0.4` (poort 52302), 2026-09-30.
