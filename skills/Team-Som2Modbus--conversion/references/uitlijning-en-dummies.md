# Uitlijning, verschoven variabelen en de dummy-truc

**Som2Modbus rekent de adressen zelf uit; het leest ze niet uit de PLC.** Waar zijn
uitlijnregels afwijken van wat de PLC-compiler doet, schuift alles vanaf dat punt op en
lees je aan de andere kant onzin — een REAL die een rare waarde geeft, een string die half
opschuift, een BOOL die op de verkeerde bit staat.

De beproefde noodoplossing in onze projecten is een **dummy-variabele in de PLC-structuur**
die het gat opvult. Zoek in de usercode-structuren van een project op `dummy` en je ziet waar
dat al gebeurd is. In de structuren van onze eigen libraries staan ze niet — daar is de
indeling bewust op ronde grenzen gehouden.

> **De dummy blijft voorlopig de werkwijze.** Er is nog geen fout in de adresberekening
> bewezen, en er is niets aan gewijzigd. Wil je uitzoeken of er er echt een zit, gebruik dan
> `/VALIDATE` — zie [Nagaan of het klopt](#nagaan-of-het-klopt-meet-de-offsets-na) hieronder.
> Blijkt er een fout te zijn, dan hoort die **in de tool** rechtgezet te worden, niet per
> machine. De stand van zaken per punt: `internals.md` (zelfde map).

## Hoe het er in de praktijk uitziet

Twee echte gevallen uit `ME2220_CU` (klant-CU):

```iecst
TYPE ST_Configuration_ClampPlier :
STRUCT
    etType                     : ET_ClampType;        // BYTE-enum   → 1 byte
    etDropMode                 : ET_GoodPartDrop;     // INT-enum    → 2 bytes
    xSpecialDropModes          : BOOL;
    xDummy                     : bool;                // ← opvulling vóór het array
    astSpecialOutfeedPositions : ARRAY[1..5] OF ST_SpecialOutfeedPosition;
    xRobot                     : BOOL;
    …
END_STRUCT
```

```iecst
    byVelocityPercentage     : BYTE;
    byAccelerationPercentage : BYTE;
    byDummy                  : BYTE;                  // ← opvulling
    etActivateToolSpray      : ET_ToolSpray;          // BYTE-enum
    xDetailedMarkingLog      : bool;
    byDummy2                 : BYTE;                  // ← opvulling helemaal op het einde
END_STRUCT
```

Twee soorten:

| Plaats | Waarvoor |
|---|---|
| **vóór** een lid dat op een grens moet vallen (een array, een geneste structuur, een REAL) | dat lid op de juiste offset duwen |
| **helemaal op het einde** van de structuur | de structuur op een **even aantal bytes** laten eindigen, zodat ze op een woordgrens sluit en het volgende lid in de bovenliggende structuur goed begint |

Die tweede is de belangrijkste vuistregel: **laat een structuur die ergens ingebed of in een
array gebruikt wordt, altijd op een even aantal bytes eindigen.** Modbus rekent in woorden
van 16 bit; een structuur die op een oneven byte eindigt heeft geen zuivere woordgrootte, en
daar gaat het mis. In `ST_MachineSettings_General` hierboven zorgt `byDummy2` ervoor dat de
structuur op 238 bytes = precies 119 woorden uitkomt.

## Nagaan of het klopt — meet de offsets na

Je hoeft niet te gokken: **de gegenereerde uitvoer bevat de berekende offsets.** Vergelijk die
met de indeling die de PLC-compiler maakt (leden op hun natuurlijke grens: BYTE/BOOL op 1,
INT/WORD op 2, DINT/REAL op 4 bytes).

**Bij een C#-conversie** staat per lid het bit-offset in de gegenereerde klasse:

```csharp
// SOMM_ST_Configuration_ClampPlier.cs
private int _ettype            = 0;     // byte 0
private int _etdropmode        = 16;    // byte 2
private int _xspecialdropmodes = 32;    // byte 4
private int _xdummy            = 40;    // byte 5
private int _xrobot            = 88;    // byte 11
…
Size = 12;                              // woorden
```

en de indeling van geneste structuren en arrays in de `BaseAddress`-setter:

```csharp
stStartSpeedPoint.BaseAddress = value.Clone(12,0);   // woord 12, bit 0
((SOMM_ST_SpecialOutfeedPosition)astSpecialOutfeedPositions[i0]).BaseAddress
        = value.Clone(3 + index * 0, index * 8);     // woord 3, stap 8 bit per element
```

Deel het bit-offset door 8 en je hebt de byte-offset in de structuur. Loopt die vanaf een
bepaald lid uit de pas met de PLC-indeling, dan heb je je plek gevonden.

**Bij een VJD/EOTE-conversie** staat het adres per regel in de CSV (`%MW<woord>` en
`BitNumber` `X0`/`X8`). Zelfde oefening, maar in woorden in plaats van bits.

## Werkwijze bij een verschoven variabele

1. **Bepaal het eerste lid dat fout staat.** Alles ervóór klopt, alles erna schuift mee — het
   probleem zit dus altijd op de overgang.
2. **Meet het gat.** Vergelijk de berekende offset met de offset die de PLC gebruikt.
3. **Vul op aan de PLC-kant**: een `xDummy : BOOL;` (1 byte) of `byDummy : BYTE;`, zoveel als
   nodig, vlak vóór het lid dat verkeerd staat. Geef ze een naam met `Dummy` erin zodat de
   volgende die de structuur leest weet dat het opvulling is, en zet er een commentaar bij
   waarom.
4. **Exporteer opnieuw en converteer opnieuw** — de dummy moet ook langs Som2Modbus, anders
   verschilt de PC-kant weer van de PLC.
5. **Meet na** volgens het punt hierboven, en controleer op de machine of het lid dat fout
   stond nu klopt.

> ⚠️ Een dummy is een **wijziging aan een communicatiestructuur**: PLC en PC moeten samen
> vervangen worden. Zet ze nooit alleen aan één kant.

## Waar het misloopt

Twee plaatsen in `clsConversion_GenerateAddresses.cs` / `clsConversion_CSharp.cs` die
aantoonbaar niet met elkaar overeenkomen. Ze zijn het startpunt voor wie dit echt wil
oplossen — zie `internals.md` (zelfde map).

**1. Een structuur krijgt geen sluitende opvulling.** `structure.Size = lastoffset` — de
grootte is exact waar het laatste lid eindigt, zonder afronding naar de eigen uitlijning van
de structuur. Een structuur die op een oneven byte eindigt krijgt dus geen hele woordgrootte.
**Aanname, niet gemeten:** dat de PLC-compiler daar wél tot de eigen grens opvult — dat is de
gewone C-regel, maar niet tegen Machine Expert getoetst (zie "Wat een aanname is" in
[internals-adresberekening-onderzoek.md](internals-adresberekening-onderzoek.md); meten met
`/VALIDATE`). Klopt ze, dan is dit dezelfde familie als de fout die in v2.3.1 half hersteld is
("when total size of a struct is uneven number of bytes, the total number of words is 1 too
less"), en is dit wat een dummy op het einde van een structuur repareert.

**2. Een array van structuren wordt op twee manieren doorgerekend.** Voor dezelfde array
bestaan er twee verschillende stapgroottes in de gegenereerde code:

| Waar de array staat | Stap tussen twee elementen |
|---|---|
| **genest in een structuur** — de bovenliggende klasse zet elk element zelf | `value.Clone(<woord>, index * <bits>)` — exact, in bits |
| **als eigen regel in *Variables to Convert*** — de arrayklasse zet zichzelf | `value.Clone(index * element.Size)` — in **woorden**, en `Size` is naar boven afgerond met `(bits + 8) / 16` |

Voor een structuur die een rond aantal woorden groot is geven beide hetzelfde. Voor een
structuur met een oneven aantal bytes lopen ze uiteen: `ST_SpecialOutfeedPosition` is 1 byte
groot, wordt genest met een stap van **8 bit** doorgerekend, en als losse regel met een stap
van **1 woord** — dubbel zo veel.

> Zet daarom een array van kleine structuren liever niet als losse regel in *Variables to
> Convert*, maar in een omhullende structuur. En hou de grootte van een structuur die je in
> een array gebruikt op een rond aantal woorden.

**3. De uitlijning is afgetopt op 32 bit en niet instelbaar per doel.**
`AdjustAddressOffset` lijnt elk lid uit op `Math.Min(grootte, 32)` bit — dus **nooit ruimer
dan 4 bytes**. Een `LREAL` (64 bit) komt daardoor op een 4-byte grens te staan:

```
TYPE ST_Configuration_Mechanics_SingleAxes :        Som2Modbus     bij 8-byte uitlijning
STRUCT
    xUserMechanics  : BOOL;                         byte 0         byte 0
    xDirection      : BOOL;                         byte 1         byte 1
    lrFeedConstant  : LREAL;                        byte 4    ←    byte 8
    diGearIn        : DINT;                         byte 12        byte 16
    …                                               32 woorden     36 woorden
```

Voor de PacDrive-LMC van dit project **klopt die 4-byte uitlijning** — er staan geen dummy's
rond deze `LREAL`'s en de machine draait. Maar de regel staat hard in de code en is
**niet instelbaar per controllertype**, terwijl de uitlijning van een 64-bit type nu net
verschilt van doel tot doel. Draai je dezelfde structuur naar een M241/M251/M262, dan is dit
het eerste wat je moet nameten. (De vlag `/CODESYS` zet de uitlijning op 8 bit voor
CODESYS V2.4 — dat is het enige knopje dat er vandaag is.)

Verder berekent `CompleteStructureAddressing` een variabele `itemSize`, die een structuurlid
op 32 bit zou uitlijnen, maar die wordt **nergens gebruikt**. De regel
`if (size <= 8) size = max(size, 8); else size = max(size, 16);` verhóógt de uitlijning tot
minstens 8 of 16 bit rond een structuurgrens — ze verlaagt niets.

## Uitzoeken of er echt een fout in zit

Loop je hier vaak tegenaan, dan is het de moeite om het één keer goed te meten in plaats van
telkens een dummy bij te zetten:

1. Converteer één keer met de extra vlag **`/VALIDATE`**. Naast het exportbestand komen dan
   `<naam>_Offsets.csv` (wat de tool berekende) en `<naam>_OffsetProbe.st` (een PLC-programma
   dat de échte indeling meet).
2. Plak de probe in het ME-project en draai ze **één keer in simulatie** — geen machine nodig.
   `xSizesOk = TRUE` betekent dat de tool en de PLC het eens zijn over de structuurgroottes.
3. Klopt er iets niet, meld het dan met dat resultaat erbij. Zo'n fout hoort **in de tool**
   rechtgezet te worden zodat iedereen dezelfde berekening heeft — niet met een instelling per
   machine, want dan loopt de volgende collega tegen hetzelfde aan.

Achtergrond, en waarom een uitlijningsprofiel per machine bewust afgewezen is:
`internals-adresberekening-onderzoek.md` (zelfde map).

> ⚠️ **Laat bestaande dummy's staan.** Ze nemen echte bytes in het PLC-geheugen in, dus de
> berekening houdt er terecht rekening mee en alles blijft kloppen. Wil je ze opruimen, doe dat
> dan als een aparte stap waarbij **PLC en PC-programma samen** vervangen worden.
