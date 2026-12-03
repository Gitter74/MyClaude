# Bestanden en formaten van de C#-Helper

> **Waar deze tool ophoudt.** `AUT_TranslationHelper_C` levert alleen de
> **Engelse basisteksten**: `UIStrings.resx` en `UIStrings.zu.resx`. Bij het
> bouwen van het project maakt MSBuild daar `zu\<assembly>.resources.dll` van.
> **Alle andere talen worden gemaakt met `TranslationManager`** →
> [manager-language-files.md](manager-language-files.md). Vertalen zelf gebeurt handmatig,
> regel per regel, in die tool (of via de Excel-uitwisseling met een vertaler).
> Het overzicht van de hele keten: [SKILL.md](../SKILL.md).

## Waar staat wat

### Bij de tool (`R:\Tools\AUT_TranslationHelper_C\bin\Debug\`)

| Pad | Inhoud |
|---|---|
| `AUT_Translation_C.exe` | de tool; starten met argument `\DEBUG` |
| `ProgramData.xml` | laatst gekozen projectmap + historiek (max 15) |
| `TranslationFiles\` | werkmap: `UIStrings.txt`, `.resx`, `.Designer.cs`, `UIStrings.zu.*` |
| `temp\` | scratch + **`ResGen.exe`, `al.exe`, `ildasm.exe`** (moeten daar staan) |

### Bij het project

| Pad | Inhoud |
|---|---|
| `<project>\Translation.xml` | boomselectie + de drie filterlijsten; hoort in git |
| `<project>\Resources\Languages\UIStrings.resx` | basistaal (Engels), embedded resource |
| `… \UIStrings.Designer.cs` | gegenereerde klasse `UIStrings` |
| `… \UIStrings.zu.resx` + lege `UIStrings.zu.Designer.cs` | het **default-taalslot**: kopie van de Engelse basistekst onder een cultuurcode die nooit de systeemtaal is, zodat "default" niet de computertaal wordt |
| `bin\<config>\<taalcode>\<assembly>.resources.dll` | de vertaalde satellite per taal — **gemaakt door TranslationManager**, niet door deze tool |
| `bin\<config>\<taalcode>\<code>.png` | vlag; **zonder afbeelding verschijnt de taal niet in de UI** |

De taalmappen staan **direct naast de exe** — `GetAvailableLanguages` scant
`Directory.GetCurrentDirectory()`, dus `bin\Debug\de\`, `bin\Debug\fr\`, …
Dat is meteen ook de `Languages`-root die je in TranslationManager openzet. De definitie
van de `Languages`-map en van `zu` staat in [SKILL.md](../SKILL.md).

⚠ In CU_Master staat er daarnaast nog een map `bin\Debug\languages\` met een
tweede, verouderde kopie van diezelfde taalmappen. Dat is een **restant van een
oude test** en hoort niet bij de werkwijze: het programma leest ze niet en ze
lopen intussen uiteen (`nl` ontbreekt er, `languages\zu\` mist de `zu.png`).
Bewerk die kopie niet, en let op dat je ze niet per ongeluk in TranslationManager
openzet. Ze mag weg.

## De formaten

### `UIStrings.txt` — het interne uitwisselingsformaat

Eén regel per tekst, `sleutel=tekst`:

```
Machine_number=Machine number
Bar_too_short_to_execute___0___1__=Bar too short to execute {0} ({1})
```

Dit is het formaat dat `ResGen.exe` leest. Regels zonder `=` worden genegeerd;
alles ná de eerste `=` is tekst (dus een `=` in de tekst is geen probleem).

### Hoe een sleutel uit een tekst ontstaat

```
"Set clamp width to {0}{1}"  →  Set_clamp_width_to__0__1_
```

Regels (in volgorde):

1. Elk teken dat geen `a-z A-Z 0-9` is wordt `_`.
2. Afgekapt op **50 tekens**.
3. Begint het resultaat met een cijfer, dan komt er een `_` voor.
4. Alles naar lowercase, eerste letter uppercase → `Set_clamp_width_to__0__1_`.
5. Bestaat die sleutel al voor een **andere** tekst, dan komt er een volgnummer
   achter: `…positio1`, `…positio2`.

Gevolgen die je moet kennen:

- **Lange teksten die pas na 50 tekens verschillen, krijgen dezelfde stam** en
  worden onderscheiden door een cijfer. Verandert er later één van, dan kunnen de
  nummers verschuiven en verwijst een oude vertaling naar de verkeerde zin. Het
  bestaande `UIStrings.resx` inlezen (gebeurt automatisch bij `Show text`)
  beschermt hiertegen zolang de teksten zelf niet wijzigen.
- Sleutels van teksten die **al in de resx stonden** worden nooit hernoemd
  (`FromResX`-vlag). Nieuwe teksten krijgen een verse sleutel.
- Niet-ASCII tekens (ä, é, ³) worden `_`. De tekst zelf blijft correct.

### `UIStrings.csv` — legacy uitwisselformaat

```
sleutel;originele tekst;te vertalen tekst;
```

De derde kolom was ooit de kolom die de vertaler invulde. Bij het terug inlezen
gebruikt `CSV_TO_DLL` **kolom 0 en kolom 2**, verwacht exact **4 velden** per
regel (dus een sluitende `;`) en slaat de eerste regel over als kopregel — terwijl
`RESX_TO_CSV` er geen kopregel bij schrijft, zodat de eerste tekst verloren gaat.

⚠ Dit formaat is **vervangen door de Excel-uitwisseling van TranslationManager**.
Gebruik het hoogstens nog om snel de inhoud van een resx te bekijken. De separator
is bovendien `;`, dus teksten met een puntkomma breken het formaat.

## Hoe een taal er nu bij komt — niet met deze tool

De satellite-DLL's van de échte talen (`de`, `fr`, `nl`, …) worden gemaakt met
**`TranslationManager`**. De rolverdeling:

1. **`AUT_TranslationHelper_C`** (deze tool) → `UIStrings.resx` +
   `UIStrings.zu.resx` met de Engelse basisteksten.
2. **Project compileren in Visual Studio** → MSBuild maakt
   `zu\<assembly>.resources.dll`. Dat is de **referentietaal** die de Manager
   toont als de blauwe, alleen-lezen `zu`-kolom.
3. **`TranslationManager`** → alle andere talen: teksten worden **handmatig,
   regel per regel** vertaald in het raster, of via een Excel-export naar een
   vertaler en terug. De Manager schrijft per bundle een geldige
   `<assembly>.resources.dll` per taal weg.

Volledige werkwijze, de kleurcodes (rood = nog niet vertaald, oranje =
ontbrekende sleutel), het toevoegen van een taal en de Excel-uitwisseling:
[manager-language-files.md](manager-language-files.md).

Twee dingen die je vanuit déze tool moet onthouden:

- **Nieuwe teksten ontstaan altijd hier, nooit in de Manager.** Draai eerst een
  `Translate`-ronde en compileer, anders ziet de vertaler de nieuwe zinnen niet.
- **Herformuleer geen Engelse teksten zonder reden.** De sleutel verandert mee en
  de bestaande vertalingen in alle taalmappen worden wees.

### Het conversiemenu (combobox rechtsonder) — grotendeels legacy

Dit menu dateert van vóór de TranslationManager. Alleen de eerste drie zijn nog
zinvol (bv. om snel te zien wat er in een resx zit):

| Keuze | Doet | Status |
|---|---|---|
| `RESX_TO_CSV` | `UIStrings.resx` → `UIStrings.csv` | werkt |
| `RESX_TO_TXT` | `UIStrings.resx` → `UIStrings.txt` | werkt |
| `TXT_TO_RESX` | `UIStrings.txt` → `.resx` **én** `.Designer.cs` (via `temp\ResGen.exe`) | werkt — dit gebruikt `Translate` zelf |
| `CSV_TO_DLL` | vertaalde `.csv`/`.txt` → satellite-DLL | ⚠ **stuk en overbodig** — gebruik TranslationManager |
| `DLL_TO_CSV` | satellite terug uitpakken naar `.csv` | ⚠ vindt zijn exe's niet — gebruik TranslationManager |

Waarom die twee stuk zijn (cultuur hard op `ro`, `.resx` ingebed in plaats van
`.resources`, resourcenaam zonder `Languages`, `ResGen.exe`/`al.exe` op de
verkeerde plaats gezocht): [helper-c-internals.md](helper-c-internals.md) →
known-issues 2, 3, 3b, 3c. Repareren heeft weinig zin nu de Manager dat werk doet;
weghalen is waarschijnlijk netter dan laten staan.

## Testtalen genereren

De verborgen knop *Generate testlanguage files* (debugmodus, en bovendien
`Visible = false` gezet) maakt `UIStrings.nl/de/fr` waarin elke tekst voorafgegaan
wordt door de taalcode (`nlStart machine`). Handig om te zien welke schermteksten
nog niet door de vertaalketen lopen. Wil je dat gebruiken, zet de knop zichtbaar
in `MainForm.Designer.cs`.

## Vertaling ongedaan maken

Knop **Undo translation** vervangt `<Namespace>.UIStrings.<sleutel>` in alle
`.cs` terug door de letterlijke tekst, en maakt alle `TranslateComponent()`-bodies
leeg.

⚠ Werkt alleen op basis van `temp\UIStrings.resx`, dus **enkel meteen na een
`Show text` in dezelfde sessie**. Zonder dat bestand doet de knop niets. En de
`$""`→`string.Format()`-omzetting wordt níét teruggedraaid.
