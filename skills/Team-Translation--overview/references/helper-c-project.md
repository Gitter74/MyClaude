# Een C#-programma vertalen

Wij vertalen C#-teksten met **standaard .NET-resources**. De tool herschrijft de
broncode: elke zichtbare literal `"Start machine"` wordt
`<Namespace>.UIStrings.Start_machine`, en elke tekstproperty uit een
`.Designer.cs` verhuist naar een gegenereerde methode `TranslateComponent()`.
Bij runtime kiest .NET via `Thread.CurrentUICulture` de juiste satellite-assembly.

> Het contract tussen code en vertaling is **de Engelse brontekst zelf** — de
> resourcesleutel wordt uit die tekst afgeleid. Dat is het grote verschil met de
> PLC-variant [helper-plc-project.md](helper-plc-project.md), waar het contract
> een StringID is. Wijzig je hier een basistekst, dan ontstaat een nieuwe sleutel
> en is de bestaande vertaling van die zin weg.

## De vier delen

| Deel | Wat | Waar |
|---|---|---|
| **PC-tool `AUT_TranslationHelper_C`** | scant `.cs` en `.Designer.cs`, herschrijft de code, genereert `UIStrings.txt/.resx/.Designer.cs` | broncode `R:\Tools\AUT_TranslationHelper_C`, uitvoeren: `bin\Debug\AUT_Translation_C.exe` **met argument `\DEBUG`** |
| **De UIStrings-resources** | `UIStrings.resx` (basistaal, Engels) + `UIStrings.Designer.cs` + `UIStrings.zu.*` (het default-taalslot) | in het project, bv. `<project>\Resources\Languages\` |
| **`TranslateComponent()`** | per Form/UserControl; zet bij een taalwissel alle designerteksten opnieuw. Wordt **volledig door de tool geschreven** | in de `.cs` naast de designer |
| **Satellite-DLL's** | `<exe>.resources.dll` + een vlagafbeelding per taalmap naast de exe | `bin\Debug\<taalcode>\` |

Voorbeeldproject: **`R:\Projects\<Klant>\CU_Master`** (namespace
`Klant_CU_Profi`, resources in `Resources\Languages`, talen `de es fr it nl pl
ru zu`). Kopieer het patroon, niet de projectspecifieke namen.

> **Waar deze tool ophoudt.** Ze levert alléén de Engelse basisteksten
> (`UIStrings.resx` + `UIStrings.zu.resx`). De **andere talen** worden gemaakt met
> `TranslationManager`, waar de teksten handmatig regel per regel vertaald worden
> of via een Excel naar een vertaler gaan →
> [manager-language-files.md](manager-language-files.md). Hoe de drie vertaaltools (PLC, PC,
> talen) samenhangen: [SKILL.md](../SKILL.md).

## De tool starten

```
R:\Tools\AUT_TranslationHelper_C\bin\Debug\AUT_Translation_C.exe \DEBUG
```

**Het argument `\DEBUG` is niet optioneel.** Zonder dat argument is het
debugpaneel onderaan verborgen, staat de checkbox *Convert `$""` to
`string.Format()`* uit, en weigert de knop **Translate** met de melding dat je
eerst *Show text* met die optie moet draaien. In Visual Studio staat `\DEBUG`
al ingesteld als StartArguments (Debug-configuratie).

De tool werkt met de **werkmap** naast de exe:
`ProgramData.xml` (laatste projectmap + historiek), `TranslationFiles\` (de
gegenereerde UIStrings-bestanden) en `temp\` (met `ResGen.exe`, `al.exe`,
`ildasm.exe` — die moeten daar staan).

## Eenmalige opzet in een nieuw project

Volledige stappen met de exacte csproj-fragmenten en de runtime-code:
[helper-c-project-setup.md](helper-c-project-setup.md). Kort:

1. **Klassiek (non-SDK) .csproj vereist.** De tool leest de bestandenlijst uit
   `<Compile Include="…">` in de `.csproj`. Een SDK-style project (.NET 5+, geen
   expliciete Compile-items) geeft een **lege boom** en vindt niets.
2. **Map `Resources\Languages` met een (leeg) `UIStrings.resx`** met
   `Generator = PublicResXFileCodeGenerator`, zodat `UIStrings.Designer.cs`
   bestaat en als `<Compile Include>` in de csproj staat. **Zonder dat bestand
   vindt de tool de namespace en de doelmap niet** — het leidt beide af uit
   `UIStrings.Designer.cs`.
3. **`UIStrings.zu.resx` + een `UIStrings.zu.Designer.cs` die leeg blijft.**
   `zu` is onze **expliciete default-taal**: een cultuurcode die op geen enkele
   machine de systeemtaal is. Zonder zo'n slot valt .NET bij "default" terug op
   `CurrentUICulture`, en kreeg je op een Duitse of Franse Windows de teksten van
   de computertaal in plaats van ons Engels. De tool regenereert `zu` elke ronde
   als exacte kopie van de basistekst; de designer moet leeg blijven, anders staat
   de klasse `UIStrings` er twee keer in en compileert het project niet.
4. **`TranslateComponent()`** in elke Form/UserControl met vertaalbare
   designerteksten, en een interface (`IF_TranslateComponent`) + een
   `TranslateAllControls(Control)` die na een taalwissel de controlboom afloopt.
5. **Taalkeuze bij runtime**: `Thread.CurrentThread.CurrentUICulture =
   new CultureInfo(code)` en daarna `TranslateAllControls` over alle forms.
6. **Eerste keer projectmap kiezen, tool sluiten en heropenen.** De standaard
   *Designer properties to translate* (`Text`, `TextLabel`, `TextUnit`, `Title`)
   worden pas ingevuld als `Translation.xml` in de projectmap bestaat — dat
   bestand ontstaat pas bij de eerste analyse. Draai je zonder herstart door, dan
   worden er **geen designerteksten** gevonden.

## De vaste volgorde van een vertaalronde

1. **Commit of kopieer het project.** De tool herschrijft `.cs`-bestanden ter
   plaatse, zonder backup. De knop *Translate* vraagt hier ook naar.
2. **Sla het project op in Visual Studio** en laat het openstaan (voor
   dubbelklik-navigatie). De tool leest en schrijft van schijf, niet via VS.
3. **Projectmap kiezen** (`...` of de combobox met historiek). Zijn er meerdere
   `.csproj`-bestanden, dan vraagt de tool welke.
4. **Boom nakijken.** Uitvinken = dat bestand wordt niet gescand én niet
   herschreven. De selectie wordt bewaard in `<project>\Translation.xml`.
   Typisch uitgevinkt: gegenereerde communicatieklassen, third-party code.
5. **Filters nakijken** (drie panelen rechts, ook in `Translation.xml`):
   *Text filters* (exacte tekst nooit vertalen), *Line filters* (regel bevat →
   overslaan), *Designer properties* (welke properties uit de designer meegaan).
   Zie [helper-c-marks-and-filters.md](helper-c-marks-and-filters.md).
6. **`Show text`** met **`Convert $"" to string.Format()` aan.** Dit doet drie
   dingen: het zet `$"…{x}…"` om naar `string.Format("…{0}…", x)` (interpolatie
   is niet vertaalbaar — dit **wijzigt je broncode**), het leest het bestaande
   `UIStrings.resx` in zodat bestaande sleutels hergebruikt worden, en het vult
   de lijst met alle gevonden teksten.
7. **De lijst beoordelen.** Onderaan staat `<totaal>(<n> unused, <n> new)`.
   *unused* = staat in de resx maar wordt nergens meer gebruikt; *new* = nieuw
   gevonden. Dubbelklik op een regel springt naar de plaats in Visual Studio
   (eerst kiezen welke VS-instantie). Rechtsklik zet de tekst in de *Text
   filters*. Kolomkop klikken sorteert.
8. **Uitzonderingen markeren in de code** met `//TRANSMARK=` / `//NOTRANSMARK=`
   en `//TRANS` / `//NOTRANS`, of via de filterlijsten. Daarna **terug naar stap
   6** tot de lijst klopt. Optioneel `Delete unused texts` om verweesde teksten
   uit de resx te gooien.
9. **`Translate`.** De tool schrijft `TranslationFiles\UIStrings.txt`, herschrijft
   álle `.cs` onder de projectmap, genereert `UIStrings.resx` +
   `UIStrings.Designer.cs` via `ResGen.exe`, kopieert die naar de taalmap van het
   project, en maakt daarna hetzelfde voor `UIStrings.zu.*` (met een lege
   `UIStrings.zu.Designer.cs`).
10. **Compileren in Visual Studio.** Herlaad de gewijzigde bestanden. Dit is de
    enige controle dat de rewrite klopt.
11. **`git diff` bekijken** vóór je commit — zeker de plaatsen waar `$"…"` naar
    `string.Format` is omgezet.
12. **Talen bijwerken met `TranslationManager`.** Door het compileren in stap 10
    staat `zu\<assembly>.resources.dll` met de nieuwe Engelse teksten klaar; dat is
    de referentiekolom in die tool. De vertalingen zelf zet je daar handmatig
    (of via de Excel-ronde met een vertaler) →
    [manager-language-files.md](manager-language-files.md). Wijzigde ook de PLC-kant, doe die
    ronde dan eerst — zie [SKILL.md](../SKILL.md).

## Gouden regels

- **De brontekst is de sleutel.** Verander je "Start machine" in "Start the
  machine", dan krijg je een nieuwe sleutel en moet die zin opnieuw vertaald
  worden. Corrigeer Engelse teksten dus liefst vóór de eerste vertaalronde.
- **Eén tekst = één sleutel** over het hele project. Twee plaatsen met dezelfde
  zin delen de vertaling. Wil je dat niet, maak de teksten verschillend.
- **Zet nooit iets met de hand in `TranslateComponent()`.** De hele body wordt
  bij elke `Translate` weggegooid en opnieuw geschreven (op `base.TranslateComponent()`
  na, dat wordt automatisch teruggezet in een `override`).
- **Bewerk `UIStrings.Designer.cs` nooit met de hand** — die wordt gegenereerd.
- **De `.Designer.cs` blijft ongemoeid.** De Engelse tekst blijft daar staan als
  default; `TranslateComponent()` overschrijft ze bij runtime. Wijzig je een
  label in de designer, dan moet je opnieuw een ronde draaien.
- **Variabelen horen in `{0}`-plaatshouders**, nooit met `+` aan een zin geplakt:
  een vertaler moet de woordvolgorde kunnen omdraaien. Daarom de
  `$""`→`string.Format()`-omzetting.
- **Log-, diagnose- en protocolteksten vertaal je niet mee.** Zet ze achter een
  *Line filter* of `//NOTRANS`, zodat een logregel niet meebeweegt met de taal
  van de operator.
- **Bij `Translate` wordt élke `.cs` onder de projectmap herschreven** — ook
  bestanden die niet in de `.csproj` staan, ook `obj\` en `bin\`. Enkel wat in de
  boom is uitgevinkt wordt overgeslagen.

## Detailbladen

- **Projectopzet** — csproj-fragmenten, `UIStrings.zu`, `TranslateComponent`,
  `IF_TranslateComponent`/`TranslateAllControls`, de `Languages`-klasse en
  `SetLanguage` → [helper-c-project-setup.md](helper-c-project-setup.md)
- **Markers & filters** — `//TRANSMARK=`, `//NOTRANSMARK=`, `//TRANS`,
  `//NOTRANS`, `//TRANSREGION_START/END`, de drie filterlijsten en de
  ingebakken filters die je niet kan uitzetten →
  [helper-c-marks-and-filters.md](helper-c-marks-and-filters.md)
- **Bestanden & talen** — welk bestand waar staat, de txt/resx/csv/dll-keten,
  een taal toevoegen, wat de vertaler krijgt →
  [helper-c-files-and-languages.md](helper-c-files-and-languages.md)

## Naburige bladen

- **De talen zelf** (vertalen, taal toevoegen, Excel naar de vertaler) →
  [manager-language-files.md](manager-language-files.md)
- **Hoe de drie vertaaltools samenhangen** → [SKILL.md](../SKILL.md)
- **De PLC-kant** van hetzelfde verhaal → [helper-plc-project.md](helper-plc-project.md)
- **De tool zelf aanpassen** (C#) → [helper-c-internals.md](helper-c-internals.md)
