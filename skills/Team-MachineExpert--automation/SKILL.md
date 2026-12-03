---
name: Team-MachineExpert--automation
description: Machine Expert aansturen zonder klikken: ME met de MCP starten (testproject), headless scripten, een ME-versie naast de andere installeren via de installer-CLI, of een versie herstellen die de installer kwijt is.
when_to_use: ME openen, testproject, ListInstances leeg, script zonder IDE/boot-app, ME-versie/offline medium installeren, "No suitable version of required product", "currently in use by", "Title must not be null"
---

# Machine Expert automatiseren

Routes om Machine Expert aan te sturen zonder dat iemand iets aanklikt. Kies de route,
lees dan het referentiebestand. Voor het werk *in* een project via de MCP (RunScript, ChangeCode,
popups, libraries): [[Team-Codesys--mcp]].

## Welke route?

| Je wil… | Route | Lees |
|---|---|---|
| zelf ME openen met de MCP, een testproject met een controller aanmaken, compileren, afbreken; of `ListInstances` vindt niets | **Interactieve sessie** (`LogicBuilder.exe` met de native MCP-plugin, of `--runscript` voor de desktop-app, + CodesysServer MCP) | `references/autonomous-session.md` |
| onbewaakt/herhaald scripten zonder IDE: batch over projecten of libversies, boot-applicatie bouwen, projectdata uitlezen | **Headless** (`LogicBuilderShell.exe --noUI --runscript=`) | `references/headless-scripting.md` |
| een geïnstalleerde ME-versie ontbreekt in de Software Installer, een patch/`.seco` weigert | **Installatie herstellen** (`Configuration.db`) | `references/installer-repair.md` |
| een (oudere) ME-versie van een offline medium installeren zonder bestaande versies of gedeelde componenten te raken | **Naast elkaar installeren** (`SchneiderElectricSoftwareInstaller.Cli.exe Install-Components`) | `references/side-by-side-install.md` |

Vuistregel headless vs MCP: onbewaakt en herhaald over veel projecten → headless; één project
waar je werkend aan bijstuurt → MCP. Headless is niet sneller per project.

## Harde regels

- **Kijk eerst wat er al draait:** `ListInstances`. Is er een instantie met het juiste project,
  gebruik die. Start enkel een nieuwe als je er een nodig hebt.
- **Raak nooit een LogicBuilder aan die je niet zelf gestart hebt.** Een `LogicBuilder.exe`
  zonder MCP-poort is waarschijnlijk de gebruiker aan het werk — en met de native plugin heeft
  óók de LogicBuilder van de gebruiker een poort. Onthoud de PID die jij startte; enkel die mag
  je achteraf afsluiten (`Stop-Process -Id <PID>`).
- **De native plugin is de standaard.** Is hij in die ME-versie geïnstalleerd
  (`Plugins\Machine Expert MCP\Install.bat` van de AUT_Claude-map, menu **AI → Machine Expert MCP…**),
  dan start de MCP vanzelf met LogicBuilder — géén `--runscript`. Met `--runscript` start je er de
  desktop-app bij: twee poorten voor één ME. `scripts/Start-MachineExpertMCP.ps1` kiest zelf
  (plugin als die er is met `AutoStart`, anders desktop-app; `-Desktop` forceert de desktop-app).
- **`--SignatureVerificationWarningLevel=Silent` altijd meegeven** bij `LogicBuilder.exe`. Zonder
  blokkeert een modale "Integrity Verification"-dialoog (de MCP-DLL is niet ondertekend) het
  opstarten: het proces draait, de MCP-poort komt nooit.
- **Desktop-app: pad tússen aanhalingstekens ín het argument** (`--runscript="C:\Program Files\…"`),
  anders splitst ME op de spatie ("Could not find file 'C:\Program'").
- **`ExitMCP` stopt enkel de REST-server, niet LogicBuilder** (plugin: herstarten via
  **AI → Machine Expert MCP… → Start**). Afbreken = `CloseProject` → je eigen PID stoppen. Laat geen
  LogicBuilder achter die je zelf startte (de desktop-app houdt de DLL's in `Libs\` vast).
- **Testprojecten in een eigen map** (scratchpad of `Test`-map), nooit in een klantproject.
- **Nieuw project:** `project_name` zonder `.project` (anders read-only), `title` verplicht,
  daarna meteen `SaveProjectAs` naar `<naam>.project`.
- **Opstarttijd:** 20–50 s; eerste start na een plugin-installatie (plugincache gewist) 4–5 min — geen hang.
- **Headless: werk altijd op een kopie** van het project (exclusieve lock, ook `allow_readonly`
  helpt niet), schrijf resultaten naar een bestand (stdout is buildgeruis), en draai met een
  timeout + kill van de procesboom (`connect()` kan eindeloos hangen).
- **Installer herstellen:** sluit eerst de Software Installer; herstel enkel versies die écht op
  schijf staan (`product-information.config`); beide rijen (`Products` + `ProductsBasicFiles`)
  moeten terug, anders wist de installer de versie binnen seconden opnieuw.
- **Versie naast andere installeren:** nooit de `SchneiderElectricSoftwareInstallerSetup.exe` van
  het medium starten (overschrijft de installer); geen `UniqueSystem`-componenten en niets waarvan
  de MSI-UpgradeCode al geïnstalleerd is (Vijeo!); componentnamen = `.seco`-basisnaam. Gebruik
  `scripts/Install-MEVersion.ps1`: eerst analyse, dan `-Install` (één UAC, GUI moet dicht).

## Referenties

| Bestand | Lees wanneer |
|---|---|
| `references/autonomous-session.md` | je ME start met de MCP: startscript en exit codes, controller-ID opzoeken, project aanmaken via `new_project`, valkuilen-tabel, testen/compileren, afbreken, wat er op een nieuwe pc moet staan |
| `references/headless-scripting.md` | je een script zonder IDE draait: aanroep, API-stubs (`ScriptLib\Stubs`), resultaatbestand-patroon, projectlock, IronPython-valkuilen (`ScriptGateways` zonder `len()`, hangende `connect()`), wat niet kan (PacDrive online), boot-app bouwen, Launcher-CLI, headless vs MCP |
| `references/installer-repair.md` | de Software Installer een versie niet toont of een patch weigert: diagnose in het log, herstel met het script, valkuilen |
| `references/side-by-side-install.md` | je een ME-versie van een offline medium bijinstalleert: mediumstructuur, welke componenten wel/niet (InstallMode, UpgradeCode), CLI-verbs en valkuilen, controle achteraf |
| `references/installer-internals.md` | je moet weten hoe de installer intern werkt: bestanden, tabellen van `Configuration.db`, spec-blob, codepaden, downloadserver |
| `scripts/Start-MachineExpertMCP.ps1` | LogicBuilder starten met de MCP (`-List`, `-Version V2.3`, `-Desktop`); stdout = één JSON-regel met pid/port/server |
| `scripts/Install-MEVersion.ps1` | `-Medium <map>` analyse (geen admin) → `analysis.json`/`components.txt`; `-Install` elevated met labelcontrole en MSI-diff; stdout = één JSON-regel |
| `scripts/restore_me_version.py` | `--list` / `--restore <label>` (`--dry-run`) om een verdwenen versie terug te zetten |

---
*Versie 1.0.3 — historiek: [RELEASENOTES.md](RELEASENOTES.md)*
