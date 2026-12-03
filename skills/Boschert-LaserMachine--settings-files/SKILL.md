---
name: Personal-Boschert-LaserMachine--settings-files
description: Overzicht van de settings-klassen in 1_Classes/Settings/ van BoschertCNC (BOSHERT_LaserMachine) - welke info elk bestand bevat, in welk bestand op schijf het bewaard wordt, en waar het geladen/opgeslagen wordt. Gebruik deze skill wanneer je moet uitzoeken waar een instelling (cutting, punching tools, toolpost, UI-lay-out, studwelding, plaatafmetingen, ...) vandaan komt, in welk XML/JSON-bestand ze staat, of wie ze aanmaakt/leest/schrijft.
---

# BoschertCNC - Settings directory (`1_Classes/Settings/`)

## Architectuur

- De klassen in `1_Classes/Settings/` zijn **in-memory datamodellen**, elk gebonden als static singleton op `Program.cs` (bv. `Program.Settings`, `Program.CuttingSettings`, ...).
- Load/Save gebeurt via generieke helpers uit `CommonToolsLibrary`: `LoadSaveData<T>` (XML) en `LoadSaveDataJSON<T>` (JSON).
- Bestandslocaties (paden) staan **niet** in deze map, maar centraal in `FILES` — `BOSCHERT_Common/0_ProgramSettings/Files.cs`. Alle settingsbestanden staan onder `FILES.SettingsDirectory` = `%ApplicationPath%\Settings\`.
- Eén klasse (`ToolSettings`) is géén onderdeel van dit repo maar leeft in het gedeelde project `BOSCHERT_Common` (`1_Classes/Settings/ToolSettings.cs`); `Program.ToolSettings` verwijst ernaar via `Boschert_Functions`.
- De meeste settings worden bij opstart geladen in `9_Main/BaseForm.cs` (`Init()` / `StartupTimer_Tick`) en `Program.cs`, en opgeslagen vanuit het bijhorende settings-scherm zodra de gebruiker bevestigt (of automatisch bij afsluiten voor UI/persistente data).

## Overzichtstabel

| Static veld (`Program.cs`) | Bronbestand | Bestand op schijf (`FILES.*`) | Geladen | Opgeslagen |
|---|---|---|---|---|
| `Program.Settings` | `ProgramSettings.cs` | `Settings.xml` (`SettingsFile`) | `Program.cs` bij opstart | `BaseForm.cs` (settingsscherm OK / `Frm_Settings`) |
| `Program.ProgramData` | `ProgramData.cs` | `Program.xml` (`ProgramSettingsFile`) | `BaseForm.cs` (`StartupTimer_Tick`, stap 2) | `BaseForm.cs` (bij afsluiten) |
| `Program.CuttingSettings` | `CuttingSettings.cs` | `Cutting.xml` (`CuttingParameters`) | `BaseForm.cs` (`Init`, opstart) | `Frm_CuttingParameters.cs` (OK-knop) |
| `Program.StudWeldingSettings` | `StudWeldingSettings.cs` | `StudWelding.xml` (`StudWeldingParameters`) | `BaseForm.cs` (`Init`, opstart) | `UC_MachineSettings_Options.cs` |
| `Program.ToolSettings` | `ToolSettings.cs` **(in `BOSCHERT_Common`, niet in dit repo)** | `Tools.json`, valt terug op `Tools.xml` (`ToolParameters`) + `ToolsData.xml` (`ToolParameterData`) | `BaseForm.cs` (`Init`, enkel als `MachineType.IsCombi()`) | `Popup_UsedPunchingTools.cs` e.a. toolschermen |
| `Program.ToolPost` | `ToolPost.cs` | `ToolPost.json` (`ToolPost`) | `BaseForm.cs` (enkel offline; anders via PLC-read `ReadFromPLC`) | `Frm_ToolPost.cs`, en `ToolPost.WriteToPLC()` |
| `Program.PredefinedPlates` | `PredefinedPlates.cs` | `Plates.xml` (`PredefinedPlates`) | `BaseForm.cs` (`Init`, opstart) | `UC_AddShapes.cs` (plaat toevoegen/wijzigen/verwijderen) |
| `Program.UIData` | `UIData.cs` | `UI.xml` (`UIDataFile`) | `BaseForm.cs` (bij opstart van elk formulier) | `BaseForm.cs` (bij verplaatsen/sluiten van formulieren) |
| `Program.PersistentData` | `Persistents.cs` | `Persistent.xml` (`PersistentDataFile`) | `BaseForm.cs` (`Init`) | `BaseForm.cs` (afsluiten) en `Frm_RunForm.cs` (tijdens productie) |
| *(geen singleton, lokaal aangemaakt)* | `VersionUpdate.cs` (`ProgramVersion`) | `VersionData.json` (`VersionDataFile`) | `BaseForm.cs` (`new ProgramVersion().Check()` bij opstart) | zelfde `Check()`, via `ProgramVersion.Save()` |

## Per bestand

### `ProgramSettings.cs` → `Settings.xml`
Grootste settingsklasse: algemene **programma-/machineconfiguratie**, ingesteld via het settingsscherm (`Frm_Settings`), zelden door de operator zelf gewijzigd (eerder door integrator/servicetechnieker).
- Algemeen: `BaseDirectory`, `DataDirectory`, `MaximizeProgram`, `LoadLast`, `TouchScreen`, `MultiTouchScreen`, `AutomaticView`, `DisableLogging`, `ClearOnLoadData`, `IsAzerty`, `FTP_with_TLS`
- Controller: `IPAddress`, `MachineType` (`ET_MachineType`, o.a. `LaserMachine`)
- CNC: `BlendingAngle`, `BlendingZone`
- Geneste subklassen (elk met eigen `Clone()`):
  - `ProgramSettings_Debug` — testmode, offline-modus, cartesian kinematics, zoom-instellingen
  - `ProgramSettings_FlyCut` — vliegend snijden aan/uit + minimum aanloopafstanden
  - `ProgramSettings_Cycle` — cyclusgedrag: afvalgebruik, tiptouch-recovery, klemmen, sorteermethode figuren, ...
  - `ProgramSettings_Camera` — IP/login van de machinecamera
  - `ProgramSettings_RemoteIO` — instellingen voor de GSM/remote-IO-webserver (poort, aan/uit)
  - `ProgramSettings_BinProgram` (lijst, `NumberOfBinPrograms`=20) — programmeerbare afvalbak-sequenties (SPEED/X/Y/MSG/IN-OUT/DELAY/CONTINUE/ABORT-commando's), met eigen validatie `CheckProgram()`
  - `ProgramSettings_VelocityByWeight` (lijst) — snelheidsreductie op basis van plaatgewicht
- **Aangemaakt/geladen**: `Program.cs` bij opstart (via `LoadSaveObjects.Load(FILES.SettingsFile, Program.Settings)`). Backward-compat fallback in `0_Machine_Specific/TODO/Compatibility.cs` (oude `.xml` → nieuwe JSON).
- **Gebruikt door**: zowat overal (machinegedrag, CNC, camera, remote IO). **Opgeslagen** door `BaseForm.cs` wanneer het settingsscherm bevestigd wordt.

### `ProgramData.cs` → `Program.xml`
Kleine klasse voor **runtime UI-status die niet bij de machine hoort**: `Language`, `MultiSelection` (multi- vs single-selectie van figuren), `FigureSelection` (enkel figuren vs. figuren+vormen).
- **Geladen**: `BaseForm.cs` (`StartupTimer_Tick`, stap 2) — bepaalt meteen ook de opstarttaal.
- **Opgeslagen**: `BaseForm.cs` bij afsluiten van het programma.

### `CuttingSettings.cs` → `Cutting.xml`
Lijst van `MaterialCuttingParameters` (materiaal → gas → dikte → snijparameters, incl. piercing-parameters). Bevat `GetCuttingParameters(...)`-overloads om snijparameters op te zoeken per materiaal/gas/dikte.
- Houdt bij het opslaan een kopie (`CuttingParameters_2`) bij om wijzigingen te loggen naar `Program.Log` (via `ObjectSettings2.Compare_Objects`).
- **Aangemaakt/geladen**: `BaseForm.cs` bij opstart.
- **Gebruikt/opgeslagen door**: `Frm_CuttingParameters.cs` (het snijparameters-scherm), en verderop de execution-pipeline (`PathExecution_*`) om laservermogen/snelheid per snede te bepalen.

### `StudWeldingSettings.cs` → `StudWelding.xml`
Lijst van 15 vaste `StudWeldingParameter` (comment + diameter) voor stud welding (lasbouten). `Check()` vult de lijst altijd aan tot 15 elementen.
- **Aangemaakt/geladen**: `BaseForm.cs` bij opstart.
- **Opgeslagen door**: `UC_MachineSettings_Options.cs`.

### `PredefinedPlates.cs` → `Plates.xml`
Eenvoudige lijst van veelgebruikte plaatafmetingen (`Name`, `Width`, `Height`) — een "snelkeuzelijst" voor het plaat-editscherm.
- **Aangemaakt/geladen**: `BaseForm.cs` bij opstart.
- **Gebruikt/opgeslagen door**: `UC_AddShapes.cs` (plaat toevoegen, wijzigen, verwijderen — 4 plaatsen).

### `ToolPost.cs` → `ToolPost.json`
Weerspiegelt **welke tools fysiek in de toolpost/revolver van de machine zitten** (12 posities, `ToolPostData` per positie met een `Guid id` die verwijst naar een tool in `Program.ToolSettings`). Enkel relevant voor Combi-machines (ponsen).
- Kan met de PLC synchroniseren: `ReadFromPLC()` leest de actuele toolpost-inhoud van de PLC (`Program.PlcCombiLaser.G_stToolPostComm`), voegt op de PLC gevonden tools evt. toe aan de toolbibliotheek (via `Pd3Control.UploadFile`), en `WriteToPLC()` stuurt de lokale toolpost-configuratie (incl. CRC-check) terug naar de PLC.
- **Aangemaakt/geladen**: lokaal bestand enkel geladen bij offline werken (`BaseForm.cs`); online is de PLC de bron van waarheid (`ReadFromPLC`).
- **Opgeslagen door**: `Frm_ToolPost.cs` (toolpost-scherm) en automatisch binnen `WriteToPLC()`.

### `ToolSettings_Extentions.cs`
Geen datamodel, maar een **extensiemethode** (`CheckToolsInMachine`) op `ToolSettings` die per tool in de toolbibliotheek de vlag `InMachine` zet, op basis van wat er effectief in de `ToolPost` zit. Puur afgeleide/berekende info, niet zelf gepersisteerd.

### `UIData.cs` → `UI.xml`
Bewaart **vensterlay-out** (`FormData`: `Visible`, `Left`, `Top`, `Width`, `Height`, `WindowState`, `ScreenDeviceName`) voor drie vensters: `BaseForm`, `MachineForm`, `PortalForm`. Puur cosmetisch, geen machinelogica.
- **Geladen/opgeslagen**: `BaseForm.cs` bij respectievelijk opstarten en verplaatsen/sluiten van vensters.

### `Persistents.cs` → `Persistent.xml`
Kleine klasse (`PersistentData`) die **over herstarts heen moet blijven bestaan**: `ElapsedCycleTimeInTicks` (opgetelde cyclustijd) en een `Guid Id`.
- **Geladen**: `BaseForm.cs` (`Init`).
- **Opgeslagen**: `BaseForm.cs` (afsluiten) én `Frm_RunForm.cs` (tijdens productie, om cyclustijd niet te verliezen bij crash/stroomuitval).

### `VersionUpdate.cs` → `VersionData.json`
`ProgramVersion.Check()` vergelijkt de huidige applicatieversie (`Application.ProductVersion`) met de laatst gekende versie (`VersionData.LastRunVersion`). Bij een nieuwere versie toont het een informatief bericht (bv. "controleer parameter X na deze update") via `GetVersionInfo()`, en biedt de keuze om dit bericht de volgende keer niet meer te tonen.
- **Gebruikt/opgeslagen door**: enkel zichzelf, aangeroepen vanuit `BaseForm.cs` bij opstart. Niet bedoeld om door andere code gelezen te worden.

## Waar zoeken bij een concrete vraag

- "Waar staat instelling X op schijf?" → zoek de property in de klasse hierboven, en volg de tabel naar `FILES.*` in `BOSCHERT_Common/0_ProgramSettings/Files.cs`.
- "Wanneer wordt X geladen/herladen?" → zoek `.Load(` op het bijhorende `Program.*`-veld, meestal in `9_Main/BaseForm.cs` (`Init`/`StartupTimer_Tick`) of `Program.cs`.
- "Wie mag X wijzigen/opslaan?" → zoek `.Save(` op het bijhorende `Program.*`-veld — dat wijst naar het settingsscherm dat verantwoordelijk is (bv. `Frm_CuttingParameters`, `Frm_ToolPost`, `UC_AddShapes`).
- Tool-eigen data (`ToolSettings`, `ToolParameters`) leeft in het **gedeelde** project `BOSCHERT_Common`, niet in dit repo — check daar bij toolgerelateerde vragen.
