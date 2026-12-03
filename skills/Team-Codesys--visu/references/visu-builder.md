# Visualisaties uit code genereren

Drie scripts in `scripts/` van [[Team-Codesys--visu]] (`visu_lib.py`, `add_navbar.py`, `plaats_visu.py`). Voor het XML-formaat en waaróm het zo werkt: de SKILL.md en de andere referentiebladen van die skill. Voor de MCP-mechaniek eromheen: [[Team-Codesys--mcp]].

Deze aanpak loont zodra een scherm veel gelijkvormige elementen heeft. Een tabel van 43 rijen × 5 kolommen is 215 elementen; die klik je niet uit, en één kolom erbij is in code een regel.

## `visu_lib.py` — de bouwstenen

Python 3, buiten Machine Expert.

```python
import visu_lib as V

skel = open('Visu_Data.xml', encoding='utf-8').read()      # bestaande export
kop, oud, staart = V.splits_lijst(skel)

b = V.Bouwer(V.owner_van(skel))
b.paneel(20, 60, 600, 300, 'Assen', 'Assen')
b.knop(36, 104, 200, 40, 'start', 'G_stMachine.xStart')
b.lamp(260, 110, 26, 'G_stMachine.xOk')
b.veld(300, 104, 260, 40, 'positie %6.1f mm', 'G_astStat[1].lrPosition')
b.veld(300, 150, 260, 40, 'snelheid %5.1f', 'Gp_lrSnelheid', invoer=True)

uit = V.zet_uniqueid(kop + b.xml() + staart, b.n + 10)
open('uit.xml', 'w', encoding='utf-8', newline='').write(uit)
```

`Bouwer.el()` is de ruwe rechthoek; `knop`, `lamp`, `veld`, `label` en `paneel` zijn de vormen die je in de praktijk nodig hebt.

**`knop()` zet automatisch een echte klikafhandeling bij.** Dat is het detail waar dit staat of valt: de variabele alleen invullen is niet genoeg, er moet een ingang in `ConfiguredComplexInputs` bij. Zonder die ingang ziet de knop er in de editor volledig correct uit — variabele netjes ingevuld — en gebeurt er bij het klikken niets. Gebruik `tap=True` voor een knop die maar aan blijft zolang je drukt.

**Kleuren zijn ARGB.** `V.argb('#12467a')`. Verwissel je het met ABGR, dan wordt donkerblauw bruin.

Overschrijf `V.Stijl` als de huisstijl anders moet; `Bouwer(owner, stijl=MijnStijl)`.

## De navigatiebalk

`Bouwer.navbar()` maakt een balk met sprongknoppen en optioneel een reeks kengetallen rechts:

```python
b.navbar(1140, 1912, 'Visu_Data',
         [('Bediening', 'Visu_Main'),
          ('Vakkenlijn', 'Visu_VakkenLijn'),
          ('Data',       'Visu_Data')],
         [('output %s /min', 'GVL_Stat.G_diOutput', 240),
          ('gevuld %4.1f%%', 'GVL_Stat.G_lrGevuld', 240)])
```

De knop van het scherm waar je op staat wordt gemarkeerd en krijgt geen actie.

**Zet `y` op alle schermen gelijk.** Verspringt de balk, dan moet de bediener bij elk scherm opnieuw zoeken. Voor een webvisu van 1280×1024 met BestFit werkt 1140 goed: het scherm blijft dan onder de 1200 en hoeft niet te scrollen.

## `add_navbar.py` — balk in een bestaande visu

Voor schermen die je niet zelf gegenereerd hebt, of waar iemand met de hand in gewerkt heeft. Het werkt op de export en laat de rest ongemoeid.

```
python add_navbar.py Visu_Data.xml Visu_Data uit.xml --paginas paginas.json
```

Een balk die er al staat wordt eerst weggehaald (herkend aan de elementnamen `Navbalk` / `Nav …` / `Kengetal …`), dus opnieuw draaien stapelt niet. Gecontroleerd: tweede ronde haalt er 3 weg en zet er 3 terug.

Eén `paginas.json` voor de hele machine, en dan per scherm draaien — zo blijven de balken vanzelf gelijk.

## `plaats_visu.py` — inbrengen in het project

Draait ín ME via `RunScript`. Past het vaste ritueel toe: oude eruit, `import_native`, terug naar de map.

**De GUID is het punt.** `import_native` neemt de GUID uit het bestand over zolang er geen gelijknamig object meer staat; staat het er nog, dan krijgt het een nieuwe en breken verwijzingen zoals de startvisu van de webvisu. Dus altijd eerst `remove()`, dan importeren.

Twee dingen die het blokkeren, allebei met een misleidende foutmelding:

| symptoom | oorzaak |
| --- | --- |
| `Cannot create/remove … used on a device you are currently logged into` | ME is ingelogd op de PLC — uitloggen |
| `Object reference not set to an instance of an object` | het editorvenster van die visu staat open — sluiten |

Bij een **nieuwe** visu: `V.nieuw_skelet(bron_xml, 'Visu_Data', guid)` maakt een leeg skelet uit een bestaande export met een eigen naam en GUID. **Leg die GUID vast in je bouwscript** — laat je hem elke keer genereren, dan krijgt het scherm bij elke herbouw een andere identiteit en wijzen sprongknoppen en de startvisu naar een object dat niet meer bestaat.

## Valkuilen bij het schrijven

- **Geen BOM.** `encoding='utf-8'`, niet `utf-8-sig`. Een BOM vooraan en `import_native` doet er stilzwijgend niets mee.
- **Een letterlijk procentteken is `%%`** in de tekst van een element, want `%` begint een formaat.
- **`UniqueIdGenerator`** moet hoger staan dan het hoogste element-id — `V.zet_uniqueid(xml, b.n + 10)`.
- Voeg je elementen toe aan een bestaande visu, geef `Bouwer` dan `startid=V.hoogste_id(elementen)` mee, anders botsen de id's.
