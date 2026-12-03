# case-stepnr-renumbering — stapnummers hernummeren

Hernummert de stapnummers van een **CASE-toestandsmachine**: de stappen in een huidig
bereik worden oplopende nummers in een nieuw bereik, en elke plek die ze vermeldt volgt
mee.

```
CASE uiStepNr OF                        CASE uiStepNr OF
    2000:                                   3000:
        uiStepNr := 2002;                       uiStepNr := 3010;
    2002, 2005:            --map            3010, 3020:
        uiStepNr := 2010;   2000-2999=          uiStepNr := 3030;
    2010..2012:             3000-3999       3030..3040:
        ...                                     ...
END_CASE                                END_CASE
```

`Tools/case-stepnr-renumbering/casesteps.exe`, een .NET 8-programma dat puur op tekst
werkt. Het pad is **relatief** tegenover de `Tools/`-basismap: haal het absolute
basispad uit je eigen (persoonlijke/globale) config, zoek er niet schijf-breed naar.

## Wat wel en niet aangeraakt wordt

| Hernummerd | Blijft ongemoeid |
|---|---|
| case labels in `CASE <stapvar> OF`, ook `2000, 2005:` en `2000..2010:` | getallen in commentaar en strings |
| `uiStepNr := 2010;` (de hele rechterkant is dat ene getal) | `uiStepNr := uiStepNr + 10;` — rekenwerk |
| `IF uiStepNr >= 2010 THEN`, `IF 2012 = uiStepNr THEN` | `FC_TRANS(57,'…')`, `SetRoundDistance(200)`, `arr[45]` |
| | `T#10S`, `16#FF`, reals — getypeerde literals zijn nooit stapnummers |
| | élke andere variabele — zie hieronder |

**De stapvariabele wordt op de hele identifier gematcht, case-ongevoelig.** `UISTEPNR`
en `uiStepNr` zijn dezelfde variabele; `uiStepNrAfterMsg_Retry` en `uiStepNr_Prev` zijn
andere variabelen en houden hun nummers. Draai de tool opnieuw met díé naam om ook die
te hernummeren — hou er dan rekening mee dat ze hun eigen bereiken nodig hebben, en dat
een achtergebleven companion nog naar het oude nummer wijst.

Stapnummers die buiten élk geconfigureerd bereik vallen, worden gerapporteerd en blijven
staan.

## Veiligheid — exit 3 betekent: niets schrijven

Er wordt niets weggeschreven tenzij de hele opdracht klopt. De tool weigert (exit **3**,
met de reden op stderr en in de result-JSON) wanneer:

- een nieuw bereik te klein is voor het aantal stappen bij de gekozen increment,
- twee bereiken hetzelfde nieuwe nummer zouden opleveren,
- een nieuw nummer zou botsen met een stap die net blijft staan.

Bij `refused`: toon `message` — daar staat exact welk bereik te klein is of welke
nummers zouden botsen — en schrijf **niets** terug. Los het op met een ruimer doelbereik
of een kleinere increment.

## Aanroepen

```
casesteps --in <job.json>  --out <result.json>
casesteps --in <code.st>   --out <code.st> --var uiStepNr --map 2000-2999=3000-3999 [opties]
casesteps --text "<code>"  --var uiStepNr --map 1000-1999=2000-3000
```

| Optie | Betekenis |
|---|---|
| `--var, -v <naam>` | de stapvariabele, bv. `uiStepNr` |
| `--map <a>-<b>=<c>-<d>` | hernummer stappen `a..b` naar `c..d`. Herhaalbaar; in volgorde toegepast |
| `--increment <n>` | afstand tussen de nieuwe nummers (standaard 10) |
| `--comment` | zet de oud → nieuw-lijst als commentaar onderaan |
| `--plan` | rapporteer de mapping als JSON, zonder herschreven code |
| `--check` | schrijf niets; exit 1 als de code zou wijzigen |

Exit codes: `0` ok · `1` `--check`: zou wijzigen · `2` verkeerde argumenten of I/O-fout ·
`3` geweigerd, niets gewijzigd.

Het invoerformaat wordt uit de inhoud afgeleid: tekst die met `{` begint is een JSON-job.

## De werkwijze (via de MCP)

Een stappenmachine loopt over de POU én zijn acties, methodes en property-accessors, en
de stappen springen tussen die delen. **Stuur ze in één job**, zodat de nummering op het
volledige beeld beslist wordt.

1. `mcp__CodesysServer__GetCode` op de POU → de POU met alles eronder in één aanroep.
2. Bouw een job-JSON met één `part` per implementatie (en per declaratie, als de
   stapvariabele daar een initiële waarde heeft). Schrijf die naar een tijdelijk bestand.
3. Gebruik eerst `--plan` als je de gebruiker wil tonen wat er zou gebeuren.
4. `casesteps --in job.json --out result.json`.
5. Controleer `success`. Bij `refused`: toon `message`, schrijf niets.
6. Schrijf elk part met `changed: true` terug via `ChangeCode` / `WriteCode`, dan
   `Compile`, en pas na bevestiging `SaveProject`.

```json
{
  "stepVariable": "uiStepNr",
  "increment": 10,
  "appendMappingComment": true,
  "commentTarget": "PRG_PortalLoader",
  "ranges": [
    { "fromStart": 0,    "fromEnd": 999,  "toStart": 0,    "toEnd": 999 },
    { "fromStart": 1000, "fromEnd": 1999, "toStart": 2000, "toEnd": 3000 }
  ],
  "parts": [
    { "name": "PRG_PortalLoader",             "kind": "implementation", "text": "CASE uiStepNr OF …" },
    { "name": "PRG_PortalLoader.Pick_Plate",  "kind": "implementation", "text": "…" },
    { "name": "PRG_PortalLoader",             "kind": "declaration",    "text": "PROGRAM …" }
  ]
}
```

Het resultaat houdt de parts **in dezelfde volgorde**, dus je kunt ze op index koppelen:

```json
{
  "success": true,
  "refused": false,
  "message": "Renumbered 5 step number(s), 10 occurrence(s) in 2 part(s).",
  "mappings": [ { "old": 2000, "new": 3000 }, … ],
  "unmapped": [ 8000, 9000 ],
  "warnings": [ "Left untouched (outside every range): 8000, 9000" ],
  "parts": [ { "name": "…", "kind": "…", "text": "…", "changed": true, "replacements": 6 } ]
}
```

Meld `unmapped` en `warnings` altijd aan de gebruiker: dat zijn stappen die bewust
blijven staan omdat ze buiten elk bereik vallen — vaak net het teken dat er een bereik
ontbreekt in de opdracht.

Voor één los stuk code volstaat de platte modus:

```bash
casesteps --in action.st --out action.st --var uiStepNr --map 2000-2999=3000-3999
```

Implementatiedetails, bouwen en de Machine Expert-plugin (Automotion → Case stepnumber
renumbering…): `Tools/case-stepnr-renumbering/README.md`.
Overzicht van alle tools: [[Team-Codesys--tools]].
