# PD3Control

De brug tussen een PC-programma en een PacDrive-controller. Dit is wat achter
`Program.Pd3Control` zit.

**Namespaces:** `PD3Control`, `PD3Control.Communication`, `PD3Control.Tools`,
`PD3Control.UserControls.WinForms`, `SOMM.Communication`, `SOMM.PD3Ctrl_V2`,
`SOMM.PD3Ctrl_V3`, `SOMM.PD3Ctrl_Identification_V3`.

**Hoofdklasse** `PD3Control : IDisposable`. De API valt uiteen in vier groepen:

| Groep | |
|---|---|
| Verbinding | `Connect()`, `Disconnect()`, `Connected`, `IPAddress`, `Initialised`, `ControllerCommunication` |
| Assen | `Enable(ET_Axes)`, `Disable()`, `Home()`, `Enabled()`, `Homed()`, `Error(ET_ErrorType)`, `ResetError()` |
| Cyclus | `Start()`, `Stop(ET_Axes)`, `Pause`, `VelOverride`, `BlendingZone`, `BlendingAngle` |
| Bestanden | `GenerateGCode()`, `DownloadFile()`, `UploadFile()`, `LoadProfile()` |

**`LoadProfile(exportfile, target, noMaximaCheck, out error)`** is de belangrijkste en
doet drie dingen achter elkaar:

1. **Voorwaarden** — PLC verbonden en geïnitialiseerd, cyclus niet bezig, geen as in
   beweging, bronbestand bestaat.
2. **`GenerateGCode()`** — zet het tussenbestand om in echte NC-regels
   (`N<nr> G<code> …`) en controleert onderweg elke doelpositie tegen het maximum van
   die as, tenzij `noMaximaCheck`. Houdt zelf bij wat de laatste X/Y/Z, snelheid,
   acceleratie en modus waren om herhaling weg te laten.
3. **`DownloadFile()`** — verstuurt via **FTP** naar `ftp://<ip>/ide0:`. Doel heet
   standaard `gcode.txt` in `CommonToolsLibrary.Tools.ApplicationPath`.

**Events:** `OnErrorEvent`, `OnStartEvent`, `OnLogDataEvent`,
`OnCommunicationReinitialisation` — die laatste geeft een nieuw
`class_ControllerCommunication` door en is waar een applicatie zijn eigen
communicatiestructs opnieuw op moet binden.

**De `SOMM_*`-laag.** Onder `Communication/` zitten interfaces (`ITF_SOMM_*`) en
implementaties per communicatieversie (`V2`, `V3`). De per-project gegenereerde
`SOMM_*.cs`-klassen in een machineprogramma erven hiervan. `SOMM_BaseAddress` en
`ST_BaseAddress` doen de adresberekening; `Clone(blok, offset)` verdeelt de ruimte.

**Verder:** `OfflineClass` (draaien zonder controller), `tControllerLicense` /
`tLicense`, `ClsIoTexts`, en WinForms-usercontrols voor handbediening en asinstellingen.
