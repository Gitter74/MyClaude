# De adresberekening — wat we weten, en hoe je het uitzoekt

Over de verschoven variabelen die in projecten met dummy-variabelen opgevangen worden. De
gebruikerskant staat in `uitlijning-en-dummies.md` (zelfde map).

**Er is nog geen bug bewezen en er is niets aan de berekening gewijzigd.** Dit blad houdt bij
wat er wél vaststaat, wat een aanname is, welke aanpak is afgewezen en waarom, en hoe je de
vraag definitief beslecht.

## Wat vaststaat

**Eén aantoonbare tegenspraak in de code.** Voor dezelfde array van structuren berekent de tool
twee verschillende stapgroottes:

| Waar de array staat | Stap tussen twee elementen |
|---|---|
| genest in een structuur — de bovenliggende klasse zet elk element | `value.Clone(<woord>, index * <bits>)`, uit `item.Array.AddressOffset` — exact, in bits |
| als eigen regel in *Variables to Convert* — de arrayklasse zet zichzelf | `value.Clone(index * element.Size)` — in **woorden**, met `Size` naar boven afgerond via `(bits + 8) / 16` |

Voor `ST_SpecialOutfeedPosition` (1 byte groot) is dat 8 bit genest tegen 16 bit als losse
regel. Welke van de twee met de PLC overeenkomt weten we niet, maar ze kunnen niet **allebei**
kloppen, en de geneste variant is degene waarop de tool de rest van haar offsets baseert.

Dit is de enige plek waar de code zichzelf tegenspreekt. Ze treft alleen een array van
structuren als **losse regel** in *Variables to Convert* met een element dat geen rond aantal
woorden groot is — dat komt in het CU-project niet voor, dus een echte storing is nooit
waargenomen.

**v2.3.4 verandert niets aan de berekening.** De enige wijziging in
`clsConversion_GenerateAddresses.cs` sinds v2.3.2 is de `/CODESYS`-tak plus een verplaatste
debugregel. Upgraden lost dus niets op.

**`LREAL` staat op een 4-byte grens.** `AdjustAddressOffset` topt elke uitlijning af op
`Math.Min(…, 32)` bit. In `ST_Configuration_Mechanics_SingleAxes` zet de tool `lrFeedConstant`
op byte 4; bij 8-byte uitlijning zou dat byte 8 zijn en de structuur 36 in plaats van 32 woorden.
Die structuur draait **zonder dummy's** in het CU-project, wat een sterk vermoeden geeft dat de
PacDrive-LMC inderdaad op 4 bytes uitlijnt — maar het is een vermoeden, geen meting.

## Wat een aanname is

| Vermoeden | Waarom niet bewezen |
|---|---|
| een structuur moet sluitend opgevuld worden tot haar eigen uitlijning | dat is de gewone C-regel, maar niet tegen Machine Expert getoetst |
| de uitlijning is nooit ruimer dan 4 bytes | enkel indirect onderbouwd, en per controllertype anders |
| de grens tussen een EXTENDS-basis en de afgeleide leden is 16 bit | gekozen getal, geen bron |

## Afgewezen: een uitlijningsprofiel in een tekstbestand

Er is een werkende opzet gebouwd en weer verwijderd waarbij een `Alignment.txt` naast het exe
de uitlijnregels per type instelde, met een gecorrigeerd model erachter. **Niet doen** — de
reden is belangrijker dan de code:

- **Een team deelt deze tool.** Een bestand per machine betekent dat twee collega's uit
  hetzelfde PLC-project verschillende adressen kunnen genereren, zonder dat iemand dat ziet.
- Wie een fout in de berekening vindt, past dan zijn eigen tekstbestand aan; de volgende
  collega loopt tegen dezelfde fout op. **Een fout in de berekening hoort in de tool, uniform
  en versiegebonden.**
- Het model dat erachter zat was bovendien niet bewezen: op het CU-project gaf het byte voor
  byte dezelfde uitvoer, dus het loste niets zichtbaars op.

Wat er van bewaard is: het besef dat een correctie hier **eerst een meting** nodig heeft, en de
diagnostiek hieronder om die meting te doen.

## Hoe je het beslecht: `/VALIDATE`

De enige toevoeging die in de tool gebleven is. Diagnostiek, geen gedragsverandering:

```
SoM2Modbus.exe /LOAD:<instellingen> /VALIDATE
```

Naast het exportbestand komen dan twee bestanden:

**`<naam>_Offsets.csv`** — wat de tool berekende, per structuur:

```
Structure;SizeBytes;Member;Type;OffsetBytes;OffsetBits;SizeBytes;StrideBytes;Array
ST_Configuration_ClampPlier;24;etDropMode;ET_GoodPartDrop;2;16;2;0;
ST_Configuration_ClampPlier;24;astSpecialOutfeedPositions;ARRAY[1..5] OF …;6;48;1;1;[1..5]
```

**`<naam>_OffsetProbe.st`** — een PLC-programma dat de échte indeling meet. Plakken in het
project, één keer draaien — **simulatie volstaat, geen machine nodig** — en kijken naar
`xSizesOk`:

```iecst
astSize[0].sPath := 'ST_Machine';
astSize[0].diExpected := 10440;
astSize[0].diActual := SIZEOF(inst_ST_Machine);
```

Deel 1 gebruikt alleen `SIZEOF` — gewone IEC, dat compileert overal, en het vangt precies de
sluitende opvulling van een structuur. Deel 2 meet elk lid met `ADR(lid) - ADR(structuur)` en
staat **in commentaar**: pointerverschil wordt niet op elk doel hetzelfde geschreven en komt in
onze projecten nergens voor, dus het is niet blind te genereren. Drie schrijfwijzen staan erbij;
haal het commentaar weg en kijk welke compileert.

### De volgorde

1. Draai `/VALIDATE` op een project en plak de probe in het ME-project.
2. Draai ze één keer in simulatie per controllertype dat we gebruiken (LMC Eco, LMC Pro, M241,
   M251, M262) en bewaar het resultaat.
3. **Klopt alles** → er is geen bug in de berekening, en de dummy's in de projecten zijn
   historische ballast die je gerust laat staan.
4. **Klopt iets niet** → dan heb je een reproduceerbaar geval. Repareer het **in de tool**,
   voeg het geval toe aan de bewaarde probe-resultaten als regressietest, en breng een nieuwe
   versie uit. Niet in een configuratiebestand.

De array-stap uit "Wat vaststaat" is de eerste kandidaat om zo aan te pakken: de tegenspraak
staat vast, alleen de juiste kant nog niet.

## De structurele beperking

Ook met een correcte berekening blijft Som2Modbus een **tweede implementatie van de compiler**.
De regel per type is doelafhankelijk en staat nergens zwart op wit; elke afwijking is stil en
wordt pas zichtbaar als verminkte data op een machine. Nauwkeuriger rekenen verplaatst dat, het
verwijdert het niet. Twee richtingen die dat wél doen:

1. **Een handshake die een verschil luid maakt.** De PLC publiceert `SIZEOF` van elke
   gecommuniceerde structuur op een vaste, kleine, uitlijning-ongevoelige plek; het
   PC-programma vergelijkt dat bij het verbinden en waarschuwt. Lost een verschil niet op, maar
   maakt van stille datacorruptie een harde fout bij de inbedrijfstelling. Weinig werk, past in
   de bestaande architectuur.
2. **De layout uit Machine Expert halen in plaats van hem te berekenen.** ME kent de indeling na
   een build. Eén onderzoekssessie met een open ME-instantie via de MCP volstaat om te weten of
   het scriptingmodel of een compile-artefact de offsets prijsgeeft. Slaagt dat, dan vervalt de
   hele foutklasse.

Richting 1 is de beste verhouding kost/opbrengst; richting 2 is de zuiverste en verdient eerst
een half uur onderzoek.
