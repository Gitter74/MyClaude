# Edit mode en de Excel-uitwisseling

## Twee weergaven van hetzelfde raster

| | **Weergave** (standaard) | **Edit mode** (potloodknop) |
|---|---|---|
| Eén rij per | (bundle, sleutel) | **unieke `zu`-tekst** |
| Bewerken | nee, alles alleen-lezen | ja, behalve de kolommen Bundle, Key en `zu` |
| Kolommen Bundle/Key | de echte waarden | `"3 bundles"` / `"12 keys"` als de groep er meerdere omvat |

Edit mode bestaat omdat een programma duizenden tekst-items heeft maar veel minder unieke
teksten: "Start", "Cancel", "Position" komen tientallen keren voor, verspreid over
bundles. De tool groepeert de rijen op **exact identieke `zu`-waarde** en toont er één
rij van. Rijen met een lege of ontbrekende `zu` komen samen in één groep `(empty)`.

**Wat je moet weten voor je erin typt:**

- Eén bewerking schrijft naar **alle** onderliggende cellen van de groep. Dezelfde
  Engelse tekst krijgt dus overal dezelfde vertaling. Wil je twee plaatsen verschillend
  vertaald, dan moeten de Engelse teksten verschillen.
- De getoonde waarde is die van de **eerste** onderliggende cel. Lagen er al verschillende
  vertalingen onder dezelfde `zu`-tekst, dan zie je er maar één — en zodra je typt, worden
  ze allemaal gelijkgetrokken.
- De groepering is letterlijk: verschil in hoofdletters, spaties of leestekens maakt twee
  aparte rijen. `"Position 1:"` en `"Position 2:"` blijven dus apart.
- Rood ("nog gelijk aan `zu`") kleurt de samengevouwen cel alleen als **alle**
  onderliggende cellen nog onvertaald zijn; oranje ("ontbreekt") zodra **één** ervan
  ontbreekt.

De filters (zoekvak, *Untranslated / missing only*, de bundle-selectie in de zijbalk)
werken in beide weergaven. Een samengevouwen rij passeert de bundlefilter zodra één van
haar bronnen tot een aangevinkte bundle behoort.

## Exporteren naar Excel

*Export* schrijft altijd de **samengevouwen** rijen weg, ook als je niet in edit mode
staat — met de actieve filters en alleen de aangevinkte talen.

```
        A        B        C            D       E      …
1    Bundle    Key     zu (ref)       de      fr        ← vet, grijs, bevroren
2    CU.plc     17     Not enabled   Nicht…  Non…
3    3 bundles  5 keys Start         Start   Démarrer
```

De kleuren uit het raster gaan mee (blauw = referentie, rood = nog gelijk aan `zu`,
oranje = ontbrekend), de kopregel en de eerste twee kolommen zijn bevroren.

Voor de vertaler: **alleen de taalkolommen invullen**. Kolom A en B zijn een
identificatie en de `zu`-kolom is het origineel. Plaatshouders `{0}`, `{1}` moeten
letterlijk blijven staan (ze mogen wel van plaats wisselen).

## Importeren uit Excel

*Import* leest het werkboek, vergelijkt het met wat in het geheugen zit, en toont een
**voorbeeldscherm** vóór er iets verandert. De taalkolommen worden herkend aan de
kopregel vanaf kolom C; alles vóór de eerste spatie is de code (`zu (ref)` → `zu`).

### Hoe een Excel-rij teruggevonden wordt

1. **Op de `zu`-waarde** — dat is de primaire sleutel. Daardoor werkt een export van
   samengevouwen rijen gewoon terug, ook al staat er `"3 bundles"` in kolom A.
2. Anders op **(Bundle, Key)** exact.
3. Lukt geen van beide, dan telt de rij als *unknown*; de eerste 20 komen als
   waarschuwing in de samenvatting.

Verander in Excel dus nooit de `zu`-kolom van een rij die je wil laten terugkoppelen —
dan verliest de tool het spoor.

### Wat automatisch gaat en wat je moet kiezen

| Situatie | Gedrag |
|---|---|
| de cel is de referentiekolom `zu` | **automatisch** toegepast — zo wijzigt de Manager `zu`; zie de definitie van `zu` in [SKILL.md](../SKILL.md) |
| de huidige waarde was nog gelijk aan `zu` (onvertaald) | **automatisch** toegepast |
| de huidige waarde is een echte vertaling en de import verschilt | **jij kiest**: huidige houden of importwaarde nemen |
| de waarde is gelijk | geteld als *unchanged* |

Het voorbeeldscherm toont alleen de gevallen waarin je moet kiezen, met een zoekvak en
twee knoppen om in één keer alles naar links of naar rechts te zetten. De samenvatting
bovenaan telt hoeveel er automatisch toegepast worden.

### Nieuwe talen in het werkboek

Staat er in de Excel een taalkolom die lokaal nog niet bestaat, dan wordt die taal
**aangemaakt** met de ingevulde waarden. Lege cellen worden overgeslagen — er komen dus
alleen sleutels in die de vertaler echt ingevuld heeft. Het bestandsformaat wordt
overgenomen van het bestand van de referentietaal (`zu`).

Dat is een handige manier om een taal toe te voegen, maar let op: het resultaat is een
**onvolledige** taal (alleen wat in de Excel stond). Wil je een volledige taal met alle
sleutels, gebruik dan `+` in de zijbalk (kopie van een bestaande taal) en importeer
daarna de vertalingen.

### Na het toepassen

De wijzigingen staan **in het geheugen** en de betrokken bundles zijn "dirty". Klik
*Save changes* om ze weg te schrijven. Sluit je de tool zonder opslaan, dan is de import
weg (er is geen waarschuwing bij het sluiten — de statusbalk toont wel of er onbewaarde
wijzigingen zijn).
