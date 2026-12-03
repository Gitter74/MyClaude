# Software Installer — verdwenen versie herstellen

## Symptoom

Machine Expert V2.x staat gewoon in `C:\Program Files\Schneider Electric\EcoStruxure
Machine Expert\V2.x` en werkt, maar de Software Installer toont de versie niet in de
Version-dropdown. Een patch importeren geeft:

> **No suitable version of required product is installed: EcoStruxure Machine Expert V2.2.0.0**

De software zelf is niet stuk. Enkel de **inventaris van de installer** is de versie kwijt.
Herinstalleren is niet nodig.

## Hoe de installer bijhoudt wat geïnstalleerd is

Alles zit in één SQLite-bestand:

```
C:\ProgramData\Schneider Electric\WebInstaller\Configuration.db
```

Twee rijen per versie zijn essentieel:

| Tabel | Inhoud |
|---|---|
| `Products` | de versierij zelf — `Label` (bv. `ESME-2.2.0.0-24.07.19.02`), versie- en buildvelden, `IsInstalled` |
| `ProductsBasicFiles` | een **ZIP-blob** met de specificatiebestanden van die versie (tientallen MB uitgepakt) |

Bij het importeren van een patch vergelijkt de installer de eis uit
`meta-inf/Manifest.xml` van de `.seco` **alleen** met de tabel `Products`. Wat er op
schijf staat of in het register, telt niet mee. Geen rij = geen patch.

## Waarom een versie verdwijnt

Bij elke start ruimen twee onafhankelijke opkuisers op:

| Opkuiser | Wist de versie wanneer |
|---|---|
| `VerifyExistedProductDataValidOrNot` | `IsInstalled = 0` en er staan geen acties open |
| `UpdateVersionFromSpecificationFilesOfDb` | de `ProductsBasicFiles`-blob ontbreekt |

Daarom is enkel de `Products`-rij terugzetten **niet genoeg** — die is binnen enkele
seconden weer weg. Beide rijen moeten er staan, met `IsInstalled = 1`.

## Diagnose

```powershell
cd C:\ProgramData\Schneider Electric\WebInstaller
Select-String -Path SchneiderElectricSoftwareInstaller.log `
  -Pattern "Deleting product information|specification files missing" | Select-Object -Last 10
```

De regel die je zoekt:

```
ERROR  specification files missing in database, only possible workaround is to delete version from db
INFO   Deleting product information (ESME-2.2.0.0-24.07.19.02) from DB.
```

Het label in die regel is precies wat je moet herstellen. Overzicht opvragen:

```powershell
python <skillmap>\scripts\restore_me_version.py --list
```

Dat toont wat de installer kent en welke versies hij kwijt is — herkenbaar doordat er
nog installed-base-records van bestaan zonder `Products`-rij.

## Herstel

> **Python vereist.** `restore_me_version.py` (ook `--list` hierboven) draait enkel met
> Python, en dat staat niet op elke machine. Ontbreekt het, dan stopt het hier: installeer
> het niet zelf, meld het aan de gebruiker.

Het script wijzigt de database van de installer. Daarom in deze volgorde:

1. **Sluit eerst de Software Installer.**
2. **Eerst `--dry-run`** — toont wat er zou gebeuren, zonder iets te schrijven:

   ```powershell
   python <skillmap>\scripts\restore_me_version.py --restore ESME-2.2.0.0-24.07.19.02 --dry-run
   ```

3. **Toon de gebruiker die uitvoer en wacht op zijn akkoord.**
4. Pas dan echt herstellen:

   ```powershell
   python <skillmap>\scripts\restore_me_version.py --restore ESME-2.2.0.0-24.07.19.02
   ```

Het script maakt een backup van `Configuration.db`, haalt de originele
specificatiebestanden bij Schneider op, bouwt de blob in het formaat dat de installer
zelf gebruikt, en zet beide rijen terug.

Start daarna de installer: de versie staat in de lijst en de patch importeert normaal.
De installer herleest de specificatie en herschrijft de blob zelf — dat hoort zo.

Terugdraaien kan altijd: installer sluiten en
`Configuration.db.bak-before-restore` over `Configuration.db` kopiëren.

## Valkuilen

- **Oude versies zijn nog gewoon downloadbaar.** Ze verdwijnen uit de installer, niet
  van de server.
- **403 op `AddOnList` is normaal.** Ook V2.6 geeft 403 en installeert prima. Gebruik
  dat nooit als bewijs dat een versie ingetrokken is.
- **`C:\Windows\Temp\ESMEI` helpt niet.** De `V2.x`-mappen daar zijn leeg; de
  specificatie bestaat enkel in de blob en op de server.
- **Een `.seco` is een gewone ZIP** — `meta-inf/Manifest.xml` toont in welk
  versiebereik de patch past.
- **Er moet nog één gezonde versie van hetzelfde product overblijven.** Het script
  kloont daarvan de `Products`-rij en de `ProductList.sepl`. Is élke versie van een
  product weg (bv. `EAE`), dan stopt het script met *"Geen gezonde …-versie gevonden om
  als sjabloon te gebruiken"*. Voor ME is dat in de praktijk geen probleem.
- **Herstel enkel wat écht geïnstalleerd is.** Controleer
  `…\EcoStruxure Machine Expert\V2.x\product-information.config` vóór je herstelt —
  installed-base-records blijven soms achter na een verwijderd product, en dan zet je
  een spookversie in de lijst.

Werking van binnenuit, tabellen en codepaden: zie [installer-internals.md](installer-internals.md).
