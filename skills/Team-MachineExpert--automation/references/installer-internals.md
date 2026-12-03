# Software Installer — werking van binnenuit

Naslag bij [installer-repair.md](installer-repair.md). Alles hieronder is afgeleid uit de assemblies in
`C:\Program Files (x86)\Schneider Electric\Schneider Electric Software Installer`
en uit `SchneiderElectricSoftwareInstaller.log`.

## Bestanden en mappen

| Pad | Rol |
|---|---|
| `C:\ProgramData\Schneider Electric\WebInstaller\Configuration.db` | de volledige inventaris (SQLite, schrijfbaar zonder admin) |
| `…\WebInstaller\SchneiderElectricSoftwareInstaller.log` | log, groeit aan, bevat volledige stacktraces |
| `…\WebInstaller\SelectedVersions\<label>\` | tijdelijk uitgepakte specificatie, per sessie |
| `C:\Windows\Temp\ESMEI` | bronmap; enkel `ProductList.sepl` en `<PID>\ProductVersionList.xml`, de `V2.x`-mappen zijn leeg (admin-only) |
| `C:\ProgramData\EcoStruxure Machine Expert\Configuration Manager\SecoRepository` | hierheen kopieert de installer een geïmporteerde `.seco` |
| `C:\ProgramData\EcoStruxure Machine Expert\FirmwareRepository` | firmware, **gedeeld over alle ME-versies** |

## Tabellen in Configuration.db

| Tabel | Betekenis |
|---|---|
| `Products` | één rij per geïnstalleerde versie. `Name` is de product-id (`ESME`, `EMET`, `SSC`, `EAE`), niet de weergavenaam |
| `ProductsBasicFiles` | `ProductLabel` + ZIP-blob met de specificatiebestanden |
| `Secos` / `SecoRequirements` | de losse componenten en hun versievereisten |
| `Packages` | koppelt component aan product; `ProductLabel = 'AddOn'` voor geïmporteerde patches |
| `ContainerSecos` | welke sub-seco's in een geïmporteerde patch zitten |
| `InstalledBaseItemsTarget` | installed base per versie — **blijft staan als de Products-rij gewist wordt**, en verraadt dus welke versies verdwenen zijn |
| `CDSPackages` | geïmporteerde CODESYS-packages |

`SecoRequirements.MinVersion`/`MaxVersion` zijn ints, byte-gepakt:
`major<<24 | minor<<16 | servicepack<<8 | patch`. `2.2.0.0` = 33685504,
`2.2.0.99` = 33685603.

## Inhoud van de spec-blob

```
ProductList.sepl                              productcatalogus, identiek in élke ESME-blob
ProductList.sepl.checksum                     SHA256, hoofdletter-hex
<PID>/ProductVersionList.xml                  precies één <Version>-element
<PID>/ProductVersionList.xml.checksum         SHA256, hoofdletter-hex
<PID>/V<x.y>/<PID>_<versie>_<build>.xml       de versiespecificatie, 20-25 MB
```

De versiespecificatie is het zwaargewicht: ze bevat alle componenten, installatiepaden,
sets, talen en de `PublicKey` waartegen handtekeningen van patches gecontroleerd worden.

## Codepad bij het starten

```
Facade..ctor
└── VersionHandler..ctor → UpdateVersionHandler
    ├── ConfigurationDb.VerifyExistedProductDataValidOrNot     ← opkuiser 1
    └── VersionHandler.GetVersionsFromDb
        └── UpdateVersionFromSpecificationFilesOfDb            ← opkuiser 2
```

**Opkuiser 1** leest `SELECT [Name],[Label],[InstallConfigurations],[IsInstalled] FROM
[Products]` en wist een product als er geen openstaande acties zijn én
`IsInstalled = 0`.

**Opkuiser 2** haalt de blob op, schrijft hem weg als `<label>.seco`, pakt hem uit naar
`SelectedVersions\<label>\` en leest de specificatie. Ontbreekt de blob, dan logt hij
*"specification files missing in database, only possible workaround is to delete version
from db"* en wist het product.

Let op: de blob van elk product wordt in dezelfde lijst ingelezen. Zet er dus **nooit**
de volledige `ProductVersionList.xml` in — dan registreert de installer alle versies uit
die catalogus als geïnstalleerd.

## Codepad bij het importeren van een patch

```
AddOnHandler.ImportExternalComponent
├── VersionHandler.IsMinimumRequirementFullFilled     ← hier komt de foutmelding vandaan
├── Signing.ValidateXmlSignatureOfXmlString           ← handtekening tegen PublicKey van de versie
├── kopieert de .seco naar SecoRepository
├── IDatabaseService.AddProductComponent              → Packages('AddOn', label)
└── AddChildContainerComponent per sub-seco           → ContainerSecos
```

`IsMinimumRequirementFullFilled` overloopt de geïnstalleerde versies en vraagt drie
dingen tegelijk:

1. `IsInstalled` is waar,
2. de **weergavenaam** is gelijk aan `Requires/Product/@Name` uit het manifest — die
   naam komt niet uit de kolom `Name` maar wordt opgezocht in de
   `InstallConfigurations`-XML via `<Product id="ESME"><Name lang="en">`,
3. `MinVersion <= versie <= MaxVersion`.

Faalt dat voor alle versies, dan verschijnt *"No suitable version of required product is
installed"* met de productnaam en de MinVersion erachter.

## Downloadserver

```
https://www.seupdate.schneider-electric.com/download/SoMachine IIoT/Release/<PID>/
    ProductVersionList.xml            volledige catalogus, alle builds
    V<x.y>/<PID>_<versie>_<build>.xml de versiespecificatie
    secos/<component>.seco            de losse componenten
```

De spatie in `SoMachine IIoT` moet ge-encodeerd worden. `AddOnList` geeft 403 voor élke
versie, ook de actuele — dat is geen indicatie dat een versie ingetrokken is.

## Een verdwenen versie herkennen zonder log

Labels in `InstalledBaseItemsTarget` die niet meer in `Products` staan, zijn versies die
ooit geregistreerd waren en later gewist zijn. Dat is wat `--list` gebruikt.
