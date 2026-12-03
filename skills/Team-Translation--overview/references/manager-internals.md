# TranslationManager — de tool van binnen

WPF-tool die de taalmappen van een PC/PLC-programma beheert. Wat ze functioneel doet en
hoe je ermee werkt: [manager-language-files.md](manager-language-files.md).

Broncode: `R:\Claude tests\Translationmanager\TranslationManager` (git, versie **1.0.0**).
Een testopstelling met een echte `Languages`-map (<Klant>) staat een niveau hoger.

## Projectopzet

- **.NET 9 WPF**, SDK-style csproj, `Nullable` en `ImplicitUsings` aan, `LangVersion
  latest`. Geen MVVM-framework: `ObservableObjectBase` en `RelayCommand` staan in
  `Helpers\`.
- NuGet: **ClosedXML** (Excel), **System.Resources.Extensions**,
  **System.Text.Encoding.CodePages** (nodig voor codepage 1252 op .NET Core).
- Twee mappen worden **naast** de exe meegeleverd in plaats van embedded:
  `Help programs\` (`al.exe`, plus een ongebruikte `ResGen.exe`/`ildasm.exe`) en
  `Cultures\` (de vlag-PNG's). Paden zitten hard in `Services\BundledPaths.cs` en zijn
  bewust niet instelbaar.
- **Publiceren**: `dotnet publish -p:PublishProfile=Portable` → één self-contained
  `TranslationManager.exe` (win-x64, single-file, gecomprimeerd) in
  `bin\Publish\Portable\`. De csproj heeft daarvoor een `CopyBundledFoldersAfterPublish`-
  target: de standaard publish-pipeline laat de .exe's uit `Help programs\` vallen, dus
  die worden er na afloop zelf in gekopieerd. Sloop dat target niet — zonder `al.exe`
  kan de tool geen enkele DLL meer schrijven.
- `App.xaml.cs` zet een vaste **AppUserModelID** zodat de taakbalk het juiste icoon
  pakt; `MainWindow` laadt daarnaast alle frames uit `app.ico` (anders vult WPF maar één
  van de twee icoonslots).

## Laagindeling

```
Views  (XAML + code-behind)   ← dialogen, kolomopbouw, sorteren
  ↓
ViewModels\MainViewModel      ← rijen, filters, dirty-tracking, commando's
  ↓
Services\TranslationStore     ← laadt/bewaart, houdt de ruwe data
  ├─ LanguageScanner          ← mappen → talen + bundles
  ├─ PlcFileService           ← *.plc.txt / *.plc.wtxt lezen+schrijven
  ├─ DllResourceReader/Writer ← *.resources.dll lezen+schrijven
  └─ FlagService              ← vlaggen uit Cultures\ bijzetten
Models                        ← ResourceBundle, TranslationRow/Cell, MergedRow/Cell, ImportChange
```

`ExcelService` en `SyncService` staan náást de store: ze produceren een **plan** (een
lijst `ImportChange` + structurele toevoegingen) dat de ViewModel daarna toepast. Geen
van beide muteert zelf iets.

## Het datamodel

Twee niveaus, bewust gescheiden:

```
TranslationStore.Data : Bundle → taal → sleutel → waarde     (ruw, wat op schijf staat)
              ↓ BuildRows()
MainViewModel.Rows    : List<TranslationRow>                  (één per bundle+sleutel)
                          └ Cells : TranslationCell per taal  (bindbaar, met vlaggen)
MainViewModel.MergedRows : gegroepeerd op identieke zu-waarde (edit mode)
                          └ MergedCell schrijft door naar alle bronnen
```

- **Sleutels zijn de vereniging over alle talen** van een bundle — een sleutel die alleen
  in `de` bestaat krijgt dus ook een rij, met een lege (`IsMissing`) `zu`-cel.
- `TranslationRow.RecomputeFlags()` bepaalt per cel `IsMissing` (waarde is `null`) en
  `IsUntranslated` (niet-referentie, niet-null, exact gelijk aan de referentiewaarde).
  Die twee sturen rechtstreeks de celkleuren.
- `MergedCell.Value` lees je van de **eerste** broncel; schrijven fant uit naar alle
  bronnen. `IsUntranslated` is een *all*, `IsMissing` een *any*.
- **Dirty-tracking is per bundle** (`_dirtyBundles`). `OnCellChanged` zoekt de rij van de
  gewijzigde cel op en markeert diens bundle.

## Lezen

`LanguageScanner.Scan` loopt de directe submappen af. Een map telt alleen mee als de naam
in `_knownCultures` zit — de set uit `CultureInfo.GetCultures(AllCultures)`. Dat is
opzettelijk strenger dan `GetCultureInfo`, dat elke BCP-47-vormige string aanvaardt en
een map `Log` als cultuur zou synthetiseren.

`ClassifyFile` kent vier patronen: `.plc.txt`, `.plc.wtxt`, `.resources.dll` en
`.resources.dlls`. PLC-bundles heten `<naam>.plc`, DLL-bundles `<assembly>`. `.txt` en
`.wtxt` van dezelfde naam vallen in dezelfde `ResourceBundle`; het `FileFormat` hangt aan
de `BundleFile` **per taal**.

`DllResourceReader` doet `Assembly.Load(File.ReadAllBytes(...))` — bewust via een buffer,
zodat het bestand op schijf niet gelockt wordt — zoekt de eerste manifest-resource die op
`.resources` eindigt, en leest die met `ResourceReader`. Naast de strings wordt de
**metadata** (versie, cultuur, titel, company, copyright, …) én de exacte
resource-stream-naam bewaard: die heeft de writer straks nodig.

`TranslationStore` bewaart per bundle één `AssemblyMetadataInfo` als **template**, bij
voorkeur die van `zu`. Leesfouten worden niet gegooid maar als
`perLang[lang]["__ERROR__"] = "Failed to read …"` opgeslagen — daardoor verschijnt een
kapot bestand als een rij met sleutel `__ERROR__` in het raster. Dat is het enige signaal.

## Schrijven

`TranslationStore.SaveLanguage(bundle, taal, entries, preferredFormat?)`:

- **PLC** — het formaat van een bestaand bestand wordt altijd behouden. Bestaat het nog
  niet, dan `preferredFormat` (gebruikt bij het kopiëren van een taal), en anders
  **`PlcWideText`**. Entries worden gesorteerd (numerieke sleutels op getal, dan
  ordinaal) en als `sleutel;waarde\r\n` weggeschreven in cp1252 of UTF-16.
- **DLL** — `DllResourceWriter` schrijft de strings met `ResourceWriter` naar een tijdelijk
  bestand waarvan de **bestandsnaam gelijk is aan de gewenste stream-naam** (al.exe leidt
  de stream-naam daaruit af), roept dan `al.exe` aan met `/target:lib /culture:<code>
  /out:… /embed:<file>,<naam>` plus de metadata van de template, en ruimt de temp-map op.
  `TransposeResourceCulture` vervangt daarbij het cultuursegment in de stream-naam
  (`Foo.zu.resources` → `Foo.de.resources`). De **exit code van al.exe wordt
  gecontroleerd** en de volledige argumentenlijst gaat mee in de exception.

`MainViewModel.SaveDirty` bouwt per dirty bundle een `taal → sleutel → waarde` uit de
levende cellen (cellen met `null` slaat het over) en roept `SaveLanguage` aan **voor elke
taal**. Dat is de reden dat één celwijziging het bestand van alle talen herschrijft.

## Excel

`ExcelService.Export` schrijft altijd de **merged** rijen met de zichtbare talen, met de
celkleuren uit het raster, bevroren kop en eerste twee kolommen.

`ExcelService.PreviewImport` bouwt twee indexen over de doelrijen — op **`zu`-waarde**
(primair, want een merged export heeft `"3 bundles"` in kolom A) en op **(Bundle, Key)**
(fallback) — en levert een `ImportPlan`. Per cel:

- gelijk → `Unchanged`;
- de referentiekolom of een cel die nog gelijk was aan `zu` → `IsAutoApply = true`;
- anders een reviewbare `ImportChange`.

Taalkolommen die lokaal niet bestaan komen apart terug als `NewLanguageImport` en worden
door `MainWindow.OnImportExcel` als nieuwe taal weggeschreven (formaat = dat van `zu`).
`ImportPreviewDialog` toont alleen de niet-auto-apply-wijzigingen.

## Sync

`SyncService.Preview` laadt de andere map in een **tweede `TranslationStore`** en levert
een `SyncPlan` met drie soorten werk: cel-wijzigingen (deels auto), `FilesToCopy` (nieuwe
bundles/talen, letterlijk kopiëren) en `KeyMerges` (nieuwe sleutels in een bestaand
bestand). Kernbegrippen:

- `IsReal(value, ref)` — niet leeg én niet gelijk aan de referentie. Bepaalt of iets een
  echte vertaling is; enkel *echt vs. echt* wordt een conflict.
- `ValuesEqual` vergelijkt met `TrimEnd()`, omdat de PLC-parser spaties op het einde
  bewaart en die anders valse conflicten geven.
- `DedupReviewable` klapt conflicten met dezelfde (taal, huidige waarde, andere waarde)
  samen tot één keuze die naar alle betrokken cellen fant.

`MainViewModel.ApplySync` past toe, roept meteen `SaveDirty()` aan, schrijft de merges,
kopieert de bestanden (**overschrijvend**) en herlaadt. Er is dus geen tussenstap meer
waarop je nog kan afzien.

## De DataGrid

Kolommen worden **in code** opgebouwd (`MainWindow.RebuildColumns`), omdat het aantal
taalkolommen pas bij het laden bekend is. Per taal een `DataGridTemplateColumn` met een
`FrameworkElementFactory` voor lees- en bewerkmodus, en een `CellStyle` met drie
`DataTrigger`s op `Cells[i].IsReference/IsMissing/IsUntranslated`. De binding is
**op index** (`Cells[3].Value`) — daarom moet de volgorde van `Languages` en van de
cellen in elke rij identiek blijven; `_sortMeta` houdt per kolom bij welke index het is.

Sorteren is volledig zelf gedaan: `OnGridSorting` zet `e.Handled = true` (de
`SortMemberPath` is een dummy `_lang0` die WPF anders als property-pad zou lezen en
crashen) en hangt een `RowComparer` als `CustomSort` aan de `ListCollectionView`. De
sorteertoestand wordt gewist zodra de `ItemsSource` wisselt tussen de gewone en de merged
view.

Filteren gebeurt via `ICollectionView.Filter` op beide views tegelijk (bundle-selectie,
zoektekst, "untranslated only"). Rij- en kolomvirtualisatie staan aan, met twee bevroren
kolommen.

## Instellingen

`SettingsService` bewaart `%LocalAppData%\TranslationManager\settings.json` met alleen:
het pad naar de `Languages`-map, en de **verborgen** bundles en talen (bewust "hidden" en
niet "visible", zodat iets nieuws na een upgrade zichtbaar is). Bestaat het opgeslagen
pad niet meer, dan wordt het gewist en zoekt `AutoDetectLanguagesRoot` vanaf de exe
omhoog naar de eerste map `Languages`.

## Bekende gaten en valkuilen

Vastgesteld bij het lezen van de code, versie 1.0.0:

1. **Er is geen enkele backup.** Geen zip, geen `.bak`. `RemoveLanguage` doet meteen
   `Directory.Delete(recursive)` en `ApplySync` kopieert overschrijvend.
2. **Opslaan maakt bestanden aan die er niet waren.** `SaveDirty` schrijft elke dirty
   bundle voor élke taal; had een taal voor die bundle nog geen bestand, dan komt er één
   bij — voor PLC standaard **UTF-16 `.plc.wtxt`**, wat de <Klant>-upload niet
   meeneemt. Waren alle cellen leeg, dan is het bestand zelfs leeg.
3. **`.resources.dlls` wordt gelezen maar nooit geschreven.** `ClassifyFile` aanvaardt de
   variant met `s`; `ResolveTargetPath` schrijft altijd `.resources.dll`. Na een save
   staan er twee bestanden voor dezelfde bundle in dezelfde taalmap en beslist de
   enumeratievolgorde welk er bij het herladen wint.
4. **Geen waarschuwing bij afsluiten met onbewaarde wijzigingen.** `MainWindow` heeft geen
   `Closing`-handler; alleen de statusbalk toont de dirty-vlag.
5. **Tekenverlies bij codepage 1252 gaat stil.** `PlcFileService.Write` codeert zonder
   controle; tekens buiten 1252 worden vraagtekens. Er is geen validatie en geen
   "deze taal zou UNICODE moeten zijn"-melding.
6. **`OnCellChanged` zoekt de rij lineair op** (`Rows.FirstOrDefault(r =>
   r.Cells.Contains(c))`). In edit mode fant één bewerking uit naar N broncellen, dus N
   volledige scans over duizenden rijen. Merkbaar traag bij grote sets; een
   `cell → row`-dictionary lost het op.
7. **`Assembly.Load(byte[])` laadt in de default context en lost nooit.** Elke *Reload*
   laadt alle satellite-DLL's opnieuw in het proces; het geheugen groeit monotoon. Voor
   het huidige gebruik (enkele tientallen DLL's) onschadelijk, maar het is de reden om
   niet te gaan pollen.
8. **De Excel-import matcht primair op `zu`-waarde.** Twee rijen met identieke `zu` maar
   bewust verschillende vertalingen worden als één groep behandeld — consistent met de
   merge-semantiek van edit mode, maar het betekent dat zulke rijen na een export/import-
   ronde gelijkgetrokken worden.
9. `SyncService` geeft de dialoog `unknown: 0` mee; die teller slaat alleen op de
   Excel-import en is bij een sync betekenisloos.

## Uitbrengen

Bump `<Version>` in `TranslationManager.csproj` (het Settings-scherm toont
`AssemblyInformationalVersion`), publiceer met het **Portable**-profiel, en controleer dat
`Help programs\al.exe` en `Cultures\` naast de exe staan — zonder die twee start de tool
wel, maar kan ze geen DLL schrijven en geen vlaggen zetten.
