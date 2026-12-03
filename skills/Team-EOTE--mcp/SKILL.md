---
name: Team-EOTE--mcp
description: Werken met de EOTE MCP (server `eote`) in EcoStruxure Operator Terminal Expert 4.4 — schermen, objecten, variabelen en links wijzigen, rebuild en validatie, popups, simulatie en Som2Modbus-import, met de harde regels.
when_to_use: 'Bij een EOTE/HMI-project (.eote) of `mcp__eote__*`-tools: knop, object koppelen, variabelen importeren, rebuild, simulatie; fout no_instance, blocked_by_popup, version_mismatch, unknown_equipment.'
---

# EOTE MCP

De `eote`-MCP stuurt een **draaiende** EOTE 4.4 aan via een plugin in EOTE. Hij opent zelf geen
EOTE: de gebruiker start EOTE, het statusvenster **EOTE MCP Server** moet op *Running* staan.
Alles wat je doet gebeurt in het geopende project in EOTE — zoals de gebruiker het met de hand
zou doen, en zichtbaar in zijn scherm.

Werkt enkel met EOTE **4.4.20.x**.

## Vaste werkwijze

1. **`ListInstances`** — altijd eerst, en opnieuw na elke weigering. Toont pid, open project,
   versie en een eventueel open dialoog. Meerdere EOTE's open → geef `instance` (pid) mee.
2. **`OpenProject(path)`** — enkel als het juiste project nog niet open is. Weigert een project
   van een andere EOTE-versie (`version_mismatch`): dat migreert de gebruiker zelf.
3. **Lezen voor je schrijft**: `ListScreens`, `GetScreen(screen)`, `ListVariables(filter)`,
   `GetVariable(name)`, `GetObjectTypes(type)`. Neem padnamen en enumnamen over zoals ze daar
   staan.
4. **Wijzigen in batches**: `AddObjects`, `SetProperties`, `CopyObjects`, `DeleteObjects`,
   `LinkProperties`, `Add/Set/DeleteVariables`, `Add/Copy/DeleteScreens`,
   `SetScreenProperties`. Elk neemt een lijst items; ~50 per call is getest. Lees per item het
   resultaat: één item kan falen terwijl de rest lukt.
5. **`Rebuild`** en daarna **`GetValidation`** (standaard vanaf warning). Los fouten op voor je
   verder gaat. Een simulatie die draait eerst stoppen (`StopSimulation`).
6. **`SaveProject`** — enkel wanneer de gebruiker dat wil. Een project zonder wachtwoord vraagt
   bij elke save om er een (`blocked_by_popup` "Confirm Save"): `withoutPassword: true`
   beantwoordt dat.

Gaat er iets mis bij Open/Rebuild/Simulate: `GetLog` (Buildtime.log).

## Schermen, objecten, variabelen

- **Scherm** aanspreken met naam, nummer of uniqueId (zie `ListScreens`).
- **Knop = `Switch`.** Een nieuwe Switch doet niets bij een klik tot je een `action` meegeeft
  (`toggle`, `set`, `reset`, `momentaryOn`, `momentaryOff`) samen met de link naar een BOOL.
- **Positie**: in een Grid `Location.Row/Column`; op een Canvas `Location.Left/Top` plus
  `Width/Height`.
- **Enums** als naam (`Visibility: Hidden`), niet als getal. `GetObjectTypes(type)` toont de
  toegelaten namen.
- **`ListVariables`-filter**: deel van de naam, of patroon met `*` (één niveau) en `**` (elke
  diepte) — bv. `G_stHMI.*`.
- **PLC-structuren**: de struct zelf is intern, de members extern (op een equipment). Link naar
  een member met `variable` + `member`, of de volledige naam met punten.
- **`LinkProperties` maakt een variabele die niet bestaat aan als interne variabele.** Een
  tikfout in een PLC-naam geeft dus géén fout maar een nieuwe interne variabele: controleer
  eerst met `GetVariable`.
- **`AddVariables` met `external`** zet een variabele op een **bestaand** equipment; drivers en
  equipments aanmaken of aanpassen kan niet (`unknown_equipment`).
- **`DeleteScreens` vraagt niets**: enkel ongedaan te maken door te sluiten zonder opslaan.

## PLC-variabelen uit Machine Expert (Som2Modbus)

Nieuwe HMI-variabelen uit een ME-project komen via Som2Modbus:

1. Machine Expert MCP `RunScript` met Som2Modbus (Output EOTE) → schrijft een
   `<export>_VJDImport.csv`.
2. **`ImportVariables(path, option)`** — EOTE's eigen CSV-import, zonder dialoog. `replace`
   (standaard) bouwt een bestaande variabele/structuur met dezelfde naam opnieuw op; `add` laat
   bestaande ongemoeid.
3. `Rebuild` + `GetValidation`.

## Popups en jobs

- Een antwoord **`blocked_by_popup`** = EOTE wacht op een dialoog. `GetPopup` toont titel,
  tekst, knoppen en `hwnd`; `ActOnPopup(hwnd, action, target)` met `click_button`, `set_text`,
  `toggle`, `list_controls`. Beantwoord enkel wat je begrijpt; bij twijfel: toon het de
  gebruiker.
- `Rebuild`, `Simulate`, `ImportVariables` en grote batches geven soms een **`jobId`** terug:
  `GetJob(jobId)` tot `done`/`failed`. `blocked` = er wacht een dialoog → `ActOnPopup`, dan
  opnieuw `GetJob`.

## Simuleren en kijken

- **`Simulate()`** = EOTE's *Device Simulate*: geen communicatie, PLC-variabelen op hun
  gesimuleerde waarde. Veilig, maar toont geen echte data.
- **`Simulate(communication: true)`** = EOTE's *Simulate*: de drivers verbinden met de echte
  PLC. De simulator **leest én schrijft** de PLC (ook knopkliks). **Enkel met uitdrukkelijke
  toestemming van de gebruiker**, en nooit op een klantenmachine in productie.
- **`GetSimulatorScreenshot`** — beeld van het simulatorvenster: zo controleer je wat de
  operator ziet. Exacte PLC-waarden lees je via de Machine Expert MCP.
- Ander scherm tonen in de simulator: er is geen tool voor. In het Automotion-template kan het
  vanuit de PLC (de nieuwe-pagina-variabele van het HMI-systeem in `GVL_HMI`), via de ME MCP.

## Harde regels

- **Eerst vragen vóór elke `Delete*`** (`DeleteObjects`, `DeleteVariables`, `DeleteScreens`)
  **en vóór `ImportVariables` met `replace`** (ook de standaard, als je geen `option` meegeeft).
  Zeg wat er verdwijnt of opnieuw opgebouwd wordt en wacht op een uitdrukkelijk ja. EOTE vraagt
  zelf niets; terugdraaien kan enkel door te sluiten zonder opslaan.
- **Niet ongevraagd opslaan.** Wijzigingen staan in het geheugen van EOTE tot `SaveProject`.
  `CloseProject`/`OpenProject` met `discardChanges` gooit ze weg.
- **Auto-save** is een instelling van het project/de omgeving. Staat hij aan, dan overschrijft
  EOTE het geopende bestand zelf: werk dan op een **kopie**. Weet je het niet, vraag het.
- **Geen projectinstellingen wijzigen** (OPC UA-server, DataSharing, certificaten, target)
  zonder dat de gebruiker erom vraagt — ook niet "even" om iets te testen.
- **`DevCall` / `DevReload`** zijn ontwikkeltools voor de MCP zelf. Gebruik ze niet in gewoon
  werk.

## Gekende beperkingen

- Drivers en equipments (IP, poort, unit id) aanpassen: niet mogelijk — met de hand in de I/O
  Manager.
- Een project van een oudere EOTE openen (migratie): de gebruiker doet het met de hand.
- Excel-import van variabelen: enkel `.csv`.
- Niet getest: wijzigingen terwijl een scherm-editor open staat; objecten in contents (popup
  panels).

Botst je op een fout of een work-around, volg dan de feedbackafspraak uit de werkafspraken
(`Feedback\EoteMCP\`).

## Referenties

| Bestand | Lees wanneer |
|---|---|
| `references/installatie-en-problemen.md` | de MCP installeren of updaten, of als er geen `mcp__eote__*`-tools zijn, `/mcp` eote failed meldt, `ListInstances` leeg is (`no_instance`) of het statusvenster "Unsupported EOTE" toont |

---
*Versie 1.0.1 — historiek: [RELEASENOTES.md](RELEASENOTES.md)*
