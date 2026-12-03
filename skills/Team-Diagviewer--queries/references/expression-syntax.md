# DiagViewer — expressiesyntax en querypatronen

Naslag bij de SKILL.md van [[Team-Diagviewer--queries]].

## Expressiesyntax

De engine is **Lucene-gebaseerd**. Queries zijn **niet hoofdlettergevoelig** en matchen
standaard op **hele woorden**. Zonder kolomprefix zoek je in `Message`.

### Kolommen

Prefix een veldnaam met `:` om die kolom te targeten:

| Expressie | Betekenis |
|---|---|
| `error` | zoek "error" in Message (default) |
| `header:Alarm` | zoek in Header |
| `machine:PLC` | zoek in Machine |
| `counter:[1000 TO 2000]` | counter-range |

### Wildcards (trager — ~6x zoektijd)

| Expressie | Matcht |
|---|---|
| `Zone*` | Zone, Zone1, Zone:4949, Zones, … |
| `*Zone` | ToZone, 1234Zone, … |
| `Zone?` | één teken: Zone1, Zone2, Zone: — **niet** Zone10 |
| `machine:PLC?` | PLC1, PLC2 — **niet** PLC10 |

### Regex, fuzzy en phrases

| Expressie | Betekenis |
|---|---|
| `/[Zz]one/` | regex tussen `/` — Zone of zone |
| `/[bm]oat/` | boat of moat |
| `Zone~` | fuzzy: gelijkaardige woorden (1–2 tekens afwijking) |
| `Zone~1` / `Zone~2` | fuzzy met 1 resp. 2 tekens afwijking |
| `"Motor disabled"` | exacte woordvolgorde — geen wildcards/fuzzy binnen een phrase |
| `Motor disabled` | zonder quotes: beide woorden, willekeurige volgorde |

### Booleans en groepering

Default-operator is **AND**.

| Expressie | Betekenis |
|---|---|
| `Zone AND leave` / `Zone leave` | beide |
| `Zone OR leave` | één van beide |
| `NOT Zone` | Zone uitsluiten |
| `(Zone AND leave) OR Motor` | groepering |
| `machine:(PLC1 OR PLC2)` | machine PLC1 of PLC2 |
| `machine:(NOT PLC1)` | alle machines behalve PLC1 |

### Ranges

| Expressie | Betekenis |
|---|---|
| `counter:[1156050 TO 1156053]` | inclusieve counter-range |
| `timestamp:[20/02/2022 06:58:50 TO 20/02/2022 06:58:51]` | absoluut, formaat `dd/MM/yyyy HH:mm:ss` |
| `timestamp:[19/02/2022 21:59:59.500 TO ]` | vanaf tijdstip tot het einde |
| `timestamp:[ TO 19/02/2022 21:00:00.500]` | vanaf het begin tot tijdstip |
| `timestamp:[+00:00:00 TO +00:00:05]` | relatief: +0s tot +5s vanaf start dashboard |
| `timestamp:[-00:00:10 TO -00:00:05]` | relatief: -10s tot -5s vanaf einde dashboard |

Let op het afwijkende datumformaat: `timestamp:`-ranges gebruiken `dd/MM/yyyy HH:mm:ss`,
terwijl de `start`/`end`-parameters ISO 8601 zijn. Ranges worden door de DiagViewer-backend
afgehandeld (NumericRangeFilter), niet rechtstreeks door Lucene.

### Speciale tekens

Deze moeten met `\` geëscaped worden als je ze letterlijk bedoelt:

```
+ - && || ! ( ) { } [ ] ^ " ~ * ? : \ /
```

DiagViewer escapet `: + - !` automatisch voor je. Alternatief: zet het tussen quotes —
`"(done)"` matcht de letterlijke tekst `(done)`.

### Debugmodus

Prefix met `§§` om de preprocessing te omzeilen en de ruwe Lucene-query door te sturen:
`§§Zone\:` zoekt letterlijk naar `Zone:`.

## Veelgebruikte patronen

`intervalSize` is de batchgrootte waarin de server streamt en beperkt het antwoord **niet**
(dat doet `limit`, zie `analyse.md`). De kolom komt uit de oudere handleiding; "klein" kan geen kwaad.

| Doel | expression | intervalSize |
|---|---|---|
| Alle records | `""` | klein (5–20) |
| Berichttekst zoeken | `error` | klein |
| Eén machine | `machine:PLC1` | klein |
| Meerdere machines | `machine:(PLC1 OR PLC2)` | klein |
| Exacte zin | `"Motor disabled"` | klein |
| Categorie | `header:Alarm` | klein |
| Counter-range | `counter:[1000 TO 2000]` | klein |
| Deel van tijdvenster | `timestamp:[20/02/2022 06:58:50 TO 20/02/2022 06:59:00]` | klein |
| Laatste N records | smal recent venster, lege expressie | 1–10 |
| Wildcard op bericht | `Zone*` | klein (traag) |

## Strategieën (uit de oudere query-handleiding)

- **Laatste N records:** een smal, recent venster dat eindigt op "nu", lege expressie. Het resultaat
  is **oplopend op tijd** gesorteerd (oudste eerst): de laatste rijen in het antwoord zijn de
  recentste — maar enkel als het hele venster terugkwam (`more: false`). Bij `more: true` zie je het
  begin van het venster; maak het venster dan smaller tot aan "nu".
- **Eén recentste record:** zelfde aanpak met een heel kort venster eindigend op "nu" (vroeger
  `intervalSize: 1`; nu doet `limit` dat werk, en `limit` neemt de oudste eerst).
- **Contextoverloop vermijden:** nooit een breed venster met een lege expressie ophalen in de hoop
  alles te zien. De server kapt af op `limit` (standaard 200) en ~90.000 tekens; vernauw het venster
  of filter in plaats van meer rijen te vragen. Kijk naar `metadata.totalRecords` / `more` om de
  omvang te kennen vóór je verder haalt.
- **Data verkennen:** ken je de taxonomie niet, haal dan eerst een handvol records op over een breed
  venster en kijk welke waarden `Header` en `Machine` aannemen, vóór je filtert.
