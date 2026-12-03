# Version-compare — git-stijl change-report tussen twee versies van een project of library

Produceert een gedetailleerd, reviewbaar changelog tussen twee versies van een `.library` **of** een `.project` — bruikbaar als onderbouwing voor de ReleaseNotes-entry en voor merge-review. (Heette vroeger *library-compare*; het werkt identiek voor projecten, en voor een project komen er taken, devices/I-O en GPL's bij.) De werkwijze voor project-release-notes erbovenop: [[Team-Codesys--project-release-notes]]. Voor de MCP-mechaniek eromheen: [[Team-Codesys--mcp]].

## Waarom niet ME's eigen "Project compare"

ME's `Project → Compare...` faalt over ME-versies heen met `Item has already been added. Key in dictionary: '49'` — de twee `.library`-bestanden zijn door verschillende Core-versies geschreven (ME2.0 = Core 3.5.16.3, ME2.2.2 = Core 3.5.19.40) en hun integer-string-tabellen botsen bij het samen inladen. Volledige uitleg + bewijs: [version-compare-details.md](version-compare-details.md).

## Het snelle pad: `scripts/version-compare/me_compare.py`

Eén commando, van buiten ME (Python 3), dat de hele cyclus doet — snapshotten van beide versies
via de REST-API van de draaiende MCP-server (`POST /api/runscript`) en er het report van maken:

```
python "%USERPROFILE%\.claude\skills\Team-Codesys--tools\scripts\version-compare\me_compare.py" \
    -d "<map met de versies>" 1.0.0.3 1.0.0.4 [-o report.md]
```

Een positioneel argument mag een versie (`1.0.0.3` → `*1.0.0.3.project|.library` in `--dir`), een
bestandsnaam of een volledig pad zijn; met `--old-file/--new-file` geef je ze expliciet. Verder:
`--port`, `--cache-dir`, `--refresh`, `--clear-cache`, `--reuse-snapshots` (ME nooit aanspreken),
`--full-visu`, `--include-generated`, `--timeout` (standaard 3600 s).

**Snapshots worden gecacht, en dat is waar de tijd zit.** Een uitgebrachte versie verandert nooit
meer, dus de snapshot ervan is voor altijd herbruikbaar: `%LOCALAPPDATA%\mesnap\<versie>_<sleutel>`,
±7 MB per versie van een machineproject. De sleutel bevat het bestand (pad, grootte, mtime) **en** de
inhoud van `me_snapshot.py` + `me_snapshot_batch.py`, dus een hersaved versie of een uitbreiding van
wat de snapshot dumpt maakt de cache uit zichzelf ongeldig — je hoeft nooit aan een verouderde cache
te denken. Een halve snapshot (ME afgebroken) telt niet als cache-hit: `_ok` wordt pas achteraf
geschreven. `--refresh` forceert opnieuw, `--clear-cache` maakt hem leeg.

Gevolg voor het gewone geval "notes van de nieuwe versie": alleen die nieuwe versie moet gesnapshot
worden, en staat ze al open in ME dan doet de batch het op de open instantie zonder open/close —
openen is de duurste stap. Een report dat volledig uit de cache komt, is een kwestie van seconden.

Wat ME zelf genereert uit de projectproperties blijft standaard uit het report: de map
`Library Information` en `Project Information/GetTextProperty(2)`. Die diffen bij elke
versiebump en herhalen alleen wat bovenaan in *Project information* al staat.
`--include-generated` (oude naam `--include-libinfo` werkt nog) haalt ze terug.

Voorwaarden: ME draait met de MCP-server en het project dat open staat is **niet dirty** — er mag
maar één primair project per instantie open zijn, dus het wordt geparkeerd en achteraf terug
geopend; bij niet-opgeslagen wijzigingen weigert het script. Een groot project kost enkele
minuten per versie en blokkeert ME's UI-thread ondertussen: start het als achtergrondtaak.

Voor een projectversie-release-notes bovenop dit report: [[Team-Codesys--project-release-notes]].

## Library parameters (GPL): `scripts/version-compare/me_gpl.py`

GPL-parameters dimensioneren arrays en stemmen libgedrag af, en **geen enkele codediff toont ze**. Twee
feiten maken ze verraderlijk, beide gemeten op een machineproject (2026-08-12):

1. ME bewaart in het project **alleen waarden die van de library-default afwijken**. Een parameter die
   nooit gezet is, staat nergens — ook niet na een libupdate die hem introduceert. Verandert die default,
   dan verandert de machine zonder dat er iets in het project wijzigt, en **geen enkele
   project-tegen-project-vergelijking kan dat zien**.
2. `reference.parameters` somt daarom alleen de opgeslagen parameters op (33 waar het project er ~200
   heeft). Een niet-opgeslagen parameter **lezen** geeft "The given key was not present in the
   dictionary", wat lijkt op "de API kan geen GPL's". Dat is niet zo: **schrijven** van een onbekende
   naam wérkt, maakt de entry aan, en daarna is hij leesbaar én zichtbaar in de native export.

Voor een paar waarden in een open project volstaan de MCP-tools `GetLibraryParameters` /
`SetLibraryParameter` (per referentie en per Library Manager, met terugleescontrole). Ze zien hetzelfde
als `reference.parameters` — dus enkel de opgeslagen waarden, en voor sommige libs (bv. AUT) niets.
Voor een volledige vergelijking of het vastpinnen van een hele set blijft `me_gpl.py` de weg.

```
python me_gpl.py dump  [-o gpl_stored.csv]      # wat het project opgeslagen heeft (per manager)
python me_gpl.py check <GPL-map>                # project vs een ME-export: wat wijkt af, wat staat op default
python me_gpl.py diff  <GPL-voor> <GPL-na>      # OFFLINE, en het enige dat een gewijzigde default vindt
python me_gpl.py apply <GPL-map> [--only X] [--manager <controllernaam>]
python me_gpl.py set   "AUT_PD3Control, (Automotion NV)" Gp_uiMaxNumberOfMotors 11
```

De complete lijst mét defaults komt uit ME zelf: **Library Manager (van het controller-device) >
Library Parameters > export**. Dat schrijft een map met één CSV per library en parameterlijst:

```
AUT_PD3Control, (Automotion NV);GPL_AUT_PD3Control;Gp_uiMaxNumberOfMotors;UINT;11
library, (company)             ;GPL-lijst         ;parameter             ;type;waarde
```

`apply` schrijft die waarden expliciet in het project (en verifieert elke waarde door hem terug te
lezen). Dat is ook de manier om een default **vast te pinnen** zodat hij nooit meer meeschuift met een
libversie. De GPL-definities zitten altijd bij de Library Manager van het controller-device, niet bij de
projectbrede pool.

## De drie scripts (in `scripts/version-compare/` van [[Team-Codesys--tools]])

- **`scripts/version-compare/me_compare.py`** — Python 3 CLI buiten ME; het snelle pad hierboven. Doet snapshot + report in één keer over REST.
- **`scripts/version-compare/me_snapshot.py`** — draait **ín Machine Expert via RunScript**. Dumpt het open project naar een genormaliseerde tekstboom: per object een `.st` (declaratie + implementatie), `.visu.xml` voor visualisaties, `_libraries.md` (library-manager-referenties via `o.references`), en — omdat instellingen geen code zijn — `_tasks.md` (per taak prioriteit, interval in ms, watchdog, POU-calls in uitvoeringsvolgorde) en `_devices.md` (per device identificatie, parameterwaarden, I/O-mapping). Die twee komen van `is_task`/`is_device` + `device.get_all_parameters()`; **vraag attributen bij naam op, nooit via `dir()`** — dit zijn `ExtendedObject[IScriptObject]`-proxies die hun leden dynamisch aanhangen, dus `dir()` toont enkel de .NET-basisleden en verzwijgt de hele API. En gebruik geen `getattr(o, n, default)` als vangnet: die slikt alleen `AttributeError`, terwijl deze properties een .NET-exception gooien op het verkeerde parametertype. De caller zet `OUT_DIR` en doet `execfile(...)`; zet `_COUNT`/`_NOTES` naar wens. Staat er al een ander project open, geef dan ook `PROJ = <het project>` mee — `projects.primary` blijft anders het verkeerde project aanwijzen en je krijgt een geldig uitziende snapshot van de verkeerde versie (`_project.md` vermeldt daarom de bestandsnaam). `me_snapshot_batch.py` is de batch-variant; die parkeert een open project en zet het achteraf terug.
- **`scripts/version-compare/me_report.py`** — **Python 3 CLI** op de machine (niet in ME): `python me_report.py <oud_snapshot_dir> <nieuw_snapshot_dir> -o <out.md>`. Diff't twee snapshots naar een git-stijl markdown-report (toegevoegd/verwijderd/gewijzigd/hernoemd/verplaatst per object, per-visu). De secties *Task configuration* en *Device settings and I/O mapping* staan **vóór** de codediffs — een gewijzigde cyclustijd is een release-notes-feit op zich. De devicediff kapt af op 400 regels (één ingevoegde I/O-module verschuift alle adressen erachter) en meldt dat expliciet. Bevat `normalize_visu`, dat gecachte element-library-data strippt (LibraryId/FbMethods/TypeNode*/Timestamp) die per project drift — anders tonen visus vals als "gewijzigd". Een project-lokale textlist-ID kan een benigne residu blijven.

## Workflow

1. Open de **oude** versie in ME → RunScript `me_snapshot.py` met `OUT_DIR=<old>`.
2. Open de **nieuwe** versie → snapshot naar `OUT_DIR=<new>`.
3. `python me_report.py <old> <new> -o <report>.md`.

Volledige details, opties en de normalisatie-logica: [version-compare-details.md](version-compare-details.md).
