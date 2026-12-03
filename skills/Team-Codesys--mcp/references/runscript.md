# RunScript en scripting-recepten (volledige tekst)

Aanvulling bij de SKILL.md van [[Team-Codesys--mcp]]. Eerst de dedicated MCP-tool; RunScript is de terugval.

`RunScript` draait IronPython 2.7 op de ME UI-thread met de `projects`-global.

- **Bestanden die je in een script opent, sluit je expliciet.** `exec(io.open(pad).read())` zonder `close()` houdt het bestand open in die ME-instantie; een tweede instantie krijgt dan "being used by another process". Lees met een handle en `close()`, of geef elke instantie een eigen kopie van het script.
- **Veel online waarden naar een bestand** (bv. alle drives van alle PLC's, zonder dat de waarden via de chat passeren): in het script `oa = online.create_online_application(projects.primary.active_application)` en `oa.read_value('<pad>')` per variabele, resultaat naar CSV. Om waarden in de chat te zien is `ReadVariables` zelf snel genoeg (zie hieronder).

- **Resultaat teruggeven:** `_mcp_out = "<tekst>"` komt terug in `Output`, een dict `_mcp_data = {...}` in `Data`, en `print`-uitvoer achteraan `Output` (na `--- print output ---`). Grote resultaten (een dump, een CSV) schrijf je beter naar een bestand en lees je met `Read`:
  ```python
  import System
  System.IO.File.WriteAllText(r"C:\...\Temp\probe.txt", str(<waarde>))
  ```
- **Exceptions komen door** als `Success:false` met de volledige traceback in `Error`. Dus "`Success:true` = geen fout" is betrouwbaar.
- **Lange scripts:** geef `timeoutSeconds` mee; `StopScript` stopt een lopend script. Een script blokkeert de ME-UI zolang het loopt; andere MCP-aanroepen wachten tot het klaar is.
- **RunScript weigert te starten zolang er een venster open staat in ME** (bv. een niet-modale `Find`) en meldt titel + hwnd: laat de gebruiker het sluiten, of bedien het met `GetPopup` + `FormInfoMCP`. Opent er tijdens het script een dialoog, dan staat er een `Warning` in het antwoord.
- Gebruik LF (`\n`) in scripts.
- **Een scriptbestand uitvoeren** (`exec(System.IO.File.ReadAllText(pad))`): het bestand moet **LF** hebben — CRLF geeft `unexpected token '\r'` (Python op Windows schrijft standaard CRLF → `open(..., newline="\n")`). Gebruik **voorwaartse slashes** in paden: een map als `...\u123_fix` wordt in de ge-exec'te bron als `\u`-unicode-escape gelezen ("Illegal characters in path").
- **Acties hebben geen declaratiedeel** → test `obj.has_textual_declaration` vóór je `textual_declaration` leest.
- **Een FB aanmaken vanuit een script:** `from scriptengine import *` en dan `map.create_pou(name="FB_X", type=PouType.FunctionBlock)`, gevolgd door `.textual_declaration.replace(...)` / `.textual_implementation.replace(...)`.
  - **Functie:** het returntype als keyword — `create_pou(name=…, type=PouType.Function, return_type="BOOL")`; positioneel geeft "expected Nullable[Guid], got str".
  - **Map:** `parent.create_folder(naam)` geeft **None** terug → zoek de nieuwe map op via `parent.get_children(False)` op naam.
  - Verder: `create_gvl(naam)`, `create_dut(naam, DutType.Enumeration|Structure)`, `fb.create_method("Naam", "BOOL")` (daarna opzoeken op naam), `obj.remove()`. Een actie: `obj.create_action("Naam")` — werkt ook op een **map binnen een FB/programma** (bv. `FB_MainMachine;HMI`); daarna `.textual_implementation.replace(...)`.
  - Een script van schijf draaien met eigen parameters: `execfile(pad, {"PAYLOAD": …, "OUT": …})` — het script zelf moet dan `from scriptengine import *` doen, anders bestaat `projects` niet (eigen globals-dict). Zo blijft één script herbruikbaar over projecten.
  - Maak zo'n schrijfscript **herstartbaar**: eerst alles controleren, dan pas schrijven; een object dat al bestaat met exact de bedoelde tekst telt als gedaan (gezien: een fout halverwege liet één object achter).
- **Veel POU's in één keer schrijven** (bv. dezelfde refactor in 80 methodes): laat het script de tekst uit **gegenereerde bestanden** lezen (niets overtypen), vervang een object enkel als zijn huidige tekst nog gelijk is aan een eerdere dump (guard), log naar een bestand, en dump nadien alles terug om te diffen tegen de gegenereerde bestanden.
- **Compilermeldingen met plaats:** `Compile` geeft per melding `Source` (object) en `Position` mee, voor zover die in de meldtekst staan. Een vollediger lijst via script: `system.get_message_categories()` → `system.get_message_objects(cat)` → `m.severity`, `m.text`, `m.position_text` ("Line 99, Column 1 (Impl)"), `m.object.get_name()` / `.parent`. Ook die lijst is **onvolledig** (build-categorie afgekapt, de andere categorie bevat enkel aangeraakte objecten) — "geen warning op object X" is dus geen bewijs.
- **`Compile` is incrementeel.** Antwoordt hij `OK-UPTODATE` / "the application is up to date, NOTHING was recompiled", dan is er niets hercompileerd — ook geen librarycode. Een echte controle: `app=projects.primary.active_application; app.clean(); app.rebuild()` in RunScript en dan de meldingen zoals hierboven. (Gezien: `Compile` 0 fouten, rebuild ruim 70 fouten in een library.) Zware fouten (ontbrekend device, taakconfiguratie) stoppen de compiler vroeg: de rest verschijnt pas als die opgelost zijn.
- **`projects.primary.find(naam, True)` geeft ook de taak-aanroep terug** (een object onder de taak met dezelfde naam als het programma). Filter op `o.parent.get_name()`.
- **Open dialogen van de gebruiker blokkeren tools.** Een aanroep die achter een dialoog zou moeten wachten, faalt meteen met titel, tekst, knoppen en hwnd van die dialoog. Met de Project Compare-view open falen `WriteCode`/`ChangeCode`/`CreateCode` meteen met "close that view first". Vraag de gebruiker ze te sluiten.
- **`GetLibraries` faalde na "restore from autosave"** (`InvalidObjectGuidException`; niet hertest). Gebeurt dat: de effectieve referenties (ook verborgen subversies) lees je uit `ExportNativeObject` van het `Library Manager`-object.
- **Grafische POU's (LD/FBD) en de symboolconfiguratie** zijn onzichtbaar voor `GetCode`/`FindInCode`; een SFC-POU geeft `GetCode` als read-only tekstweergave (stappen, acties, transities) — zie [objects-and-visualisations.md](objects-and-visualisations.md).
- **Iets in de IDE zelf gewijzigd** (methode bijgemaakt, hernoemd)? De MCP pikt dat automatisch op (de plugin leest bij elke aanroep rechtstreeks uit ME). Mist de desktop-app toch iets: `refresh=true` op `GetCode` / `FindInCode` / `BatchFindInCode`.
- **"disabled by AllowScripting"**: RunScript staat uit in de config van die server — bij de plugin `<ME>\LogicBuilder\PlugIns\{5F1FB392-0ED3-41F6-B07D-F8A2F5A06099}\Machine Expert MCP.json` (per ME-versie), bij de desktop-app `Scripts\Machine Expert MCP.json`. Aanzetten doet de gebruiker.
