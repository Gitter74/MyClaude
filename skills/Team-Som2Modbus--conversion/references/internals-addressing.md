# Adresberekening — groottes, offsets en uitlijning

Alles in `clsConversion_GenerateAddresses.cs`. Intern wordt **alles in bits** gerekend; pas bij
het wegschrijven wordt er naar woorden of bytes omgezet.

## De volgorde

```
GenerateAddresses()
├── MarkUsedStructures()          welke structuren komen voor in "Variables to Convert"?
│   └── SetStructActive()         recursief: ook de EXTENDS-ouder en elk genest lid
├── ResetSize()                   alle groottes op 0 (nodig: libraries kunnen variabele lengtes hebben,
│                                 bv. STRING(GPL.StringLength), die per project verschillen)
└── herhaallus tot alles opgelost is
    └── per structuur waarvan alle leden een grootte hebben:
        CompleteStructureAddressing()
```

Waarom een **herhaallus**: de grootte van een structuur hangt af van de grootte van haar
leden, die zelf structuren kunnen zijn. Er wordt niet topologisch gesorteerd — er wordt
gewoon opnieuw over de lijst gelopen tot niets meer verandert. Loopt er iets fout
(`returnvalue == false`), dan stopt de lus.

Een lid waarvan het type een structuur **zonder inhoud** is (`hasItems` is false) wordt uit de
structuur verwijderd, anders zou de lus nooit convergeren.

## Groottes

`GetTypeSize` geeft de grootte in bits:

| Type | Grootte |
|---|---|
| basistype | uit `Types2.txt` (`BOOL` 8, `BYTE` 8, `WORD` 16, `DWORD` 32, `REAL` 32, `LREAL` 64, `BIT` 1, `STRING` 8/teken, `WSTRING` 16/teken, `POINTER`/`REFERENCE` 32) |
| enumeratie | de grootte van haar basistype |
| structuur | haar berekende `Size` |
| iets anders | `-1` → `-->unknown variable …` in het log |

Voor een `STRING`/`WSTRING` wordt de grootte vermenigvuldigd met **lengte + 1** (het
afsluitende teken). De lengte komt uit `STRING(n)` of `STRING[n]`, of anders uit de
`DefaultLength` van `Types2.txt` (80).

Voor een array wordt vermenigvuldigd met het aantal elementen van elke dimensie.

`Types2.txt` staat naast het exe en wordt aangemaakt als hij ontbreekt. Het formaat is
`naam;grootte[;standaardlengte[;koppelwoord]]` — het koppelwoord is `TO` voor `POINTER` en
`REFERENCE`, waardoor `POINTER TO ST_X` herkend wordt.

## Uitlijning — `AdjustAddressOffset`

De regel die bepaalt waar een lid in een structuur terechtkomt, en de plaats waar de
gegenereerde adressen het snelst mislopen als de PLC-compiler iets anders doet:

```
maxItemSize = min(MaxItemSize van het object, 32)
    ├── is dat 0 → min(eigen grootte, 32)
    └── met /CODESYS (CODESYS V2.4) → altijd 8
size = min(eigen grootte, maxItemSize)
grenst het lid aan een structuur (ervoor of erna)?
    → size = max(size, maxItemSize van het vorige lid), en dan opgetrokken tot 8 of 16
size = max(size, minOffset)                 minOffset = 16 op de grens tussen een structuur
                                            en de structuur waarvan ze erft (EXTENDS)
offset wordt opgehoogd tot het een veelvoud van size is
```

Samengevat: **elk lid wordt uitgelijnd op zijn eigen grootte, met een plafond van 32 bit**;
een structuurlid duwt zichzelf en zijn buur naar minstens 8 of 16 bit; en tussen de leden van
een basisstructuur en die van de afgeleide structuur zit altijd een grens op 16 bit.

`MaxItemSize` van een structuur is de grootste itemgrootte die erin voorkomt (recursief door
geneste structuren heen), en is wat de structuur als geheel laat uitlijnen.

## `CompleteStructureAddressing`

1. Alle leden verzamelen met `AddStructureItems`, **eerst de ouders** (recursief door de
   `EXTENDS`-keten) en dan de eigen leden. Elk lid krijgt een `ID` = het overervingsniveau; een
   wisselend `ID` geeft `minOffset = 16` in de uitlijning.
2. `MaxItemSize` van de structuur bepalen.
3. Per lid: de offset uitlijnen, `AddressOffset` (in bits) toekennen, de grootte optellen.
   Voor een array wordt ook `Array.AddressOffset` gezet — de stap tussen twee elementen — en
   springt de offset `(aantal − 1) × stap` verder.
4. `structure.Size` = de eindoffset, `info.AddressingDone = true`.

## Van bits naar de uitvoer

| Uitvoer | Omzetting |
|---|---|
| VJD/EOTE-adres | `adres = (basisadres_in_woorden × 16 + AddressOffset) / 16`, de rest is de bitpositie |
| VJD `BOOL` | `%MW<n>:X0` of `:X8` — alleen byte-uitlijning, want `BOOL` is 8 bit |
| VJD `BIT` | `%MW<n>:X<rest>` — de echte bitpositie (gebruikt door `@TOBITS`) |
| C# `Size` van een structuur | `(Size + 8) / 16` woorden |
| C# `BaseAddress.Clone(w, b)` | `w = AddressOffset / 16` woorden, `b = AddressOffset % 16` bits |

## Overlaptest

`CheckVariableOverlapping` draait na de generatie over alle paren uit *Variables to Convert*
en vergelijkt `[BaseAddress, BaseAddress + (Size+15)/16 − 1]`. Overlap wordt **gemeld, niet
geblokkeerd** — het bestand is dan al geschreven.
