---
name: Team-Som2Modbus--conversion
description: Het PC-programma Som2Modbus gebruiken en onderhouden — uit een ME-`.export` de Modbus-adressen van communicatiestructuren berekenen en een koppelbestand maken voor Vijeo Designer, EOTE of een PC-programma (C#/DLL).
when_to_use: PLC↔HMI/PC-communicatiestructuur maken/wijzigen (VJD/EOTE, C#-klasse), verschoven adressen, dummy-variabelen, "Convert Only @", SoM/SoMM, %MW0+UnitId, library ontbreekt; werk aan de Som2Modbus-code.
---

# Som2Modbus — van PLC-export naar koppelbestand

Som2Modbus leest een **export van een Machine Expert-project**, bouwt daaruit de volledige
typeboom op (aliassen, constanten, enumeraties, structuren, POU's, libraries), berekent voor
elke gevraagde structuur de **Modbus-woordadressen**, en schrijft dat weg als een
koppelbestand voor het doel dat je kiest.

```
  ME-project ──(export)──▶ *.export ──▶ ┌──────────────┐──▶ *_VJDImport.csv   (Vijeo Designer)
                                        │  Som2Modbus  │──▶ *_VJDImport.csv   (EOTE, tab-gescheiden)
  jij vult in ─────────────────────────▶│              │──▶ SOMM_*.cs         (C#-broncode)
  "Variables to Convert"                └──────────────┘──▶ <naam>.dll        (C#-library)
```

De PLC zet de structuur op een `%MW`-adres; Som2Modbus rekent van dat basisadres uit waar
elk lid van elke geneste structuur terechtkomt en geeft die adressenlijst aan de andere kant.

## De vaste werkvolgorde

1. **Exporteer het PLC-programma** uit ME naar een `.export` — met de DUT's van de structuren,
   de GVL's met de constanten en (voor *Analyse*) de POU's.
2. **Kies het exportbestand** (`ExportFile`). Met `LoadFile` → `LoadFolder` geef je een map op
   en pikt **Load last** het meest recente `.export`-bestand eruit.
3. **Vul "Variables to Convert" in**: één regel per structuurinstantie met haar `%MW`-adres.
4. **Kies het uitvoertype** en vul het kader eronder in.
5. **Convert.** Log, foutenlijst en overlaptest verschijnen onderaan.

- Instellingen gaan bij elke conversie naar `Som2Modbus.xml` **naast het exe**; *File → Save As*
  bewaart een instellingenbestand per project (laatste vijf in het File-menu). Gangbare aanpak:
  **een eigen kopie van het programma per doelproject**, in de projectmap.
- **Knop in Machine Expert**: leest `AUT_Som2Modbus_Settings` uit het PLC-project (exclude from
  build), bouwt, exporteert en opent Som2Modbus ingevuld of converteert onbewaakt; wijzigingen
  gaan bij het sluiten terug in het project. Installeren:
  `R:\Tools\AUT_Claude\AUT_Claude\Script Commands\Som2Modbus\Install.bat` (zie de `README.md` ernaast).
- **SoM** = M2xx (M241/M251/M262), **SoMM** = motion (LMC Eco/Pro). ⚠️ In de huidige code
  verandert die keuze **niets** aan het resultaat (de generator lijnt altijd uit op max. 32 bit);
  ze wordt enkel bewaard. Achtergrond: `references/internals.md`.

## Variables to Convert

```
stMachineData  AT %MW1000 : ST_MachineData
astAxis        AT %MW2000 : ARRAY[0..7] OF ST_Axis   |Group=Fast, UnitID=2|
stRecipe       AT %MW3000 : ST_Recipe                |Read=0, Write=0|
// een regel die met // begint wordt overgeslagen
```

Adres ook als `%MB` (÷2), `%MD` (×2), `%ML` (×4); zonder `AT …` = 0. Opties tussen `|…|`:
`Read=`, `Write=`, `Auto=`, `Group=`, `UnitID=`. Array-grenzen hier enkel als letterlijke getallen.

> **Op een PacDrive/LMC krijgt elke structuur meestal `AT %MW0` met een eigen `UnitId`.** De PLC
> registreert per structuur een datapointer onder een unit-id
> (`PRG_PD3ControlComm.AddDataPointer(254,'',ADR(G_stMachine),SIZEOF(G_stMachine),0,0)`); elke
> unit-id is een eigen adresruimte vanaf woord 0. Op een echt `%MW`-adres (M2xx) volstaat één unit-id.

## De zes uitvoertypes

| Knop | Wat het maakt | Waar |
|---|---|---|
| **VJD** | importbestand voor Vijeo Designer (CSV, `;`) — daarna zelf importeren in het VJD-project | `<map van de export>\<naam>_VJDImport.csv` |
| **EOTE** | importbestand voor EcoStruxure Operator Terminal Expert (tab-gescheiden) | zelfde bestandsnaam `…_VJDImport.csv` |
| **C# code** | de `SOMM_*.cs`-bronbestanden voor een PC-programma | de opgegeven *Output directory* |
| **C# library** | dezelfde klassen, meteen gecompileerd tot een DLL | het opgegeven *DLL filename* |
| **Analyse** | geen bestand — markeert welke POU's, FB's en acties écht aangeroepen worden | enkel op het scherm |
| **Library** | leest de export in voor *File → Save Library* als `.SoM2MLib` | `<exe-map>\Libraries` |

**VJD** en **EOTE** werken zonder licentie; de rest vraagt `SoM2Modbus.lic` naast het exe of een
hardwaresleutel (anders onzichtbaar of "License error"). *C# code* en *Analyse*
verschijnen pas met `/EXPERT`. Gegenereerde C# heeft **`ControllerComm.dll`** nodig.

## Markers in de PLC-code (regelcommentaar op een structuurlid)

| Marker | Effect |
|---|---|
| `//@` | lid telt als "geselecteerd"; met **Convert Only @** gaan enkel deze leden mee (een structuur met minstens één gemarkeerd lid telt zelf ook mee) |
| `//@TOBITS` | lid wordt uitgeklapt naar losse bits: `ARRAY[1..<aantal bits>] OF BIT` |

> ⚠️ **`@` moet onmiddellijk op `//` volgen.** `// @` en `(*@ … *)` worden niet herkend.
> `@TOBITS` daarentegen wordt hoofdletterongevoelig ergens in het commentaar gezocht
> (`//@tobits`, `// status @ToBits` en een blokcommentaar werken alle drie).

## Een structuur ontwerpen om te communiceren

Som2Modbus **rekent de adressen zelf uit**; waar dat afwijkt van de PLC-compiler schuift alles op.
- **Laat elke structuur op een even aantal bytes eindigen** (desnoods `byDummy : BYTE;` als laatste lid).
- **Groepeer per grootte**: eerst `LREAL`/`REAL`/`DINT`, dan `INT`/`WORD`, dan `BYTE`/`BOOL`.
- **Meet na** na elke wijziging: de C#-klasse toont het bit-offset per lid, de VJD-CSV `%MW`+bit.
- Loopt het toch mis: een **dummy-variabele** is de beproefde noodoplossing → `references/uitlijning-en-dummies.md`.

## Valkuilen

| Symptoom | Oorzaak |
|---|---|
| `Could not find variabetype '<type>'` | type niet in de export, of de `.SoM2MLib` van zijn library ontbreekt |
| Een structuurlid ontbreekt in het importbestand | **Convert Only @** staat aan en het lid heeft geen `//@` |
| `… overlaps with …` na de conversie | twee regels delen woordadressen; de test blokkeert de conversie niet |
| `Some indexes of variable 'x' have been skipped` | array begint niet op 0; VJD ondersteunt enkel arrays vanaf 0 |
| `… of type 'String' cannot be placed at a BYTE-address` | `STRING` op een oneven byte; verschuif het lid of het basisadres |
| **Waarden kloppen vanaf een bepaald lid niet meer** | adresberekening loopt uit de pas met de compiler → offsets nameten, dummy → `references/uitlijning-en-dummies.md` |
| Array-grenzen in *Variables to Convert* worden 0 | daar enkel letterlijke getallen, geen constanten (binnen de structuren wel) |
| De C#-klasse mist een variabele | `Auto=0` (met `Read=0 Write=0`) — wel nog in de VJD/EOTE-export |
| `/C`, `/EXPERT` doen niets (venster blijft open) | gestart vanuit Git Bash (MSYS maakt van `/C` een pad) → PowerShell/cmd of `MSYS_NO_PATHCONV=1` |

## Referenties

| Bestand | Lees wanneer |
|---|---|
| `references/variables-to-convert.md` | je de invoerlijst opstelt: volledige syntax, alle opties en hun valkuilen |
| `references/opties-libraries-commandoregel.md` | je opties per uitvoertype zet, met libraries (`.SoM2MLib`, globale parameters) werkt, het rasterscherm gebruikt, of Som2Modbus vanuit een script/commandoregel start |
| `references/generated-csharp.md` | je de gegenereerde C# in een PC-programma gebruikt (klassenamen, `BaseAddress`, `ReadType`/`WriteType`, indexers, `PLCInfo`) |
| `references/export-formats.md` | je de kolomindeling van de VJD-CSV, het `.VJDDataTypes`-XML of het EOTE-bestand nodig hebt |
| `references/uitlijning-en-dummies.md` | waarden verschuiven vanaf een lid, of je wil weten waarvoor een dummy-variabele dient |
| `references/voorbeeld-cu-master.md` | je een volledig uitgewerkt geval wil: LMC → PC-programma `CU_Master`, van GVL en `AddDataPointer` tot `Program.Plc.…` |

**Enkel nodig bij werk aan de tool zelf** (broncode `R:\Tools\AUT_SOM2Modbus_V2`: bug zoeken/fixen,
uitvoertype toevoegen, bouwen en uitbrengen):

| Bestand | Lees wanneer |
|---|---|
| `references/internals.md` | eerst: projectopzet, bestandenkaart, verloop van een conversie, decoder (TypeGuid's), lui datamodel, generatoren, licentie, bekende gaten, `/SAVEONEXIT` + `/VALIDATE`, bouwen zonder prebuild-stap (x86, `SetReleaseNotes.exe`) |
| `references/internals-addressing.md` | hoe groottes en offsets berekend worden, de uitlijnregels |
| `references/internals-adresberekening-onderzoek.md` | de verschoven adressen: wat vaststaat, wat een aanname is, waarom geen uitlijningsprofiel per machine, meten met `/VALIDATE` (`_Offsets.csv`, `_OffsetProbe.st`) |
| `references/internals-automatiseren-me-script.md` | het ME-script dat bouwen → exporteren → converteren tot één actie maakt |
| `references/internals-code-doorlichting.md` | de volledige doorlichting met bestand+regelnummer; ook "centraal in Program Files?" (nee) en "waarom traag?" (namespace-permutaties) |

---
*Versie 1.0.2 — historiek: [RELEASENOTES.md](RELEASENOTES.md)*
