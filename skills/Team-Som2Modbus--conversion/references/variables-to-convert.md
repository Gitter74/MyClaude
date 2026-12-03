# "Variables to Convert" — de invoerlijst

Het tweede invoervak van het hoofdscherm. Elke regel beschrijft één object dat over de
Modbus-lijn moet, met het `%MW`-adres waarop de PLC het gezet heeft. De regels worden
ontleed door `AnalyseVarToConvert` in `BaseForm.cs`.

## Vorm

```
<naam> [AT %MW<adres>] : [ARRAY[<a>..<b>] OF] <type> [|optie, optie, …|]
```

```
stMachineData  AT %MW1000 : ST_MachineData
astAxis        AT %MW2000 : ARRAY[0..7] OF ST_Axis    |Group=Fast, UnitID=2|
stRecipe       AT %MW3000 : ST_Recipe                 |Read=0, Write=0|
wCounter       AT %MW4000 : WORD
// deze regel wordt overgeslagen
```

Een lege regel of een regel die met `//` begint wordt genegeerd. Een regel moet na het
opsplitsen minstens drie delen tellen, anders valt ze stil weg.

## De onderdelen

| Deel | Regels |
|---|---|
| **naam** | vrij te kiezen. Wordt de mapnaam/prefix in het VJD- of EOTE-importbestand en de propertynaam in de gegenereerde C#-klasse — dus een geldige C#-identifier gebruiken als je naar C# genereert |
| **adres** | `AT %MW<n>` is het gewone geval. Ook toegelaten: `%MB<n>` (÷2), `%MD<n>` (×2), `%ML<n>` (×4) — alles wordt intern naar **woorden** herrekend. Laat je `AT …` weg, dan blijft het basisadres 0 |
| **type** | een structuur-, alias- of enumeratienaam uit de export (of uit een geladen `.SoM2MLib`), of een basistype zoals `WORD` |
| **array** | `ARRAY[0..7] OF <type>`, meerdimensionaal `ARRAY[0..2,0..3] OF <type>` |

## De opties tussen `| |`

Hoofdletterongevoelig, `naam=waarde`. Elk trefwoord wordt **ergens in de optietekst gezocht**,
dus zowel komma's als spaties werken als scheiding, en de **sluitende `|` mag weg**. In de
praktijk ziet een regel er zo uit:

```
G_stIO_Comm AT %MW0 : ST_IO  |Write=0 Group=MB_HMI UnitId=201
```

`|* … *|` mag ook — de sterretjes worden weggeknipt (zo blijft de regel geldig als je hem uit
ST-code overneemt).

> Omdat er op deelstring gezocht wordt, landt `AutoRead=0` op de optie **`Read`** (de `Auto`-test
> ziet `Read=0` erachter en slaat over omdat er geen `=` op volgt). Oude instellingenbestanden
> met `AutoRead=0` doen dus wat je verwacht, maar schrijf nieuwe regels met `Read=0`.

| Optie | Standaard | Betekenis |
|---|---|---|
| `UnitID=<n>` | -1 | Modbus unit-id van het doel. In het raster wordt alles buiten 0..255 op 0 gezet |
| `Read=0` | 1 | de structuur wordt **niet** automatisch gelezen (`AddVariableRange(..., autoRead:false)`) |
| `Write=0` | 1 | de structuur wordt **niet** automatisch geschreven bij wijziging |
| `Auto=0` | 1 | de variabele komt **niet** in de gegenereerde C#-klasse |
| `Group=<naam>` | *Default scangroup* | scangroep voor het VJD/EOTE-importbestand |

> ⚠️ **`Auto=0` werkt enkel samen met `Read=0` en `Write=0`.** Na het inlezen van de opties
> geldt `if (AutoRead || AutoWrite) AutoUpdate = true;`. Zolang één van beide nog op 1 staat,
> wordt `Auto=0` teruggezet.

`Auto=0` beïnvloedt alleen de C#-generatie: zo'n variabele krijgt geen property, geen
constructor-initialisatie en geen `AddVariableRange`. De VJD- en EOTE-export lopen over álle
regels, ongeacht `Auto`.

## Wat de rasterweergave (`grid`) doet

Het vinkje **grid** vervangt het tekstvak door een raster met de kolommen
Variable / Type / Address / UnitID; klik je op een rij, dan verschijnt een paneel met
*Auto read*, *Auto write*, *Auto update* en *Scangroup*.

- Bij het aanvinken worden de bestaande tekstregels ontleed en in het raster gezet (30 lege
  rijen vooraf).
- Bij het uitvinken **of bij Convert** wordt het raster teruggeschreven naar tekst in de vorm
  `naam AT %MW<adres> : <type> |Read=0 Write=0 Auto=0 Group=x UnitId=n|` — enkel de opties die
  van de standaard afwijken, plus altijd `UnitId` zolang die ≥ 0 is.
- `Delete` maakt de aangeklikte rij leeg.

> ⚠️ Het raster bewaart geen array-informatie: de kolom Type toont de `TypeDescription`, en die
> wordt bij een `ARRAY[…] OF`-regel **niet ingevuld** (de ontleder zet ze enkel in de
> niet-array-tak). Zulke regels komen met een lege typekolom in het raster en verliezen hun
> type bij het terugschrijven — bewerk ze in de tekstweergave.
>
> ⚠️ **Vink het raster niet aan bij meer dan 30 regels.** Er worden exact 30 rijen aangemaakt
> en er kan er geen bij; vanaf de 31ste variabele loopt Som2Modbus vast met een
> `ArgumentOutOfRangeException`. Dat is een crash, geen melding — je verliest wat je nog niet
> bewaard had.

## Valkuilen bij het ontleden

| Valkuil | Waarom |
|---|---|
| `ARRAY [0..7]` met een spatie, of `ARRAY[0..2, 0..3]` met een spatie na de komma | de regel wordt op spaties opgesplitst en de ontleder verwacht `ARRAY[…]` als één woord, met `OF` er twee posities verder. Met een spatie erin schuift alles op en wordt het type niet gevonden |
| `ARRAY[0..cMaxAxis]` | de array-grenzen in **dit invoervak** worden gelezen door de oude `FindArrayDimensions`, en die kent hier geen constanten (haar constantenlijst blijft leeg). Gebruik letterlijke getallen. Binnenín de structuren van de export mogen constanten wél |
| `stX AT %MW100 : ST_X;` met puntkomma | mag: `;` wordt vervangen door een spatie |
| type met namespace, bv. `GVL.ST_X` | mag: de typeresolutie probeert alle combinaties van de namespaces die aan het type hangen |
