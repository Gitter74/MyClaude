# AUT_TranslationHelper_C — binnenkant

**Repo:** `R:\Tools\AUT_TranslationHelper_C` (git, branch `master`).
**Project:** `AUT_Translation_C.csproj`, C# WinForms, **.NET Framework 4.7.2**,
klassiek csproj met `packages.config`. Assembly + namespace `AUT_Translation_C`.
Huidige versie: **1.0.0.3** (`Properties\AssemblyInfo.cs`).
**Uitvoeren:** `bin\Debug\AUT_Translation_C.exe \DEBUG`.

NuGet: `CsvHelper 15.0.6`, `EnvDTE 16.7`, `Newtonsoft.Json`.
Externe tools die de exe aanroept: `ResGen.exe`, `al.exe`, `ildasm.exe`.

> ⚠ De map `AUT_Translation_C\` **binnen** de repo is een oude, losstaande kopie
> (eigen `MainForm.cs`, `Filehandling.cs`, `CheckTranslationFile.cs`). Ze staat
> niet in de `.sln` en wordt niet gecompileerd. Negeer ze; wijzig er niets.

## Bestandenkaart

| Map / bestand | Rol |
|---|---|
| `Program.cs` | entry point; leest argument `\DEBUG` → `Program.DebuggingMode`; houdt de globale `LoadSaveParameters` |
| `MainForm.cs` (904 r.) | alle UI-logica en de twee knopflows |
| `Files/PathLocations.cs` | statische padden en vaste bestandsnamen (`UIStrings.*`), `Namespace`, `UIStringNamespace`, `Path_ProjectLanguage` |
| `Classes/Settings/ProgramData.cs` | projectmap + historiek → `ProgramData.xml` naast de exe |
| `Classes/Settings/UserdataParam.cs` | boomselectie + 3 filterlijsten → `<project>\Translation.xml` |
| `Classes/Settings/LoadSaveParameters.cs` | XML-serialisatie van beide |
| `Classes/TransRegions.cs` | de `//TRANSMARK=` / `//NOTRANSMARK=` / `//TRANSREGION_*` statemachine |
| `Classes/VisualStudioHelper.cs` | springt naar een bestand+regel in een draaiende VS (via `SendKeys` + Command Window) |
| `ProjectAnalyser/ProjectAnalyser.cs` | het datamodel `TextItem` + `TextItems`-lijst |
| `ProjectAnalyser/GetAllStrings.cs` (432 r.) | **de scanner**: `GetTextCs`, `GetTextDesigner`, `MakeCsUIstrings`, `CheckUINames` |
| `ProjectAnalyser/Filter.cs` | `IsFilter` + `CheckContext` — de ingebakken uitsluitingen |
| `ProjectAnalyser/Replace_ToString_StringFormat.cs` | `$"…"` → `string.Format(…)` |
| `ProjectAnalyser/ReplaceStringToUIString.cs` (254 r.) | **de rewriter**: `ConvertStringToUIstrings` + `SetTextDesingerToUIstrings` |
| `ProjectAnalyser/CreateUIstringsTXT.cs` | `TextItems` → `UIStrings[.<code>].txt` |
| `ProjectAnalyser/UndoUIStrings.cs` | de omgekeerde rewrite |
| `ProjectAnalyser/UpdateExistingResourceDll.cs` | **dode code**, wordt nergens aangeroepen |
| `FileConversions/Trans_*.cs` | de conversies uit het *File conversion*-menu |
| `MyControls/`, `UserControls/`, `FormLayout/`, `Popup/` | UI-bouwstenen (treeview, listview, filterpaneel, kleuren, statuspopup) |

## Het datamodel

```csharp
public class TextItem
{
    public string Text;          // de gevonden tekst, zonder aanhalingstekens
    public string UIstringName;  // de resourcesleutel
    public string Context;       // de volledige codelijn (getrimd)
    public string PropertyName;  // enkel voor designerteksten: "Text", "Title", ...
    public string File;          // volledig pad
    public int    LineNr;
    public int    Used;          // aantal keer gebruikt
    public bool   FromResX;      // kwam uit het bestaande UIStrings.resx
}
```

`ProjectAnalyser.TextItems` is de enige waarheid tussen scan en rewrite.
`FromResX` is de belangrijkste vlag: die items behouden hun sleutel ongewijzigd
(`CheckUINames` slaat ze over), zodat bestaande vertalingen blijven matchen.

## De twee pipelines

Stap-voor-stap met de exacte volgorde en de regexen:
[helper-c-pipeline.md](helper-c-pipeline.md). Samengevat:

**`Show text` (`getText_Click`)**
1. optioneel `Replace_ToString_StringFormat` over elk aangevinkt niet-designer
   `.cs` (**schrijft de broncode al weg**);
2. `<project>\…\UIStrings.resx` → `temp\UIStrings.txt` → `TextItems` met
   `FromResX = true`;
3. tel het gebruik van elke bestaande sleutel in de code (`CountUsedUIStrings`);
4. `AnalyseProjectFile` per aangevinkt bestand → nieuwe `TextItem`s;
5. `CheckUINames` (normaliseren + ontdubbelen) → lijst tonen.

**`Translate` (`SetTransFile_Click`)**
1. `CreateUIstringsTXT("")` → `TranslationFiles\UIStrings.txt`;
2. `AnalyseertransFiles` → **recursief alle `.cs` onder de projectmap**
   herschrijven (`ConvertStringToUIstrings` + `SetTextDesingerToUIstrings`);
3. `TxtToResxFile` → `ResGen.exe` maakt `.resx` en `.Designer.cs`;
4. kopiëren naar de taalmap van het project (alle `*.Designer.cs` daar worden
   eerst verwijderd);
5. hetzelfde voor `UIStrings.zu.*`, met een **lege** `UIStrings.zu.Designer.cs`.

## Vaste ontwerpkeuzes (verander die niet zonder reden)

- **Regel voor regel, geen parser.** Alles gebeurt met `File.ReadAllLines` +
  regex per regel. Een string over twee regels wordt niet herkend; commentaar
  wordt alleen herkend als de regel met `//` *begint*.
- **Herschrijven = bestand wissen en regel per regel weer aanschrijven**
  (`File.Delete` + `File.AppendAllText` in een lus). Er is geen transactie: crasht
  de tool halverwege, dan is het bestand afgekapt. Vandaar de verplichte commit.
- **De `.Designer.cs` wordt nooit herschreven.** De Engelse tekst blijft daar als
  default staan; `TranslateComponent()` overschrijft ze bij runtime.
- **De body van `TranslateComponent()` wordt integraal weggegooid en opnieuw
  gegenereerd.** Alleen `base.TranslateComponent()` wordt teruggezet, en enkel als
  de signatuur ` override ` bevat.
- **De sleutel wordt uit de tekst afgeleid**, niet uit een teller. Zie
  `MakeCsUIstrings` en het detailblad
  [helper-c-files-and-languages.md](helper-c-files-and-languages.md).

## Bekende gaten en bugs

Volledige lijst met code-verwijzingen:
[helper-c-known-issues.md](helper-c-known-issues.md). De vier die je het
snelst tegenkomt:

1. **`CSV_TO_DLL`/`DLL_TO_CSV` zijn stuk én overbodig** (cultuur hard op `ro`,
   `ResGen.exe`/`al.exe` in de verkeerde map gezocht). Het bouwen van vertaalde
   satellite-DLL's is overgenomen door `TranslationManager` →
   [manager-language-files.md](manager-language-files.md). Kandidaat om te verwijderen.
2. **Enkel klassieke (non-SDK) csproj** — SDK-style projecten geven een lege boom.
3. **`DesignerPropertiesToTranslate` blijft leeg bij een nieuw project** tot je de
   tool één keer herstart.
4. **Designerbestanden worden gelezen met `Encoding.UTF7`** — dat verminkt
   niet-ASCII tekens en `+`.

## Bouwen en uitbrengen

Openen met Visual Studio 2022 (`AUT_Translation_C.sln`), bouwen in Debug. Er is
geen installer: de teamleden draaien rechtstreeks `bin\Debug\AUT_Translation_C.exe`
op de netwerkschijf. Bij een release:

1. `AssemblyVersion` én `AssemblyFileVersion` in `Properties\AssemblyInfo.cs`
   bumpen (patch = vierde cijfer, zoals `1.0.0.3`);
2. bouwen, en controleren dat `bin\Debug\temp\` nog `ResGen.exe`, `al.exe` en
   `ildasm.exe` bevat (die staan niet in git-tracked output);
3. committen met een boodschap die begint met de versie en per punt opsomt wat er
   wijzigde — dat is de bestaande gewoonte in dit repo en er is geen apart
   changelog-bestand.

## Naburige bladen

- **Gebruik van deze tool** → [helper-c-project.md](helper-c-project.md)
- **De talen zelf** (satellite-DLL's, vertalen, Excel) →
  [manager-language-files.md](manager-language-files.md) · [manager-internals.md](manager-internals.md)
- **Hoe de drie vertaaltools samenhangen** → [SKILL.md](../SKILL.md)
- **De PLC-tegenhanger** → [helper-plc-internals.md](helper-plc-internals.md)
