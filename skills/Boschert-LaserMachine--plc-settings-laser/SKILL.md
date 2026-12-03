---
name: Boschert-LaserMachine--plc-settings-laser
description: Alle instellingen (settings) van de laser-subsystemen in het CODESYS-programma van de Boschert CombiLaser 4020 - G_stMachine.stSettings.stLaserGenerator, stChillerControl, stAssistGasControl (+ per gas Oxygen/Nitrogen/Air), stProCutterLaserHead, stHeightSensingUnit, stLaser (one-shot) en G_stMachineCombi.stSettings.stStudWelding. Per veld type, eenheid, default, wat het doet en welke PRG/FB het gebruikt. Bevat de schaling analoog-volt naar vermogen/druk/temperatuur/focuspositie.
when_to_use: Gebruik wanneer je moet weten wat een laser-instelling doet of waar ze gebruikt wordt - lrMinimumPowerAnalogValue, lrCoolingTemperatureSetpoint, iPumpRunOnTime, iPurgeNumber, lrPurgePressure, lrTolerance, iToleranceTime, lrFocusPrecision, lrOneShotPower, iOneShotDuration, iWeldingTime, xDisableRingSensor - of bij fouten "Invalid analog value settings", "Invalid power value settings", verkeerd laservermogen/gasdruk/focus, chiller die niet koelt of pomp die nablijft, studwelding-timing.
---

# Laser-instellingen van het PLC-programma (CombiLaser 4020)

Alle instellingen hieronder zijn **persistente machine-instellingen**: ze zitten in `G_stMachine.stSettings` (type `ST_MachineSettings`) of, voor studwelding, in `G_stMachineCombi.stSettings` (type `ST_MachineSettings_CL`). Ze worden bij het opstarten uit het settings-bestand geladen en bij wijziging automatisch opgeslagen (recipe `recipe_MachineSettings` / `PRG_LoadSaveMachineSettings`; checkword `dwCheckWord`). Ze worden ingesteld via het scherm van de PC-applicatie (of de PLC-visu); de PLC zelf schrijft ze nooit (uitzondering: `PRG_AssistGasControl` corrigeert intern een *kopie* van de purge-tijden, zie verder).

Elke sub-struct wordt in `PRG_Main;Logic_active` als `i_stSettings` doorgegeven aan één programma:

| Struct | Doorgegeven aan | Aangeroepen in |
|---|---|---|
| `stSettings.stLaserGenerator` | `PRG_LaserGenerator` | `PRG_Main;Logic_active` |
| `stSettings.stChillerControl` | `PRG_ChillerControl` | idem |
| `stSettings.stAssistGasControl` | `PRG_AssistGasControl` | idem |
| `stSettings.stProCutterLaserHead` | `PRG_ProcutterLaserHead` | idem |
| `stSettings.stHeightSensingUnit` | `PRG_HeightSensingUnit` | idem |
| `stSettings.stLaser` | `G_fbLaser` (`FB_Laser_Base`) | idem |
| `G_stMachineCombi.stSettings.stStudWelding` | `PRG_StudWelding` | idem |

## Kernidee: lineaire schaling met 2 ijkpunten

Bijna alle analoge instellingen zijn **twee ijkpunten (minimum, maximum)** die een fysieke grootheid koppelen aan een analoge spanning (V, 0-10 V). Ze worden verwerkt door `FC_GetScaledValue(i_lrValue, i_lrMinimumValue, i_lrMinimumScaledValue, i_lrMaximumValue, i_lrMaximumScaledValue, q_xOutOfRange=>)`:

`uitkomst = (waarde - minWaarde) / (maxWaarde - minWaarde) * (maxUit - minUit) + minUit`

- Uitkomst wordt **begrensd** op [minUit, maxUit]; buiten dat bereik gaat `q_xOutOfRange` TRUE.
- Is `|maxWaarde - minWaarde| < 0.001`, dan geeft de functie `minUit` terug en `q_xOutOfRange` = TRUE (foute instelling: beide ijkpunten gelijk).
- `FC_GetScaledValue_Inv` wordt gebruikt voor de omgekeerde richting (analoge feedback → positie); zelfde ijkpunten.
- Alle ijkpunten op 0 (default van een lege settings-file) = werkende schaling onmogelijk. Daarom valideert enkel `PRG_LaserGenerator` expliciet (zie hieronder).

Alle waarden hieronder zijn **0 / FALSE** als default, tenzij anders vermeld. Actuele waarden van de machine zijn niet uitgelezen (PLC niet online tijdens het schrijven van deze skill) - lees ze met `ReadVariables` indien nodig.

---

## 1. `stLaserGenerator` (`ST_LaserGeneratorSettings`) - vermogensschaling van de laserbron

Gebruikt door `PRG_LaserGenerator`. Twee ijkparen: één voor het **stuursignaal** (gewenst vermogen → analoge uitgang) en één voor de **feedback** (analoge ingang → werkelijk vermogen).

| Veld | Type | Eenheid | Betekenis en gebruik |
|---|---|---|---|
| `lrMinimumPower` | LREAL | W (vermogen zoals gevraagd via `i_lrLaserPower`) | Onderste ijkpunt stuursignaal: vermogen dat hoort bij `lrMinimumPowerAnalogValue`. Gebruikt in `FC_GetScaledValue(i_lrLaserPower, lrMinimumPower, lrMinimumPowerAnalogValue, lrMaximumPower, lrMaximumPowerAnalogValue)` → `lrAnalogControl`. Ook: validatie (zie onder), IOT-info (zie onder) en in virtual mode wordt het gebruikt als gesimuleerde feedback (`Virtual_Laser`: `i_stInputs.lrLaserPower := lrMinimumPower`). |
| `lrMinimumPowerAnalogValue` | LREAL | V | Spanning op de analoge uitgang bij `lrMinimumPower`. |
| `lrMaximumPower` | LREAL | W | Bovenste ijkpunt stuursignaal (machine-maximum). Wordt ook als `lrLaserPower` (machine-info) naar de IOT-structuur `G_stMachineIOT.stMachineInfo` geschreven (`PRG_HandleIOT_Laser`). |
| `lrMaximumPowerAnalogValue` | LREAL | V | Spanning bij `lrMaximumPower`. Dient ook als bovengrens: `lrAnalogControl` wordt nooit hoger dan deze waarde gezet. |
| `lrMinimumPower_Feedback` | LREAL | W | Onderste ijkpunt van de **feedback**: werkelijk vermogen bij `lrMinimumPowerAnalogValue_Feedback`. |
| `lrMinimumPowerAnalogValue_Feedback` | LREAL | V | Spanning op de analoge ingang (`i_stInputsIntern.lrLaserPower`) bij `lrMinimumPower_Feedback`. |
| `lrMaximumPower_Feedback` | LREAL | W | Bovenste ijkpunt feedback. |
| `lrMaximumPowerAnalogValue_Feedback` | LREAL | V | Spanning bij `lrMaximumPower_Feedback`. |

Gedrag in `PRG_LaserGenerator` (gecontroleerd in de code):
- **Validatie** zolang de sturing loopt (`uiStepNr>0`): als `lrMaximumPowerAnalogValue - lrMinimumPowerAnalogValue < 1` → fout `Invalid_analog_value_settings` ("Invalid analog value settings"); als `lrMaximumPower - lrMinimumPower < 10` → fout `Invalid_power_value_settings` ("Invalid power value settings"). Bij een fout gaat de generator naar stap 9500 (alle uitgangen af). De feedback-ijkpunten worden **niet** gevalideerd.
- Zodra de laser klaar is (`q_xReady`): `lrAnalogControl = FC_GetScaledValue(gevraagd vermogen, ...)`; minimum **0,1 V** (hard in de code), maximum `lrMaximumPowerAnalogValue`.
- `q_stState.lrActualPower = FC_GetScaledValue(i_stInputsIntern.lrLaserPower, lrMinimumPowerAnalogValue_Feedback, lrMinimumPower_Feedback, lrMaximumPowerAnalogValue_Feedback, lrMaximumPower_Feedback)`.
- `q_stState.lrBackReflection` gebruikt geen instelling (vaste schaling 0-10 → 0-10).

## 2. `stChillerControl` (`ST_ChillerControlSettings`) - koeler/verwarming van het koelwater

Gebruikt door `PRG_ChillerControl`. Twee thermostaten: **koelen** (setpoint boven) en **verwarmen** (setpoint onder), elk met hysterese. Temperatuur komt van een analoge ingang die met 2 ijkpunten wordt omgerekend.

| Veld | Type | Eenheid | Betekenis en gebruik |
|---|---|---|---|
| `lrCoolingTemperatureSetpoint` | LREAL | °C | Koelen start wanneer de temperatuur **5 s lang** hoger is dan dit setpoint (`tActualTemperatureToHigh`). Toegelaten bereik volgens commentaar in de declaratie: 19,0 - 23,3 °C (niet in code afgedwongen). |
| `lrDifferentialTemperature` | LREAL | °C (verschil) | Hysterese voor beide thermostaten. Koelen stopt wanneer de temperatuur 5 s lang lager is dan `lrCoolingTemperatureSetpoint - lrDifferentialTemperature`. Verwarmen stopt wanneer de temperatuur 5 s lang hoger is dan `lrHeatingTemperature + lrDifferentialTemperature`. Bereik volgens commentaar: 0,5 - 30,0 °C. |
| `lrHeatingTemperature` | LREAL | °C | Verwarmen start wanneer de temperatuur 5 s lang lager is dan dit setpoint. Bereik volgens commentaar: 15,0 - 25,0 °C. |
| `iCoolingRestartPreventTime` | INT | s | Minimale wachttijd tussen twee koel-starts (herstartbeveiliging compressor): `tRestartPrevention.PT = iCoolingRestartPreventTime * 1000 ms`. Terwijl de timer loopt, blijft `xCooling` uit en toont de status "waiting for Restart prevention time". Bereik volgens commentaar: 0 - 240 s. |
| `iPumpRunOnTime` | INT | s | Nalooptijd van de pomp nadat er niet meer gekoeld/verwarmd/gevraagd wordt (`i_xPump` uit): `tPumpRunOn.PT = iPumpRunOnTime * 1000 ms`; `xChillerStart` blijft zolang aan. |
| `lrLowTemperature_voltage` | LREAL | V | Onderste ijkpunt temperatuurmeting: spanning op de analoge ingang. |
| `lrLowTemperature` | LREAL | °C | Temperatuur bij `lrLowTemperature_voltage`. |
| `lrHighTemperature_voltage` | LREAL | V | Bovenste ijkpunt: spanning. |
| `lrHighTemperature` | LREAL | °C | Temperatuur bij `lrHighTemperature_voltage`. |

De temperatuur wordt berekend als `q_stState.lrActualTemperature = FC_GetScaledValue(i_stInputsIntern.lrActualTemperature, lrLowTemperature_voltage, lrLowTemperature, lrHighTemperature_voltage, lrHighTemperature)` en is dus **begrensd** tot het ijkbereik.

Niet-instelbare tijden in dezelfde PRG (hard in de code, ter info): waterflow-fout na 10 s, lage druk 25 s / hoge druk 5 s, "cooler not ready" 40 s (lage druk) / 2 s (hoge druk), pomp-aan bevestiging 3 s.

## 3. `stAssistGasControl` (`ST_AssistGasControlSettings`) - snijgas (zuurstof, stikstof, lucht)

Gebruikt door `PRG_AssistGasControl`. Een proportioneel drukventiel wordt met 0-10 V aangestuurd; de gasdruk-metingen komen als spanning binnen.

### Top-level velden

| Veld | Type | Eenheid | Betekenis en gebruik |
|---|---|---|---|
| `lrMinimumPressure` | LREAL | bar | Onderste ijkpunt **drukmeting** (ingangen `lrInputActualPressure`, `lrOutputActualPressure`, en de uitgangsspanning `lrDemandGasPressure` voor de teruglezing): druk bij `lrMinimumPressureAnalogValue`. Gebruikt in private methode `VoltToBar` → `FC_GetScaledValue(volt, lrMinimumPressureAnalogValue, lrMinimumPressure, lrMaximumPressureAnalogValue, lrMaximumPressure)`. |
| `lrMinimumPressureAnalogValue` | LREAL | V | Spanning bij `lrMinimumPressure`. |
| `lrMaximumPressure` | LREAL | bar | Bovenste ijkpunt drukmeting. |
| `lrMaximumPressureAnalogValue` | LREAL | V | Spanning bij `lrMaximumPressure`. |
| `stOxigen` | `ST_AssistGasControlSettingsPerGas` | - | Grenzen/tolerantie voor zuurstof (`ET_GasType.Oxygen`). (De veldnaam is zo geschreven in de code: `stOxigen`.) |
| `stNitrogen` | idem | - | Idem voor stikstof (`ET_GasType.Nitrogen`). |
| `stAir` | idem | - | Idem voor lucht (`ET_GasType.Air`). |
| `iDebounceTime` | INT | s | Commentaar in de declaratie: maximale tijd dat de druk onder het minimum mag zakken. **Nergens gebruikt in de code (gecontroleerd met FindInCode over het hele project)** - de tolerantiecontrole gebruikt `iToleranceTime` per gas. |
| `iPurgeNumber` | INT | aantal | Aantal purge-cycli na een gaswissel. Kleiner dan 1 wordt bij de start van een purge op 1 gezet (in de kopie `i_stSettings`, niet in de opgeslagen instelling). |
| `iPurgeTimeOn` | INT | ms | Duur per purge-cyclus met druk `lrPurgePressure`. Minimum 100 ms (kleinere waarden worden intern op 100 gezet). Wordt gebruikt als `DINT_TO_TIME(iPurgeTimeOn)` → ms. |
| `iPurgeTimeOff` | INT | ms | Duur per purge-cyclus met druk 0. Minimum 100 ms, zelfde behandeling. |
| `lrPurgePressure` | LREAL | bar | Druk tijdens de aan-fase van elke purge-cyclus; omgezet met `BarToVolt` (vast: **10 V = 30 bar**, dus 1 bar = 0,333 V; dit staat hard in de code, niet in de settings). |

Purge-verloop: bij een **gaswissel** (andere `ET_GasType` dan de vorige, via `SelectGas` of `privateSelectGas`) wordt `xStartPurge` gezet. Dan: `iPurgeNumber` × (`iPurgeTimeOn` ms met `lrPurgePressure`, daarna `iPurgeTimeOff` ms met druk 0). Tijdens de purge is `q_xPurging` TRUE en `q_stState.xPressureOk`/`xStartPressureOk` FALSE. Let op: `i_stSettings` is een VAR_INPUT; de correctie van de minima wijzigt enkel de lokale kopie, niet `G_stMachine.stSettings`.

### `ST_AssistGasControlSettingsPerGas` (per gas)

Bij het selecteren van een gas wordt `stActualGasSetting` gevuld met `stOxigen`, `stNitrogen` of `stAir` (in `privateSelectGas`).

| Veld | Type | Eenheid | Betekenis en gebruik |
|---|---|---|---|
| `lrMinimumPressure` | LREAL | bar | Kleinste toegelaten **gevraagde** druk voor dit gas; de gevraagde druk (`i_lrPressure`) wordt hiertoe opgehoogd (`IF lrTarget < lrMinimumPressure`). |
| `lrMaximumPressure` | LREAL | bar | Grootste toegelaten gevraagde druk voor dit gas; de gevraagde druk wordt hiertoe begrensd. |
| `lrTolerance` | LREAL | bar | Maximaal toegelaten verschil tussen gemeten **uitgangsdruk** en gevraagde druk. `xOutOfTolerance = |uitgangsdruk - gevraagd| > lrTolerance`; `tInTolerance` wordt TRUE na 3 s binnen tolerantie (vast). |
| `iToleranceTime` | INT | s | Hoe lang het verschil buiten `lrTolerance` mag blijven vooraleer `tOutOfTolerance.Q` en dus `q_stState.xPressureOk = FALSE` wordt (status "Waiting for gas pressure"): `PT = iToleranceTime * 1000 ms`. |

`xPressureOk` = uitgangsdruk > 0,05 (spanningsingang) én niet buiten tolerantie én geen fout én niet aan het purgen. `FB_Laser_Base` gebruikt `xPressureOk` (fout "gas pressure error during emission").

## 4. `stProCutterLaserHead` (`ST_ProCutterLaserHeadSettings`) - focuspositie van de ProCutter-laserkop

Gebruikt door `PRG_ProcutterLaserHead`. De focus wordt via een analoge uitgang (0-10 V) gepositioneerd; de werkelijke positie komt van de kop via een CAN/parameter-uitlezing (parameter 5 "Aktuelle Fokusposition") waarvan de ruwe waarde met een tweede ijkpaar wordt omgezet.

| Veld | Type | Eenheid | Betekenis en gebruik |
|---|---|---|---|
| `lrMinimumPosition` | LREAL | mm (focuspositie) | Onderste ijkpunt van de **doelpositie**: positie bij `lrMinimumPositionAnalogValue`. `i_stOutputsIntern.lrFocalPointControl = FC_GetScaledValue(q_lrFocusTargetPosition, lrMinimumPosition, lrMinimumPositionAnalogValue, lrMaximumPosition, lrMaximumPositionAnalogValue)` (stap 205). Ook fallback voor de terugmelding (zie verder). Eenheid mm is afgeleid; niet expliciet vermeld in de declaratie. |
| `lrMinimumPositionAnalogValue` | LREAL | V | Spanning bij `lrMinimumPosition`. |
| `lrMaximumPosition` | LREAL | mm | Bovenste ijkpunt doelpositie. |
| `lrMaximumPositionAnalogValue` | LREAL | V | Spanning bij `lrMaximumPosition`. |
| `lrMinimumActualPosition` | LREAL | mm | Onderste ijkpunt van de **werkelijke positie**: positie bij `lrMinimumActualPositionAnalogValue`. |
| `lrMinimumActualPositionAnalogValue` | LREAL | ruwe waarde uit de kop-parameter (analoge waarde, `lrCorrValue`) | Ruwe waarde bij `lrMinimumActualPosition`. |
| `lrMaximumActualPosition` | LREAL | mm | Bovenste ijkpunt werkelijke positie. |
| `lrMaximumActualPositionAnalogValue` | LREAL | idem | Ruwe waarde bij `lrMaximumActualPosition`. |
| `lrFocusPrecision` | LREAL | mm | Default **0,2**. Nauwkeurigheid: `q_xInPosition` is TRUE (en een nieuwe positioneeropdracht wordt overgeslagen) als `|doel - werkelijk| < lrFocusPrecision`. Ook gebruikt in de foutteksten "Procutter positioning error (target, actual, precision)" van `FB_Laser_Base`. |

Terugmelding in `PRG_ProcutterLaserHead` (`ReadParameter`, parameter 5): als `|MaxActualPosition - MinActualPosition| < 0,1` **of** `|MaxActualPositionAnalogValue - MinActualPositionAnalogValue| < 0,1` (dus niet ingesteld), wordt `q_lrFocusPosition` berekend met `FC_GetScaledValue_Inv` op de **doel**-ijkpunten (`lrMinimumPosition...`); anders met de **Actual**-ijkpunten. Met andere woorden: de `Actual`-velden zijn optioneel; leeg laten betekent "zelfde ijking als de uitgang".

In virtual mode (`G_xVirtualModeActive`) wordt de analoge positionering overgeslagen (naar stap 7000).

## 5. `stHeightSensingUnit` (`ST_HeightSensingUnitSettings`) - hoogtesensor (capacitief, nozzle)

Velden (allemaal LREAL, default 0): `lrMinimumExtNozzleAnalogValue_act`, `lrMinimumScaledPosition_act`, `lrMaximumExtNozzleAnalogValue_act`, `lrMaximumScaledPosition_act`, en dezelfde vier met suffix `_target`.

Bedoeld (volgens naamgeving en de bestaande documentatie): schaalinstellingen analoge waarde ↔ positie, apart voor de actuele positie (`_act`) en de doelpositie (`_target`) van de ExtNozzle-afstand (0-10 V stuursignaal `lrExtNozzle`).

**Status in de code: nergens gebruikt.** `PRG_HeightSensingUnit` ontvangt de struct als `i_stSettings`, maar leest geen enkel veld (gecontroleerd: de namen komen in het volledige project enkel in de DUT-declaratie voor; alleen `PRG_Main;Logic_active` geeft de struct door). Het wijzigen van deze waarden heeft in de PLC dus geen effect. Of de PC-applicatie ze toont of gebruikt, is **niet onderzocht**.

## 6. `stLaser` (`ST_Laser_Settings`) - one-shot (enkele laserpuls)

Gebruikt door `G_fbLaser` (`FB_Laser_Base`) bij het commando `i_stCommand.xExecuteOneShot` (stappen 100-...).

| Veld | Type | Eenheid | Betekenis en gebruik |
|---|---|---|---|
| `lrOneShotPower` | LREAL | W (zelfde eenheid als `PRG_LaserGenerator.i_lrLaserPower`) | Laservermogen tijdens de one-shot; wordt in stap 105 op `PRG_LaserGenerator.i_lrLaserPower` gezet (met `i_xEmission := FALSE`, `i_xGuideOn := FALSE`; de puls zelf wordt via PWM-uitgang gemaakt). |
| `iOneShotDuration` | INT | **aantal aanroepen van de actie `FB_Laser_Base.OneShot`**, die in `PRG_SercosTask` wordt aangeroepen (dus Sercos-taakcycli); niet expliciet ms | Pulsduur: de actie `OneShot` telt `iPuls` op per aanroep, zet uitgang `DQ_2` aan bij `iPuls=1` en uit wanneer `iPuls > iOneShot` (`iOneShot := i_stSettings.iOneShotDuration`). Tevens is de watchdog `tDelay.PT = INT_TO_TIME(iOneShotDuration*2)` (INT_TO_TIME → ms): na die tijd wordt de one-shot afgebroken met fout `OneShot_error` als `iOneShot` niet op 0 is gekomen. De duur van één Sercos-taakcyclus is niet gecontroleerd. |
| `lrOneShotFocusPosition` | LREAL | mm (focuspositie, afgeleid) | Focuspositie waar de kop naartoe rijdt vóór de puls: `PRG_ProcutterLaserHead.ToPosition(lrOneShotFocusPosition)`; bij niet bereiken: fout `Procutter_positioning_error`. |

## 7. `G_stMachineCombi.stSettings.stStudWelding` (`ST_StudWeldingSettings`) - boutlasunit

Gebruikt door `PRG_StudWelding` (`i_stSettings`). Enkel aanwezig in de Combi-instellingen (`ST_MachineSettings_CL`), niet in `G_stMachine.stSettings`.

| Veld | Type | Eenheid | Betekenis en gebruik |
|---|---|---|---|
| `iWeldingTime` | INT | ms | Lasduur: in stap 1040 wacht `tDelay` `INT_TO_TIME(iWeldingTime)` nadat de unit "busy" meldt (`xUnitBusy`); daarna gaat de stripper omhoog (`xStripperDown := FALSE`) en volgt de controle van ringsensor, unit-up en stripper-up. Gemeld in de foutdiagnose "STUD settings". |
| `xDisableRingSensor` | BOOL | - | TRUE = de controle "ring limit switch (`xRingLimitSw`) is tijdens het lassen geactiveerd" (stap 1050) wordt overgeslagen. FALSE = binnen 5 s moet de ringsensor gezien zijn, anders fout `Stud_welding_unit_ring_sensor`. Bedoeld voor een defecte/afwezige ringsensor (afgeleid). |

Vaste (niet instelbare) tijden in `PRG_StudWelding`: 5 s timeouts per stap, contactfilter 200 ms, startpuls 200 ms, 3 startpogingen.

---

## Valkuilen

- **Twee ijkparen per grootheid, niet omwisselen**: stuursignaal (uitgang) en feedback (ingang) hebben aparte ijkpunten bij de laserbron (`..._Feedback`) en de laserkop (`...Actual...`). Bij `stAssistGasControl` is er **één** ijkpaar voor de drukmeting en de uitgangsspanning-terugmelding, terwijl de vertaling gewenste druk → spanning een **vaste** verhouding is (10 V = 30 bar).
- De volgorde in `FC_GetScaledValue` is (waarde, min-in, min-uit, max-in, max-uit). Bij het stuursignaal (vermogen → volt, focus → volt) is de "in"-kant de fysieke grootheid; bij metingen (volt → temperatuur/druk/feedbackvermogen, zie `PRG_ChillerControl`, `VoltToBar`, `q_stState.lrActualPower`) is de "in"-kant de spanning. Elk ijkpaar bestaat dus uit een spanning en een fysieke waarde die bij elkaar horen; de veldnaam zegt welke bij welke hoort.
- Tijdseenheden verschillen per veld: seconden (`iCoolingRestartPreventTime`, `iPumpRunOnTime`, `iToleranceTime`, `iDebounceTime`) tegenover milliseconden (`iPurgeTimeOn/Off`, `iWeldingTime`) tegenover taakcycli (`iOneShotDuration`).
- `iDebounceTime` en alle velden van `stHeightSensingUnit` hebben in de PLC geen effect.
- Alleen `PRG_LaserGenerator` controleert of de schaling ingevuld is; andere subsystemen werken bij lege ijkpunten stilzwijgend met foute waarden (bv. `FC_GetScaledValue` geeft dan de minimumuitkomst).
- Virtual mode: `Virtual_Laser` (actie in `HWCopy_Inputs`) simuleert het laservermogen als `lrMinimumPower`.

## Waar zoeken bij een concrete vraag

| Vraag | Kijk naar |
|---|---|
| Laser geeft niet het gevraagde vermogen | sectie 1 (ijkpunten en 0,1 V minimum), `PRG_LaserGenerator` einde van de code |
| Fout "Invalid analog value/power settings" | sectie 1 validatie |
| Koeler start te vaak / pomp blijft draaien | sectie 2 (`iCoolingRestartPreventTime`, `iPumpRunOnTime`) |
| Gasdruk wordt niet bereikt of purge duurt te lang | sectie 3 |
| Focus komt niet in positie | sectie 4 (`lrFocusPrecision`, ijking) |
| Boutlas te kort/lang of ringsensor-fout | sectie 7 |
| Instellingen persistent maken / bestand | `PRG_LoadSaveMachineSettings` (`G_stMachine.stSettings`), `PRG_LoadSaveMachineSettingsCombi` (`G_stMachineCombi.stSettings`) |
| Andere machine-instellingen (mechanica, cycle, joystick, ...) | de andere PLC-settings-skills |

## Geanalyseerd

- DUT's: `ST_MachineSettings`, `ST_LaserGeneratorSettings`, `ST_ChillerControlSettings`, `ST_AssistGasControlSettings`, `ST_AssistGasControlSettingsPerGas`, `ST_ProCutterLaserHeadSettings`, `ST_HeightSensingUnitSettings`, `ST_Laser_Settings`, `ST_StudWeldingSettings`.
- Programma's/FB's: `PRG_LaserGenerator`, `PRG_ChillerControl`, `PRG_AssistGasControl` (incl. `BarToVolt`, `VoltToBar`, `privateSelectGas`, `SelectGas`), `PRG_ProcutterLaserHead` (o.a. stappen 205 en ReadParameter), `PRG_HeightSensingUnit` (geen gebruik van settings), `PRG_StudWelding`, `FB_Laser_Base` (one-shot stappen 100-107 en actie `OneShot`), `FC_GetScaledValue`, `PRG_Main;Logic_active`, `PRG_HandleIOT_Laser`, `HWCopy_Inputs;Virtual_Laser`.
- Niet doorgelezen: de PC-applicatie/visu die de waarden invult; `FC_GetScaledValue_Inv` (enkel gebruik nagekeken); Sercos-taakcyclus.
- Project `CombiLaser4020_ME2.2.2_V2.23.0.4` (poort 52302), gecontroleerd op 30-09-2026; PLC was niet online, dus geen actuele waarden.
