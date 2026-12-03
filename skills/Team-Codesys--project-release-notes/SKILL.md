---
name: Team-Codesys--project-release-notes
description: 'Hoe wij release notes maken voor een ME/CODESYS-project (geen library) — per versie-overgang een md naast de projectbestanden, onderbouwd door een change report (me_compare.py), plus de entry in de POU ReleaseNotes.'
when_to_use: 'Wat veranderde er tussen twee versies van een ME-project; release notes / changelog / aanpassingslog maken ("van 1.0.0.3 naar 1.0.0.4"); nieuwe projectversie uitbrengen; libupdate in een project.'
---

# Release notes van een ME-project

Voor een library zit de release-notes-tekst ín de library (POU `ReleaseNotes`, zie
[[Team-Codesys--aut-libs]] → references/conventions.md); het change report hieronder werkt daar
net zo goed als onderbouwing. Voor een **project** houden we vier dingen bij:

| wat | waar | publiek |
|---|---|---|
| korte lijst per versie | POU `ReleaseNotes` in het project | klant / service |
| uitgebreide notes: wat, waarom, waar op te letten | **één bestand per overgang**: `ReleaseNotes_<project>_<oud>_to_<nieuw>.md` | wij, later |
| git-stijl diff als onderbouwing | `_ChangeReports/<project>_<oud>_to_<nieuw>.md` | wie het wil nakijken |
| wegwijzer over alle versies | `ReleaseNotes_<project>.md` | wie zoekt waar iets zat |

Eén bestand per overgang (teamafspraak, 2026-08-11): een versiestap is de eenheid waarin gewerkt en
uitgeleverd wordt. `ReleaseNotes_<project>.md` blijft als index: uitleg, één regel per versie, het
commando en de beperkingen. Hoe zo'n overgangsbestand en de index eruitzien:
[references/example.md](references/example.md).

## Voorwaarden

- **Skill [[Team-Codesys--tools]] staat aan** — de scripts staan daar (`scripts/version-compare/`).
  Staat hij uit (CheckUpdates > Installation > Skills), dan bestaat het pad hieronder niet.
- **Python 3** op de machine (`python --version`); de scripts gebruiken enkel de standaardbibliotheek.
- **Machine Expert draait met de MCP** (plugin of desktop-app; REST-poort 52301–52320), met
  het open project **zonder niet-opgeslagen wijzigingen** — het wordt geparkeerd en achteraf terug
  geopend; bij een dirty project weigert het script.
- De versies staan als aparte bestanden in één map, met de versie in de bestandsnaam
  (`<project>_1.0.0.3.project`). Anders: `--old-file` / `--new-file` met volledige paden.

## Werkvolgorde

1. **Report genereren** — één commando, van buiten Machine Expert:

   ```
   cd "<map met de projecten>"
   python "%USERPROFILE%\.claude\skills\Team-Codesys--tools\scripts\version-compare\me_compare.py" ^
       1.0.0.1 1.0.0.2 1.0.0.3 --out-dir _ChangeReports
   ```

   Geef meteen de hele reeks: elke versie wordt één keer gesnapshot, één report per stap. Twee
   versies mag ook (dan kan `-o <bestand>`). Reken op enkele minuten per projectversie voor een
   machineproject van ±1400 objecten; start het als achtergrondtaak, ME's UI-thread staat
   ondertussen stil. Snapshots worden gecacht, dus een versie die al eens gesnapshot werd kost
   daarna seconden. Opties en cache: [[Team-Codesys--tools]] → references/version-compare.md.
2. **Report lezen** en per wijziging het thema bepalen (dezelfde aanpassing in 12 × `Init_<as>` is
   één beslissing, niet 12 items). Instellingen (taken, devices) staan in een eigen sectie bovenaan —
   [references/change-report.md](references/change-report.md).
3. **Per overgang een bestand schrijven**: kop `# <project> <nieuw> — wat er veranderde t.o.v. <oud>`,
   één regel met de datum (= wijzigingsdatum van het projectbestand) en het pad van het change report,
   dan per thema een alinea die met het *waarom* begint. Sluit af met "Administratie" (inclusief de
   tekst die in de POU hoort) en "Wat niet veranderde".
4. **Index bijwerken**: één regel per versie in de tabel.
5. **POU `ReleaseNotes`** bijwerken (Engels, kort). Staat de entry er nog niet, zeg dat expliciet in
   de md in plaats van het stil te laten.

## Van diff naar entry

- **Controleer een gewijzigde waarde tegen de rest van de oude code voor je "gewijzigd" schrijft.**
  Voorbeeld: in `Init_<as>` gaan homingparameters omhoog — maar een `PRG_Homing` legde die waarden
  voorheen al elke cyclus op. Juiste entry: "de waarde staat nu op één plaats, de machine homet
  identiek", niet "de homing is sneller gezet". Precies dat verschil moet een service-technicus weten.
- **Eén thema, niet één object per bullet.** Groepeer op de beslissing; noem de objecten in de
  alinea of in een tabel.
- **Bugfix = symptoom + oorzaak.** "SysMemSet wiste 4 bytes in plaats van de hele structuur:
  `SIZEOF(pointer)` in plaats van `SIZEOF(pointer^)`" is bruikbaar; "fix in FB_EQ_Xyz" niet.
- **Gegenereerde objecten vermeld je niet** (`Project Information/GetTextProperty(2)`, map `Library
  Information` — het report laat ze weg, beslissing 2026-08-12). Onder "administratie" hoort alleen
  wat een mens veranderde: de projectnaam/property `Project` en de ReleaseNotes-POU.
- De projectversie zit doorgaans in de **bestandsnaam**; de property `Version` in de
  projecteigenschappen wordt vaak niet bijgehouden. Neem de bestandsnaam als bron.
- **Noem bij een project met meer dan één controller altijd bij welke controller een instelling
  hoort** — taaknamen zijn per controller vaak dezelfde. Tabel als de waarden per controller verschillen.

## Referenties

| bestand | lees wanneer |
|---|---|
| [references/example.md](references/example.md) | je het eerste overgangsbestand of de index van een project schrijft |
| [references/change-report.md](references/change-report.md) | je het report leest: taakconfiguratie en deviceparameters/I-O-mapping, lange devicediffs, wat het report (nog) niet ziet |
| [references/libupdate.md](references/libupdate.md) | je een library bijwerkt in een project — nulmeting per target, versie in plaats wijzigen, GPL's vóór/na bewijzen (`me_gpl.py`), meerdere library managers, niet opslaan bij rode build |

---
*Versie 1.0.2 — historiek: [RELEASENOTES.md](RELEASENOTES.md)*
