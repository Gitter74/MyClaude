---
name: Boschert-LaserMachine--plc-settings
description: Wegwijzer naar alle instellingen (settings) van het PLC-programma CombiLaser4020 / FiberLaser 4020 - de drie settings-globals G_stMachine.stSettings, G_stMachineCombi.stSettings en G_stMachineLoader.stSettings en welke skill welk deel veld voor veld uitlegt.
when_to_use: Gebruik als startpunt bij elke vraag "welke instelling doet X", "waar zit parameter Y", "waar worden de machine-instellingen bewaard" - en om te bepalen welke van de plc-settings-skills je daarna opent.
---

# PLC-instellingen: welke skill voor welk deel

De PLC heeft drie persistente settings-structuren (allemaal `.stSettings` van een `G_stMachine*`-global, gedeclareerd in `GVL_Program_Variables`). Elk wordt door een eigen load/save-POU in een recipe-bestand bewaard, met `dwCheckWord` (123456) als controle en auto-save bij wijziging.

| Global | Type | Inhoud | Skill |
|---|---|---|---|
| `G_stMachine.stSettings` | `ST_MachineSettings` (BOS_Common) | Algemene machine: mechanica (Bolt1/Bolt2, klemmen, Y-brug), joystick, cyclus, backlash, safety, opties, timings, IOT | `Boschert-LaserMachine--plc-settings-machine` |
| idem, laser-substructs | `stLaserGenerator`, `stChillerControl`, `stAssistGasControl`, `stProCutterLaserHead`, `stHeightSensingUnit`, `stLaser` | Laserbron, koeler, assistgas, snijkop, hoogtesensor, one-shot | `Boschert-LaserMachine--plc-settings-laser` |
| `G_stMachineCombi.stSettings` | `ST_MachineSettings_CL` (Application) | Combi (stans/laser/stud): `stMechanics`, `stHoming`, `stScraper`, `stToolChange`, `xPunchScratchFree`, `xSpray` | `Boschert-LaserMachine--plc-settings-combi-mechanics` |
| idem | `stMeasure`, `stPositions`, `stTools`, `stOptions`, `stTimings` | Plaatmeting, posities, tools, opties, timings | `Boschert-LaserMachine--plc-settings-combi-process` |
| idem | `stStudWelding` | Stud welding | `Boschert-LaserMachine--plc-settings-laser` |
| `G_stMachineLoader.stSettings` | `ST_MachineSettings_PL` (PortalLoader) | Portal-loader: posities, snelheden, vacuüm, sorteertafel, dikte | `Boschert-LaserMachine--plc-settings-loader` |

Verwante skills: `Boschert-LaserMachine--portalloader-kinematics` (assen van de loader), `Personal-Boschert-LaserMachine--settings-files` (de C#-kant: in welk XML/JSON-bestand het PC-programma zijn eigen instellingen bewaart - niet dezelfde bestanden als de PLC-recipes).

## Algemene regels (gelden voor alle drie)

- Een instelling die in de skills als "nergens gebruikt" staat, wordt door de PLC niet gelezen; het PC-programma (HMI, C#) kan ze wel gebruiken. De C#-kant is in deze skills niet nagekeken.
- Defaults in de skills komen uit de declaratie, niet van de draaiende machine (PLC was niet ingelogd bij het schrijven). Lees de echte waarde met `ReadVariables` op poort 52302 als de PLC online is.
- Wijzigingen worden door de auto-save bewaard; een verkeerd `dwCheckWord` maakt dat het bestand bij laden geweigerd wordt.

## Bronnen / geanalyseerd

Project `CombiLaser4020_ME2.2.2_V2.23.0.4` (poort 52302), `GVL_Program_Variables`, `ST_MachineSettings`, `ST_MachineSettings_CL`, `ST_MachineSettings_PL`. Toestand 30-09-2026. De detailskills hebben elk hun eigen geanalyseerd-blok.
