# Gegenereerde visualisaties inbrengen — werkwijze en valkuilen

Alles hier is op een draaiend project ondervonden, niet uit documentatie.

## De vaste volgorde

1. **Exporteer** de bestaande visualisatie met `export_native` — die dient als skelet
   (kop, profiel, staart) én als bron voor de object-GUID.
2. **Genereer** de nieuwe elementenlijst en schrijf het bestand weg, zonder BOM.
3. **Verwijder** het bestaande object met `obj.remove()`.
4. **Importeer** met `p.import_native(pad)`.
5. **Verplaats** het geïmporteerde object naar de juiste map: het landt in de project-root.
   Dat is te vermijden: roep `import_native` op de **doelmap** aan in plaats van op het
   project (`proj.find('8_Visualisations', True)[0].import_native(pad)`), dan landt het er
   meteen in. Zoek die map telkens vers op na een remove/import — een bewaarde referentie is
   daarna verouderd. Zie [frames-en-guids.md](frames-en-guids.md), "De volledige workflow".
6. **Compileer** en controleer.

Stap 3 vóór stap 4 is niet optioneel — zie hieronder.

## De GUID bepaalt of verwijzingen blijven kloppen

`import_native` gedraagt zich anders naargelang er al een gelijknamig object staat:

| situatie | gevolg |
| --- | --- |
| gelijknamig object nog aanwezig | het geïmporteerde krijgt een **nieuwe** GUID; je houdt er twee over |
| naam vrij | het neemt de **GUID uit het bestand** over |

Dus: eerst `remove()`, dan importeren, en de identiteit blijft behouden. Verwijzingen naar
de visualisatie — de startvisu van de webvisu, sprongknoppen op andere schermen — blijven
dan kloppen.

Voor een **nieuwe** visualisatie: neem de export van een bestaande, vervang overal de
object-GUID door een nieuwe en pas de `Name` in het MetaObject aan. **Leg die GUID vast in
het bouwscript.** Genereer je hem elke keer opnieuw, dan krijgt het scherm bij elke
herbouw een andere identiteit.

## Twee blokkades met een misleidende melding

| melding | echte oorzaak |
| --- | --- |
| `Cannot create/remove … used on a device you are currently logged into` | ME is ingelogd op de PLC. Objecten aanmaken of verwijderen kan dan niet. Bestaande code bewerken met `ChangeCode`/`WriteCode` kan wél. |
| `Object reference not set to an instance of an object` bij `remove()` | het editorvenster van die visualisatie staat open in ME. `CloseView` faalde hier met "Unknown error"; sluiten in de IDE werkte wel. |

Gebeurt de tweede halverwege een omwisseling, dan is het oude object weg en het nieuwe nog
niet geplaatst. Niet erg: importeer opnieuw — met de naam nu vrij neemt het de GUID uit het
bestand over, wat zelfs het nettere resultaat is.

## Bestandsvorm

- **Geen BOM.** `export_native` schrijft UTF-8 zonder BOM; schrijf je terug met een BOM,
  dan doet `import_native` er stilzwijgend niets mee. In Python: `encoding='utf-8'`
  (niet `utf-8-sig`) en `newline=''`.
- `export_native` **overschrijft geen bestaand bestand** — verwijder het eerst.
- Formaatbreedte: een scherm van 550 elementen is ongeveer 2,5 MB XML. Dat gaat prima door
  `import_native`, maar niet door `SetVisualisationContent` als tool-argument.

## Wat de MCP-tools wel en niet doen

- **`GenerateVisualisation`** werkt sinds MCP 1.1.16.4 (ME V2.1–V2.6, ook elementen met tekst) en
  leest het resultaat terug. Goed voor een eenvoudig scherm met losse elementen; voor klonen van
  bestaande elementen, frames en grote tabellen blijft de werkwijze hierboven nodig.
- **`SetVisualisationContent`** verwijdert de node en importeert opnieuw — dus dezelfde
  GUID-kwestie als hierboven, en de hele XML moet als tool-argument mee. Weigert CODESYS de
  inhoud, dan blijft de vorige staan en komt de melding terug.
- **`ImportNativeObject(path, file, replace=true)`** importeert een bestand in de juiste map en
  vervangt een bestaand object met behoud van GUID — het bestand blijft op schijf, dus geen
  grootteprobleem zoals bij `SetVisualisationContent`.
- **`ChangeCode`** matcht ook meerregelige `oldString`s (regeleinden worden genormaliseerd).

## Controleren wat er werkelijk in staat

Exporteer na het inbrengen opnieuw en tel na. Dat vangt een halfgelukte import op zonder
dat je de IDE hoeft open te klikken:

```python
s = open('check.xml', encoding='utf-8').read()
print(s.count('VisualElementTypeName'))                  # aantal elementen
print(s.count('Visu_ToggleInput'), s.count('Visu_TapInput'))   # werkende knoppen
print(s.count('<Single Name="InputType" Type="string">Edit</Single>'))  # invoervelden
print(re.findall(r'<Single Name="Assign33" Type="string">([^<]*)</Single>', s))
```

De onderkant van een scherm bepalen — handig om te controleren of het onder de
webvisu-hoogte blijft:

```python
blokken = re.split(r'(?=<Single Type="\{f86c2928-[^}]*\}" Method="IArchivable">)', s)[1:]
onder = max(g(b, 357335551) + g(b, 2134141914) for b in blokken)   # y + hoogte
```

## Diagnose op de draaiende machine

Staat de PLC online, gebruik dan `ReadVariables` in plaats van te redeneren. Twee keer in
dit project heeft dat een verkeerde hypothese meteen omgedraaid:

- een reeks opduwers die "niet duwden" bleek allemaal in dezelfde stap te hangen, met een
  slavepositie die in simulatie op 0 blijft — de visu was in orde, de wachtvoorwaarde niet;
- vulgraadpercentages die "fout" leken, klopten exact met de uitgelezen array. De berekening
  was juist, de vraag erachter was de verkeerde.

Een veld dat verkeerd lijkt te staan, toont soms gewoon correct een waarde die niet klopt.
