# De pipelines van AUT_TranslationHelper_C, stap voor stap

Alle regelnummers verwijzen naar de stand van versie 1.0.0.3.

## 0. Opstarten en projectanalyse

`MainForm()` → `LoadProgramdata()` (`ProgramData.xml` naast de exe) →
`LoadUserdata()` (`<projectmap>\Translation.xml`) → `StartupTimer` → `AnalyseCsProj`.

```csharp
// MainForm.AnalyseCsProj(path)
if (PathLocations.Path_ProjectDir == path) return;   // ← doet niets als het pad al gezet is
Path_ProjectDir = path;                              // setter reset ProjectName/Namespace/ProjectLanguage
var files = Directory.GetFiles(path).Where(x => x.ToUpper().EndsWith(".CSPROJ"));
// 0 → melding, 1 → direct, >1 → Popup_Selection
```

`_analyseCsProj(file)` doet twee dingen:

1. **`ProjectFiles` vullen** uit `<ItemGroup><Compile Include="…">`.
   Zodra een child van een ItemGroup géén `Compile` is, wordt die hele ItemGroup
   afgebroken (`break`).
2. **Namespace en taalmap afleiden**: zoek `UISTRINGS.DESIGNER.CS` in
   `ProjectFiles`, lees daar de regel die met `namespace ` begint →
   `PathLocations.Namespace`; de map van `UIStrings.resx` →
   `PathLocations.Path_ProjectLanguage`.

`MyProjectTreeview.RefreshTree(ProjectFiles)` bouwt de boom; elke node krijgt het
volledige pad als `Tag`, en `Checked = !UnselectedDir.Contains(pad)`.

---

## 1. `Show text` — `MainForm.getText_Click`

### 1a. `$"…"` → `string.Format(…)` (optioneel, checkbox)

`ProjectAnalyser.Replace_ToString_StringFormat(path)` per aangevinkt niet-designer
`.cs`. Werkwijze per regel:

1. Alle `ToString("…")`-aanroepen worden vervangen door een tijdelijke placeholder
   `@§µ<n>@§µ`, zodat hun formaatstring niet als tekst geldt.
2. De interpolatiestring wordt gematcht met een balanced-group regex die de
   `{…}`-expressies apart vangt:
   ```
   (.*)[^//][^\$]\$"(?:\\"|(?<Open>[{])((?:[^{};]|(?<Open>[{])|(?<-Open>[}]))*?)(?<-Open>[}])(?(Open)(?!))|[^";])*"(.*)
   ```
3. Elke gevangen expressie wordt van achter naar voor vervangen door een index
   (`{0}`, `{1}`, …) en achteraan als argument bijgezet; `$` wordt
   `string.Format(` en er komt een `)` bij.
4. `CheckContext` wordt per expressie gedraaid — staat de interpolatie in een
   uitgesloten context (log, `.Name =`, …) dan blijft de regel ongemoeid.
5. Het bestand wordt alleen weggeschreven als de inhoud effectief veranderde
   (vergelijking via `JsonConvert.SerializeObject`).

⚠ Dit **wijzigt de broncode** al vóór er iets vertaald is. `ReplaceDollarSignDone`
onthoudt dat het gebeurd is; `Translate` weigert zonder die vlag.

### 1b. Bestaande resx inlezen

```
<taalmap>\UIStrings.resx → temp\UIStrings.resx → RESX_To_TXT → temp\UIStrings.txt
```

Elke regel `sleutel=tekst` wordt een `TextItem { FromResX = true, File = "ResX" }`.
Splitsen gebeurt op `=`, waarbij alle extra `=` terug aan de tekst geplakt worden.

### 1c. Gebruik tellen

`ResXImportSortedByLength` = de resx-items gesorteerd op sleutel**lengte,
aflopend** (langste eerst, anders zou `Start` ook in `Start_machine` matchen).
Per aangevinkt niet-designer bestand loopt `CountUsedUIStrings` over de regels en
verhoogt `Used` per gevonden `<Namespace>.UIStrings.<sleutel>`.

Truc voor afgebroken regels: eindigt een regel op de UIStrings-namespace, dan
wordt ze vooraan de volgende regel geplakt voor de telling.

### 1d. Scannen — `ProjectAnalyser.AnalyseProjectFile`

Alleen `.cs`, en alleen als het pad niet in `UnselectedDir` staat.

#### `GetTextCs` (gewone `.cs`)

Per regel:

1. `TransRegions.CheckTransConfig(line)` bijwerken;
2. als `NameSpaceFound`: region- en hoofdmarker toepassen (whitelist/blacklist);
3. line filters;
4. alle literals vangen met
   ```
   ([""'])(?:(?=(\\?))\2.)*?\1
   ```
   (zowel `"…"` als `'…'`), aanhalingstekens afknippen;
5. `IsFilter(tekst, regel, filters)` → zo niet gefilterd: nieuw `TextItem` met
   `UIstringName = MakeCsUIstrings(tekst)`.

#### `GetTextDesigner` (`.Designer.cs`, of de `.cs` zelf als er geen designer is)

- Geeft `null` terug als het bestand geen regel met `" InitializeComponent()"`
  bevat.
- Leest met **`Encoding.UTF7`** (zie known-issues).
- Scant enkel binnen `InitializeComponent()`: vanaf de regel met
  `" InitializeComponent()"` worden `{` en `}` geteld; bij gelijke stand stopt de
  scan.
- Per property uit `DesignerPropertiesToTranslate`:
  ```
  (?:\A\s*)(this|)\.(.*)\.<prop>(\s*=)(?:\s)(.*)
  ```
  groep 2 = controlnaam, groep 4 = waarde. `null;` wordt overgeslagen; de waarde
  wordt van `"` en `";` ontdaan en door `GetCleanedText` gehaald (`\'` → `'`).
- Markers en line filters gelden hier net zo goed.

Beide varianten waarschuwen achteraf over inconsistente `//TRANS`/`//NOTRANS`-
markers, springen naar Visual Studio en zetten de ontbrekende declaratie op het
klembord.

`AnalyseProjectFile` voegt een item alleen toe als `CheckTextAlreadyExist(sleutel)`
false is; anders wordt `Used` van het bestaande item verhoogd.

### 1e. `MakeCsUIstrings` en `CheckUINames`

```csharp
// bestaat er al een TextItem met exact dezelfde Text? → hergebruik die sleutel
// anders: niet-alfanumeriek → '_', afkappen op 50, cijfer vooraan → '_' ervoor,
//         ToLower + eerste letter Upper, en bij botsing een volgnummer erachter
```

`CheckUINames` draait daarna nog eens over de hele lijst: normaliseren
(`FirstLetterToUpper(ToLower())`) en dubbele sleutels nummeren — **behalve** voor
`FromResX`-items, die blijven ongewijzigd.

### 1f. Lijst tonen

`RefreshList()` → `MyTextListView.RefreshLV` met kolommen
`Text | Usage | Context | Path:regel | UIstrings`, en het label
`<totaal>(<n> unused, <n> new)` waarbij *unused* = `Used < 1` en *new* =
`FromResX == false`.

---

## 2. `Translate` — `MainForm.SetTransFile_Click`

Voorwaarden: bevestiging van de commit-vraag, `TextItems.Count > 0`, en
`ReplaceDollarSignDone == true`.

1. **`CreateUIstringsTXT("", false)`** → `TranslationFiles\UIStrings.txt`
   (`sleutel=tekst`; `\'` wordt `'`, een tekst die met een spatie begint krijgt er
   een extra bij omdat ResGen leidende spaties opeet).
2. **`AnalyseertransFiles(projectmap, …)`** → `GetAllFiles` haalt **recursief alle
   `*.cs` onder de projectmap** op (dus ook `obj\`, `bin\` en bestanden die niet in
   de csproj staan) en draait per bestand `ConvertProjectToUIstrings`:
   - staat het pad in `UnselectedDir` → overslaan;
   - `.Designer.cs` → overslaan;
   - anders `ConvertStringToUIstrings` + `SetTextDesingerToUIstrings`.

### `ConvertStringToUIstrings`

Bestand wissen, per regel de markers bijwerken, alle literals matchen, en voor elk
`TextItem` waarvan `Text` hoofdletterongevoelig gelijk is aan de literal:

```csharp
newtext = newtext.Replace(Txt, $"{PathLocations.UIStringNamespace}.{transtext.UIstringName}");
```

Regel per regel weer aanschrijven met `File.AppendAllText`.

### `SetTextDesingerToUIstrings`

1. Zoek de designer: `Path.GetFileName(path).Split('.')` moet exact 2 delen hebben;
   `<naam>_Translations.cs` mapt op `<naam>.Designer.cs`; bestaat die niet, dan
   wordt het bestand zelf gebruikt.
2. `GetTextDesigner` levert de lijst designerteksten. Leeg → niets doen.
3. Zoek `void TranslateComponent(` in de `.cs`. Niet gevonden → melding en stoppen.
4. Bestand herschrijven: de signatuurregel, `{`, dan per designertekst
   ```
   <linkerkant van de designer-toewijzing>= <Namespace>.UIStrings.<sleutel>;
   ```
   (de linkerkant is `Context.Split('=')[0]`, dus alles vóór de eerste `=`),
   eventueel `base.TranslateComponent();` als de signatuur ` override ` bevat, en
   `}`.
5. De **oude body wordt overgeslagen**: elke regel wordt alleen bewaard als ze
   *alle* geconfigureerde designerproperties bevat — met de standaardlijst van
   vier is dat nooit waar, dus de oude inhoud verdwijnt volledig.

### 3. resx en designer genereren — `FileConversions.TxtToResxFile`

Twee `ResGen.exe`-aanroepen in `temp\` (via `cmd.exe`, `WaitForExit(2000)`):

```
ResGen.exe UIStrings.txt  UIStrings.resx
ResGen.exe UIStrings.resx /str:csharp,<namespace>,UIStrings,UIStrings.Designer.cs
```

Resultaat wordt teruggekopieerd naast het bronbestand. Ontbreekt een van de twee
outputs, dan toont de tool de opgevangen stdout/stderr van ResGen.

### 4. Naar het project kopiëren

- alle `*.Designer.cs` in de taalmap verwijderen;
- `UIStrings.resx` + `UIStrings.Designer.cs` kopiëren;
- `CreateUIstringsTXT("zu", false)` + `TxtToResxFile` → `UIStrings.zu.resx`
  kopiëren, en `UIStrings.zu.Designer.cs` **leeg** wegschrijven.

---

## 3. `Undo translation` — `MainForm.but_UIstring_to_text_Click`

Leest `temp\UIStrings.resx` (dus enkel bruikbaar ná een `Show text` in dezelfde
sessie), vult `TextItems`, en draait `UndoUIStrings`:

- `UndoStringToUIstrings`: vervangt `<Namespace>.UIStrings.<sleutel>` door
  `"tekst"`, sleutels van lang naar kort zodat prefixen niet botsen;
- `UndoTextDesingerToUIstrings`: maakt elke `TranslateComponent()`-body leeg.

De `$""`→`string.Format()`-omzetting wordt niet teruggedraaid.

---

## 4. Hulpstukken

**`TransRegions`** — statemachine over de regels:

| Regel bevat | Effect |
|---|---|
| `namespace ` | `NameSpaceFound = true` (pas dán worden markers toegepast) |
| `//TRANSREGION_START` / `_END` | `InRegion` aan/uit |
| `//TRANSMARK=<x>` | whitelist: alleen regels die `<x>` bevatten worden gescand |
| `//NOTRANSMARK=<x>` | blacklist: regels die `<x>` bevatten worden overgeslagen |

De `if/else if`-keten betekent dat een regel met `namespace ` zelf geen marker kan
zetten. Zonder marker geldt de default `MainNoTransMark = "_-_-_-_-_-"`, wat
neerkomt op "alles vertalen".

**`VisualStudioHelper`** — zoekt vensters met "Microsoft Visual Studio" in de
titel (`WindowFunctions.GetOpenWindows`), brengt het gekozen venster naar voren en
stuurt via `SendKeys` `Ctrl+Alt+A` (Command Window) gevolgd door
`Edit.OpenFile "<pad>"` en `Edit.GoTo <regel>`, met het klembord als transport.
Fragiel maar effectief; het oorspronkelijke klembord wordt hersteld.

**`LoadSaveParameters`** — XML-serialisatie. `ProgramData.xml` staat naast de exe,
`Translation.xml` in de projectmap. `LoadUserdata()` roept `UserData.Check(true)`
aan (standaardwaarden invullen) **alleen als het bestand bestond**; anders
`new UserdataParam()` met `Check(false)` en dus lege lijsten.
