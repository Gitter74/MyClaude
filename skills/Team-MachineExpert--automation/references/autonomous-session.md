# Autonoom een Machine Expert-sessie draaien

De keten: **LogicBuilder starten met de MCP → project aanmaken of openen →
werken via de `mcp__CodesysServer__*`-tools → instantie stoppen.** Alles hieronder is
gemeten op ME **V2.3** met een TM241CEC24T (15/10/2026).

Voor het werk *in* een project: [[Team-Codesys--mcp]] (libraries, RunScript, popups),
[[Team-Codesys--programming]]. Zonder IDE en zonder MCP: `headless-scripting.md` (zelfde map).

## 0. Grondregels

Staan in de SKILL.md van [[Team-MachineExpert--automation]] (eerst `ListInstances`, nooit een
LogicBuilder afsluiten die je niet zelf startte, testprojecten in een eigen map).

## 1. Starten

Twee MCP-servers bieden dezelfde REST-API en tools aan (McpCodesysServer ziet geen verschil):

- **De native plugin** (`MachineExpertMCP.plugin.dll`, standaard) — geïnstalleerd met
  `Plugins\Machine Expert MCP\Install.bat` van de AUT_Claude-map in elke ME-versie (V2.1–V2.6) en
  SoMachine V4.41. Start **vanzelf** met LogicBuilder: geen `--runscript`, geen script command.
  Menu **AI → Machine Expert MCP…** toont versie, poort, licentie, Start/Stop. Sneller (2,7× per
  TestList-ronde, lezen tot 100×) en zonder SomDeveloperLib/FormInfoMCP. `/api/ping` geeft
  `"server": "MachineExpertMCP.plugin"`.
- **De desktop-app** (`Scripts\Machine Expert MCP.dll`) — enkel via `--runscript="Machine Expert MCP.py"`.
  Start je die in een ME mét plugin, dan heeft die ene ME twee poorten (beide in `ListInstances`).
  Kies er één en blijf daarbij.

```powershell
powershell -File "<deze skillmap>\scripts\Start-MachineExpertMCP.ps1" -List          # versies, plugin, script commands
powershell -File "<deze skillmap>\scripts\Start-MachineExpertMCP.ps1" -Version V2.3  # plugin als die er is
powershell -File "<deze skillmap>\scripts\Start-MachineExpertMCP.ps1" -Version V2.3 -Desktop
```

Stdout is één JSON-regel: `{"success":true,"pid":11804,"port":52301,"version":"V2.3","server":"plugin","seconds":21}`.
Exit 0 = MCP up, 1 = gestart maar niet bereikbaar, 2 = versie ontbreekt, of geen plugin én geen script command.
Lopende instanties blijven staan; het script meldt de **nieuwe** poort (52301–52320).
Die poort gebruik je als `projectName` (`"52301"`) zolang er nog geen project open is.

Wat het script doet, voor als je het met de hand moet:

```powershell
# plugin
Start-Process -FilePath $exe -ArgumentList '--SignatureVerificationWarningLevel=Silent'
# desktop-app
Start-Process -FilePath $exe -ArgumentList @(('--runscript="{0}"' -f $py), '--SignatureVerificationWarningLevel=Silent')
```

- `$exe` = `C:\Program Files\Schneider Electric\EcoStruxure Machine Expert\V2.x\LogicBuilder.exe`
  (SoMachine: `C:\Program Files (x86)\Schneider Electric\SoMachine Software\V4.41 Motion\`).
- Plugin geïnstalleerd = `<install>\LogicBuilder\PlugIns\{5F1FB392-0ED3-41F6-B07D-F8A2F5A06099}\<versie>\MachineExpertMCP.plugin.dll`.
  Met `"AutoStart": false` in de `Machine Expert MCP.json` van die GUID-map komt er geen poort
  tot iemand **Start** drukt in het AI-tabblad.
- `$py` (desktop-app) = `Machine Expert MCP.py`, gezocht in `<install>\LogicBuilder\Script Commands\`, dan
  `%LocalAppData%\EcoStruxure Machine Expert\Script Commands\` (V2.2+), dan
  `C:\ProgramData\EcoStruxure Machine Expert\Script Commands\` (≤ V2.1).
- **`--SignatureVerificationWarningLevel=Silent` altijd.** Zonder blokkeert een modale
  "Integrity Verification"-dialoog (de MCP-DLL is niet ondertekend) het opstarten: het
  proces draait, de poort komt nooit.
- **Desktop-app: pad tússen aanhalingstekens ín het argument.** Anders splitst ME op de spatie in
  `Program Files` ("Could not find file 'C:\Program'").
- **Geen poort, plugin geïnstalleerd?** Geen geldige licentie (de server start dan niet; zie
  **AI → Machine Expert MCP… → About / License…**), `AutoStart` uit, of een dialoog bij het opstarten.
  Log: `%LOCALAPPDATA%\Automotion\MachineExpertPlugIns\MachineExpertMCP.log`.

Duur: **20–50 s**. Na een plugin-installatie (de plugincache `C:\ProgramData\AP\PlugInCaches`
is dan gewist) **4–5 minuten** — dat is geen hang.

## 2. Nieuw project met een controller

Er is geen aparte MCP-tool voor; het gaat via `RunScript` met de Schneider-global
`new_project`. RunScript geeft `_mcp_out`, `_mcp_data` en `print` terug; de voorbeelden hieronder
schrijven hun resultaat toch naar een bestand, zodat het ook bewaard blijft als het script halverwege
faalt.

**a. Controller-ID opzoeken** (type/id/versie verschillen per geïnstalleerde versie):

```python
import System
out = []
for d in device_repository.get_all_devices():
    n = d.device_info.name
    if 'TM241' in n or 'LMC' in n:          # filter naar wens
        i = d.device_id
        out.append('%s | type=%s id=%s ver=%s' % (n, i.type, i.id, i.version))
System.IO.File.WriteAllText(r'C:\...\devs.txt', chr(10).join(out))
```

Voorbeelden op V2.3: `TM241CEC24T/U` = 4096 / `101a 0706` / `5.3.12.51`, `TM251MESE` =
4096 / `101a 0750`, `PacDrive LMC 300/400/…` = 4096 / `1003 0082` / `1.80.2.2`.
Kies bij meerdere versies van hetzelfde toestel de hoogste.

**b. Project aanmaken** (`RunScript`, projectName = de poort):

```python
import System
try:
    c = new_project.create_common_project_settings()
    c.project_name = 'MijnTest'               # ZONDER .project
    c.project_path = r'C:\Test\MijnTest'      # map moet bestaan
    c.title = 'MijnTest'                      # verplicht
    c.author = 'Claude'
    c.company = 'Automotion'
    k = new_project.create_controller_settings()
    k.type = 4096
    k.id = '101a 0706'
    k.version = '5.3.12.51'
    k.device_name = 'MyController'
    k.implementation_language = k.implementation_language.structured_text
    new_project.create_project(c, k)
    r = 'OK ' + str(projects.primary.path)
except Exception as e:
    import traceback
    r = 'ERR ' + traceback.format_exc()
System.IO.File.WriteAllText(r'C:\Test\MijnTest\create.txt', r)
```

Duur ~20 s. Resultaat: een standaardproject met `Application`, `SR_Main` (in de MAST-taak) en
een `GVL`. **Het bestand heet `MijnTest` zonder extensie** — doe dus meteen:

**c. `SaveProjectAs`** naar `C:\Test\MijnTest\MijnTest.project`. Vanaf dan is de projectnaam
voor de MCP `MijnTest` en kan je het later gewoon met `OpenProject` heropenen.

Valkuilen:

| Melding / symptoom | Oorzaak | Doe |
|---|---|---|
| `The property Title must not be null` | `title` niet gezet | `c.title` invullen |
| `A primary project is already open at …` | er staat al een project open | eerst `CloseProject` |
| project opent **read-only**, "could not be saved" | `.project` in `project_name` gezet | nooit doen; zonder extensie + `SaveProjectAs`. Zit je erin: instantie stoppen en opnieuw starten (een close ruimt die toestand niet op) |
| achtergebleven `<naam>.~u` | lockfile van een mislukte poging | mag weg zodra niets het project open heeft |

`project_type` laat je op de standaard (StandardProject). Waarden ter info:
`EDESIGN_Project=0, StandardProject=1, EmptyProject=2, Library=3, SmartTemplateProject=4`.

## 3. Testen

- Code: `CreateCode` / `WriteCode` / `ChangeCode` (prefereer ChangeCode voor kleine wijzigingen).
  Een POU die je wil laten compileren moet onder de Application hangen en aangeroepen worden
  (bv. vanuit `SR_Main`), anders wordt hij niet meegebouwd.
- `Compile` — ~3 s op een leeg TM241-project; verwacht resultaat
  `0 errors, 1 warnings` (de CheckBounds-waarschuwing). Fouten komen terug met Source + Position.
- Online/simulatie (`LoginToPLC`, `ReadVariables`, `StartApplication`) is niet in deze skill
  uitgetest. Let op: met een simulatiecontroller ziet de **desktop-app** soms de Application-POU's
  niet; de plugin heeft dat probleem niet (online met simulatie getest op V2.2 en V4.41). Een
  simulatie faalt ook bij een projectpad langer dan ±260 tekens — houd testprojecten op een kort pad.
- `SaveProject` vóór je stopt als het resultaat bewaard moet blijven.

## 4. Afbreken

1. `CloseProject` (eventueel zonder opslaan voor een wegwerpproject).
2. `Stop-Process -Id <de PID uit stap 1>` — enkel de PID die jij gestart hebt. Laat er geen
   achter (een LogicBuilder met de desktop-app houdt bovendien de per-versie DLL's in `Libs\` vast).

`ExitMCP` stopt enkel de REST-server, niet LogicBuilder — niet nodig als je het proces toch stopt.
Bij de plugin staat de server daarna op *Stopped* tot iemand **Start** drukt in het AI-tabblad
(of ME herstart); gebruik het dus niet op een ME van de gebruiker.

## 5. Wat er op de pc moet staan

Volledige installatie: `Documentation\Integretate_in_Machine_Expert.txt` en
`Documentation\Install_claude_CLI_EN.txt` in de AUT_Claude-repo. Kort:

1. **Machine Expert** (de gewenste versies) met de controllers/packages die je wil gebruiken.
2. **Claude Code** + git, en de **.NET 8 Desktop Runtime** (McpCodesysServer is framework-dependent).
3. **AUT_Claude-repo** gekloond. Daarin zitten al: `Programs\MCPCodesysServer\`,
   `Plugins\Machine Expert MCP\` (de native plugin, één build per ME-versie), de desktop-app
   (`Scripts\Machine Expert MCP.dll` + `FormInfoMCP.exe`, `Libs\<versie>\` = SomDeveloperLib per
   ME-versie), de script commands en deze skill.
4. **`Scripts\Machine Expert MCP.json`** uit de `.default`, met `AllowScripting: true` (zonder kan
   RunScript, en dus project aanmaken, niet). De plugin-installer kopieert dit bestand bij de eerste
   installatie naar elke ME-versie (zie 5); voor de desktop-app ook `ExtraAssemblyPath` = `<repo>\Libs`.
5. **Plugin installeren:** alle ME's sluiten, `Plugins\Machine Expert MCP\Install.bat` (vraagt
   admin) — installeert in elke gevonden ME/SoMachine. Daarna leeft de config per versie in
   `<ME>\LogicBuilder\PlugIns\{5F1FB392-0ED3-41F6-B07D-F8A2F5A06099}\Machine Expert MCP.json`
   (later aanpassen = dáár, of in het AI-tabblad met `"ExpertMode": true`; de plugin leest
   `Scripts\…json` niet meer). Eerste ME-start daarna: 4–5 min.
   *Enkel voor de desktop-app:* `Script Commands\Install.bat` — zet `Machine Expert MCP.py` klaar
   voor elke ME-versie en vult het DLL-pad in.
6. `.mcp.json` (of de globale `CodesysServer`-entry in `%USERPROFILE%\.claude.json`) die naar
   `<repo>\Programs\MCPCodesysServer\McpCodesysServer.exe` wijst; Claude Code daarna herstarten.
7. **Licentie** voor de MCP — machinegebonden, dus een nieuwe aanvragen op die pc (zelfde
   procedure als DiagViewer). Eén licentie (`%AppData%\Automotion\MachineExpertMCP\Licensing\license.skm`)
   geldt voor plugin én desktop-app; in de plugin: **AI → Machine Expert MCP… → About / License…**
   (aanvraagbestand opslaan, `.skm` importeren). Zonder licentie start de REST-server niet en
   antwoordt de poort nooit.
8. `Skills\LinkSkills.cmd` draaien zodat deze skill gevonden wordt.
9. Voor echt onbewaakt werk: de `mcp__CodesysServer__*`-tools en PowerShell in de
   Claude Code-permissies toelaten, anders vraagt elke stap om bevestiging.
