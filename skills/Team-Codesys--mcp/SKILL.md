---
name: Team-Codesys--mcp
description: Hoe je Machine Expert-projecten en .library-bibliotheken bewerkt, bouwt en installeert via de CodesysServer MCP - de vaste per-lib workflow, RunScript (IronPython) als terugval, ChangeCode, ReadVariables en popups.
when_to_use: 'Via mcp__CodesysServer__*: lib openen/bouwen/installeren, refs/placeholders, library-parameters (GPL), code of project porten/samenvoegen, RunScript, popup blokkeert, "Object reference not set"; grafische POU (LD/FBD/CFC/SFC) lezen/schrijven.'
---

# CODESYS-bibliotheken bewerken via de CodesysServer MCP

Praktische mechaniek voor het werken aan Machine Expert `.library`-bestanden (en projecten) via de **CodesysServer MCP**. ST-code zelf: [[Team-Codesys--programming]] en [[Team-Codesys--naming-conventions]]. Hoe onze libs zijn opgebouwd: [[Team-Codesys--aut-libs]].

## Grondregels

- **Werk altijd via de `mcp__CodesysServer__*` tools.** Een `.library` is een ZIP van binaire CODESYS-objecten — je kan hem niet als XML lezen/bewerken. Geen MCP-verbinding? Stop en meld het.
- **Altijd eerst `ListInstances`.** Er kunnen meerdere ME-instanties draaien (poorten 52301–52320). Per instantie staat er één project open; een project openen **vervangt** het huidige. `OpenProject` heeft **beide** nodig: `projectName` (de instantie: projectnaam, poort `'52301'` of `'ip:poort'`) én `filePath`. Na een Save As onder een nieuwe naam weigert de MCP de oude projectnaam.
- **Eerste-lijns tool eerst, RunScript als terugval.** Reik eerst naar de dedicated MCP-tool; val enkel terug op `RunScript` (IronPython 2.7) als een tool ontbreekt of faalt. Zie "Waarom eerste-lijns tools boven RunScript" onderaan.
- **Twee servers, dezelfde tools.** Standaard draait de MCP als **native plugin** in ME zelf (`Plugins\Machine Expert MCP\` van de AUT_Claude-map; start vanzelf met ME, menu **AI → Machine Expert MCP…**); de oudere **desktop-app** start enkel via `--runscript`. `ListInstances`/`/api/ping` toont welke (`"server": "MachineExpertMCP.plugin"`). Draaien beide in één ME, dan staat hetzelfde project op twee poorten: kies er één (adresseer met de poort) en blijf daarbij. ME zelf opstarten: [[Team-MachineExpert--automation]].
- **Wat er in de MCP veranderd is:** desktop-app + McpCodesysServer in `Scripts\RELEASE_NOTES.txt`, de plugin in `Plugins\Machine Expert MCP\README.md` van de AUT_Claude-map (waar die staat: zie je eigen `CLAUDE.md`). Lees die vóór je een work-around bovenhaalt: veel oude work-arounds zijn intussen een echte tool. Nieuwe bevindingen gaan als bestand naar `Feedback\CodesysMCP\` (zie de werkafspraken); vermeld welke server (plugin/desktop + versie uit `/api/ping`).
- **Open dialogen van de gebruiker blokkeren tools.** Een aanroep die achter een dialoog zou moeten wachten, faalt meteen met titel, tekst, knoppen en hwnd. Met de Project Compare-view open falen `WriteCode`/`ChangeCode`/`CreateCode` met "close that view first". Vraag de gebruiker ze te sluiten.
- **Iets in de IDE zelf gewijzigd?** De MCP pikt dat automatisch op — de plugin leest bij elke aanroep rechtstreeks uit ME. Enkel de desktop-app kan iets missen: dan `refresh=true` op `GetCode` / `FindInCode` / `BatchFindInCode`.
- **Grafische POU's (LD, FBD, CFC, SFC) en de symboolconfiguratie** ziet `GetCode`/`FindInCode` niet (SFC enkel als read-only tekst). Lezen en schrijven gaat via PLCopen (`export_xml`/`import_xml`) of de native export: references/graphical-languages.md.

## RunScript in het kort (volledig: references/runscript.md)

- **Resultaat:** `_mcp_out = "<tekst>"` → `Output`, dict `_mcp_data = {...}` → `Data`, `print` achteraan `Output`. Grote resultaten naar een bestand (`System.IO.File.WriteAllText(...)`) en lezen met `Read`.
- **Exceptions** komen door als `Success:false` met traceback in `Error` → "`Success:true` = geen fout" is betrouwbaar.
- **Lange scripts:** `timeoutSeconds`; `StopScript` stopt. Een script blokkeert de ME-UI; andere MCP-aanroepen wachten.
- **RunScript weigert te starten zolang er een venster open staat in ME** (meldt titel + hwnd) → gebruiker laten sluiten, of `GetPopup` + `FormInfoMCP`.
- **"disabled by AllowScripting"** → `"AllowScripting": true` in de config van die server. Plugin: `<ME>\LogicBuilder\PlugIns\{5F1FB392-0ED3-41F6-B07D-F8A2F5A06099}\Machine Expert MCP.json` (één per ME-versie; niet `Scripts\Machine Expert MCP.json`, dat is van de desktop-app). Vraag het de gebruiker; zet het niet zelf aan.
- **LF** in scripts en scriptbestanden (CRLF → `unexpected token '\r'`), **voorwaartse slashes** in paden (`\u` wordt een unicode-escape). Bestanden die je in een script opent, sluit je expliciet.
- **`Compile` is incrementeel** (`OK-UPTODATE` = niets hercompileerd). Echte controle: `Compile` met `rebuild=true` (clean + build; de online-change-informatie gaat verloren, de volgende login is een volledige download). Code die nog niets aanroept, compileert de compiler niet mee: `includeUnreferenced=true`. De meldingenlijst blijft onvolledig: de compiler stopt na 500 fouten / 100 waarschuwingen (het resultaat meldt dat).
- Recepten (FB/functie/map/GVL/DUT/actie aanmaken, `execfile` met parameters, herstartbare schrijfscripts, veel POU's in één keer, online waarden naar CSV, `find` geeft ook de taak-aanroep, `GetLibraries` na autosave-restore) → references/runscript.md.

## ChangeCode: wat wel en niet lukt

- **Meerregelige `oldString` werkt:** ChangeCode normaliseert de regeleinden (LF of CRLF maakt niet uit). `oldString` moet exact één keer voorkomen, tenzij `replaceAll=true`.
- **Elke geschreven tekst wordt teruggelezen** (ook bij `WriteCode`/`CreateCode`): weigert CODESYS de wijziging (read-only, Project Compare, grafische body), dan krijg je een fout in plaats van een valse success.
- **Acties/methodes in een submap van een POU** (bv. `FB_EQ_X_Base;TPL;Base_Logic_active`, init-acties in `Init`) vind je ook zonder de map: `FB_EQ_X_Base;Base_Logic_active` werkt (`GetCode`, `ChangeCode`, `WriteCode`, `SetExcludeFromBuild`). Bij "No code block found" noemt ChangeCode de volledige paden van objecten met die naam.
- **Een PROGRAM dat door een taak aangeroepen wordt** (bv. `PRG_SLOW`) kan bij `ChangeCode` "ambiguous — matched 2 blocks" geven: het programma én de taak-aanroep met dezelfde naam. Gebruik dan het volledige pad met `absolute:true`: `Application;MainMachine;PRG_SLOW`.

## Online lezen (ReadVariables)

Eerst `GetOnlineState` (ingelogd? RUN?). Kort:
- Volledige paden **mét GVL- of POU-prefix** (`GVL_Program.G_x`, `PRG_Main.fbPing`). Een fout pad wordt benoemd ("'xNope' is not a member of …").
- **Structs, FB-instanties, arrays (ook van structs, meerdimensionaal) en `REFERENCE TO <struct>` worden uitgevouwen** tot alle scalaire bladeren; een kale GVL- of programmanaam leest al zijn variabelen. Duizenden bladeren in één aanroep gaan vlot (max. 100 000). Bladeren achter een niet-toegewezen `REFERENCE`/`VAR_IN_OUT` geven "Dereference of invalid pointer".
- **Drive-objecten uit de devicetree lees je rechtstreeks**: `DRV_<naam>.Position`, `.EncoderPosition`, `.WorkingMode` (1 = echt), `.AxisState`, `.DiagCode`, `.DiagMsg`, `.MotorTemp`, `.SerialNumber`, …
- Meerdere controllers: `applicationName` = `'Controller.Application'` of de controllernaam (zo ook bij `GetOnlineState` en `LoginToPLC`; bij `Compile` heet de parameter `application`).
- Op een draaiende lijn: schrijven (`WriteVariables`) doet de gebruiker zelf in ME, tenzij hij het uitdrukkelijk vraagt.

## De vaste per-lib workflow (migreren / bouwen / installeren)

**In één aanroep:** `ProcessLibrary(projectName=<instantie>, file=<.library>)` doet de hele cyclus — openen → nieuwste compiler + visu-profiel → refs die op `libraryFilter` passen (standaard `AUT_*`) naar de nieuwste geïnstalleerde versie → fixed → placeholder waar de geïnstalleerde lib er een declareert → `CheckAllPoolObjects` → opslaan → installeren (overwrite). Stopt vóór het opslaan bij fouten. Stap voor stap:

1. **`OpenProject(<instantie>, <pad>)`** — bij een oude-ME lib verschijnt een "Update project"-popup; **die annuleer je altijd** (user-regel). De MCP annuleert hem zelf (Close + "Confirm Cancellation" OK).
2. **`NormalizeLibraryProject`** — nieuwste compilerversie + visu-profiel (enkel als ze verschillen), optioneel library-refs naar de nieuwste versie (`libraryFilter`; standaard een dry-run, `applyLibraryUpdates=true` voert uit). Losse tools: `SetCompilerVersion` / `SetVisualizationProfile` (`'newest'`), `UpdateLibrariesToNewest`.
   - `proj.update_project()` (RunScript) is de zware variant: die zet ook álle Schneider-refs op de nieuwste geïnstalleerde versie. Hij ruimde bij PnP hardnekkige "unresolved type"-fouten op, maar kan ook code breken (zie references/codesys-mcp-workflow.md) — enkel bewust gebruiken, en enkel als de juiste Schneider-packages geïnstalleerd zijn.
3. **`CheckAllPoolObjects`** — de build-check voor libraries (`Compile` op een `.library` verwijst je hierheen). Duurt hij lang: `StartBuildJob(kind='checkallpoolobjects')` + `GetBuildJob(jobId, waitSeconds=600)`. Visualisatie-fouten mag je negeren.
4. **Fix** wat nodig is.
5. **`SaveProject`** — schrijft naar het `.library`-bestand.
6. **`InstallLibraryInRepo(path=<het .library-bestand>, overwrite=true)`** — de "Save + add to repository"-knop; `overwrite=true` vervangt een al geïnstalleerde lib met dezelfde titel en versie. `RefreshInstalledLibrary` doet opslaan + installeren in één keer. `UninstallLibraryFromRepo` aanvaardt titel, bestandsnaam of pad.

Na het fixen van een lib waarvan andere libs afhangen: **heropen de dependents** zodat ze de verse repo-versie oppikken (een herinstall alleen wordt niet altijd opgepikt).

## Versie & nieuw bestand

- **Versie zetten:** `SetProjectMetadata` (version-veld) — de `Library Information`-functies regenereren automatisch.
- **Opslaan als nieuw bestand:** `SaveProjectAs(projectName, filePath)`. Faalt die toch, dan RunScript `projects.primary.save_as(r'<pad>')` (herricht het actieve project naar het nieuwe bestand; het oude blijft bevroren).
- **Compiler/visu-profiel** blijven oud na een save-as van een `_ME20`/`_ME21`-lib → `SetCompilerVersion('newest')` + `SetVisualizationProfile('newest')` (idempotent; leeg = enkel lezen), of `NormalizeLibraryProject`.
- **`.compiled-library`:** `SaveAsCompiledLibrary(projectName)` schrijft `<basisnaam>.compiled-library` naast de `.library`; met `filePath` (absoluut) ergens anders. ⚠️ Heeft de lib onbewaarde wijzigingen, dan slaat ME eerst de `.library` zelf op, ook als de export daarna faalt — het antwoord meldt dat (`librarySaved`).

## Popups

- **De MCP beantwoordt de gekende dialogen zelf** terwijl een aanroep loopt (met `EnablePopupMonitoring`, standaard aan): "Update Project" → annuleren, safety-"Warning", "already logged in", "save changes" → No, boot-applicatie niet up-to-date, … Wat hij beantwoordde staat in `answeredDialogs` van het antwoord. Login- en certificaatvragen beantwoordt hij **niet**: die komen terug als `userDecisionRequired` — een beslissing voor de gebruiker.
- Een onbekende dialoog blijft staan: het resultaat bevat dan een `unknownPopup`-blok, of na ±20 s de fout "blocked by a dialog …" (`/api/ping` toont hem in `uiBlockedByDialog`; andere aanroepen falen meteen tot hij weg is). `GetPopup(<instantie>)` rapporteert de dialoog; `FormInfoMCP(hwnd, action='click_button', target='OK')` (of `set_text`/`check_box`/`send_keys`) bedient hem.
- Terugkerende dialogen tijdens gescripte bewerkingen laat je ME zelf beantwoorden met `SetPromptAnswers`.
- **Vaste regel:** de "Update project"-popup **altijd annuleren**. De "Item has already been added"-popup → OK (maar de build is dan meestal al dood; zie de detailbladen).

## Waarom eerste-lijns tools boven RunScript

De MCP is in actieve ontwikkeling. Elke RunScript-work-around is een gat dat het MCP-team kan dichten. Gebruik dus de echte tool waar mogelijk, en telkens je tóch een work-around gebruikt: leg (of ververs) een `open-<slug>.md` in `Feedback\CodesysMCP\` met exacte output/log, reproductie, de work-around en een voorstel-fix.

## Referenties

| Bestand | Lees wanneer |
|---|---|
| [references/runscript.md](references/runscript.md) | Je een script schrijft: objecten aanmaken, scripts van schijf met parameters, bulk-schrijven, compilermeldingen met plaats, clean+rebuild, online waarden naar CSV. |
| [references/library-references.md](references/library-references.md) | Library-referenties, versies en placeholders wijzigen; library-parameters (GPL-waarden) lezen, zetten of terugzetten (`reset`). |
| [references/placeholder-audit.md](references/placeholder-audit.md) | Beslissen welke lib fixed vs placeholder is, of de namenmap nodig hebt. |
| [references/porting-code.md](references/porting-code.md) | Code tussen libs overzetten met behoud van comments/opmaak; CreateCode/WriteCode; een parameterlijst (Type `GPL`) aanmaken of bewerken. |
| [references/project-conversion.md](references/project-conversion.md) | Een volledig project, of een groot deel ervan, omzetten of samenvoegen naar een andere versie, lib of project: eerst vergelijken, kopiëren dan aanpassen, werken in fasen. |
| [references/graphical-languages.md](references/graphical-languages.md) | Je een LD-, FBD-, CFC- of SFC-POU moet lezen, begrijpen of schrijven: welke editor (LD1/LD2), PLCopen- en LD2-formaat, schrijfroutes, controleren en wat (niet) werkt. |
| [references/objects-and-visualisations.md](references/objects-and-visualisations.md) | Objectboom: import/export_native, move/remove, stray folders, visu-content, SFC/grafische POU's. Nieuwe visu-elementen bouwen: [[Team-Codesys--visu]]. |
| [references/build-install-compare.md](references/build-install-compare.md) | Bouwen en installeren in de repo, popups daarbij, versies vergelijken (`CompareProjects`; volledig change-report: [[Team-Codesys--tools]] → references/version-compare.md). |
| [references/codesys-mcp-workflow.md](references/codesys-mcp-workflow.md) | Volledige achtergrond en uitgebreide gotchas, dieper dan dit blad. |

---
*Versie 1.0.5 — historiek: [RELEASENOTES.md](RELEASENOTES.md)*
