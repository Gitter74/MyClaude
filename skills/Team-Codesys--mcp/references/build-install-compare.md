# Bouwen, installeren & vergelijken

## Bouwen — `CheckAllPoolObjects`

- **De build-check voor libraries.** `Compile` op een `.library` weigert en verwijst naar `CheckAllPoolObjects`.
- **Vereist dat alle AUT_\*-dependency-libs GEÏNSTALLEERD zijn** in de repository van deze instantie, anders honderden cascaderende "Unknown type"-fouten.
- **Negeer visualisatie-fouten.**
- **Lange checks** (grote libs / net na een compilerversie-wissel): `StartBuildJob(kind='checkallpoolobjects')` + `GetBuildJob(jobId, waitSeconds=600)`, dan gaat het resultaat niet verloren aan de request-timeout.
- **Een modale popup** (bv. de "Item has already been added"-dialoog) laat de check niet meer hangen: na ~20 s komt een fout met titel, tekst, knoppen en hwnd. Beantwoord hem met `GetPopup` + `FormInfoMCP click_button OK`, al is de build dan meestal al dood — zoek de oorzaak met `FindDuplicateObjects`. De autoritatieve check blijft: de lib compileren in een écht *applicatie*-project.
- Output kan enorm zijn (naar een bestand geschreven) → filter/grep.

## Installeren in de repository

- **"Save + add to repository" = `RefreshInstalledLibrary`**, of `SaveProject` en dan `InstallLibraryInRepo(path=<het .library-bestand>, overwrite=true)`. Beide installeren in de `User`-repository, zoals ME zelf.
- **Dezelfde versie herinstalleren:** `overwrite=true` vervangt een al geïnstalleerde lib met dezelfde titel en versie, ook als andere libs ervan afhangen. Zonder `overwrite` faalt het met een melding die dat als waarschijnlijke oorzaak noemt.
- **`UninstallLibraryFromRepo`** aanvaardt de repo-TITLE (uit Project Information), de bestandsnaam of het volledige pad; optioneel `version`. Let op: titel ≠ bestandsnaam kan nog altijd verwarren (root-object `AUT_SercosComm` maar title `AUT_SercosIIIComm`; file `AUT_Template_PD` maar title/namespace `AUT_TPL_PD`) — `GetProjectInfo` (Title) of `GetAvailableLibraries(name=...)` geeft de exacte titel.
- **Uninstall kan transient falen** → gewoon één keer opnieuw proberen.
- **Uninstall is geblokkeerd als andere repo-libs afhangen** van de lib → brede libs (bv. AUT_Error) zijn niet clean te verversen.
- **Stale dependents:** een herinstall wordt niet altijd opgepikt door een reeds-geresolvde dependent → **heropen de dependent** na het verversen van de repo (gevalideerd: SimpleRobot 1 fout → 0 na repo-refresh + heropen).

## Vergelijken (change-report tussen twee lib-versies)

**Snel, per object:** `CompareProjects(projectName, fileB, fileA?)` — toegevoegde/verwijderde objectpaden en per gemeenschappelijk object of declaratie en/of implementatie verschillen (aantal regels). Opent beide bestanden als secundair project; het open project blijft onaangeroerd.

**Volledig change-report** (ME's eigen Project-compare faalt over ME-versies heen): een aparte tooling — zie de skill **[[Team-Codesys--tools]] → references/version-compare.md** (`me_snapshot.py` draait ín ME via RunScript en dumpt een genormaliseerde tekstboom; `me_report.py` is een Python 3 CLI die twee snapshots diff't). Gebruik die skill wanneer je een changelog tussen twee versies nodig hebt.

## `.compiled-library` (eindstap)

`SaveAsCompiledLibrary(projectName)` → `<basisnaam>.compiled-library` naast de `.library`, of op `filePath` (absoluut, de map wordt aangemaakt). ⚠️ Onbewaarde wijzigingen slaat ME daarbij eerst in de `.library` zelf op (het antwoord meldt `librarySaved`).
