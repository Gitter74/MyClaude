# Library-referenties, versies & placeholders

Hoe je de Library Manager van een `.library` beheert via de MCP. Regel: **AUT_\*-libs en Schneider *applicatie*-libs = vaste (fixed) versie; niet-forward-compatible systeem-libs = placeholder.** Zie [[Team-Codesys--aut-libs]] → references/conventions.md voor de inhoudelijke regel.

> **Libupdate in een project** (de versie van een library wijzigen in een machineproject): lees eerst [[Team-Codesys--project-release-notes]] → references/libupdate.md. Kern: wijzig de versie in plaats (`UpdateLibraryVersion`), nooit verwijderen en opnieuw toevoegen — dat zet elke library-parameter (GPL) terug op default, en geen codediff toont het.

## Versie van een referentie wijzigen

- **`UpdateLibraryVersion(name, version)`** — één bewuste ref-bump, in elke Library Manager (beperk met `libraryManager`), in plaats (parameters blijven). Een versie die niet geïnstalleerd is wordt geweigerd met de lijst van geïnstalleerde versies. Rapporteert per manager OK / SAME / FAIL.
- **`UpdateLibrariesToNewest(filter, dryRun)`** — zet fixed refs op de nieuwste geïnstalleerde versie, met correcte numerieke ordening (nooit naar beneden, systeemlibs overgeslagen). Standaard een dry-run.
- **Voor een hele gemigreerde lib:** `NormalizeLibraryProject` of `ProcessLibrary` (zie [SKILL.md](../SKILL.md)); `proj.update_project()` (RunScript) enkel bewust — die zet ook álle Schneider-refs op de nieuwste versie.
- ⚠️ **Brede dependency-graaf:** een per-lib bump van een diep-gedeelde *leaf*-lib (AUT_Error/Translation/Internal/SercosIIIComm) kan **"An item with the same key has already been added"** geven, waarna `CheckAllPoolObjects` vastloopt op die popup. Oorzaak = inconsistente upgrade (AUT-refs bijgewerkt maar de transitieve Schneider-robotpackages niet). Fix: werk de **hele gelinkte set samen** bij, bv. `UpdateLibrariesToNewest(filter='AUT_*, Robotic, RoboticModule, SchneiderElectricRobotics*')` (gezien: alle AUT-refs → merged én Robotic 3.8.1.0 / RoboticModule 2.20.3.0 / SchneiderElectricRobotics Parameters 2.20.2.0 / SchneiderElectricRobotics 2.16.2.0).

## Library-parameters (GPL) lezen en zetten

Een library-parameter is een constante uit een parameterlijst (GPL) van de bibliotheek, die je per referentie in de Library Manager kan overschrijven. Het GPL-object zelf (in het library-project) bewerk je met `GetCode`/`WriteCode`/`CreateCode`, Type `GPL`: zie [porting-code.md](porting-code.md).

- **`GetLibraryParameters(projectName, library?)`** toont élke parameter die een gerefereerde bibliotheek declareert, ook van gecompileerde libs: `value` (de override, anders de standaardwaarde), `type`, `default`, `overridden` en `parameterList` (de GPL waarin hij staat). `library` filtert op naam; zonder krijg je alle Library Managers.
- **`SetLibraryParameter(projectName, library, name, value)`** zet een gedeclareerde parameter, ook als er nog geen override bestond. `value` is een ST-expressie als tekst (`'200'`, `'ET_LogLevel.Nothing'`). Een onbekende naam geeft een fout met de lijst van gedeclareerde namen. Beperk met `libraryManager` als de lib in meerdere managers staat.
- **`reset=true`** (zonder `value`) haalt de override weg: terug naar de standaardwaarde van de bibliotheek.
- **ME V2.1 en ouder (ook SoMachine):** de Library Manager houdt daar altijd alle parameters bij. `overridden` betekent er "wijkt af van de standaardwaarde" en `reset` schrijft de standaardwaarde terug.
- **Net toegevoegde bibliotheek:** ME laadt ze uitgesteld. Ontbreken haar parameters, vraag ze dan na een twintigtal seconden opnieuw op (gezien op V1.2).
- **Vereist de native plugin 1.9.0.2 en McpCodesysServer 1.1.18.3.** Oudere builds en de desktop-app tonen enkel parameters die al een override hebben en weigeren de andere ("not a parameter of this reference").
- Na een wijziging: compileren (de parameter is een constante, dus arraygroottes e.d. veranderen mee) en het project opslaan.

## ⚠️ De "Automatic"-knop verkeert AUT-versies

De Library-Manager **"Automatic"**-knop (version-mapping) mag je gebruiken voor puur Schneider transitieve/placeholder-resolutie, maar **nooit voor AUT-deliverable-refs**: hij mis-ordent de AUT-versienummering — hij denkt dat `2.0.2.0` **ouder** is dan een dev-build `2.0.1.1013` (het hoge 4e "build"-veld verslaat de patch) en **downgradet** je AUT-ref → herintroduceert fouten. Zet AUT-refs dus met `UpdateLibraryVersion` / `UpdateLibrariesToNewest` (die ordenen correct) en controleer achteraf dat Automatic ze niet heeft aangeraakt.

## Placeholders lezen

**`GetLibraries`** toont elke Library Manager (per controller-applicatie en de pool), gegroepeerd, mét placeholders: placeholdernaam, effectieve resolutie, of die geredirect is (met de default), namespace en vlaggen. Referenties naar niet-geïnstalleerde libs staan apart als "NOT INSTALLED". Andere wegen:

- **Snapshot:** de snapshot-tooling ([[Team-Codesys--tools]] → `scripts/version-compare/me_snapshot.py`, `o.references`) → `_libraries.md` met een ontdubbelde fixed-vs-placeholder-lijst incl. effective/redirected.
- **Of** RunScript: `proj.export_xml([libraryManagerObj], path)` → een `<Library>` met `DefaultResolution=` is een placeholder (`Name="#SysMem"`); zonder = fixed (`Name="SysMem, 3.5.17.0 (System)"`).
- **Effective/redirection:** `lm.references` (op het Library-Manager-object) → elk item is `IScriptLibraryReference`/`IScriptPlaceholderReference`: `get_effective_resolution`, `get_is_redirected`, `set_redirection(str)`.

## Fixed → placeholder converteren

**Tools:** `ConvertReferenceToPlaceholder` (vaste ref → placeholder, standaard `'Titel, * (Leverancier)'`), `AddPlaceholder(name, resolution, libraryManager?)` (standaard in de pool-manager) en `SetPlaceholderResolution` (redirecten naar een versie, of de redirectie weghalen). Elk resultaat wordt teruggelezen; een placeholder die naar niets zou resolven wordt vastgepind op een concrete versie of ongedaan gemaakt (FAIL). Of een lib een placeholder hoort te zijn: `GetInstalledLibraryInfo` (geeft de gedeclareerde `Placeholder` en het advies). `AddLibrary` voegt enkel een FIXED versie toe.

Terugval via het Library-Manager-object rechtstreeks (RunScript):

```python
lm.add_placeholder('Standard', 'Standard, * (System)')
lm.add_placeholder('SE_Toolbox', 'Toolbox, * (Schneider Electric)')   # placeholder-naam != lib-naam
lm.remove_library('Standard, 3.5.18.0 (System)')                       # volledige fixed identity-string
```

- De **placeholder-naam wijkt soms af** van de lib-naam: Toolbox → `SE_Toolbox`, CAA CiA 405 → `CAA CiA405`.
- **Definitieve bron "moet dit een placeholder zijn?":** de geïnstalleerde lib z'n `ProjectInfo` `Placeholder`-waarde — `GetInstalledLibraryInfo(name)`, of via script: `librarymanager.get_all_libraries(True)` → match op `.title` → privé-veld `_library` (IManagedLibrary) → `get_ProjectInfo().GetValue('Placeholder')`. Niet-null = niet-forward-compatible → placeholder (de waarde ÍS de placeholder-naam); null = forward-compatible → laat fixed. Alle `AUT_*` en Schneider *applicatie*-libs (PD_*, GMC, Robotic, Mathematics, GeoMath, …) = null → fixed.

## De `FILE`-valkuil

`FILE.*` (`FILE.Open/Read/Write/Close`) is de **CAA File**-lib als placeholder — de placeholder heet `CAA File` (de default-namespace van CAA File ís FILE). **Maak nooit een placeholder die letterlijk `FILE` heet** — dan bindt `FILE.*` aan `aut_internal` → 137 fouten ("no definition for xDone/hFile"). Recept om te zetten:

```python
lm.add_placeholder('CAA File', 'CAA File, 3.5.19.0 (CAA Technical Workgroup)')   # add met een GEÏNSTALLEERDE versie
# daarna in lm.references de ref vinden en:
# IScriptPlaceholderReference.set_redirection(ref, 'CAA File, 4.0.0.1 (CAA Technical Workgroup)')
```

(Direct de doelversie adden faalt als die niet geïnstalleerd is — add met een stand-in, dan redirecten.)

Volledige placeholder-audit + namenmap: [placeholder-audit.md](placeholder-audit.md) (in deze `references/`-map).
