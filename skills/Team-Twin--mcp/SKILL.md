---
name: Team-Twin--mcp
description: 'Werken met de Twin MCP (server `twin`) in Machine Expert Twin 2.4: modellen genereren of uit een ME-project halen, een machinecyclus laten draaien en nakijken, en een model over OPC UA aan een LMC koppelen.'
when_to_use: 'Alles met ME Twin of `mcp__twin__*`: Twin-model maken, band/portaal laten lopen, model aan PLC koppelen; laag 2 niet bereikbaar, BadIdentityTokenRejected, BadSecurityChecksFailed, model laadt niet.'
---

# Twin MCP

De `twin`-MCP start en bedient **Machine Expert Twin 2.4** op deze pc. Hij werkt op twee lagen:
- **Laag 1** is de web API van Twin: starten, simulatie, scène, OPC UA-verbindingen.
- **Laag 2** is een klein C#-script (`laag2.cs`) dat in elk gegenereerd model zit: PLC-signalen, motoren, pakketten,
  events, bewaren.

Daarnaast **genereert** hij modellen: uit een JSON-beschrijving, of uit een Machine Expert-project.

Installatie en instellingen: `Programs\TwinMCP\README.md` in AUT_Claude. Technische achtergrond:
`Programs\TwinMCP\TECHNISCH.md`. Wat nog niet werkt: `Feedback\TwinMCP\`. Relatieve paden in de referentiebladen
(`gen\…`, `scripts\…`) staan onder `Programs\TwinMCP\`.

## Harde regels

- **`twin_stop` stopt enkel de Twin die deze MCP startte.** Draait er al een Twin (`twin_start` meldt "draait al"),
  dan is dat mogelijk die van de gebruiker. Die nooit doden.
- **De scriptvraag** ("Model contains executable script code") beantwoordt de MCP enkel met `TWIN_ACCEPT_OWN_SCRIPT=1`
  in zijn omgeving, en dan alleen voor het eigen `laag2.cs`. Geef `acceptScriptDialog=true` **pas nadat de gebruiker
  daar ja op zei** voor dit model. Anders vraag je hem om op het scherm te klikken.
- **Een echte controller** (`twin_opcua connect*`, `twin_from_project {online}`, een model met een PLC-adres plus
  `autoconnect`) gebruik je pas na akkoord van de gebruiker. De verbinding valt op bij wie aan de machine staat, en
  **een model met uitgangen die een PLC-pad dragen schrijft naar de PLC** zodra het verbonden is: de carrier-uitgang
  `Collision` gaat naar `astCarriers[n].xCollisionDetection` als `paths.collision` gezet is, de limietuitgangen van een
  portaal of as via `limitPaths` (28-10-2026: Demomachine 2.0 kreeg zo een minuut lang collision-vlaggen in
  `G_axCarrierCrash`). Sinds 29-10-2026 bewaakt de MCP dat zelf: `controle.uitgangen_met_pad` noemt ze (waarschuwing
  `SCHRIJFT NAAR DE PLC`), `twin_opcua connect*` en `twin_start` met een autoconnect-model **weigeren** zo'n model, en
  `twin_from_project` zet het collision-pad enkel met `collisionPaths: true`. Zie je die weigering, haal dan het pad uit de
  spec en bouw opnieuw. `allowOutputs: true` geef je **enkel** wanneer de gebruiker een schrijvende twin wil (gesloten
  lus) en dat voor dit model gezegd heeft. Kent de MCP het model niet (Twin door de gebruiker gestart), geef `model=<pad>`
  mee aan `connect*`, anders verbindt hij zonder controle en zegt hij dat.
- **Wachtwoorden** gaan enkel als argument mee (`opcuaCredentials`, `online.password`, `connect_secure`), nooit in een
  spec, een model, een bestand of een samenvatting.
- **Downloads en online changes naar een PLC** doe je nooit via deze MCP. Dat is werk voor de CodesysServer-MCP
  ([[Team-Codesys--mcp]]), en telkens eerst voorleggen.
- **Open een model met `twin_open`, niet met File → Open in Twin**: na File → Open loopt de simulatie niet, en bij een
  model met laag2 ≤ 0.14 blijft laag 2 bij het oude model (sinds 0.15 neemt het nieuwe model de poort over).
- **Nooit het venster "Untrusted Certificate" laten wegklikken**: de focus staat op *Yes*.
- **Lees `controle`** in het antwoord van `twin_generate` voor je Twin start (`uitgangen_met_pad` moet leeg zijn voor
  een twin die alleen leest), en **kijk zelf** met `twin_screenshot` voor je de gebruiker zegt dat het klopt.
- Een eigen laag2-script van iemand anders overschrijf je (`twin_upgrade_script` met `force`) enkel na akkoord.

## Werkwijzen in één oogopslag

1. **Model genereren en laten lopen**: `twin_generate` (lees `controle`, eventueel eerst `dryRun:true`) →
   `twin_open {model, gui:true}` (kijk naar `laag2`) → PLC naspelen met `twin_set_input`/`twin_move`/`twin_wait`/
   `twin_rule`, of een hele cyclus als JSON met `twin_run` → `twin_screenshot` → `twin_stop`.
2. **Model uit een ME-project**: `twin_from_project` (2 à 3 min, werkt op een kopie) → rapport lezen → eventueel
   online waarden lezen (na akkoord) → `generate:true`.
3. **Koppelen aan een LMC (fw 1.80)**: SignAndEncrypt + login, client- en servercertificaat vertrouwen,
   `twin_opcua {action:"status"}` moet `Connected` geven.

## Vensters

`twin_start` beantwoordt zelf:
- *Select Catalog(s)*: altijd
- *OPC UA Credentials*: met `opcuaCredentials`
- *Model contains executable script code*: enkel volgens de regel hierboven

Blijft laag 2 weg terwijl het model geladen is, dan staat er een venster open op het scherm van de gebruiker. Zeg welk.

## Referenties

| Bestand | Lees het wanneer |
|---|---|
| [references/model-genereren.md](references/model-genereren.md) | je een spec voor `twin_generate` schrijft of aanpast: maten, banden, eigen CAD/STL/STEP, botsen, losse assen, pakketten met CAD-vorm, robots (P/T/scara/cobot, gereedschap), multicarrier, `controle`, `twin_upgrade_script`; of een nieuw catalogusobject in de generator wilt krijgen |
| [references/machinecyclus-draaien.md](references/machinecyclus-draaien.md) | je een model opent (`twin_open`), signalen zet, voedt, grijpt, beweegt/wacht, een P-robot naar een punt stuurt, een multicarrier-trein laat rijden, `twin_run` schrijft, een screenshot neemt, bewaart (`twin_save`) of stopt |
| [references/model-uit-project.md](references/model-uit-project.md) | je een model uit een ME-project haalt (`twin_from_project`), het rapport leest of online waarden wilt |
| [references/lmc-opcua.md](references/lmc-opcua.md) | je een model aan een echte controller koppelt; bij `BadIdentityTokenRejected`, `BadSecurityChecksFailed`, `CertificateDidNotMatchException`, `Could not connect`; certificaten vertrouwen; paden naar PLC-variabelen |
| [references/onderzoekstools.md](references/onderzoekstools.md) | je uitzoekt hoe een Twin-object werkt (`twin_*_inspect/invoke/set`, `twin_l2`, `twin_mesh_info`), of de MCP buiten Claude om test (`mcp-call.mjs`) |

Snel naar het juiste blad bij een symptoom:
- laag 2 "niet bereikbaar" → [machinecyclus-draaien.md](references/machinecyclus-draaien.md) stap 2 en *Vensters* hierboven
- weigering "SCHRIJFT NAAR DE PLC" / `uitgangen_met_pad` niet leeg → harde regels hierboven, [model-genereren.md](references/model-genereren.md) (`controle`)
- "node-opcua niet gevonden" → `Install.cmd` in `Programs\TwinMCP\` ([model-uit-project.md](references/model-uit-project.md), README)
- model laadt niet / ouder laag2-script → [model-genereren.md](references/model-genereren.md) (`twin_upgrade_script`), README
- OPC UA-fouten → [lmc-opcua.md](references/lmc-opcua.md) → *Fouten*

---
*Versie 1.0.0 — historiek: [RELEASENOTES.md](RELEASENOTES.md)*
