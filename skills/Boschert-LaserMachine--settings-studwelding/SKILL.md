---
name: Boschert-LaserMachine--settings-studwelding
description: De instellingen van StudWeldingSettings in het BoschertCNC PC-programma (StudWelding.xml) - de 15 lasboutprogramma's (Program 1..15) met Comment en Diameter - waar ze ingesteld worden (Machine settings > Options), hoe een lasbout-shape naar een programmanummer verwijst (Shape_StudWelding.Program, usercode 520;P=), en waarvoor de Diameter in de PC gebruikt wordt (weergave, klemcontrole). Gebruik deze skill zodra je moet weten wat een stud-welding-programma op de PC bevat, waar de lasparameters (stroom, tijd, ...) NIET staan, hoe programmanummer en lijstpositie samenhangen, of waarom een lasbout-cirkel of klemcontrole een bepaalde grootte heeft. De PLC-kant (SOMM_ST_StudWeldingSettings, PRG_StudWelding) staat hier niet.
---

# BoschertCNC - StudWeldingSettings (`StudWelding.xml`)

`StudWeldingSettings` (`1_Classes/Settings/StudWeldingSettings.cs`, `Program.StudWeldingSettings`) is een lijst van **15 lasboutprogramma's** (`StudWeldingParameter`, in `1_Classes/Settings/Subs/StudWeldingParameter.cs`). Elk programma heeft op de PC maar **twee velden**. De echte lasparameters (bv. stroom, tijd, ...) zitten niet op de PC maar in de PLC-instellingen (`SOMM_ST_StudWeldingSettings`, communicatieklassen, ergens anders beschreven; de PC-usercontrol `UC_StudWeldingSettings` bewerkt die PLC-structuur en hoort dus niet bij dit bestand).

Verwante skills: [[Boschert-LaserMachine--settings-programsettings]], [[Boschert-LaserMachine--executionlist-to-exportfile]] (schrijft `520`), [[Boschert-LaserMachine--create-exportfile]].

## Velden

| Property | Type | Betekenis |
|---|---|---|
| `Comment` | string | Vrije omschrijving van het programma (bv. boutsoort). Wordt in de lijst bij het toevoegen van een lasbout getoond als `01  <comment>` |
| `Diameter` | double | Boutdiameter. Eenheid niet in het scherm getoond (tekeningen zijn in mm, dus vermoedelijk mm - niet bevestigd). Op de PC enkel gebruikt voor weergave en klemcontrole, niet voor het lassen zelf |

## Lijst, programmanummer en indexering

- `StudWeldingParameters` is een `List<StudWeldingParameter>`; `Check()` (ook in de constructor en bij `Load`/`Save`) vult de lijst aan tot **minstens 15** items met lege programma's. Er wordt niets weggesneden bij meer dan 15.
- **Programmanummer = lijstindex + 1** (dus 1..15). `Program.StudWeldingSettings.StudWeldingParameters[program - 1]` is het programma. Alle code controleert `1 <= program <= Count` voor het toegang neemt.
- De 15 gebruikersinvoerblokken in `UC_MachineSettings_Options` zijn `UC_StudWeldingProgram` met `ProgramNr = 1..15` (vast in de designer); bij `OnActivate` wordt het object naar de controls gezet (`ObjectSettings2.PutSettings`), bij `OnDeactivate` teruggeschreven en `StudWeldingSettings.Save()` aangeroepen.
- De PLC valideert het programmanummer in usercode `520` op 1..15 (fout 181 als buiten bereik) - zie de usercode-skill. Een 16e programma op de PC zou dus nooit uitvoerbaar zijn.

## Van instelling tot lasbout op de plaat

1. Operator kiest in `UC_AddShapes` bij het toevoegen van een lasbout-shape een regel in de lijst `lst_StudWelding` (gevuld door `FillStudWeldingList()`); `Shape_StudWelding.Program = SelectedIndex + 1`. Bij het bewerken wordt de lijst op `Program - 1` gezet (buiten bereik: eerste regel).
2. `clsData` maakt uit de shape een figuur (twee cirkels met de programma-`Diameter`) en een `StudWeldingPoint`. Ligt het programmanummer buiten 1..`Count`, dan wordt de shape overgeslagen (`continue`).
3. Bij het genereren van het exportbestand schrijft `PathExecution_ExecuteList` voor elke bout de usercode `520;ID=<id>;P=<programma>;X=<x>;Y=<y>` (na `203;STUD`, tooldeselect `500;ID=0`, evt. `311`, en `201;ID=..`). De PC stuurt dus enkel het **nummer**; de PLC voert het lasprogramma met dat nummer uit.
4. De PC gebruikt `Diameter` verder in `Popup_Clamps` (klemposities): rond elke bout wordt een veiligheidszone `Diameter/2 + lrSafetyDistance` gerekend om te controleren of een klem binnen bereik van de bout valt.

## Regels voor `Diameter` in de code

- Overal `Math.Max(Diameter, 4)`: een waarde kleiner dan 4 wordt als 4 behandeld.
- Is het programmanummer onbekend/buiten bereik (bv. uit een ingelezen G-code-bestand of klemcontrole), dan geldt een standaarddiameter van **10** (`GCodeToPunchingInformation`, `Popup_Clamps`).
- Weergave van de bout: twee cirkels rond het punt met radius `Diameter` en `Diameter - 3` (de `Arc`-constructor krijgt de diameterwaarde als straal; de klemcontrole rekent wel met `Diameter/2`). Dit verschil is zichtbaar bij grote diameters; of het bedoeld is is niet nagevraagd.

## Opslag en laden

| Wat | Waar |
|---|---|
| Bestand | `<ApplicationPath>\Settings\StudWelding.xml` (`FILES.StudWeldingParameters`), XML van `List<StudWeldingParameter>` |
| Laden | `BaseForm.cs` bij opstart: `Program.StudWeldingSettings.Load()` (wist de lijst, laadt, `cp.Check()` per programma, `Check()`) |
| Opslaan | `UC_MachineSettings_Options.OnDeactivate()` (bij verlaten van de Options-pagina in het settingsscherm) |

## Valkuilen

1. Opslaan gebeurt enkel in `OnDeactivate()` bij het **verlaten** van de Options-pagina; er is geen aparte Save-knop (of een crash daarvoor wijzigingen laat verloren gaan is niet getest).
2. Comment en Diameter staan enkel in `StudWelding.xml`; er is geen wijzigingslog zoals bij de snijparameters.
3. Een `Program` in een tekening/job dat verwijst naar een programma dat later hernoemd of verwijderd is, gebruikt gewoon de nieuwe inhoud van die positie; de link is alleen het nummer.
4. De lasparameters zelf (die de kwaliteit van de las bepalen) staan **niet** hier: raadpleeg de PLC-instellingen.

## Geanalyseerd

Bestanden: `BOSHERT_LaserMachine/1_Classes/Settings/StudWeldingSettings.cs`, `1_Classes/Settings/Subs/StudWeldingParameter.cs`, `2_UserControls/Settings/UC_StudWeldingProgram.cs` (+ Designer), `2_UserControls/UC_MachineSettings_Options.cs` (+ Designer), `2_UserControls/Laser/UC_AddShapes.cs` (~282, ~325, ~1069), `1_Classes/Data/clsData.cs` (~932), `1_Classes/Data/MakeShape.cs` (`Shape_StudWelding`), `1_Classes/Subs/GCodeToPunchingInformation.cs` (~206), `1_Classes/Subs/PathExecution_ExecuteList.cs` (`520`), `9_Main/Popup/Cycle/Popup_Clamps.cs` (~882), `BOSCHERT_Common/0_ProgramSettings/Files.cs`. Toestand: branch `develop_4020_Claude`, 2026-09-30.
