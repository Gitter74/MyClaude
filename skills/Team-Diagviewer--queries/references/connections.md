# DiagViewer-verbindingen

Naslag bij de SKILL.md van [[Team-Diagviewer--queries]].

De MCP-server kent **alle** verbindingen tegelijk. Elke verbinding is een eigen bestandje in de
map `connections\` naast `DiagviewerMCP.exe`:

    connections\klant-x.json    { "URL": "https://...", "AccessToken": "..." }
    connections\default.txt     naam van de verbinding voor een query zonder `connection`

De bestandsnaam ís de naam van de verbinding. De server leest die map bij **elke** call opnieuw:
een toegevoegde, gewijzigde of verwijderde verbinding werkt meteen, zonder herstart.

Wat overal hetzelfde is (API-pad, organisatie, de lokale DiagViewer-map) staat één keer in
`appsettings.json.default` (of een eigen `appsettings.json`, als die er is). Een
verbindingsbestand vermeldt enkel wat daarvan afwijkt.

## Een verbinding kiezen bij een query

`fetch_diagviewer_data` en `get_diagviewer_sources` hebben een parameter **`connection`**: de
naam uit `list_diagviewer_connections`. Laat je hem leeg, dan neemt de server de default — of de
enige verbinding als er maar één is.

- Werk je met **meer dan één klant** in hetzelfde gesprek, geef `connection` dan **altijd** mee.
  Steun niet op de default; die kan intussen in een ander gesprek veranderd zijn.
- Elk antwoord vermeldt in `query.connection` en `query.url` welke DiagViewer het écht was.
  Noem dat in je antwoord als er meer dan één verbinding in het spel is.
- Twijfel je welke klant bedoeld wordt, roep dan `list_diagviewer_connections` aan en vraag het.

## Tools

| Doel | Tool |
|---|---|
| Lijst tonen (tokens gemaskeerd, default aangeduid) | `list_diagviewer_connections` |
| Toevoegen | `add_diagviewer_connection` met `name`, `address`, `accessToken` |
| Bestaande vervangen (nieuwe token, ander adres) | idem met `overwrite: true` |
| Toevoegen én meteen default maken | idem met `makeDefault: true` |
| Default kiezen | `set_default_diagviewer_connection` |
| Verwijderen | `remove_diagviewer_connection` |

`address` mag `<IP-adres>`, `<IP-adres>:52323` of een volledige `https://.../api/v1` zijn; wat
ontbreekt wordt aangevuld (poort 52323, pad `/api/v1`).

Heeft die DiagViewer een andere organisatienaam, geef dan `organization` mee. Dat wordt op die
ene verbinding bewaard en geldt niet voor de andere.

Bij `overwrite: true` mag `accessToken` leeg blijven als enkel het adres verandert; de bestaande
token blijft dan staan.

## Die vier waarden vraag je, je verzint ze niet

**Ontbreekt er één van de vier, vraag er dan naar en voeg pas daarna toe.** Niet gokken,
niet afleiden, niet stilzwijgend een default nemen — ook niet als het voor de hand lijkt
te liggen. Een verbinding die op een verkeerd adres of onder een nietszeggende naam in de
lijst belandt, kost later meer tijd dan die ene vraag nu.

| Waarde | Waar je op let |
|---|---|
| **Naam** | De **klantnaam**, niet het IP. De lijst moet leesbaar zijn en je kiest ermee bij elke query. Een gebruiker die een adres en een token geeft maar geen naam, is de naam gewoon vergeten — vraag hem. |
| **IP** | Nooit zelf verzinnen of uit context afleiden. |
| **Poort** | Vraag ernaar, ook al vult de tool 52323 aan als je niets meegeeft. Die default is er niet om jouw vraag over te slaan. |
| **Access token** | Zie hieronder: die maakt de gebruiker aan in DiagViewer zelf. |

Vraag ze in één keer samen op, niet één per bericht. Heb je er drie van de vier, noem dan
wat je al hebt en vraag enkel het ontbrekende stuk.

## Wat je moet weten

- **Vraag de token aan de gebruiker; verzin er nooit een.** Ze maken hem aan in DiagViewer
  zelf. Toon een token niet terug in je antwoord en zet hem niet in een commit — de tools tonen
  bewust enkel de laatste vier tekens.
- **Overschrijven en verwijderen: eerst bevestigen.** `add` weigert een bestaande naam met
  `ConnectionExists`; zet `overwrite: true` pas als de gebruiker gezegd heeft dat de oude weg
  mag. `remove` vraagt niets meer zelf — vraag het dus jij.
- **Foutcodes en wat je doet:**
  - `NoConnections` → er is nog geen enkele; vraag de vier waarden en voeg toe.
  - `NoDefaultConnection` → geef `connection` mee, of vraag welke de default moet worden.
  - `ConnectionNotFound` → het antwoord somt de bekende namen op; kies of vraag.
  - `AuthenticationError`, of een `NetworkError` met *HTTP 500* en iets over Base-64 of een
    onvolledig blok → de token klopt niet. Vraag een nieuwe en sla hem op met `overwrite: true`.
  - `NetworkError` met een time-out of *connection refused* → controleer eventueel met
    `Test-NetConnection <ip> -Port <poort>` of de DiagViewer bereikbaar is, voor je aan de
    token twijfelt.
- **`get_diagviewer_sources` vraagt de bronnen aan de DiagViewer van de verbinding.** Een
  oudere DiagViewer kan dat niet: op deze PC leest de tool dan de lokale map, op een andere
  machine geeft hij `SourcesNotAvailable` en vraag je de bron aan de gebruiker. Hij meldt ook
  `AccessTokenRefused` (nieuwe token nodig) en `DiagViewerNotLicensed` (licentie van die
  DiagViewer in orde brengen); zie `analyse.md` (zelfde map).
- **Een oude opzet blijft werken.** Een `appsettings.json` met een token in de sectie
  `DiagViewer` wordt bij de eerste start één verbindingsbestand; een `ActiveConnection` van het
  vroegere script `Connections.ps1` geldt als default tot er een andere gekozen wordt.
- **De map `connections\` bevat access tokens** en staat in `.gitignore`, net als
  `appsettings.json`. Nooit committen of doorsturen.

Voor het opvragen van de data zelf: de SKILL.md van [[Team-Diagviewer--queries]].
