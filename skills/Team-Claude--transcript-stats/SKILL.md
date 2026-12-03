---
name: Team-Claude--transcript-stats
description: De tool transcript-stats gebruiken - uittellen waar de context van je Claude Code-sessies naartoe gaat, uit de .jsonl-transcripten onder %USERPROFILE%\.claude\projects. Geeft per tool, per soort actie, per bestand en per sessie hoeveel er binnenkwam, telt afbeeldingen apart op hun echte tokenkost, toont welke sessies tegen de contextlimiet liepen en hoeveel er opging aan hetzelfde bestand twee keer inlezen. Bevat ook de afwegingstabel voor het wegdelegeren van zware inleesacties naar een goedkoper model.
when_to_use: Gebruik deze skill wanneer een sessie tegen de contextlimiet loopt of verdacht snel vol raakt en je wil weten wat ze vult, wanneer je wil nagaan of een optimalisatie aan de manier van werken (smaller lezen, subagents, delegeren naar een goedkoper model) de moeite loont, of wanneer iemand voorstelt om daar een hook of tool voor te bouwen - meet eerst. Ook bij "waar gaan mijn tokens heen", "welke sessie was de duurste", "lees ik dat bestand niet te vaak opnieuw".
---

# transcript-stats — waar gaat de context naartoe

Claude Code schrijft elke sessie weg als `.jsonl` onder
`%USERPROFILE%\.claude\projects\<project>\<sessie>.jsonl`. Deze tool leest die
bestanden, koppelt elk resultaat aan de tool-call die het opriep, en telt uit waar
het volume zit.

`Tools/transcript-stats/transcript-stats.cmd` — een Node-script met een `.cmd`
eromheen, zonder dependencies. Het pad is **relatief** tegenover de `Tools/`-basismap:
haal het absolute basispad uit je eigen (persoonlijke/globale) config, zoek er niet
schijf-breed naar.

## Aanroepen

```
Tools\transcript-stats\transcript-stats.cmd
Tools\transcript-stats\transcript-stats.cmd --project academy --top 15
Tools\transcript-stats\transcript-stats.cmd --session 3ba2fc91
Tools\transcript-stats\transcript-stats.cmd --since 2026-09-01 --json
```

`--dir` (andere transcriptmap), `--project` / `--session` (filter op deel van de naam),
`--since JJJJ-MM-DD`, `--top n`, `--threshold n` (tekens, voor de kolom `>drempel`),
`--json`, `--help`.

Zonder filters draait hij over **alle** projecten. Dat duurt enkele seconden op ~100 MB
transcript; er is geen reden om het te beperken tenzij je een specifieke sessie zoekt.

**Contract.** Rapport op stdout, voortgang en waarschuwingen op stderr. Exit `0` = ok,
`1` = foutieve aanroep of onleesbare map, `2` = geen transcripten gevonden. Met `--json`
is stdout één JSON-object — gebruik dat zodra je op de cijfers moet vertakken in plaats
van ze voor te lezen.

## Wat je eruit haalt

- **PER SOORT** — is het volume inlezen, zoeken, MCP-verkeer of beeld? Dit is meestal
  meteen het antwoord. `cat`/`sed`/`Get-Content` via Bash telt als inlezen, net als een
  `Read`, dus de indeling klopt ook in auto-modus.
- **ZWAARSTE SESSIES** — kolom `comp = ja` betekent dat die sessie tegen de contextlimiet
  liep. Kolom `herlezen` = tokens die opgingen aan hetzelfde bestand meermaals inlezen
  binnen die ene sessie; staat daar een groot getal, dan is gerichter lezen (met een
  regelbereik) of een subagent de winst, niet een tool.
- **WAT ZOU WEGDELEGEREN OPLEVEREN** — per drempel wat een `shunt`-achtige hook zou
  besparen, tegenover de wachttijd die hij kost. Gebruik deze tabel om zo'n voorstel te
  beoordelen vóór je eraan begint.
- **AFBEELDINGEN** — apart, op hun echte tokenkost.

## Twee valkuilen bij het interpreteren

**Base64 is geen tokens.** Een beeld staat als base64 in het transcript; die lengte zit
er een factor 20 naast. De tool meet daarom de echte afmetingen van het bestand
(PNG-`IHDR` / JPEG-`SOF`), schaalt naar 1568 px op de lange zijde en rekent
`b x h / 750`, max 1600. Staat het bestand er niet meer, dan schat hij 800 en zegt het
rapport hoeveel beelden geschat zijn. **Redeneer nooit over beeldkost op basis van
bestandsgrootte** — daar is deze tool net voor gemaakt.

**Het is wat binnenkwam, niet wat betaald is.** Tekst wordt geschat op tekens/4, en wat
in context blijft staan en elke beurt opnieuw meegaat, telt hier één keer. Goed genoeg
om te rangschikken en te beslissen, niet om een factuur na te rekenen.

## Waar dit vandaan komt

Gebouwd in september 2026 om te toetsen of Spotify's `shunt`-aanpak (zware inleesacties
onderscheppen met een hook en naar een goedkoper model sturen) bij ons iets zou opleveren.
Antwoord: nee — onze zwaarste inleesactie ooit was ~12 k tokens en gemiddeld lezen we
758 tokens per keer, omdat we grote bestanden al met `sed -n` per stuk lezen. Eén sessie
van 51 liep ooit tegen de limiet, en dat was er één met 57 screenshots.

Draai de tool opnieuw als het werk verandert — grotere bestanden, of sessies die wél
beginnen te compacteren. De afwegingstabel is er om die beslissing te kunnen **herzien**
in plaats van ze te moeten geloven.

Implementatiedetails en het uitbreiden: `Tools/transcript-stats/Code/README.md`.
