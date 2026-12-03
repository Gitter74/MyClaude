# AUT_TranslationHelper — de add-in van binnen

C#-add-in voor Schneider **Machine Expert**, gebouwd door Automotion NV. Ze scant de ST
van het geopende project, herschrijft literals naar `FC_TRANS(id,'tekst')` en beheert de
tekstlijst. Voor wat ze functioneel doet en hoe je ermee werkt:
[helper-plc-project.md](helper-plc-project.md).

**Waar het staat:** de bron in `R:\Tools\AUT_TranslationHelper\`. Er is ook een werkkopie
`R:\Claude tests\AUT_TranslationHelper\` met de drie delen naast elkaar (`pc program\`,
`plc libs\`, `example project\`) — handig om samen te bekijken, maar niet de bron.

**Verwar het niet met `R:\Tools\AUT_TranslationHelper_C`.** Dat is de zustertool
(`AUT_Translation_C.exe`) die hetzelfde doet voor **C#-PC-programma's**: literals worden
`UIStrings`-resourceverwijzingen in plaats van `FC_TRANS`-aanroepen, en de sleutel is daar
de Engelse tekst zelf in plaats van een StringID. Eigen bladen:
[helper-c-project.md](helper-c-project.md) en
[helper-c-internals.md](helper-c-internals.md). Hoe alle vertaaltools samenhangen:
[SKILL.md](../SKILL.md).

## Projectopzet

- .NET **Framework 4.8**, WinForms, **legacy csproj + packages.config**. Bouwt
  `AUT_TranslationHelper.dll`.
- `dotnet build` werkt voor het hoofdproject alleen; zodra er SDK-style projecten naast
  staan (bv. een testproject) heb je de volledige Visual Studio-MSBuild nodig.
- Externe assemblies: `Automotion.SomDeveloperLib` (abstractie over de ME-objectboom),
  `CSLib_Logging`, `CommonToolsLibrary`, `ReleaseNotesLibrary`. Embedded dll's worden bij
  het starten opgelost via een `AssemblyResolve`-handler.

## Entry point en opstart

`ModClasses.Starter.Main(system, projects, onlineObject, libManager, deviceRepo, args)` —
aangeroepen door de scripting-host van ME met de vijf host-objecten.
`Main_Debug(args)` start hem los (alles null) voor debuggen.

- Argumenten (`;`-gescheiden): `/DEBUG`, `/SCRIPTINGDEBUG` — zetten het logniveau.
- Log: map `DVL\` naast de assembly. Programma-instellingen: `<assembly>.actuals`.
- `Frm_TranslationHelper` bouwt een `SomLogicBuilder` uit de host-objecten en roept
  `FindAllSomachineObjects` op. Geen open project → melding + `Application.Exit()`.

## De objectboom

`FindAllSomachineObjects` doet drie dingen:

1. `AUT_TranslationHelper_Settings` zoeken (of aanmaken) en `PLCTranslationSettings.ReadSettings` erop draaien.
2. Uitsluitlijst opbouwen: de settings-POU zelf + alles onder `#Exclude`.
3. De boom aflopen en per knoop van type `APP, POU, ACTION, METHOD, PROJECT, PROPERTY,
   GETSET, FOLDER` een `SomachineObject` maken. Een knoop waarvan de **naam** in de
   uitsluitlijst staat wordt met heel zijn subboom overgeslagen.

**`SomachineObject.Code` en `.Vars` schrijven direct terug.** De setters roepen
`SetSomachCode()` / `SetSomachVars()` aan, die de tekst in het ME-object zetten. Elke
toekenning is dus een echte projectwijziging. Ze staat in het geopende project — pas bij
opslaan in ME staat ze op schijf.

## De scanner (`FindTransTexts`)

De hele truc is **`CleanupCode`**: het maskeert commentaar (`//`, `(* *)`), attributen
(`{ }`, `" "`) en NOTRANSBLOCK-regio's door ze teken voor teken door `*` te vervangen —
**de lengte blijft gelijk**, dus elke index die je in de gemaskeerde code vindt is geldig
in de originele code. `(*NOTRANS*)` en `(*NOTRANSPOU*)` worden expliciet gespaard. Het
algoritme telt geneste `(*` en houdt bij of het binnen quotes zit (met `$'`-escape).

Daarna vier regexfasen die *regio's* opleveren, en één die de literals oplevert:

| Fase | Zoekt | Levert |
|---|---|---|
| 1 | `(ADDTOLIST\|FBDIAG)\((.+?);` | regio's waarin tekst naar de diagnoselijst gaat |
| 2 | `(CONCAT\|MERGESTRINGS)\d?\(([^;]+?);` | regio's die nog omgezet moeten worden |
| 3 | de geconfigureerde transfunctie + `(id,'text' … )` | bestaande `FC_TRANS`-aanroepen, mét ID |
| 4 | `'text'` gevolgd door `(*NOTRANS*)` | expliciet uitgesloten literals |
| 5 | `'((?:\$\'\|[^']\|)*?)'` | **alle** literals |

Elke literal uit fase 5 wordt op index vergeleken met de regio's uit 1–4 en wordt zo een
`TransText` met vlaggen `IsAddToList`, `IsConcat`, `IsNumber`, `IsLongText` (>255) en met
`InfoTransFC` / `InfoNoTrans`. Daaruit volgt de begintoestand:
`InfoTransFC != null` → `Translated`, `InfoNoTrans != null` → `NotTranslated`, anders
`Undecided`. Het ID komt uit de bestaande aanroep, of `"0"`.

`(*NOTRANSPOU*)` wordt zowel in `Code` als in `Vars` gezocht en zet de hele POU op
`NotTranslated`. **Literals worden enkel in `Code` gezocht, niet in `Vars`** — initwaarden
in het declaratieblok vindt de tool dus niet.

## Herschrijven (`UpdatePOUTranslation`)

Drie modi (`ET_TranslationMode`): `Translate`, `OnlyUpdateMarkers` (enkel de
NOTRANS-markers bijwerken — de knop *Update list*), `RemoveMarkers` (*Remove Translation
From Code*).

De lijst `TransTexts` wordt **omgekeerd** doorlopen, zodat een vervanging de indices van
de nog te behandelen teksten niet verschuift. Per tekst bepaalt
`TranslationNeedsUpdate(mode)` of er iets moet gebeuren; `UpdateTranslationTransText`
knipt het buitenste bereik weg (literal + eventuele `FC_TRANS(...)`-omhulling +
eventuele `(*NOTRANS*)`) en schrijft er één van drie dingen voor terug:
`FC_TRANS(<id>,'<tekst>')`, `'<tekst>'(*NOTRANS*)`, of gewoon `'<tekst>'`.

Op POU-niveau wordt daarna `(*NOTRANSPOU*)` toegevoegd of verwijderd — bij voorkeur in
`Vars`, en in `Code` voor acties en voor knopen zonder ouder.

## Concat-omzetting (`ReplaceConcats` + `Extension`)

- `ReplaceConcats` zoekt `MULTICONCAT|CONCAT|MERGESTRINGS` met een balancerende
  haakjes-regex (`(?<Open>[(])` / `(?<-Open>[)])`) en behandelt enkel matches waarin een
  gevonden `TransText` ligt. Hier loopt de vervanging **voorwaarts** met een lopende
  offset.
- `GetStringPartsFromConcatMatch` splitst de argumenten op komma's, maar telt eerst de
  quotes zodat een komma *binnen* een literal geen splitsing veroorzaakt, en verbergt
  haakjes binnen literals tijdelijk als `§+§`/`§-§`. Geneste concats worden recursief
  uitgeplooid.
- `GetFCMakeTextString` bouwt `FC_MakeText<N>('<sjabloon>',<vars>` — **zonder sluithaakje**,
  want de vervanging vervangt alleen tot en met de argumenten en laat het originele
  `)` staan. Literale delen gaan in het sjabloon, andere worden `{n}`. Zijn **alle**
  delen literal, dan worden ze allemaal als variabele behandeld.

## Instellingen-POU (`PLCTranslationSettings`)

`ReadSettings` parseert regels die met `#` beginnen: `#Exclude` (elke volgende regel is
een objectnaam) en `#TransFunction=` (zet `SomachineObject.TransFunction`).
`WriteSettings` genereert `#TranslationInfo` + `#Exclude` terug.

⚠ `WriteSettings` schrijft **`#TransFunction` niet terug** en opent een `(*`-blok dat het
nooit sluit. Wie de vertaalfunctie overschrijft, verliest die instelling bij de eerste
*Update Translation In Code*.

## Bekende gaten en bugs

*(vastgesteld bij het schrijven van dit blad — verifieer voor je erop bouwt)*

- **`_EXT` wordt niet gezet.** `FC_MakeText_EXT`, `FC_GetText` en `FC_GetTextNoTrans`
  komen in **geen enkel** C#-bestand voor; Bart zet ze met de hand. Wil je het
  implementeren: de natuurlijke plaats is in `ReplaceConcats` (na de CONCAT→MakeText-stap)
  én na de `FC_TRANS`-wrapping-lus. Detectie = de **geconfigureerde** transfunctie
  gevolgd door `(` binnen het argumentbereik van de MakeText-aanroep. Eisen: idempotent,
  en **nooit** `_EXT` verwijderen buiten `RemoveMarkers` — een handgeschreven `_EXT` kan
  vertaalde inhoud van elders krijgen die de tool niet ziet.
- **Literals in het declaratieblok worden niet gescand** (`FindTransTexts` leest `Vars`
  enkel voor de POU-marker).
- **Niet-ST-POU's** worden niet ondersteund. Het vlagje `IsNotST` bestaat, maar de
  constructor doet `this.IsNotST = IsNotST;` — een toekenning aan zichzelf, dus het staat
  altijd op `false`.
- **`SortByID` gebruikt `int.Parse`** (`Frm_TranslationHelper.SortByID`). Een niet-numeriek
  ID in de code — bv. `FC_TRANS(c_iMyId,'tekst')` — laat de sortering met een exception
  klappen.
- **De ID-conflictwaarschuwing bij `Save`** (`Frm_CheckTranslationFile.btn_Save_Click`)
  test twee keer `GetAllInstancesWithIdConflicts` (de tweede zou de tekstconflicten
  moeten zijn) en vergelijkt het resultaat van een OK-only `MessageBox` met
  `DialogResult.No` — die tak wordt dus nooit genomen en het bestand wordt altijd
  opgeslagen.

## Waar hoort een wijziging thuis

| Wijziging | Plaats |
|---|---|
| ander detectiegedrag voor literals | `SomachineObject.FindTransTexts` |
| commentaar/markers anders behandelen | `SomachineObject.CleanupCode` |
| wat er in de code geschreven wordt | `SomachineObject.UpdateTranslationTransText` |
| concat-omzetting | `SomachineObject.ReplaceConcats` + `Extension.GetFCMakeTextString` |
| ID-toekenning en conflicten | `Frm_UpdateID` |
| bestandsformaat in/uit | `Frm_TranslationHelper.LoadExistingTransTextFile` / `SaveTransTextFile` |
| projectinstellingen | `PLCTranslationSettings` |
| filters en lijstweergave | `TransTextFilteroptions`, `TransTextListview`, `CustomTransTextFilter` |
