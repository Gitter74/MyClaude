# Sturen wat er vertaald wordt: markers en filters

Er zijn **vier** mechanismen om een tekst buiten (of net binnen) de vertaling te
houden. Ze werken allemaal per **regel**, niet per expressie.

Volgorde waarin de tool ze toepast bij het scannen van een regel:

1. TRANS-markers (`//TRANSMARK=` / `//NOTRANSMARK=`, eventueel per region)
2. Line filters (regel bevat …)
3. Ingebakken tekst- en contextfilters
4. Text filters (exacte tekst)

## 1. TRANS-markers in de code

Bovenaan een bestand kies je één van twee modi. Zet de regel **direct boven de
`namespace`-regel** — de markers worden pas toegepast nadat de tool een regel met
`namespace ` heeft gezien.

### Blacklist (standaard, meest gebruikt)

```csharp
//NOTRANSMARK=//NOTRANS
namespace Klant_CU_Profi._1_Classes
{
    ...
    newName = string.Format(UIStrings.Shape__0_, index); //NOTRANS   ← deze regel wordt overgeslagen
}
```

Alles wordt vertaald **behalve** regels die `//NOTRANS` bevatten.

### Whitelist (voor bestanden met veel technische strings)

```csharp
//TRANSMARK=//TRANS
namespace Klant_CU_Profi._1_Classes
{
    ...
    sError = UIStrings.Missing__app_file; //TRANS   ← alleen zulke regels worden bekeken
}
```

Alleen regels die `//TRANS` bevatten worden gescand.

### Zonder marker

Bevat het bestand geen `//TRANSMARK=` of `//NOTRANSMARK=`, dan wordt **alles na de
`namespace`-regel vertaald** (intern zet de tool een dummy-nomarker
`_-_-_-_-_-` die nooit voorkomt).

### Regions

```csharp
//TRANSREGION_START
//TRANSMARK=//TRANS
   ... hier geldt de whitelist ...
//TRANSREGION_END
```

Binnen `//TRANSREGION_START … //TRANSREGION_END` geldt een eigen marker die de
hoofdmarker van het bestand overschrijft. Wordt in CU_Master niet gebruikt.

### Waarschuwingen van de tool

- *"Both transmark types found in file X"* — je gebruikt `//TRANS` én `//NOTRANS`
  in hetzelfde bestand. Kies er één.
- *"'TRANS' mark but no Transmark Definition found in file X"* — je zette
  `//TRANS` op een regel maar vergat de declaratie bovenaan. De tool springt naar
  het bestand in Visual Studio **en zet `//TRANSMARK=//TRANS` op je klembord**.
- Idem voor `//NOTRANS` → `//NOTRANSMARK=//NOTRANS` op het klembord.

Onderaan het hoofdscherm staan vier klikbare labels die precies deze vier teksten
naar het klembord kopiëren.

⚠ De detectie van een *losse* marker vraagt `//TRANS ` of `//NOTRANS ` **met een
spatie erachter**. Een regel die exact op `//TRANS` eindigt zet de waarschuwing
niet aan (het overslaan zelf werkt wel). Zet er dus altijd iets achter of gebruik
de kopieerlabels (die bevatten voorloopspaties).

## 2. De drie filterlijsten (rechterkolom, opgeslagen in `Translation.xml`)

`Translation.xml` staat **in de projectmap** en reist dus mee met het project.

### Text filters to ignore (exact match)

Exacte, hoofdletterongevoelige match op de gevonden tekst (zonder de
aanhalingstekens). Voorbeeld uit CU_Master:

```xml
<Filters>
  <string>dY =</string>
  <string>{0}mm</string>
  <string>ms</string>
  <string>kg</string>
  <string>g/cm³</string>
  <string>XY</string>
</Filters>
```

Sneltoets: **rechtsklik op een regel in de tekstlijst** voegt die tekst hier toe.

### Line filters to ignore (containing)

Bevat de **codelijn** een van deze fragmenten, dan wordt de hele regel
overgeslagen — zowel bij het scannen als bij het herschrijven, en ook in
`.Designer.cs`. Dit is het krachtigste filter.

```xml
<LineFilters>
  <string>Program.Log.Add</string>
  <string>.Name</string>
  <string>.HeaderText</string>
  <string>Program.ChangePage</string>
  <string>.Image</string>
  <string>.BackgroundImage</string>
</LineFilters>
```

Truc uit de historiek: geef een designerlabel de tekst `"Titel(NOTRANS)"` en zet
`(NOTRANS)` als line filter — dan blijft dat ene label onvertaald.

### Designer properties to translate

Welke properties uit `InitializeComponent()` als tekst tellen. Standaard:

```xml
<DesignerPropertiesToTranslate>
  <string>Text</string>
  <string>TextLabel</string>
  <string>TextUnit</string>
  <string>Title</string>
</DesignerPropertiesToTranslate>
```

De tool zoekt per property met de regex
`(?:\A\s*)(this|)\.(.*)\.<prop>(\s*=)(?:\s)(.*)` — dus alleen op regels van de
vorm `this.<control>.<prop> = "…";`. Toewijzingen met `null;` worden overgeslagen.
Heb je eigen controls met een andere tekstproperty, voeg ze hier toe.

⚠ **Bootstrap:** deze standaardlijst wordt alleen ingevuld als `Translation.xml`
al bestaat én de lijst leeg is. Bij een gloednieuw project betekent dat:
projectmap kiezen → tool sluiten → tool opnieuw starten. Anders staat de lijst
leeg en vindt de tool géén designerteksten.

## 3. Ingebakken filters (niet configureerbaar)

Deze zitten hard in `ProjectAnalyser/Filter.cs` en zijn geschreven op ónze
projecten. Ze gelden altijd.

**Op de tekst zelf** — genegeerd als de tekst:

- leeg is;
- begint met `"\` (escape-sequence) of met `".`;
- géén twee opeenvolgende letters bevat (`[a-zA-Z]{2}`) — dus `"{0}"`, `"12"`,
  `"mm"` haalt het net wel, `"1)"` niet;
- het woord `AUTOMOTION` bevat.

**Op de context (de hele codelijn)** — genegeerd als de regel begint met `//` of
`[` (attribuut), of als de tekst direct volgt op een van deze aanroepen:

`Debug.Print` · `Program.Log.Add` · `Program.Log.Add(string.Format` ·
`Program.NewFormName =` · `ShowForm(` · `ToString(` · `Logger?.Add(` ·
`AdjustControlProperty(` · `.Name =` · `.Filter =` · `.WriteLine` · `find` ·
`replace` · `contains` · `tag ==`

Wil je hier iets aan toevoegen of weghalen voor een ander project: dat is
broncodewerk, zie [helper-c-internals.md](helper-c-internals.md).

## 4. Bestanden uitsluiten via de boom

Een bestand uitvinken in de treeview zet zijn volledige pad in
`<UnselectedDir>` van `Translation.xml`. Zo'n bestand wordt **noch gescand, noch
herschreven**. Gebruik dit voor gegenereerde code (in CU_Master: alle
`SOMM_*.cs`-communicatieklassen) en voor third-party bestanden.

Een map uitvinken vinkt alle kinderen mee uit. De selectie wordt onmiddellijk
opgeslagen.
