---
name: Team-Diagviewer--queries
description: Diagnosedata uit DiagViewer opvragen en analyseren via de DiagViewer MCP — juiste bron en tijd (UTC), Lucene-expressies, grote vensters, flushes herkennen — en de verbindingen (klanten, IP, access token) beheren.
when_to_use: DiagViewer-data doorzoeken (alarmen, meldingen rond een tijdstip, counters), filterexpressie schrijven, 0 records; DiagViewer van klant toevoegen, nieuwe token, NoConnections, ConnectionNotFound.
---

# DiagViewer queries

Diagnoserecords ophalen en lezen met `mcp__diagviewer__*`. Lees de harde regels; de details staan
in de referenties onderaan.

## Tools

| Tool | Gebruik |
|---|---|
| `mcp__diagviewer__fetch_diagviewer_data` | haalt de diagnoserecords op |
| `mcp__diagviewer__get_diagviewer_sources` | lijst de bronnen van een verbinding (`connection`); geloof hem enkel bij `listedFrom: "api"` of `"localFolder"` → `references/analyse.md` |
| `list_/add_/remove_/set_default_diagviewer_connection` | verbindingen beheren → `references/connections.md` |

### Parameters van `fetch_diagviewer_data`

| Parameter | Type | Default | Omschrijving |
|---|---|---|---|
| `source` | string | **verplicht** | Bronnaam: live = **`realtime`** (een lege string komt op dezelfde index uit) |
| `expression` | string | **verplicht** | Filterexpressie; lege string = alle records |
| `start` | string | **verplicht** | ISO 8601 starttijd, **UTC**, bv. `'2026-01-01T00:00:00Z'` |
| `end` | string | **verplicht** | ISO 8601 eindtijd (UTC) |
| `connection` | string | default-verbinding | Welke DiagViewer (klant); altijd meegeven als er meer dan één in het spel is |
| `isDataSet` | bool | `false` | `true` = geëxporteerde/bewaarde dataset (dan `source` = zijn naam), `false` = actieve dataset |
| `intervalSize` | int | `500` | Records per batch waarin de server streamt; beperkt niets |
| `limit` | int | `200` | Hoogstens zoveel rijen terug, en nooit meer dan ~90.000 tekens |

### Recordvelden (`DataLine`)

`Id` (int), `Timestamp` (ISO 8601), `Machine` (bv. `"PLC"`, enkel van belang bij multimachine),
`Header` (categorie/type; waarden verschillen per project), `Counter` (int, nullable — cyclusteller),
`Message` (de tekst). **Er is geen `level`-veld** — filter nooit op `level`; gebruik `Header` of `Message`.

## Harde regels

- **De bron is bijna altijd `realtime`.** `source` is een Lucene-indexnaam op de server, niet de
  naam van de connectie (`korfvis` is een connectie, geen bron). **Gok nooit een bronnaam:** een
  onbestaande bron geeft `success: true` met 0 records én maakt een lege index-map aan op de server
  van de klant. Levert `realtime` niets op en heb je geen lijst met `listedFrom: "api"`: vraag de bron.
- **De API is UTC, de DiagViewer-UI toont lokale tijd** (Europe/Brussels, `dd/mm/jjjj`): −2 u in de
  zomer (CEST), −1 u in de winter (CET). UI `06/08/2026 17:57:22.628` → `2026-08-06T15:57:22Z`.
  Bevestig de offset eerst met een venster van **±3 s** rond één bekend record.
- **0 records bewijst niets.** Controleer in volgorde: tijdzone → bron → venster (lege expressie) →
  pas dan de expressie. **Herhaal elke 0 twee à drie keer** (ook zonder filter) voor je er iets uit
  besluit; een niet-nul resultaat is betrouwbaar, een enkele 0 niet. Een mislukte call is geen leeg venster.
- **Hoogstens `limit` (200) rijen, oudste eerst.** Bij `metadata.more: true` is de omvang onbekend:
  **vernauw** (korter venster, `header:`/`machine:`/woord) in plaats van meer rijen te vragen;
  doorlezen vanaf `metadata.continueFrom`.
- **Vensters van meerdere dagen lopen in de time-out** (100 s), ook met filter: vraag per dag of korter.
  Geen tijdstip gegeven? Vraag het tijdstip, of begin met de laatste 24 u (`end` = nu, datum uit de
  context) en schuif daarna per dag terug.
- **Bursts zijn een flush, geen events** (honderden regels met dezelfde paar `Counter`-waarden binnen
  ~200 ms, vaak dubbel): de timestamp is het doorsturen, niet het gebeuren. **`Id`-volgorde is geen
  tijdsvolgorde** — sorteer op `Timestamp`. **Eén record is zelden het antwoord**: kijk of het zich herhaalt.
- **Verbindingen:** de vier waarden (klantnaam, IP, poort, access token) vraag je, je verzint ze niet;
  toon nooit een token; overschrijven/verwijderen eerst laten bevestigen.

## Expressie in het kort

Lucene, **niet hoofdlettergevoelig**, **hele woorden**, default-kolom `Message`, default-operator AND.
`header:Alarm`, `machine:(PLC1 OR PLC2)`, `counter:[1000 TO 2000]`, `"Motor disabled"` (phrase),
`Zone*` (wildcard, ~6x trager; schrijf wildcards in kleine letters), `NOT header:*traj*`,
`timestamp:[20/02/2022 06:58:50 TO 20/02/2022 06:58:51]` (let op: `dd/MM/yyyy HH:mm:ss`, niet ISO).
Bij twijfel aan een phrase of wildcard: losse, zeldzame woorden met AND. Volledige syntax →
`references/expression-syntax.md`.

## Referenties

| Bestand | Lees wanneer |
|---|---|
| `references/expression-syntax.md` | je een expressie schrijft of debugt: kolommen, wildcards, regex, fuzzy, phrases, booleans, ranges (absoluut/relatief), speciale tekens, debugmodus `§§`, veelgebruikte patronen, strategieën (laatste N records, data verkennen) |
| `references/analyse.md` | een query leeg of te groot is, of je de bronnenlijst moet interpreteren: antwoorden van `get_diagviewer_sources`, tijdzone, werkwijze voor een druk uur, responsstructuur (`more`, `continueFrom`, `totalRecords`), 0-valkuilen, flushes |
| `references/me-projects.md` | de data komt van een Automotion Machine Expert-project: headers per module, hulp-FB's, robot-TRAJ-regels, stapwissels, operator-tijdstippen, oorsprong van een melding |
| `references/connections.md` | een DiagViewer toevoegen/wijzigen/verwijderen of default kiezen, of een query faalt met `NoConnections`, `NoDefaultConnection`, `ConnectionNotFound`, een token- of netwerkfout |

---
*Versie 1.0.1 — historiek: [RELEASENOTES.md](RELEASENOTES.md)*
