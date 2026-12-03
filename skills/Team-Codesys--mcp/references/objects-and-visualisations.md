# Objectboom & visualisaties (import/export_native, move/remove, visu-content)

## Objecten kopiëren tussen projecten — `export_native` / `import_native` (RunScript)

**Tools:** `ExportNativeObject(path, file)` exporteert een object mét alle descendants; `ImportNativeObject(path, file, replace)` importeert in de parent van `path` (met `replace=true` wordt een bestaand object vervangen en behoudt het zijn GUID; `replace=false` faalt meteen als het al bestaat). `MoveObject` / `RemoveObject` / `ListObjects` werken op volledige boompaden. Gebruik die eerst; de scripting-API hieronder is de terugval en de achtergrond:

- **`proj.export_native(objects, path)`** — schrijft native XML op volle fideliteit (incl. visualisaties). **Recurseert NIET** — geef de **platgeslagen descendant-lijst** mee, niet enkel de map (op SoMM 4.41 werkt ook `recursive=True`). **Een bestaand exportbestand geeft een ME-dialoog "The export file is already existing … Do you want to overwrite it?"** De MCP klikt die weg, maar in een lus per object komt die dialoog duizenden keren terug. Dat neemt het scherm van de gebruiker over en kan de instantie laten crashen (gezien met 3 instanties tegelijk). **Verwijder het bestand altijd vóór elke export, of gebruik per object een nieuwe bestandsnaam.** De POU-oproepen onder een taak (`Task Configuration;<taak>;<POU>`) laten zich niet exporteren: gebruik `GetTasks`.
- **`proj.import_native(path)`** — reconstrueert de subtree, maar:
  - **droppt het topobject in de project-ROOT**, en het geïmporteerde object z'n `.parent` geeft de `ScriptProject` terug (misleidend — niet de bevattende map).
  - **MERGET in een gelijknamige map** → `obj.remove()` de oude gelijknamige map EERST, anders krijg je duplicaten (een testimport gaf 342 objecten / duplicaat-tak).

**Recept (gevalideerd, bv. de M2xx gedeelde-map-overdracht):**
1. Verzamel alle descendants in één platte lijst; verwijder het exportbestand als het bestaat.
2. Op het doel: `obj.remove()` de oude gelijknamige map.
3. `import_native(path)`.
4. Vind het ECHTE doelmap-object (wandel de boom, match een map via een gekend kind-object) en `obj.move(map)`.
5. Verifieer de eindplaatsing (`ListVisualisations` + de kinderen van de map oplijsten).

**De echte signatuur** (ME 2.2): `import_native(filename | filenames, filter, handler)` — het tweede
argument is een `NativeImportFilter` (of `None`), **geen doelmap**. Een handler erft van
`NativeImportHandler` en heeft alle drie de methodes nodig: `conflict(self, name, existing, newguid)` →
`NativeImportResolve.replace | skip | cancel` (niet `ConflictResolve`), `progress(self, name, obj, exc)`,
`skipped(self, list)`. Met `replace` in de handler, terwijl het origineel bleef staan, kwam er een kopie
met een nieuwe GUID in de project-root bij.

Dat geldt voor `import_native` met een eigen handler in een RunScript. De MCP-tool
`ImportNativeObject(path, file, replace=true)` is een andere route: die vervangt het bestaande object en behoudt de
GUID (getest op ME V2.6 met rebuild en tegenproef). Daarop steunen de routes in
[graphical-languages.md](graphical-languages.md).

## Grafische POU's (LD/FBD/CFC/SFC), symboolconfiguratie

- `GetCode`, `FindInCode` en tekstdumps zien **enkel ST** (een SFC-POU geeft `GetCode` als read-only tekstweergave met stappen, acties en transities; LD/FBD/CFC niet). Een hernoeming of retype van globale variabelen is
  pas gecontroleerd als ook de grafische POU's, de symboolconfiguratie en de visu's doorzocht zijn:
  `export_native` per object zonder `textual_implementation` en grep. In LD staan de variabelen als
  `<Single Name="Operand" Type="string">GVL.x.y</Single>`.
- Een grafische POU lezen of schrijven gaat via PLCopen of de native export: zie
  [graphical-languages.md](graphical-languages.md).
- Een hernoeming over het hele project (ook grafische POU's, symboolconfiguratie en visu's): laat de gebruiker
  **Edit → Replace** doen met bereik "hele project" (werkt ook in ladder) en controleer met een
  export-diff voor/na. `FormInfoMCP(hwnd=<hoofdvenster>, action='send_keys', value='^h')` opent die
  dialoog (hoofdvenster-hwnd: `Get-Process LogicBuilder` → `MainWindowHandle`); laat het invullen bij
  voorkeur aan de gebruiker.

## Visualisatie-inhoud bewerken

- **`ListVisualisations`** — naam + logisch pad + count (het pad is een *logische* groepering, niet betrouwbaar de echte boom-parent).
- **`GetVisualisationContent(name)` / `SetVisualisationContent(name, content)`** — geeft/zet de **native serialisatie-XML** (groot; kan 150+ KB zijn). De plugin vervangt de inhoud ter plaatse (native import met replace in dezelfde map, zelfde GUID). De desktop-app **verwijdert de node en her-importeert** (zwaar voor kleine edits; controleer daar de plaats en `MoveObject` terug in de `Visualisations`-map). Weigert CODESYS de inhoud, dan komt de melding terug en blijft de vorige inhoud staan.
- **Heropenen is niet meer nodig** om een geïmporteerd of vervangen object terug te vinden: de plugin leest bij elke aanroep rechtstreeks uit ME, de desktop-app ververst zijn objectmodel na elke `RunScript`, import en `SetVisualisationContent`, en pikt wijzigingen in de IDE op. Vindt de desktop-app het toch niet: eerst een aanroep met `refresh=true` (bv. `GetCode`), pas dan `OpenProject` opnieuw. Let bij heropenen op een eventuele bevestigingspopup — onbevestigd lijkt `OpenProject` minutenlang te hangen. Zie [[Team-Codesys--visu]].
- **Formaat:** low-level serialisatie — elke property is een `(Id, Value)`-paar met `Id` een *numerieke hash* van de propertynaam. String-waarden matchen op inhoud werkt (teksten, variabele-bindingen zoals `PRG_X.iq_stConfig...`, `ExplicitColor`-ints, fonts, een Table z'n array-`Bounds`).
- **Geometrie is NIET te fragiel om aan te raken.** Ouder advies hier luidde "doe dat in de IDE"; de id's zijn intussen ontcijferd en schermen van 150 tot 550 elementen zijn zo gegenereerd en draaien. Voor het volledige formaat — property-id's, de `ConfiguredComplexInputs` die een knop pas laat werken, invoervelden en visu-sprongen — zie [[Team-Codesys--visu]]; voor de bouwstenen [[Team-Codesys--visu]] → references/visu-builder.md. Grootschalig werk (een rij per as/vak/module) hoort daar thuis; eenmalige schermen, frames, trends en alarmtabellen blijven IDE-werk.

**Typisch geval — visu "type mismatch":** een Table cachet een verouderde array-bound (bv. `ARRAY[1..Gp_uiMaxNumberOfMotors]` waar de constante 6→8 wijzigde). Fix = `export_native` de visu, edit de `Bounds`-Value in de XML, `import_native`, dan `move()` terug in de Visualisations-map. De array opnieuw doen in de editor regenereert kolommen (verliest breedtes/titels) — vermijd dat.

## Stray/duplicaat-detectie

Een duplicaat-stray-parent (van CreateCode of een cross-project-kopie) is de exacte oorzaak achter `Item has already been added. Key in dictionary: '49'`. Detecteer met **`FindDuplicateObjects`** (objecten die een naam delen onder één parent, en GUIDs die meermaals voorkomen; zelfde naam met ander type staat apart) en ruim op met `MoveObject` / `RemoveObject`.

## Recipe-definities: eerst de tools

`GetRecipes` / `GetRecipeDefinition` lezen managers, definities, variabelen en waarden; `CreateRecipeDefinition` / `SetRecipeDefinition` (variabelen toevoegen/verwijderen/wijzigen) / `SetRecipe` (recepten maken, vullen, verwijderen) schrijven. Niet op ME V2.1 en ouder (de ScriptDriverRecipe-plugin ontbreekt; de tools melden dat). De scripting-API hieronder blijft de terugval, en de enige manier voor `insert_at` op een vaste positie.

## Recipe-definities bewerken (`recipe_*` onder RecipeManager)

Een recipe-definitie somt **elke arrayindex apart** op. Groeit een array in een structuur die
via `AUT_Recipes` bewaard wordt, dan moeten de nieuwe elementen erbij — in elke applicatie
apart. Er is een eigen scripting-API op het object (`dir()` toont ze niet, ze bestaan wel):

```python
o.is_recipedefinition          # True
o.variables                    # IScriptRecipeVariableList
len(o.variables)               # aantal regels
o.variables[k].variablename    # 'G_stMachine.….asTools[10].sGuid'
o.variables[k].type            # 'STRING(49)' — door het project opgelost
o.variables.add(name)          # achteraan
o.variables.insert_at(name, i) # op positie i  ← gebruik dit om bij de buren te blijven
o.variables.remove_at(i)
o.recipes                      # IScriptRecipeList; recipes[r].set_value_at(i, '…')
```

`insert_at` schuift de waarden van elk recept mee op — je hoeft die niet zelf bij te werken.
Het type wordt uit het project opgelost, dus de arraygrens moet **eerst** groter staan.

> ⚠️ **`import_native` werkt hier niet.** Een bewerkt export-bestand van een recipe-definitie
> terug importeren geeft `NativeImportResult.skipped`, zonder popup en zonder fout: het
> topobject belandt in de project-**root**, en een recipe-definitie mag daar niet staan. Doe je
> dat na een `remove()` van het origineel, dan ben je het object kwijt — herstel door het
> project te sluiten **zonder opslaan** en opnieuw te openen. Gebruik de scripting-API hierboven.

> ⚠️ **Geen BOM schrijven.** `export_native` schrijft UTF-8 **zonder** BOM. Bewerk je een
> export in Python, gebruik dan `encoding='utf-8'` (niet `utf-8-sig`) en `newline=''` — een BOM
> vooraan laat `import_native` er stilletjes niets mee doen.
