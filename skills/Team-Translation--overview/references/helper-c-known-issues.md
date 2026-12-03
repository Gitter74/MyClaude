# Bekende gaten, bugs en scherpe randen (v1.0.0.3)

Vastgesteld door de code te lezen, niet door alles te reproduceren. Waar het om
een duidelijke vergissing gaat staat er **bug**; waar het een bewuste of
historische beperking is staat er **beperking**.

## Blokkerend bij gebruik

### 1. De tool weigert te vertalen zonder `\DEBUG` — **beperking**
`chk_ConvertToSTring_Format` zit in `tbl_Debug`, en
`tbl_Debug.Visible = Program.DebuggingMode` (`MainForm.cs`). De checkbox staat in
de designer niet op `Checked`, dus standaard uit → `ReplaceDollarSignDone` blijft
false → `SetTransFile_Click` toont de waarschuwing en doet niets.
`AUT_Translation_C.csproj.user` zet daarom `StartArguments = \DEBUG`.
*Fix als je wil:* de checkbox uit het debugpaneel halen en default op `true` zetten.

> **Punten 2, 3, 3b en 3c gaan over `CSV_TO_DLL`/`DLL_TO_CSV`. Die keten is
> vervangen door `TranslationManager`** (zie
> [manager-language-files.md](manager-language-files.md)), die de satellite-DLL's per taal
> bouwt met zijn eigen `al.exe`. Repareren heeft dus weinig zin; de analyse staat
> hier alleen zodat je begrijpt wat er staat als je de code opruimt. Weghalen is
> waarschijnlijk netter dan laten staan.

### 2. `CSV_TO_DLL` / `DLL_TO_CSV` vinden hun tools niet — **bug (legacy)**
```csharp
public static string Exe_ResGen => Path_CurrentDir + "\\ResGen.exe";
public static string Exe_al     => Path_CurrentDir + "\\al.exe";
```
maar `ResGen.exe`, `al.exe` en `ildasm.exe` staan in `bin\Debug\temp\`, niet in
`bin\Debug\`. Beide conversies stoppen dus meteen met *"… not found"*.
(`TxtToResxFile` doet het wél goed en gebruikt `temp\ResGen.exe`.)
*Fix:* `Path_Temp` gebruiken in `Exe_ResGen`/`Exe_al`, of de exe's meekopiëren.

### 3. `CSV_TO_DLL` staat hard op cultuur `ro` — **beperking**
`Trans_csv_to_dll.cs` gebruikt `File_rocsv/rotxt/roresx/roresource` en
`al.exe /t:lib /out:… /culture:ro /embed:…`. Elke gebouwde satellite krijgt dus
Roemeens als cultuur en wordt door .NET niet geladen voor een andere taal.
*Fix:* een taalcode-parameter toevoegen (UI-veld of afgeleid van de bestandsnaam)
en die door `PathLocations` en de `al.exe`-aanroep trekken.

### 3b. `CSV_TO_DLL` embedt het verkeerde bestand — **bug**
```csharp
File.Copy(Path_Temp + "\\" + PathLocations.File_roresx,      // ← UIStrings.ro.RESX
          Path_Temp + $"\\{ProjectName}.Resources.UIStrings.ro.resources", true);
al.exe /t:lib /out:… /embed:"…\{ProjectName}.Resources.UIStrings.ro.resources"
```
Er wordt een `.resx` gekopieerd onder een `.resources`-naam en dán ingebed; de
zojuist gemaakte `File_roresource` wordt genegeerd.

Bovendien klopt de **resourcenaam** niet meer met de huidige projectindeling: de
`ResourceManager` in `UIStrings.Designer.cs` zoekt
`<RootNamespace>.Resources.Languages.UIStrings`, terwijl hier
`<ProjectName>.Resources.UIStrings.ro` wordt gebouwd (geen `Languages`, wél een
`.ro`). Wie deze route weer wil gebruiken moet de naam afleiden uit
`PathLocations.Namespace` in plaats van uit `ProjectName`.

### 3c. `CSV_TO_DLL` slaat de eerste regel over, `RESX_TO_CSV` schrijft geen kop — **bug**
`CSV_To_Dll` doet `bool skipfirstrow = true;` op de eerste regel, maar
`RESX_To_CSV` en `DLL_To_CSV` schrijven geen kopregel. De eerste vertaalde tekst
gaat dus stilzwijgend verloren.

### 4. Enkel klassieke (non-SDK) `.csproj` — **beperking**
`_analyseCsProj` leest `<Compile Include>`. Een SDK-style project levert een lege
boom en dus geen enkele tekst.

### 5. `DesignerPropertiesToTranslate` is leeg bij een nieuw project — **bug**
`LoadUserdata()` roept `UserData.Check(true)` (standaarden invullen) alleen aan
in de tak waar `Translation.xml` bestond. In de nieuwe-projecttak is het
`new UserdataParam()` → `Check(false)` → lege lijst. Gevolg: de eerste run vindt
geen designerteksten. Workaround: projectmap kiezen, tool herstarten.
*Fix:* `Check(true)` ook op het nieuwe object aanroepen.

## Correctheid van scan en rewrite

### 6. `.Designer.cs` wordt gelezen als UTF-7 — **bug**
`GetTextDesigner`: `File.ReadAllLines(path, Encoding.UTF7)` terwijl
`GetTextCs` gewoon `File.ReadAllLines(path)` doet. Designerteksten met umlauten,
accenten of een `+` komen verminkt in de resx terecht.

### 7. `IsFilter` krijgt de tekst één keer mét en één keer zónder quotes — **bug**
- `GetTextCs` knipt de aanhalingstekens er eerst af en roept dan `IsFilter` aan;
- `ConvertStringToUIstrings` roept `IsFilter(m.Value, …)` aan, dus **mét** quotes.

De checks `ToCheck.StartsWith("\"\\")` en `StartsWith("\".")` slaan daardoor alleen
aan bij het herschrijven. Een tekst als `"\nHello world"` komt dus wél in de resx
maar wordt nooit in de code vervangen — hij verschijnt daarna als *unused*.

### 8. De hele body van `TranslateComponent()` verdwijnt — **bug met bruikbaar effect**
```csharp
bool DesignerTextToTranslate = true;
foreach (var p in userdata.DesignerPropertiesToTranslate)
    if (!newtext.Contains($".{p} =")) DesignerTextToTranslate = false;
if (DesignerTextToTranslate) File.AppendAllText(path, newtext + …);
```
Dit vraagt dat één regel **alle** properties tegelijk bevat. Met de standaardlijst
van vier is dat nooit waar → alles wat er stond wordt weggegooid. Dat is meestal
gewenst (de body wordt herbouwd), maar handgeschreven regels sneuvelen mee. Met
maar één geconfigureerde property draait het om: dan worden de oude `.Text`-regels
juist bewaard **naast** de nieuwe → duplicaten. De bedoelde logica is
waarschijnlijk `if (!newtext.Contains(...)) → bewaren` met een `any`-test.

### 9. `Translate` herschrijft meer dan de boom — **beperking**
`AnalyseertransFiles` → `GetAllFiles` loopt recursief over `Directory.GetFiles(path,
"*.cs")` vanaf de projectmap. Dus ook `obj\`, `bin\`, backups en bestanden die niet
in de csproj staan. Alleen `UnselectedDir` (de boom) sluit uit. De boom-checkboxen
sturen dus wél de scan, en toevallig ook de rewrite — maar bestanden die niet in
de csproj staan verschijnen niet in de boom en kunnen dus ook niet uitgevinkt
worden.

### 10. Geen transactie bij het herschrijven — **beperking**
Elke rewrite is `File.Delete(path)` gevolgd door een lus met `File.AppendAllText`.
Een exception halverwege laat een half bestand achter. De `try/catch` in
`ConvertProjectToUIstrings` staat bovendien uitgecommentarieerd. Vandaar de
verplichte git-commit vooraf.

### 11. `ResGen.exe` wordt aangeroepen via `cmd.exe` met `WaitForExit(2000)` — **beperking**
Bij een groot project of een trage netwerkschijf kan die timeout te kort zijn; de
tool controleert daarna wel of het uitvoerbestand bestaat en toont de opgevangen
uitvoer. `Trans_csv_to_dll`/`Trans_dll_to_csv` gebruiken zelfs vaste
`Thread.Sleep(500/1000)`.

### 12. Commentaar wordt maar half herkend — **beperking**
`CheckContext` sluit een regel alleen uit als ze **begint** met `//`. Een literal
in commentaar achteraan een coderegel wordt gewoon gevonden en vervangen. Blokcommentaar
`/* … */` wordt helemaal niet herkend.

### 13. Strings over meerdere regels — **beperking**
De scanner werkt per regel. Een verbatim string (`@"…"` over meerdere regels) of
een expressie die over twee regels loopt wordt niet correct herkend.

### 14. Sleutels botsen na 50 tekens — **beperking**
`MakeCsUIstrings` kapt af op 50 tekens; twee lange zinnen die pas daarna
verschillen krijgen `…1` / `…2`. Verandert er later één, dan kan de nummering
verschuiven. Zolang `Show text` de bestaande resx inleest blijven bestaande
sleutels stabiel (`FromResX`), maar het blijft een zwakke plek.

### 15. `ProjectFiles` wordt nooit leeggemaakt in `_analyseCsProj` — **kleine bug**
Alleen `Dirtext_TextChanged` doet `ProjectFiles.Clear()`. Bij meerdere `.csproj` in
één map en een tweede keuze in de popup stapelen de lijsten op.

## Dode / ongebruikte code

- `ProjectAnalyser/UpdateExistingResourceDll.cs` wordt nergens aangeroepen en
  bevat bovendien twee fouten: `if (File.Exists(FilePath)) return false;`
  (omgekeerd) en `newresourcetext = …` in plaats van `+=` in de lus.
- `ProjectAnalyser.Givetext(…)` in `ReplaceStringToUIString.cs` wordt niet gebruikt.
- `FileConversions/Trans_dll_to_txt.cs` staat niet in het conversiemenu.
- De knoppen *Save/Load directory view* en *Save/Load texts* gebruiken
  `BinaryFormatter` — verouderd en in nieuwere .NET-versies geblokkeerd.
- De knop *Generate testlanguage files* staat op `Visible = false`.
- De map `AUT_Translation_C\` in de repo is een oude kopie en zit niet in de `.sln`.

## Als je iets wijzigt

- Test op een **kopie** van een echt project (bv. een clone van `CU_Master`) en
  vergelijk met `git diff`; er zijn geen unit tests.
- De volgorde scan → rewrite deelt code (`GetTextDesigner`, `IsFilter`,
  `TransRegions`): een wijziging aan een filter werkt automatisch in beide
  richtingen door — controleer dat je die symmetrie niet breekt (zie punt 7 voor
  hoe het misgaat).
- Bump `AssemblyVersion` **en** `AssemblyFileVersion` en beschrijf de wijziging in
  de commit-boodschap, beginnend met het versienummer.
