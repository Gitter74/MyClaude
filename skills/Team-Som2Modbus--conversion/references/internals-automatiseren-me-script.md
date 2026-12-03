# De iteratie automatiseren vanuit Machine Expert — wat er gebouwd is

Het staat er, als **knop in Machine Expert**:
`R:\Tools\AUT_Claude\AUT_Claude\Script Commands\Som2Modbus\` — `Som2Modbus.py`, de
settings-template, het `.default`-configbestand, een installer en een README. Dit blad is de
ontwerpkant; voor het gebruik: die README.

## Waarom dáár

`Script Commands/` is het mechanisme waarmee Machine Expert eigen Python-scripts als knop en
menu-item toont (zie `Script Commands/Command Scripts How To.md`). Daarmee is uitrollen niets
meer dan: de repo pullen en de installer draaien. Twee dingen om te weten:

- **Het script moet ín de Script Commands-map staan.** Vanaf V2.2 weigert ME verwijzingen naar
  bestanden buiten die map als niet-vertrouwd. De canonieke kopie staat dus daar, niet in de
  skill — anders lopen twee kopieën uit elkaar.
- **Maximaal 16 entries per `config.json`**, en de overtollige verdwijnen zonder melding. De
  installer waarschuwt.

De alternatieven die er ook zijn: de **Automotion Tools-plugin** (mooier menu, maar de plugin
is een DLL waarvan de broncode niet in deze repo staat — een nieuw menu-item vraagt dus een
rebuild) en de conventie **`Tools/<tool>/ME script/`** (bedoeld voor een ME-knop die een
command-line tool aanroept; onze zaak is puur een script, geen exe).

Vandaag is één rondje vijf keer handwerk — **bouwen → exporteren → Som2Modbus openen →
instellingen kiezen → Convert** — en het gaat mis zodra iemand de export vergeet te verversen
of de verkeerde installatie opent. Het script maakt er één actie van.

## Er ontbrak geen enkele bouwsteen

| Bouwsteen | |
|---|---|
| Som2Modbus aanstuurbaar | `/LOAD:` `/EXPORTFILE:` `/PATH:` `/C` `/N`, destijds toegevoegd voor de Somachine-scriptingtool |
| ME-scripting | IronPython 2.7 op de UI-thread, met de `projects`-global |
| Native export | `projects.primary.export_native(objecten, pad)` — het `.export`-formaat dat Som2Modbus leest. In gebruik in `me_snapshot.py` van [[Team-Codesys--tools]] → references/version-compare.md |
| Bouwen | `proj.active_application.generate_code()`, of de MCP-tool `Compile` |
| Exclude from build | de MCP ondersteunt dit native |
| Een menu in ME | de plugin **Automotion Tools** hangt al een *Automotion*-menu op dat command-line tools start |

## Eén ding moest wél aan de tool veranderen

Bij `/C` toonde Som2Modbus na een geslaagde VJD/EOTE-export een dialoog
*"DONE … Copy link?"* — die blokkeert elke onbewaakte run. Dat is nu onderdrukt zodra `/C`
meegegeven is (`BaseForm.DoConvert`). Zonder die fix loopt automatisering vast op een venster
dat niemand ziet.

## De instellingen in een PRG — en het toolpad juist niet

De instellingen stonden in `Som2Modbus.xml` **naast het exe**, en dát is de reden dat er per
doelproject een aparte kopie van het programma bestaat (`Som2Modbus V2.3.2_CU` en `…_Common`).
Ze horen bij het **PLC-programma**, niet bij de tool.

Zodra ze in het ME-project zitten vervalt de reden voor die kopieën, en gaan we naar **één
centrale installatie** van Som2Modbus voor alle projecten. Daarom is er een tweede scheiding:

| Wat | Waar |
|---|---|
| wat er geconverteerd moet worden | de PRG in het PLC-project — gaat mee in git |
| waar Som2Modbus staat | `som2modbus.local.txt` — machinegebonden, niet in git; waar het staat: de README |

Een project mag nog steeds een eigen tool-pad pinnen als het aan één versie vast moet; dat wint.

**Het formaat van de settings-PRG beschrijft dit blad niet meer** — het is intussen veranderd,
en een tweede beschrijving loopt uit elkaar met het origineel. De bron is
`Script Commands/Som2Modbus/AUT_Som2Modbus_Settings.template.st` (de sleutels en hun betekenis)
samen met de `README.md` in dezelfde map (waar de PRG staat, meerdere settingsblokken, waar het
tool-pad staat). Wat ontwerpmatig blijft: het `Variables`-blok heeft **exact dezelfde syntax als
het invoervak van de tool**, zodat kopiëren in beide richtingen niets kost.

## Wat geverifieerd is

- **De ontleding** — nagegaan tegen de template: 7 sleutels, 4 variabelen, uitgecommentarieerde
  opties correct genegeerd.
- **De gegenereerde `Som2Modbus.xml`** — door de echte `SoM2Modbus.exe` gedraaid op de
  CU-export. Het resultaat is **byte-identiek** aan dat van de handmatig ingevulde instellingen.
  Het XML-contract (roottag `clsProgramSettings`, de veldnamen, `ExportType` 1..6) klopt dus.
- **`/C` sluit nu netjes af** zonder venster (exitcode 0).

**Niet geverifieerd:** alles wat een open ME-sessie nodig heeft — `find_object`, het lezen van
de declaratie, `generate_code()`, `export_native()`. De idiomen komen uit een script dat in
gebruik is, en elke stap is defensief verpakt, maar de eerste run hoort met `[Convert] 0` te
gebeuren zodat je het log ziet.

## Volgende stap

Als menu-item **Automotion → Som2Modbus…** in de `Automotion Tools`-plugin. Die doet vandaag al
precies dit voor drie andere tools. Een tweede uitbreiding die stille fouten wegneemt: het
script laten melden welke gegenereerde `SOMM_*.cs` nog niet als `<Compile Include=…>` in het
`.csproj` staan — vandaag compileert een nieuwe structuur gewoon niet mee tot iemand het merkt.
