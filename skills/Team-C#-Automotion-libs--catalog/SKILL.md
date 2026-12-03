---
name: Team-C#-Automotion-libs--catalog
description: Naslagcatalogus van onze gedeelde C#-libraries in R:\Libraries\C# (PD3Control, DXFConversion, CommonToolsLibrary, ControllerComm, Keyboard en kleinere) - per library doel, namespaces, publieke API en gebruik.
when_to_use: Iets uit een gedeelde library in een PC-machineprogramma (Pd3Control, ObjectSettings2, MyConvert, LoadSaveObjects, TouchEditBox, DXFConversion.Entities, ExportFileFunctions), of een library wijzigen.
---

# Gedeelde C#-libraries

Alle machine-PC-programma's van Automotion delen dezelfde set libraries in
`R:\Libraries\C#`. Ze worden per project **als projectreferentie** in de solution
opgenomen (niet als NuGet of DLL-kopie), dus een wijziging raakt elk project dat mee
herbouwd wordt.

> **Negeer de varianten.** `DXFConversion2`, `CommonToolsLibrary2`,
> `ControllerComm_newC#` en `TestProject_DXFConversion` zijn overblijfselen van
> experimenten en worden niet gebruikt. Werk altijd in de naam zonder achtervoegsel.

| Library | Regels | Kern |
|---|---|---|
| PD3Control | 22.500 | communicatie met de PacDrive-controller |
| DXFConversion | 20.000 | tekeningen, entiteiten, DXF lezen/schrijven, tekenvenster |
| CommonToolsLibrary | 11.000 | conversie, settings-binding, opslaan/laden, timers, tekenen |
| Keyboard | 4.300 | schermtoetsenbord, touch-invoervelden, eenheden, bestandsdialogen |
| ControllerComm | 3.900 | de onderliggende Modbus/socket-verbinding (VB.NET) |
| WinTouch | 960 | Windows touch-gebaren |
| Som2ViewerLib | 820 | property-grid om objecten te inspecteren |
| ExportFileLibrary | 800 | het exportfile-formaat (bewegingen en usercodes) |
| AUT_CS_ReleaseNotesLibrary | 560 | release notes tonen |
| AUT_SomachineDeveloperLib | 24.200 | **geen machinelibrary** — ontwikkeltooling |

## Werken aan deze libraries

- Ze zitten **als projectreferentie** in elke machine-solution. Een wijziging raakt dus
  elk project dat daarna herbouwd wordt — controleer wie de klasse nog gebruikt vóór je
  een signatuur wijzigt.
- Elk van deze libraries heeft een eigen `ReleaseNotes`-klasse; werk die bij bij een
  functionele wijziging.
- Hoort iets in de applicatie of in de library? Vuistregel: **kent het de machine, dan
  hoort het in de applicatie.** Alleen wat voor elke Automotion-machine geldt komt hier.

## Referenties

| Bestand | Lees wanneer |
|---|---|
| `references/pd3control.md` | `Program.Pd3Control`, verbinding/assen/cyclus, `LoadProfile` → `GenerateGCode` → FTP-download, events (`OnCommunicationReinitialisation`), de `SOMM_*`-laag |
| `references/dxfconversion.md` | tekeningen: `DXFLib` (ruw formaat) vs `DXFConversion.Entities` (ons model), `StandardFigureInformation`, tekenvenster, licentiesleutel |
| `references/commontoolslibrary.md` | `MyConvert` (punt/komma), `ObjectSettings2` (Tag = propertypad), `LoadSaveObjects`/`LoadSaveData<T>`/JSON, `TOn`/`TOnOff`/`TRIG`, DrawLib |
| `references/keyboard.md` | `PopupKeyboard`, `TouchEditBox`/`TouchEditComboBox`, `UnitConversions`, `OpenFileDlg`/`SaveFileDlg` |
| `references/controllercomm.md` | `class_ControllerCommunication`, Modbus TCP/socket, de enige VB.NET-library |
| `references/kleinere-libraries.md` | WinTouch, Som2ViewerLib (`ObjectPropertyGrid`), ExportFileLibrary (`ExportFileFunctions.Resolution`, `*_Data`), AUT_CS_ReleaseNotesLibrary, AUT_SomachineDeveloperLib |

---
*Versie 1.0.0 — historiek: [RELEASENOTES.md](RELEASENOTES.md)*
