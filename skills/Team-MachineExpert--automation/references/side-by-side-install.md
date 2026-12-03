# Een ME-versie naast de andere installeren (offline medium, CLI)

Doel: een (oudere) Machine Expert-versie van een offline medium installeren zonder dat er
iets verandert aan de versies of componenten die al op de pc staan. Twee keer zo gedaan
(V2.0.3.1 en V1.2.10.0 naast V2.1–V2.6): 0 gedeelde MSI's gewijzigd.

## Snel

```powershell
$s = "<skill>\scripts\Install-MEVersion.ps1"
& $s -Medium C:\Downloads\OfflineMedium            # analyse, geen admin; lees analysis.json
& $s -Medium C:\Downloads\OfflineMedium -Install   # UAC; duurt 10-15 min
```

`-Install` blokkeert tot de installatie klaar is: start hem met `run_in_background` en volg
`<OutDir>\install_log.txt` (regels `Installing component: … (step n/N)`, eindigt met
`=== EXIT <rc>`). Exit codes en uitvoer: zie de kop van het script.

## Het medium

```
<medium>\ProductList.sepl                         productcatalogus -> <PID> (ESME)
<medium>\<PID>\ProductVersionList.xml             één <Version id= buildNr=>; <Name> = de echte versie (bv. 2.0.3.1)
<medium>\<PID>\V<x.y>\<PID>_<id>_<build>.xml      versiespecificatie (SecoPackage per component)
<medium>\<PID>\V<x.y>\secos\*.seco                de componenten
<medium>\offlineMedium\SchneiderElectricSoftwareInstallerSetup.exe   NIET starten
```

Start de meegeleverde `SchneiderElectricSoftwareInstallerSetup.exe` **niet**: die
installeert of overschrijft de Software Installer zelf. De geïnstalleerde installer leest het
medium prima via `--source <medium>\ProductList.sepl`.

## Welke componenten wel, welke niet

Per `SecoPackage` in de spec:

| `InstallMode` | Betekenis | Doen |
|---|---|---|
| `UniqueSystem` | één exemplaar op de pc, gedeeld door alle versies (Gateway, OPC, NetmanageServer, SoftSPS, Launcher, Diagnostics, Controller/Device Assistant, DiffViewer, LicenseManager, Software Update, Motion Sizer, alle DTM's, Cognex, Tool2Tool, SQLGateway) | **weglaten**, de nieuwere die er staat werkt ook voor de oude versie |
| `UniqueVersion` | per ME-versie (LogicBuilder, repositories, M2xx, online help) | installeren, **tenzij** de UpgradeCode al een product heeft (zie Vijeo) |
| `Unlimited` | libraries, LMC/LXM-devices, firmware | installeren |

- **Vijeo valt erdoor.** In V1.2 staat Vijeo 6.2.9 als `UniqueVersion`, maar het deelt de
  MSI-UpgradeCode met de geïnstalleerde Vijeo Designer 6.2.12: dat wordt een MSI-upgrade of
  -downgrade. Het script controleert daarom elke UpgradeCode met `WindowsInstaller.Installer.RelatedProducts`.
- **Afhankelijkheden van gedeelde componenten** (`Requires/Seco`) hadden in beide gevallen
  enkel een `MinVersion`, geen `MaxVersion`: de nieuwere geïnstalleerde versie voldoet. Staat
  er ooit een `MaxVersion` in `analysis.json → sharedRequirements`, dan eerst nakijken.
- **`SelectionMode = Dependency`** (ProductEnvironment, RepositoryService, SoMachine
  Configuration Manager) kies je niet zelf; de installer zet ze erbij als ze nodig zijn.
  ProductEnvironment en RepositoryService kwamen mee (eigen UpgradeCode per versie, geen
  conflict), de Configuration Manager bleef ongemoeid omdat hij al stond.

## CLI-valkuilen

| Symptoom | Oorzaak / oplossing |
|---|---|
| `Application is already running` + NullReferenceException | de installer-GUI staat open. `CloseMainWindow()` sluit hem niet (er hangt een bevestigingsdialoog): vraag de gebruiker hem te sluiten |
| `Please start command line window with admin rights!` | ook `Get-AvailableComponents` vraagt admin: alles in één elevated script, één UAC-prompt |
| `Following component does not exist: LogicBuilder_2.0.0.0_22.5.30.1` | componentnaam = **basisnaam van het `.seco`-bestand** (`SecoFile/@file`), niet `Name_Version_Build` uit de spec (`22.5.30.1` ≠ `22.05.30.01`, `Core Libraries` → `CoreLibraries_2.0.3.0_…`). Het script valideert elk label tegen `Get-AvailableComponents` vóór het installeert |
| `--help` geeft niets bruikbaars | de opties staan als CommandLineParser-attributen in de exe: laden met **32-bit** PowerShell (`SysWOW64`) en via reflection de `Verb`/`Option`-attributen uitlezen |
| `Get-AvailableVersions` lijkt leeg in een gefilterde tail | de tabel komt op meerdere regels; lees het hele log |

Relevante verbs: `Get-AvailableVersions`, `Get-AvailableSets`, `Get-AvailableComponents`,
`Install-Components` (`--components` ;-gescheiden), `Install-Sets`, `Install-Product`,
`Get-ProductComponentsStatus`. Elk met `--productId ESME --productVersion <id>
--productBuild <buildNr> --source <ProductList.sepl>`; `--languages en` beperkt de talen.

## Controle achteraf

Het script legt een snapshot van de MSI-producten (Uninstall-sleutels, 32 en 64 bit) vóór en
na de installatie vast in `msi_diff.txt`. Verwacht: enkel `+`-regels van per-versie pakketten
(versie-reeks `20.22.x` voor V2.0, `12.2x.x` voor V1.2), geen enkele `-`-regel. Daarnaast:
`C:\Program Files\Schneider Electric\EcoStruxure Machine Expert\V<x.y>\LogicBuilder.exe` bestaat
en `C:\ProgramData\Schneider Electric\WebInstaller\<PID>-<id>-<build>\` is aangemaakt.
Opstarten en licentie test je apart (zie [autonomous-session.md](autonomous-session.md)).
