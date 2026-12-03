# DiagViewer — bronnen, grote vensters, lege resultaten en interpretatie

Naslag bij de SKILL.md van [[Team-Diagviewer--queries]].

## De bron is bijna altijd `realtime`

`source` is een **Lucene-indexnaam op de DiagViewer-server**, niet de naam van de
connectie waarmee je verbonden bent (`korfvis` is een connectie, geen bron).

- Live data: **`realtime`**. Een lege string komt op dezelfde index uit.
- Een bewaarde dataset: zijn **naam**, samen met `isDataSet: true`.

`get_diagviewer_sources` vraagt de lijst **eerst aan de DiagViewer-API** van de verbinding.
Kijk naar `listedFrom` en `error` in het antwoord:

| Antwoord | Wat het betekent |
|---|---|
| `listedFrom: "api"` | De echte bronnen van die DiagViewer. Die mag je gebruiken. |
| `listedFrom: "localFolder"` | Een oudere DiagViewer op **deze PC**: gelezen uit `DiagViewerPath\Lucene`. Klopt voor deze PC. |
| `SourcesNotAvailable` | Een oudere DiagViewer op een andere PC, of hij antwoordt niet. **Vraag de bronnaam aan de gebruiker.** |
| `AccessTokenRefused` | De token werd geweigerd: vraag een nieuwe en sla hem op met `overwrite: true`. |
| `DiagViewerNotLicensed` | De token is goed, maar die DiagViewer heeft geen geldige licentie en beantwoordt geen enkele query. Zeg dat aan de gebruiker. |

**Gok nooit een bronnaam.** Een onbestaande bron geeft `success: true` met 0 records
*en* maakt een lege index-map aan op de server van de klant (de `SearchEngine`-constructor
maakt het pad aan). Er is dus geen enkel signaal dat je fout zat, en gokken laat rommel
achter. Levert `realtime` niets op: vraag de bronnaam aan de gebruiker.

**0 records bewijst daarom niets** — niet dat de bron leeg is, niet dat hij bestaat.

## Tijd: de API is UTC, de DiagViewer-UI toont lokale tijd

Een tijdstip dat de gebruiker uit de UI kopieert (`06/08/2026 17:57:22.628`, dus
dd/mm/jjjj) staat in **Europe/Brussels**: trek er 2 uur af in de zomer (CEST), 1 uur
in de winter (CET). Die `17:57:22.628` vraag je op als `2026-08-06T15:57:22Z`.

Bevestig dat eerst met een venster van **±3 seconden**. Komt dat ene record terug, dan
klopt je offset en kan je gerust verbreden. Doe je dat niet, dan lijkt een verkeerde
offset op een lege bron — en die twee zien er identiek uit.

## Grote vensters: hoogstens 200 rijen per antwoord

Een drukke DiagViewer logt honderden rijen per seconde: een uur kan 100.000 rijen zijn, een dag
miljoenen. `fetch_diagviewer_data` geeft daarom **hoogstens `limit` rijen terug (standaard 200)
en nooit meer dan ongeveer 90.000 tekens**, de oudste eerst, en stopt dan met lezen.

- **`metadata.more: true`**: het venster bevat meer, en **hoeveel is niet bekend**
  (`totalRecords` ontbreekt dan). Trek geen besluit uit de getoonde rijen alleen.
- **Vernauw eerst**, vraag niet meer rijen: een korter venster rond het moment dat telt, of een
  `expression` op `header`, `machine` of een woord uit de melding. DiagViewer filtert in zijn
  eigen index, dus dat is ook over miljoenen rijen snel.
- **Doorlezen** kan vanaf `metadata.continueFrom` (de tijd van de laatste rij) als nieuwe
  `start`; rijen op precies dat tijdstip kunnen dubbel komen.
- **Meer rijen** (`limit`) enkel als je echt elke rij van een al smal venster nodig hebt.
- **Een mislukte call is geen leeg venster**: probeer opnieuw voor je zegt dat er geen data is.

Zo zoek je een probleem in een druk uur:

1. Haal het uur zonder filter op en kijk wat de 200 rijen tonen: welke machines, welke
   `header`s, hoe de meldingen eruitzien.
2. Filter op wat op een probleem wijst (`header:Alarm`, `header:Error`, woorden als fout,
   timeout, stop) en op wat de gebruiker noemt (een as, een machine, een tijdstip).
3. Rond de eerste treffer: haal het venster net ervoor op om te zien wat eraan voorafging.

## Respons

```json
{
  "success": true,
  "query": { "source", "expression", "start", "end", "isDataSet", "intervalSize" },
  "metadata": { "returnedRecords": N, "more": false, "totalRecords": N, "continueFrom": "...", "note": "...", "retrievedAt": "..." },
  "data": [ { "Id", "Timestamp", "Machine", "Header", "Counter", "Message" }, ... ]
}
```

`totalRecords` staat er enkel als het hele venster terugkwam (`more: false`); bij `more: true`
staan er `continueFrom` en een `note`. Bij `success: false` bevat de respons `error`, `message` en
soms `parameter`.

## Tijdvenster kiezen

Gebruik voor `end` de huidige datum uit de context. Neem als `start` standaard
30 dagen eerder, tenzij de gebruiker iets anders vraagt.

Levert een query niets op, controleer dan in deze volgorde:

1. **De tijdzone** — is het een lokaal tijdstip dat nog naar UTC moet? Dit is veruit de
   vaakste oorzaak.
2. **De bron** — staat `source` op `realtime`? Neem een andere enkel uit een lijst van
   `get_diagviewer_sources` met `listedFrom: "api"`. Anders: gok geen alternatief, vraag het.
3. **Het venster** — verbreed het met een lege expressie en kijk naar `metadata.totalRecords`.
4. Pas daarna de expressie zelf.

**Herhaal elke 0 twee à drie keer voor je er iets uit besluit — ook een query zónder filter.**
De zoekmachine geeft soms 0 terwijl er wel records staan (gezien: steekproeven
van 1 s met een lege expressie gaven 0 over vier dagen die vol data stonden; daaruit "geen data sinds
vrijdag" besluiten was fout). Een niet-nul resultaat is betrouwbaar; een enkele 0 niet.

Nog twee valkuilen van dezelfde avond:
- **Een ankerwoord met `AND`** (`POSCHK AND SWEEP`) gaf herhaald 0, terwijl `POSCHK` alleen de regels
  `POSCHK SWEEP …` wél teruggaf. Vraag het ankerwoord alleen op en filter lokaal.
- **Vensters van meerdere dagen lopen in de time-out** (`HttpClient.Timeout of 100 seconds`), zelfs met
  een filter. Vraag per dag of korter op — ook als het standaardvenster hierboven 30 dagen zegt.

## Wat je leest is niet altijd wat er gebeurde

- **Bursts zijn een flush, geen events.** Honderden datalines die eenzelfde handvol
  `Counter`-waarden delen binnen ~200 ms, vaak met elk bericht dubbel, zijn één dump van
  de PLC-buffer. Hun timestamp is het moment van doorsturen, niet van gebeuren.
- **`Id`-volgorde is geen tijdsvolgorde.** Sorteer op `Timestamp`; leid nooit een volgorde
  af uit `Id`.
- **Eén record is zelden het antwoord.** Haal dezelfde `header` over enkele uren op en kijk
  of het zich op een vast interval herhaalt — een regelmatige cyclus is een ander probleem
  dan een incident.
