# Som2Modbus — de binnenkant

C#, **WinForms**, **.NET Framework 4.7.2**, x86 (`Prefer32Bit`). Eén project:
`R:\Tools\AUT_SOM2Modbus_V2\SoM2Modbus.sln` → `SoM2Modbus\SoM2Modbus.csproj`, root namespace
`SoM2Modbus`. Voor wat het programma doet en hoe je het bedient: de SKILL.md van
[[Team-Som2Modbus--conversion]].

## Entry point

`Program.cs` leest de commandoregel in **statische velden** (`ExpertMode`, `LoadSettings`,
`LoadExportFile`, `DefaultPath`, `Convert`, `AutoQuit`, `Codesys24`, `StopConvert`) en start
`BaseForm`. Die statics worden overal in het programma rechtstreeks gelezen — `Program.StopConvert`
is bijvoorbeeld de afbreekvlag die in elke lus getest wordt.

Een `AssemblyResolve`-handler laadt `AutLicense.dll` en `BouncyCastle.Crypto.dll` uit de
**embedded resources**; die DLL's staan niet naast het exe.

## Bestandenkaart

```
SoM2Modbus/
├── Program.cs                     entry point + commandoregel
├── Types2.txt                     de basistypes met hun bitgrootte (wordt aangemaakt als hij ontbreekt)
├── License/                       AutoLicenseExt.cs (AutLicense) + HWKey/ (hardware-dongle)
├── 0_ReleaseNotes/                ReleaseNotes.xml + ReleaseNotesLibrary.dll
└── Reworked/
    ├── Forms/BaseForm.cs          het volledige hoofdscherm en de conversieaansturing (~1700 regels)
    ├── Settings/ProgramSettings.cs  ProgramSettingsData, XML-geserialiseerd
    └── Classes/
        ├── clsConversion.cs                      de kern: componentlijsten, Types2.txt, overlaptest
        ├── clsComponents.cs                      clsComponents + Save/LoadLibrary (.SoM2MLib)
        ├── clsConversion_DecodeExportFile.cs     de .export-lezer
        ├── clsConversion_GenerateAddresses.cs    structuurgroottes en offsets
        ├── clsConversion_HMI*.cs                 VJD-CSV, VJDDataTypes-XML, EOTE-TSV
        ├── clsConversion_CSharp*.cs              C#-klassen, C#-interfaces
        ├── clsConversion_Libraries.cs            .SoM2MLib zoeken en inladen
        ├── clsConversion_AnalyseExportFile.cs    "welke POU's/FB's/acties worden echt gebruikt"
        ├── Types/                                clsStructure, clsEnumerations, clsVariables, …
        └── ConversionClasses/
            ├── ConversionFunctions.cs            typeresolutie (het hart van het datamodel)
            └── clsCreateClasses.cs               ⚠ de OUDE conversie, 2771 regels — zie hieronder
```

`clsConversion` is één klasse, opgesplitst als **partial class** over al die
`clsConversion_*.cs`-bestanden. Wie een generator zoekt, zoekt dus een `clsConversion`-methode.

> ⚠️ **`clsCreateClasses.cs` is dood gewicht.** Dat is de volledige oorspronkelijke conversie.
> De herwerkte code roept er nog exact één methode van aan: `FindArrayDimensions`, om de
> array-grenzen uit een regel van *Variables to Convert* te halen. `outputType`
> (SoM=1/SoMM=2) en `selectiveImportVjd` worden er wel op gezet maar nergens meer gelezen —
> **daarom heeft de SoM/SoMM-keuze in het scherm geen effect meer.** Vroeger stuurde ze daar
> de uitlijnbasis: SoM 64 bit, SoMM 16 bit.

## Het verloop van een conversie

`BaseForm.DoConvert` doet alles op de UI-thread, met `Application.DoEvents()` voor de
voortgangsbalk en `goto exit_CmdConvert` als foutuitgang:

| # | Stap | Waar |
|---|---|---|
| 1 | instellingen bewaren, log wissen, `conversion.Clear()` | `BaseForm` |
| 2 | *Variables to Convert* ontleden → `conversion.VariablesToConvert` | `AnalyseVarToConvert` |
| 3 | **`DecodeExportFile`** — de `.export` uitlezen naar `ProgramComponents` | `clsConversion_DecodeExportFile.cs` |
| 4 | **`GetLibraryInformation`** — per libraryreferentie het `.SoM2MLib` laden | `clsConversion_Libraries.cs` |
| 5 | programma + libraries samenvoegen in `Components`; de globale libraryparameters over de constanten leggen | `clsComponent_Extentions.Add` |
| 6 | **`GenerateAddresses`** (overgeslagen bij *Analyse*) | `clsConversion_GenerateAddresses.cs` |
| 7 | de generator van het gekozen uitvoertype | zie onder |
| 8 | `CheckVariableOverlapping` — waarschuwt als twee objecten woordadressen delen | `clsConversion.cs` |

Er zijn **drie componentlijsten**: `ProgramComponents` (uit de export), `LibraryComponents`
(uit de `.SoM2MLib`'s) en `Components` (de samenvoeging, waar alles op werkt).

De try/catch-blokken rond stap 3, 6 en 7 staan **uitgecommentarieerd** — een uitzondering
tijdens de conversie slaat door naar de gebruiker. Dat is bewust gebleven om te kunnen
debuggen; hou er rekening mee bij het testen.

## De decoder

Een `.export` van Machine Expert is XML met per object een `TypeGuid`. `GetNextLine` doet
alles in één doorgang: de XML uitpakken, de objectsoort bepalen, commentaar afsplitsen en de
kale ST-regel teruggeven.

| TypeGuid | Object |
|---|---|
| `8ac092e5-3128-4e26-9e7e-11016c6684f2` | Action |
| `f8a58466-d7f6-439f-bbb8-d4600e41d099` | Method |
| `6f9dac99-8de1-4efc-8465-68ac443b7d08` | POU |
| `ffbfa93a-b94d-45fc-a329-229860183b1d` | GVL |
| `2db5746d-d284-4425-9f7f-2663a34b0ebc` | DUT |
| `51a11660-6c0d-4598-8c08-419c5845ea1f` | libraryreferentie |
| `085afe48-c5d8-4ea5-ab0d-b35701fa6009` | projecteigenschappen (Title, Version, DefaultNamespace) |

De eigenlijke code zit in `<Single Name="Text" …>`-regels; declaratie tegenover implementatie
wordt bijgehouden met `InterfaceBusy`/`ImplementationBusy`. `TextBlobForSerialisation` kan over
meerdere regels lopen (`xBlobStarted`).

Per regel wordt daarna: commentaar afgesplitst (`//` en geneste `(* *)` met een teller
`iCommentaarGestart`), `{attribute …}`-pragma's weggeknipt, en buiten de implementatie de `;`
vervangen door een spatie. Het commentaar reist mee als tweede uitvoerparameter — daar hangen
de `@`-markers aan.

`DecodeExportFile` herkent daarna op tekstniveau `VAR_GLOBAL CONSTANT`, `TYPE … END_TYPE`
(struct, enum of alias) en koppelt op het einde acties en methodes aan hun POU via
`ParentGuid`.

## Het datamodel: alles is lui

Een type wordt **nooit** als object opgeslagen, alleen als **tekst**. De property `Type` lost
die tekst elke keer opnieuw op:

```csharp
public clsData Type { get { return ConvertionFunctions.GetData(null, Array, _type); } }
```

`GetRealType__(string)` zoekt in volgorde: basistypes uit `Types2.txt` (inclusief
`STRING(n)` en `POINTER TO …`) → aliassen (recursief) → structuren → enumeraties en hun items
→ constanten. Vindt hij niets, dan geeft hij de tekst zelf terug. Namespaces worden getest via
alle permutaties van de namespaces die aan het object hangen (`CheckName` + `clsPermutations`).

Gevolgen om rekening mee te houden:

- **`Type` opvragen is duur** en gebeurt in strakke lussen. De adresberekening draait daarom
  in een herhaallus tot alles opgelost is, in plaats van in één doorgang.
- Een statische vlag **`MarkAsUsed`** staat enkel aan tijdens `GenerateAddresses`; alleen dan
  krijgen constanten, aliassen en enumeraties hun `Used`-markering (oranje in de objectboom).
- Arrays: maximaal **5 dimensies** (`clsArrayIndices.Dimensions`).

Hoe de groottes en offsets berekend worden — inclusief de uitlijnregels die bepalen waar een
lid van een structuur terechtkomt: [internals-addressing.md](internals-addressing.md).

## De vier generatoren

| Uitvoertype | Ingang | Bijzonderheid |
|---|---|---|
| VJD / EOTE | `GenerateHMIExportFile`, `GenerateVijeoDesignerExportFileWithDataTypes` | schrijft regelsgewijs; de kolomindeling komt uit `enumVJDValues` / `enumEOTEValues` |
| C# klassen | `GenerateCScharpClasses` | bouwt de code als **tekst** in een `MemoryStream` per klasse; bij *C# library* gaat de verzameling door `CSharpCodeProvider` met een referentie naar `ControllerComm.dll` naast het exe |
| C# interfaces | `GenerateCScharpInterfaces` | zelfde structuur, maakt `ITF_*` + `<Object>.itfxml` |
| Analyse | `AnalyseExportFile` | leest de export **twee keer**: eerst om FB-instanties te vinden, dan om te zien welke instanties, functies en acties effectief aangeroepen worden |

De C#-code wordt met `sw.WriteLine($"…")` regel per regel uitgeschreven; er is geen
CodeDOM-boom. Wie daar iets wijzigt, wijzigt letterlijke tekst — let op de `{{`/`}}`-escapes
in de interpolaties.

Na het schrijven wordt de stream gelezen tot de eerste `\0`:
```csharp
var pos = txt.IndexOf('\0'); if (pos >= 0) txt = txt.Substring(0, pos);
```
Dat is het restant van een oudere aanpak met een vaste buffer van `cMaxBufferSize` (100 000)
bytes. In `clsConversion_CSharp.cs` gebruikt men intussen een groeiende `MemoryStream`, maar
in `clsConversion_CSharp _Interfaces.cs` staat de **vaste buffer** er nog. Een `MemoryStream`
op een vaste `byte[]` kan niet groeien: gaat een gegenereerde interface over 100 kB, dan volgt
een `NotSupportedException` — geen stille afkapping, maar een crash.

## Instellingen en licentie

`clsProgramSettings : ProgramSettingsData` serialiseert alle velden naar XML. Let op: het zijn
bewust **publieke velden**, geen properties — `Load` kopieert ze terug met
`GetFields()`/reflectie, dus een property zou stilzwijgend niet geladen worden.

Standaardbestand: `Som2Modbus.xml` naast het exe; daarnaast per project een eigen `.xml` via
*Save As*, met een MRU van 5 in het File-menu.

> ⚠️ **De tool schrijft op vier plaatsen naast zijn eigen exe**: `Som2Modbus.xml` (bij elke
> Convert én bij het sluiten), de map `Libraries\` (bij elke start), `Types2.txt` (als die
> ontbreekt) en hij zoekt er `SoM2Modbus.lic`. Een installatie in `C:\Program Files\…` loopt
> daardoor vast op een `UnauthorizedAccessException`. Wie naar één centrale installatie wil,
> moet een map met schrijfrecht kiezen of die vier plaatsen eerst verhuizen — zie
> [internals-code-doorlichting.md](internals-code-doorlichting.md) §1.

`AutoLicense.Check()` (in `License/AutoLicenseExt.cs`) test eerst een `SoM2Modbus.lic` naast
het exe tegen een ingebakken publieke ECDSA-sleutel (product `SOM2Modbus`, type `BaseLicense`),
en valt daarna terug op een **hardwaresleutel** (`SglW32.dll`/`SglW64.dll`). De
uitkomst stuurt de zichtbaarheid van de radioknoppen in de constructor van `BaseForm` én de
test in `Cmd_Convert_Click`: enkel VJD en EOTE mogen zonder licentie.

## Bekende gaten

De volledige doorlichting van de broncode staat in
[internals-code-doorlichting.md](internals-code-doorlichting.md) — met bestand en
regelnummer per punt.

| Gat | Gevolg |
|---|---|
| **drie verschillende arraystappen voor dezelfde array van structuren** | de code spreekt zichzelf tegen; treft een array van structuren als losse regel in *Variables to Convert* met een element dat geen rond aantal woorden is. Eerste kandidaat om echt op te lossen — zie het onderzoeksblad |
| **alles wordt naast het exe geschreven** (instellingen, `Libraries\`, `Types2.txt`, `.lic`) | een centrale installatie in een niet-schrijfbare map crasht |
| **drie afrondingen van dezelfde structuurgrootte** | `(Size+8)/16` in de gegenereerde klasse, `(Size+15)/16` in de overlaptest, `(Size+7)/8` in de validatie |
| **het rasterscherm crasht boven 30 variabelen** | er worden exact 30 rijen aangemaakt en `AllowUserToAddRows` staat af |
| één onoplosbaar type zet de **hele** overlapcontrole af | `CheckVariableOverlapping` doet `return false` bij het eerste type dat niet oplost — en `false` betekent "geen overlap" |
| typeresolutie bouwt alle namespace-permutaties | bij 5 namespaces 325 stringvergelijkingen per opzoeking; de reden dat een grote conversie traag is |
| commandoregelwaarden worden in hoofdletters gelezen | `/LOAD:`, `/PATH:` en `/EXPORTFILE:` leveren paden in hoofdletters |
| de adresberekening kan uit de pas lopen met de PLC-compiler | in projecten opgevangen met dummy-variabelen. Nog geen fout bewezen; meet met `/VALIDATE` |
| ~~`/C` blijft op een "DONE"-dialoog staan~~ | **opgelost** — bij `/C` verschijnt die dialoog niet meer, zodat de tool onbewaakt kan draaien |
| vaste buffer van 100 kB in `clsConversion_CSharp _Interfaces.cs` | een grote gegenereerde interface wordt afgekapt |
| SoM/SoMM stuurt niets meer aan | het scherm suggereert een keuze die geen effect heeft |
| `clsCreateClasses` blijft volledig meegecompileerd | 2945 regels dode code; enkel `FindArrayDimensions` leeft nog, en die kent geen constanten omdat haar constantenlijst nooit gevuld wordt |
| try/catch rond de conversiestappen uitgecommentarieerd | een uitzondering slaat door naar de gebruiker in plaats van in het log te komen |
| `Thread.Sleep(2000)` op het einde van `DoConvert` in objectweergave | de UI hangt twee seconden na elke conversie |
| foutlijst afgekapt op 100 regels (`Math.Min(100, ConversionLog.Count)`) | bij veel fouten zie je enkel het begin |
| `GetNextLine` blijft doordraaien op `if (LineNr == 117143) ;` en soortgelijke debugregels | onschuldig, maar het staat vol met achtergelaten breakpoint-haken (`if (structure.Name.Contains("…")) ;`) |
| `ReadDataTypes` test op `Types2.txt` maar het commentaar zegt `Types.txt` | `Types.txt` in de projectmap is een overblijfsel en wordt niet gelezen |

## De verschoven adressen

Het bekendste klachtenpatroon: de berekende indeling zou afwijken van wat de PLC-compiler maakt,
waardoor alles vanaf een bepaald structuurlid opschuift. In projecten wordt dat opgevangen met
dummy-variabelen in de PLC-structuur — de gebruikerskant staat in
`uitlijning-en-dummies.md` (zelfde map).

**Er is nog geen fout bewezen.** Wat wél vaststaat is één tegenspraak in de code: voor dezelfde
array van structuren berekent de tool twee verschillende stapgroottes (bit-exact genest,
afgerond op woorden als losse regel). Verder zijn er drie aannames over wat de compiler doet —
de sluitende opvulling van een structuur, de aftopping op 32 bit, en de 16-bit grens tussen
EXTENDS-niveaus — die geen van drie tegen Machine Expert getoetst zijn.

Wat vaststaat, wat een aanname is, waarom een uitlijningsprofiel per machine afgewezen is, en
hoe je het met `/VALIDATE` **meet in plaats van afleidt**:
[internals-adresberekening-onderzoek.md](internals-adresberekening-onderzoek.md).

## Recent werk (in de werkmap, nog niet gecommit)

| Onderwerp | Blad |
|---|---|
| de verschoven adressen: wat vaststaat, wat een aanname is, en hoe je het meet met `/VALIDATE` | [internals-adresberekening-onderzoek.md](internals-adresberekening-onderzoek.md) |
| het ME-script dat bouwen → exporteren → converteren tot één actie maakt | [internals-automatiseren-me-script.md](internals-automatiseren-me-script.md) |
| de volledige doorlichting van de broncode, met bestand en regelnummer per vondst | [internals-code-doorlichting.md](internals-code-doorlichting.md) |

Drie kleine toevoegingen aan de tool in **v2.3.5.0**, alle drie gedragsneutraal voor wie ze niet
gebruikt. Het ME-script eist die versie ook: onder 2.3.5.0 weigert het te starten, want een
oudere tool kent `/SAVEONEXIT` niet en zou alles wat je instelt stil laten verdwijnen.

| Vlag | |
|---|---|
| `/SAVEONEXIT` | schrijft de instellingen bij het sluiten terug naar het bestand dat `/LOAD:` aanwees; het ME-script haalt ze daar op. Zet ook `LastToolVersion` in dat bestand |
| `/VALIDATE` | schrijft `<naam>_Offsets.csv` en `<naam>_OffsetProbe.st`. Diagnostiek, verandert niets aan de conversie |
| — | bij `/C` verschijnt de "DONE"-dialoog niet meer, zodat onbewaakt draaien werkt |

> **De adresberekening zelf is onaangeroerd.** Er is een uitlijningsprofiel in een tekstbestand
> gebouwd en weer verwijderd: een tool die een team deelt mag niet per machine anders rekenen —
> een fout in de berekening hoort in de tool, uniform en versiegebonden. De redenering staat in
> het onderzoeksblad. Nagemeten: de VJD-uitvoer is byte-identiek aan die van v2.3.2.

Bouwen zonder de interactieve prebuild-stap:

```
MSBuild SoM2Modbus\SoM2Modbus.csproj /p:Configuration=Release /p:Platform=x86 ^
        /p:PreBuildEvent= /p:PostBuildEvent=
```

> ⚠️ De **solution**configuratie "Any CPU" bouwt het project niet (het is x86) — `MSBuild
> SoM2Modbus.sln` meldt dan doodleuk "Build succeeded" zonder iets te doen. Bouw het `.csproj`
> met `/p:Platform=x86`. En de prebuild-stap start `SetReleaseNotes.exe`, dat op een dialoog
> blijft wachten; vandaar `/p:PreBuildEvent=`.

## Bouwen en uitbrengen

Gewone build van de solution (x86, Release). De releasenotes staan in
`0_ReleaseNotes\ReleaseNotes.xml` en worden getoond via *Help → Release notes*
(`ReleaseNotesLibrary.dll`); voeg bij een nieuwe versie daar een `ReleaseNotesItem` toe. De
helpfile is `SoM2Modbus.chm` naast het exe (bron: `SoM2ModbusHelp.hnd`, HelpNDoc).
