# Machine Expert headless scripten

Machine Expert kan een CODESYS-scriptengine-script draaien zonder dat de IDE
opengaat en zonder dat er iemand klikt. Dat is de weg voor onbewaakt en
herhaalbaar werk. Voor **interactief** werk aan een `.library` blijft de MCP beter
— zie [[Team-Codesys--mcp]] en de afweging onderaan.

> Alles hieronder is gemeten op ME **V2.2.2** op een echt project
> (`ME2220_CU_4.4.0.3.project`, 12 MB, twee controllers). Waar iets een aanname is,
> staat dat erbij.

## 1. De aanroep

```
"C:\Program Files\Schneider Electric\EcoStruxure Machine Expert\V2.2\LogicBuilderShell.exe" --noUI --runscript=<volledig pad naar script.py>
```

- **`LogicBuilderShell.exe`** is de consolevariant en de juiste keuze. Hij neemt
  `--noUI`, toont geen venster en **sluit vanzelf af** als het script klaar is.
- **`LogicBuilder.exe`** neemt óók `--runscript=` (zonder `--noUI`), toont dan het
  volledige IDE-venster en sluit daarna eveneens af (exit code 0) — het duurt alleen
  merkbaar langer. Gebruik dit enkel om te zién wat er gebeurt tijdens foutzoeken;
  het deblokkeert **niets** (zie §6).
- Er is één installatie per versiemap: `…\EcoStruxure Machine Expert\V<x.y>\`.
  `Launcher.exe where` geeft ze netjes terug (§8).

In het script zijn dezelfde globals beschikbaar als bij `RunScript` via de MCP:
`system`, `projects`, `online`, `librarymanager`, `device_repository`. Het is
IronPython **2.7** — geen f-strings, `%`-formatting.

## 2. Waar de API staat

Volledige, leesbare stubs van de scriptengine staan gewoon op de machine:

```
…\V2.2\LogicBuilder\ScriptLib\Stubs\scriptengine\*.pyi      (67 bestanden)
```

Dit is de referentie — raadpleeg die in plaats van te gokken. De nuttigste:

| Bestand | Wat erin zit |
|---|---|
| `ScriptProjects.pyi` | `projects.open(path, …, allow_readonly=…)` |
| `ScriptProject.pyi` / `ScriptTreeObject.pyi` | `proj.find(naam, recursive)`, `export_native`, `save_archive` |
| `ScriptApplication.pyi` | **`create_boot_application(pad)`** |
| `ScriptOnline.pyi` | `online.gateways`, `create_online_device`, `connect`, `upload_file` / `download_file`, `get_file_list_of_directory` |
| `ScriptDeviceObject.pyi` | `get_address`, `get_gateway`, `set_gateway_and_address` |
| `ScriptSystem.pyi` | `prompt_handling`, `prompt_answers`, `get_message_categories`, `get_message_objects` |

## 3. Resultaten terugkrijgen: schrijf naar een bestand

**Stdout is onbruikbaar als resultaatkanaal.** Bij een build spuwt ME er tientallen
`Build: Information:`-regels in; jouw uitvoer verdrinkt erin. Het patroon dat werkt:

```python
import traceback
RESULT = "C:\\...\\result.txt"
_lines = []

def emit(text):
    # herschrijf het hele bestand bij elke regel: na een harde crash of een kill
    # staat alles wat je tot dan emit'te er nog steeds in
    _lines.append(text)
    h = open(RESULT, 'w'); h.write("\n".join(_lines) + "\n"); h.close()

try:
    emit("STEP opening project")
    ...
    emit("OK <wat er lukte>")
except:
    emit("FATAL %s" % traceback.format_exc())
```

Gebruik een prefix per regelsoort (`STEP` / `OK` / `ERR` / `FATAL`) zodat de
aanroeper kan vertakken. Vang **per deeltaak** af in plaats van één grote `try`,
anders stopt je batch bij het eerste project dat tegenvalt.

Hou de stdout wél vast, maar toon hem enkel als er iets misging — dan is het
buildlog precies wat je nodig hebt.

## 4. Werk altijd op een kopie van het project

ME neemt een **exclusieve lock** op een open project. Staat het project open in de
IDE van de collega (of van jezelf), dan faalt openen:

```
StandardError: The selected project is currently in use by '<gebruiker>' on '<machine>'.
```

`projects.open(pad, allow_readonly=True)` helpt **niet** — die wordt even hard
geweigerd. Getest en bevestigd.

**Kopieer het project naar een werkmap en open de kopie.** Dat lost de lock op én
garandeert dat je het echte project nooit wijzigt — belangrijk, want dingen als
`set_gateway_and_address` zijn projectwijzigingen in geheugen.

Neem de `.opt`-bestanden mee onder de naam van de kopie:

```
<project>.project
<project>-AllUsers.opt
<project>-<Gebruiker>-<Domein>.opt      bv. -ThomasGoemaere-AzureAD.opt
```

Let op: die `.opt`-bestanden bevatten **niet** de gateway/adres-instellingen —
meekopiëren verandert niets aan wat `get_gateway()` teruggeeft. Ze meenemen is
netjes, maar verwacht er geen effect van.

## 5. IronPython-valkuilen

- **`online.gateways` kent geen `len()` en geen index.** `len(gateways)` geeft
  `TypeError: object of type 'ScriptGateways' has no len()`, en `gateways[0]` wordt
  als guid/naam gelezen, niet als positie. Itereren werkt wél, en lookup op naam
  (`online.gateways["Local Gateway"]`) of guid ook.
- **De gateway-guid in het project bestaat vaak niet meer** → `KeyError: Gateway
  <guid> not found.` Bouw een terugval:

  ```python
  def resolve_gateway(device_node):
      try:
          wanted = device_node.get_gateway()
          return wanted, online.gateways[wanted]
      except:
          pass
      for candidate in online.gateways:          # eerste die deze installatie kent
          return candidate.guid, candidate
      # TCP/IP-driverparameters: 0 = IP-Address, 1 = Port
      created = online.gateways.add_new_gateway("batch", {0: "localhost", 1: 1217})
      return created.guid, created
  ```

  `add_new_gateway(naam, params, driver=None, gateway_guid=None)` aanvaardt een
  **eigen guid** — je kan dus exact de gateway aanmaken die het project verwacht.
- **`connect()` kan hángen in plaats van falen.** Met een gateway die niet resolvet
  gemeten: 413 s zonder ooit terug te keren. **Draai een headless run altijd met een
  timeout en kill het proces** (inclusief procesboom) als die verstrijkt. Emit een
  `STEP` vlak vóór elke verdachte aanroep, dan wijst het resultaatbestand aan waar
  hij bleef staan.
- **Berichten lezen kost de juiste categorie.** `system.get_message_objects()` kijkt
  standaard enkel naar de ScriptMessage-categorie en geeft dus niets terug voor
  compilerfouten. Loop de categorieën af:

  ```python
  for category in system.get_message_categories(False):
      for m in system.get_message_objects(category):
          m.severity, m.text, m.prefix, m.number
  ```

  Eén echt project gaf **101 waarschuwingen**. Vat samen (aantal + de eerste paar)
  in plaats van alles door te sluizen.
- **Dialogen** zijn te sturen met `system.prompt_handling` (`PromptHandling.NONE`
  onderdrukt eenvoudige prompts, `LogMessageKeys` logt de message keys) en
  `system.prompt_answers[<key>] = PromptResult.OK`. Werkt niet voor §6.

## 6. Wat headless niet kan

**Online gaan met een PacDrive-controller.** `ScriptOnlineDevice.connect()` faalt met:

```
It tries to update the controller selection list.
Note: If only one controller is found by the current controller type, it is automatically selected.
```

Dit is **geen** headless-beperking: met de volledige IDE (`LogicBuilder.exe`) komt
exact dezelfde melding. Er is ook geen Schneider-specifieke scripting-API om het te
omzeilen — de globals zijn de vijf uit §1, meer niet. De stappen ervóór werken wel
(`find_address_by_ip` vindt de controller echt), dus het strandt precies op die ene
stap. Nog niet uitgeput: de message key van die dialoog opsporen via
`LogMessageKeys` + alle categorieën, en hem met `prompt_answers` beantwoorden.

Gevolg: **bestanden van een draaiende PacDrive halen lukt langs deze weg niet.**
Moet je aan `Application.app` / `Application.crc`, genereer ze dan uit het project
(§7) in plaats van ze van de controller te plukken.

## 7. Wat headless wél goed kan

**Een boot-applicatie bouwen** — geen PLC, geen netwerk, geen `connect()`:

```python
device = proj.find("LMC_CNC_ECO", True)[0]
app = device.find("Application", True)[0]
app.create_boot_application(r"...\ECO\Application.app")   # schrijft ook Application.crc ernaast
```

Gemeten op het CU-project: **~50 s** om het project te openen, daarna **20-40 s per
controller**; twee controllers samen **128-141 s** over vijf runs. Levert een `.app`
van ~6,8 MB en een `.crc` van 28 bytes per controller.

**Ruim de werkmap op.** Een build laat naast het project een `.compileinfo` van
**~45 MB per applicatie** achter, plus de `.opt`-bestanden en de projectkopie zelf.
Drie runs zetten zo 103 MB in `%TEMP%`. Wis na afloop alles behalve je script en je
resultaatbestand.

Verder geschikt: projecten/libs uitlezen en vergelijken (`me_snapshot.py` uit
[[Team-Codesys--tools]] → references/version-compare.md kan hier ook headless), `export_native`,
`save_archive`, objectbomen dumpen.

## 8. De Launcher als hulpmiddel

`…\EcoStruxure Machine Expert\Tools\Launcher\Launcher.exe` heeft een bruikbare CLI
met verbs `launch`, `open`, `where`, `project-integrity`, `help`.

```
Launcher.exe where --product=Esme --OutputFormat=json --nologo --OutputFile=<pad>
```

geeft alle geïnstalleerde versies met `InstallationDir` en `MainExeName` — netter dan
zelf over `Program Files` scannen.

```
Launcher.exe open --path="X.project" --whatif --nologo
```

is een **dry run** die teruggeeft welke LogicBuilder hij voor dát project zou starten,
zonder iets te starten. Handig als je de juiste versie per project moet kiezen zonder
Schneiders versiedetectie na te bouwen.

> ⚠️ Die uitvoer ziet eruit als JSON maar is het **niet**: de backslashes in de paden
> zijn niet ge-escaped (`"c:\Program Files\…"`), dus elke JSON-parser struikelt.
> Lees hem met een regex op `"fileName"`.

De Launcher geeft **geen** eigen argumenten door aan LogicBuilder — hij start het
altijd met enkel `--project=…`, en een onbekend argument laat hem helemaal niets
starten.

## 9. Headless of de MCP?

| | Headless | CodesysServer MCP |
|---|---|---|
| Opstart per actie | volledige ME-start + project openen (~50 s), **elke run opnieuw** | één keer, daarna warm |
| Onbewaakt draaien | ja | nee, iemand stuurt bij |
| Parallel | ja, losse processen | één instantie per poort (52301-52320) |
| Project al open in ME | onmogelijk (lock) → werk op een kopie | het ís de open instantie |
| Popups | enkel via `prompt_handling` / `prompt_answers` | de MCP meldt ze (`unknownPopup`) en je kan reageren |
| Iteratief bijsturen | nee, script erin, resultaat eruit | ja |

**Vuistregel:** onbewaakt en herhaald over veel projecten → headless. Eén project
waar je al werkend aan bijstuurt → MCP. Headless is *niet sneller per project*; de
winst is dat er niemand bij hoeft te zitten en dat je runs parallel kan zetten.

## Werkende referentie-implementatie

`R:\Claude tests\PackageCreator` bevat een uitgewerkt voorbeeld in C#:
`Services\MachineExpertRunner.cs` (versies vinden, script starten met timeout,
project stagen, werkmap opruimen) en `Models\BootApplicationJob.cs` (scriptgeneratie
en resultaatverwerking volgens §3).
