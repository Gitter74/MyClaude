# Frames, rijframes, VAR_IN_OUT-bindingen en GUID-remap

Praktijkkennis uit het bouwen van `VIS_DetectionBuffer_2` (een 20-rijen lijst met een herbruikbaar rij-frame, één kolom per substructuurveld) toen `OpenView` in de sessie niet werkte en alles via `GetVisualisationContent`/`SetVisualisationContent`/`RunScript` moest. Vult de detailverwijzing die [[Team-Codesys--mcp]] → [references/objects-and-visualisations.md](../../Team-Codesys--mcp/references/objects-and-visualisations.md) al noemde maar nog niet had.

Terug naar het hoofdblad: [SKILL.md](../SKILL.md). Voor de volledige property-id-tabel (kleuren, lettertypes, beweging, knoppen): [element-format.md](element-format.md); voor het import-ritueel in het kort: [werkwijze.md](werkwijze.md).

Later aangevuld vanuit een tweede, onafhankelijk geval: `Visu_Afduwers` in een klantproject — elf rijen × negentien kolommen met knoppen, lampen en invoervelden, plus een navigatieknop op vier bestaande schermen. Dat scherm is eerst **fout** gebouwd (286 losse gekloonde elementen) en daarna herbouwd met **twee rijframes van elk elf plaatsingen**: 330 elementen werden er 65. Daar kwamen de uniciteit van `VisualElementIdentifier`, de input-actions, de kleurbindingen, de kanarie-test op `Compile`, en het binden van een **functieblokinstantie** vandaan. Alles wat hieronder als "bevestigd" staat, is in minstens twee projecten gezien.

> **De regel die eruit volgt: meer dan een handvol identieke rijen bouw je nooit als losse elementen.** Eén frame + N plaatsingen scheelt niet alleen bestandsgrootte — een kolom bijzetten of een breedte wijzigen doe je dan op één plaats in plaats van elf.

## Grondregels

- **Parse met `xml.etree.ElementTree`, nooit met regex/string-slicing voor structuur.** Het formaat hergebruikt dezelfde wrapper-tags (`Single`, `Type="{f86c2928-...}"`) op elke nesting-diepte — een `str.find('</Array>')` na een self-closing tag matcht al snel de verkeerde sluit-tag verderop in het bestand. Regex is wél veilig voor een **gerichte, welbepaalde** substring-vervanging binnen één reeds geïsoleerd element (zie hieronder).
- **Klein bouw je nooit vanaf nul — je kloont een bestaand, écht werkend element.** De property-ID's zijn ongedocumenteerde hashes; zonder een werkend voorbeeld ernaast reverse-engineer je blind. Zoek een vergelijkbaar element elders in het project (`GetVisualisationContent` op een bestaande visu), isoleer het via ElementTree, en pas alleen gericht aan wat moet veranderen.
- **`Compile` valideert visu-inhoud maar half — maar de expressies WEL.** Met een kanarie bewezen: een element met `TextVariable = 'DezeVariabeleBestaatNiet123'` gaf meteen twee fouten (*"Cannot convert type 'Unknown type: ADR(...)'"*). Een schone compile betekent dus echt dat elke `TextVariable`, elke toggle- en elke kleurvariabele oplost. Hij ziet ook de uniciteit van de element-namen (`GenElemInst_<n>`, zie hieronder) — dat gaf 275 foutmeldingen.

  Wat hij NIET ziet: een `VAR_IN_OUT`-interfacevariabele die erbij komt, en een frame-plaatsing die naar een niet-bestaand element wijst. Voor de lay-out en voor de frame-*binding* blijft de IDE de enige controle.

  **Gebruik die kanarie.** Zet bij een nieuwe constructie één element met een onbestaande variabele in je set, compileer, en kijk of er een fout komt. Komt hij, dan is een schone compile van de rest bewijs. Komt hij niet, dan zegt een schone compile niets en moet je het scherm laten openen.

  Wil je toch de volledige meldingenlijst: `Compile` met `filter='warnings'` (de deserialisatiefout die dat vroeger gaf, is opgelost in MCP 1.1.0.1; elke melding heeft nu `Source` en `Position`). Een lange build: `StartBuildJob(kind='compile')` + `GetBuildJob`. Of via `RunScript` kan je `projects.primary.active_application.generate_code()` draaien en daarna `system.get_message_objects()` uitlezen — die geeft warnings én errors.

## Waar de dingen staan in het bestand

Twee ankers die je telkens nodig hebt, en die je anders zelf moet gaan zoeken in twee miljoen
tekens:

```python
# de elementenlijst: één per scherm, alle elementen zijn hier directe kinderen van
vel = [e for e in root.iter()
       if e.tag == 'List' and e.get('Name') == 'VisualElementList'][0]

# de naam van het object zelf (komt exact één keer voor)
'<Single Name="Name" Type="string">Visu_Main</Single>'
```

Let op: er zitten ook `Array Name="Elements"`-knopen in het bestand, maar die zijn leeg en
misleidend — `VisualElementList` is de echte lijst.

Daarnaast staat het **canvasformaat** onder `Single Name="VisuSizeManager"` als een woordenboek
met drie `Width`/`Height`-paren (ingang 0 = de maat, ingang 1 en 2 = die maat + 1). Er is in
deze ME-versie **geen** `SizeX`/`SizeY` onder een `Properties`-sleutel. Bij een frame is dit
de maat waarvan een plaatsing schaalt — zie "De maat van een frame". Kijk daar eerst als je iets moet bijplaatsen: bij ons was het
scherm 1912 × 1196 en al vol tot de navbalk, waardoor een tabel erbij niet paste en het een
eigen scherm moest worden.

Een heel scherm hergebruiken als skelet gaat het makkelijkst door een bestaand scherm te
exporteren, de kinderen van `VisualElementList` te verwijderen en er je eigen elementen in te
hangen. Je erft dan de paginagrootte, het kleurschema en alle schema-boilerplate gratis.

## De property-ID-kaart (bevestigd via meerdere onafhankelijke, werkende voorbeelden)

Elke property in een element staat als een `(Id, Value)`-paar:
```xml
<Single Type="{c694e3a2-5c0b-4177-ab35-cb06bd5a6a02}" Method="IArchivable">
  <Single Name="Id" Type="long">1649127785</Single>
  <Single Name="Value" Type="int">45</Single>
</Single>
```
Bevestigde Id's (geometrisch geverifieerd door meerdere echte elementen met verschillende posities te vergelijken):

| Id | Betekenis | Opmerking |
|---|---|---|
| `1649127785` | Left (X) | |
| `357335551` | Top (Y) | |
| `2422045748` | Width | |
| `2134141914` | Height | |
| `550940142` | **CenterX** | = `round(Left + Width/2)`. **Niet** de native afmeting van een doel-visu — die aanname was fout en gaf een frame dat ver buiten zijn eigen rechthoek uitwaaierde. Moet je **altijd** herberekenen als je Left/Width wijzigt. |
| `1473355128` | **CenterY** | = `round(Top + Height/2)`. Idem. |
| `2340015797` | Horizontale uitlijning | `HCENTER` / `LEFT` / `RIGHT` |
| `2565699834` | Verticale uitlijning | `VCENTER` / `TOP` / `BOTTOM` |
| `2477733581` | **TextVariable** | ST-expressie die dynamisch geëvalueerd wordt (mag een functie-aanroep zijn, bv. `FC_X(...)`, of een veldpad zoals `iq_stData.stPiece.liScrapId`) |
| `390574330` | **Text** | de statische tekst-template. Bevat het element **enkel** een statische caption → zet hier de letterlijke tekst. Is er ook een `TextVariable` gezet → **moet hier `%s` in staan**, anders wordt de bron-waarde nooit weergegeven (zie "Text vs TextVariable" hieronder). |
| `564465120` | Vorm-type | letterlijke string: `VISU_ST_RECTANGLE`, `VISU_ST_ROUNDRECT` (knoppen), `VISU_ST_CIRCLE` (lampjes). Laat ongewijzigd bij klonen tenzij je echt een andere vorm wil. |
| `3729828405` | Font (complexe waarde, lijst) | laat ongewijzigd tenzij je het lettertype echt wil wijzigen |
| `2812299069` | Vulkleur, normaal | ARGB als **niet-ondertekend decimaal getal** (bv. `4292863726`), niet als hex |
| `494569607` | Randkleur, normaal | idem |
| `493260384` | Vulkleur, **alarmtoestand** | de kleur die getoond wordt zolang de kleurvariabele hieronder TRUE is |
| `135947015` | Randkleur, alarmtoestand | idem |
| `1999528970` | **Kleurvariabele** | de BOOL die tussen normaal en alarm schakelt. Dit is wat een lampje een lampje maakt en wat een togglende knop opgelicht houdt. |
| `1186196937` | **Toggle-variabele** | de BOOL die de knop bij aantikken omzet. **Komt twee keer voor** in het element (één keer onder `ConfiguredComplexInputs`, één keer in de memberlist) — zet ze allebei, anders werkt de knop half. |
| `823443203` | Tekstlijst-id | per element een eigen nummer. **Laat dit paar weg bij het klonen** (zie hieronder). |

De kleur-id's, de kleurvariabele en de toggle-variabele zijn afgeleid door elementen met een bekend verschil naast elkaar te leggen: een lampje (cirkel, alleen een kleurvariabele) tegenover een togglende knop (roundrect, kleurvariabele én toggle-variabele) tegenover een zuiver statisch label (geen van beide).

De herkomst van die Id's (CRC32 van het IEC-memberpad), het dumpscript en de extra Id's voor beweging, hoek, onzichtbaarheid en frame-scaling staan in [element-format.md](element-format.md#waar-de-ids-vandaan-komen-crc32-van-het-iec-memberpad).

Frame-specifiek (element-type `VisuFbFrame`, `VisualElementTypeName="VisuFbFrame"`):

| Property | Betekenis |
|---|---|
| `VisualElementFrameInformation` → `Array Name="ContainedVisualizations33"` → `Single` | naam van het gekoppelde doel-scherm (zichtbaar/gebruikt voor afhankelijkheids-tracking) |
| diep genest in de meegekopieerde type-schema-boom: `Single Name="VisNodeRefs33"` (komt **twee keer** voor) | **dit is wat de IDE toont als "welk scherm is hier gekoppeld".** Bij het klonen van een frame-plaatsing sleep je onvermijdelijk de type-schema van het ORIGINELE doel mee (incl. zijn `VisNodeRefs33`, zijn interface-variabelenaam en zijn structtype-naam als losse tekstwaarden, verspreid over de schema-boom). Vergeet je die te vervangen, dan **wijst het frame in de IDE nog naar het oude doel**, ook al staat `ContainedVisualizations33` al correct. |
| `1379344399` | de expressie die aan de **enige `VAR_IN_OUT`-interfacevariabele** van het doelscherm gebonden wordt (zie hieronder — **niet universeel**, per geval leren/verifiëren). |

## Wat per element uniek moet zijn — drie velden, niet één

Dit kostte een volledige extra import+heropen-ronde. Een gekloond element draagt **drie**
identiteitsvelden mee, en ze moeten alle drie uniek zijn binnen het scherm:

| veld | type | wat het is |
|---|---|---|
| `VisualElementIdentification` | `System.Guid` | interne guid van het element |
| `VisualElementId` | `int` | volgnummer |
| **`VisualElementIdentifier`** | `string` | **de gegenereerde instantienaam, `GenElemInst_<n>`** |

Die laatste is de valstrik: hij ziet er uit als een naampje dat er niet toe doet, maar het is de
naam waaronder CODESYS het element in de gegenereerde visu-code instantieert. Vergeet je hem,
dan compileert het project met honderden meldingen van de vorm:

```
[Error] Element nr. 0 already has the name <GenElemInst_81>. The element name must be unique.
```

Het nummer in de melding is dat van het **origineel** waarvan je gekloond hebt, niet van de
kloon — vandaar dat dezelfde lage nummers eindeloos herhaald worden en de melding op het eerste
gezicht nergens op slaat.

**De tellers lopen niet gelijk.** In een met de hand gemaakt scherm had element 1
`VisualElementId`=1 met `GenElemInst_2`, en element 2 `Id`=3 met `GenElemInst_4`. Bouw je een
scherm vanaf nul, dan mag je beide vanaf 1 laten lopen; **vul je een bestaand scherm aan, leid
de nieuwe `GenElemInst_<n>` dan af van de bestaande Identifier-nummers** (en van
`LastUsedIdForIdentifier`), niet van de `VisualElementId`'s.

Zet bij elke kloon dus alle drie:

```python
set_named(e, 'VisualElementIdentification', str(uuid.uuid4()))
set_named(e, 'VisualElementId', seq)
set_named(e, 'VisualElementIdentifier', 'GenElemInst_%d' % seq)
```

En controleer het vóór de import — dat is drie regels en het scheelt een hele ronde:

```python
for veld in ('VisualElementIdentifier', 'VisualElementId', 'VisualElementIdentification'):
    v = [(g.text or '').strip() for c in vel for g in c.iter() if g.get('Name') == veld]
    assert len(set(v)) == len(v), '%s bevat dubbels' % veld
```

`VisualElementName` (het label dat de IDE in de elementenlijst toont) hoeft níét uniek te zijn,
maar houd het toch uniek en beschrijvend — het is het enige waarmee je later een element
terugvindt in een bestand van twee miljoen tekens.

> Het referentiescript hieronder zette `VisualElementIdentifier` altijd al correct
> (`make_text_element`, `make_frame_element`), maar deze tekst zei niet waaróm. Wie zijn eigen
> bouwscript schrijft op basis van de property-kaart hierboven — en niet vertrekt van het
> referentiescript — mist het daardoor. Vandaar deze sectie.

**Laat `823443203` (de tekstlijst-id) weg** bij het klonen: `drop_pair(e, 823443203)`. Elk
element krijgt normaal zijn eigen entry in de tekstlijst; twee elementen met dezelfde id delen
één vertaling. Zonder het paar valt CODESYS gewoon terug op de letterlijke `Text`, wat is wat je
wil bij gegenereerde elementen.

## Input actions — togglen, schermwissel, invoerveld

Naast de `(Id, Value)`-paren heeft een element een `Dictionary Name="VisualElementInputActions"`
met per gebeurtenis (`OnMouseDown`, `OnMouseClick`, ...) een array van acties. Drie soorten die
je in de praktijk nodig hebt:

**Togglende knop / drukknop** — geen actie in de dictionary, maar de twee paren
`1186196937` (toggle-variabele) en `1999528970` (kleurvariabele). Zet ze op dezelfde BOOL en je
hebt een knop die omzet én oplicht. Een drukknop-met-puls ziet er identiek uit; het verschil zit
in de PLC-code, die de bit zelf weer afzet.

**Schermwissel** — `OnMouseDown` → actie van `Type` `Assignment`, met de **naam van het
doelscherm** in `Assign33`:

```xml
<Single Name="AssignExpr" Type="string" />
<Null Name="Assign" />
<Single Name="Assign33" Type="string">Visu_VakkenLijn</Single>
<Single Name="Type" ...>Assignment</Single>
```

> **De knop die naar zijn EIGEN scherm wijst heeft geen `Assign33`.** Op `Visu_VakkenLijn` is de
> knop "Vakkenlijn" alleen een opgelicht label. Kloon je een navknop, kies dan expliciet eentje
> die wél ergens heen schakelt, anders faalt je `assert n == 1` op `Assign33` — of erger, je
> krijgt een knop die niets doet:
> ```python
> tmpl = next(c for c in kandidaten if any(g.get('Name') == 'Assign33' for g in c.iter()))
> ```

**Invoerveld (waarde bewerken)** — `OnMouseClick` → actie met `InputType` = `Edit` en
`UseTextOutputVariable` = `True`. Dat laatste betekent: bewerk de variabele die al in
`TextVariable` (`2477733581`) van dit element staat. Je hoeft `InputBoxVariable` dus niet in te
vullen; een gewoon waarde-element + deze actie is een bewerkbaar veld. `InputBoxMin`/`-Max`
begrenzen de invoer als je dat wil.

## Text vs TextVariable — de meest voorkomende fout

Een tekst-/rechthoek-element toont niets tenzij `Text` (`390574330`) het patroon bevat waarin `TextVariable` (`2477733581`) wordt ingevuld:
- **Geen `TextVariable`** (puur statische caption): zet de letterlijke tekst rechtstreeks in `Text`, laat `TextVariable` leeg.
- **Wél een `TextVariable`**: zet `Text` op **`%s`** (en niets anders — geen extra letterlijke tekst eromheen, tenzij je dat expliciet wil). Vergeet je dit, dan compileert alles foutloos en toont de IDE het frame ook correct gekoppeld — maar elk veld blijft leeg. Dit was letterlijk de bug die deze skill heeft opgeleverd.

Check dit voor **elk** element in een geklonede set (loop erover, print `Text`/`TextVariable` naast elkaar) vóór je importeert — zie het referentiescript.

## VAR_IN_OUT-interfacevariabelen op een frame-doel

Een doelscherm (het "frame") kan een eigen interface declareren, zichtbaar/bewerkbaar als platte tekst:
```
entry → Object → TextDocument → TextBlobForSerialisation (Type="string")
```
bevat letterlijk:
```
VAR_IN_OUT
	iq_stData				: ST_Data_DetectionBuffer;
END_VAR
```
- **Let op de plaats:** `TextDocument` hangt onder `Object`, **niet** rechtstreeks onder `entry`. Een export van een "kaal" scherm (zonder ooit een interfacevariabele gehad te hebben) mist dit element soms helemaal — dan moet je het zelf aanmaken (zie referentiescript, `build_visu(..., var_in_out_decl=...)`).
- Binnen het doelscherm zelf refereer je gewoon naar `iq_stData.veldnaam` in `TextVariable`-expressies (net als een gewone POU-parameter).
- **Op de plek van gebruik** (waar het frame geplaatst wordt) bind je de hele struct in één keer via property `1379344399`, met een expressie van het juiste structtype, bv.:
  `GVL_EQ_MultiPicker.fbEQ_MultiPicker.fbDetectionBuffer.q_apstProductDataViewList[3]^`
  (let op de `^` om de pointer te derefereren — `VAR_IN_OUT` wil een echte lvalue, geen pointer).
- **Id `1379344399` is NIET universeel bevestigd als vaste constante.** Twee onafhankelijke, structureel identieke voorbeelden in dit project (`VIS_ModuleSelectionButton` met `iq_stModuleSelectionData`, en `FR_SingleMessage` met `iq_stMessage`) gebruikten elk een ANDER Id (`1379344399` resp. `1799116603`) voor exact hetzelfde concept ("de enige VAR_IN_OUT-binding"). Waarom ze verschillen is niet achterhaald (geen simpele stringhash van de variabelenaam gaf een match — CRC32/Adler32/FNV/DJB2/klassieke .NET-stringhash zijn geprobeerd, geen enkele kwam overeen). In de praktijk werkte hergebruik van `1379344399` voor een derde, nieuw genoemde variabele (`iq_stData`) — maar **verifieer dit per geval** (in de IDE, of door een écht werkend voorbeeld met dezelfde structuur te zoeken) in plaats van blind te vertrouwen.

## Een rijframe: bind het FUNCTIEBLOK, niet een struct

De sterkste vorm in de praktijk, en meteen het antwoord op "wat geef ik zo'n rij mee". Bij elf
identieke rijen die elk bij één instantie van hetzelfde functieblok horen, bind je gewoon die
instantie:

```
interface van het frame:      VAR_IN_OUT  fbAfduwer : FB_Afduwer;  END_VAR
binding per plaatsing:        PRG_Sequence.fbAfduwer[1] ... [11]
```

Binnen het frame heb je daarmee rechtstreeks alle `VAR_INPUT`, `VAR_OUTPUT` **en lokale
variabelen** van dat blok: `fbAfduwer.i_sNaam`, `fbAfduwer.q_sStatus`, `fbAfduwer.diTeGaan`.
Dat laatste is met een compile bevestigd — een lokale `VAR` van een FB-instantie is geldig in
een visu-expressie.

Wat níét op het functieblok staat, indexeer je met een veld van dat blok zelf:

```
G_stMachine.axStartAfduwer[fbAfduwer.i_uiNrAfduwer]
PRG_Sequence.astAfduwer[fbAfduwer.i_uiNrAfduwer].q_udiAantalAfgeduwd
```

Ook dat is met een compile bevestigd: **een member-expressie mag als array-index in een
visu-expressie**. Daarmee heb je geen tweede interfacevariabele nodig — en dus ook geen tweede
onbekend property-Id.

> **Maak géén weergavestruct die je elke cyclus kopieert** wanneer de rij toggles of
> invoervelden bevat. Die schrijven; bij een kopie gaat de klik verloren of vecht hij met de
> PLC die diezelfde bit zet. Met een index schrijft het scherm rechtstreeks naar de echte
> variabele.

De `VAR_IN_OUT`-leden van het gebonden functieblok (`fbAfduwer.iq_stXxx`) heb ik bewust niet
gebruikt en dus ook niet beproefd — neem de omweg via de globale array.

## De maat van een frame: zet de scaling op FIXED

**Dit is de fout die een frame-scherm onherkenbaar maakt.** Een frame heeft een **eigen
canvasmaat**, los van zijn inhoud, opgeslagen in `VisuSizeManager`. Property
`3549563837` op de plaatsing bepaalt wat daarmee gebeurt:

| waarde | gedrag |
|---|---|
| `ANISOTROPIC` | schaalt de **canvas** van het frame naar de plaatsingsrechthoek (de stand die je krijgt als je een frame met de hand plaatst) |
| `ISOTROPIC` | idem, maar met behoud van de verhouding |
| **`FIXED`** | **geen schaling** — de inhoud wordt op ware grootte getekend en de canvasmaat doet er niet meer toe |

**Zet hem op `FIXED`.** Dan hoef je de canvasmaat van het frame nooit in sync te houden
met wat je erin zet, en verandert er niets aan de rijen wanneer iemand later een
plaatsing versleept of een kolom bijzet.

Wat er misgaat met de standaardwaarde: een frame dat met de hand is aangemaakt krijgt de
canvasmaat van de paar testelementjes die erop staan. Vul je het daarna programmatisch
met een volle rij, dan **groeit die canvas niet mee**:

```
canvas     199 x 42     van het handgemaakte frame met 2 testelementen
inhoud    1828 x 34     er programmatisch in gezet
plaatsing 1828 x 34
                        ANISOTROPIC -> schaal 1828/199 = 9,2x
                        -> de inhoud belandt rond x = 16 800, ver buiten beeld
```

`Compile` zegt daar niets over: de expressies kloppen allemaal, alleen de meetkunde niet.

> **De waarde is een gewone string** (`<Single Name="Value" Type="string">FIXED</Single>`),
> geen enum-type. Een typfout wordt dus **niet** geweigerd bij de import — hij levert stil
> een frame op dat zich raar gedraagt. De geldige leden staan in
> `LogicBuilder\Common\VisualElem.dll`: `ANISOTROPIC`, `ISOTROPIC`, `FIXED`. Controleer na
> een import of de waarde er na opslaan+heropenen nog staat.

Zet daarnaast de **canvasmaat van het frame gelijk aan de bounding box van zijn inhoud**.
Met `FIXED` is dat niet meer nodig om het beeld te laten kloppen, maar het frame opent dan
wel netjes in de editor in plaats van als een klein hoekje met alles eromheen:

```python
def zet_canvas(root, breedte, hoogte):
    # VisuSizeManager heeft drie ingangen: 0 = de maat zelf, 1 en 2 = die maat + 1.
    # Dat patroon staat zo in elk scherm van het project.
    vsm = [e for e in root.iter() if e.get('Name') == 'VisuSizeManager']
    assert len(vsm) == 1
    for entry in vsm[0].find('Dictionary2').findall('Entry'):
        k = int(entry.find('Key/Single').text.strip())
        v = entry.find('Value/Single')
        v.find('Single[@Name="Width"]').text  = str(breedte if k == 0 else breedte + 1)
        v.find('Single[@Name="Height"]').text = str(hoogte  if k == 0 else hoogte  + 1)
```

Begin de inhoud van een frame bovendien op `(0, 0)` — anders is de bounding box groter dan
je denkt.
## De frame-plaatsing: wat er per plaatsing moet wijzigen

Gemeten op Machine Expert 2.2.2 (een `VisuFbFrame` uit een met de hand gemaakte plaatsing):

| wat | waar | aantal |
|---|---|---|
| de **binding** (expressie achter de interfacevariabele) | property-Id **`636622265`** én `BasicTypeNodeValue` | samen **2** tekstvoorkomens |
| de **naam van het doelscherm** | `VisNodeRefs33` (2×) + nog één plek | **3** |
| het **type** van de interfacevariabele | `Name` en `QualifiedName` (elk 2×) | 4 — *blijft gelijk bij hetzelfde interfacetype* |
| de **naam** van de interfacevariabele | `TypeNodeName` | 2 — *idem* |

Twee waarschuwingen:

- **Id `636622265` is wéér een andere waarde** dan de `1379344399` en `1799116603` uit de
  vorige twee gevallen. Daarmee is het definitief: dit is géén constante. **Laat iemand één
  plaatsing met de hand maken en lees de Id uit die export** — dat is twee minuten werk en het
  enige betrouwbare pad.
- **Volgorde:** de `Value` van dat property-Id is één van de twee tekstvoorkomens van de
  bindexpressie. Doe je eerst `set_pair(FRAMEBIND, ...)` en daarna je
  `replace_text(oude_expressie, ..., verwacht=2)`, dan klopt de telling niet meer. Vervang
  eerst de tekst, dan pas het paar.
- `ContainedVisualizations33` was in deze versie **leeg**; de doelnaam zit alleen in
  `VisNodeRefs33` en die ene derde plek. Tel dus, ga niet uit van de veldnamen alleen.

## GUID-classificatie & remap (nodig zodra je een NIEUW object van een gekloond origineel maakt)

Elke GUID-waarde in het bestand valt in een van twee categorieën:
- **Schema/type-GUID** (nooit aanraken): komt ELDERS in hetzelfde bestand ook voor als `Type="{diezelfde-guid}"`-attribuut (een archiveringstype-stempel, gedeeld door duizenden properties).
- **Instantie-GUID** (moet uniek/nieuw zijn voor een nieuw object): komt alleen voor als `Type="System.Guid">waarde<` (element-inhoud) of als `Guid="{waarde}"`-attribuut.

Mechanische test (Python):
```python
schema = {g for g in all_guids if ('Type="{%s}"' % g) in xml_text}
instance = all_guids - schema - {EXTERNAL_PARENT_GUID}  # de guid van de bevattende map/folder blijft ongewijzigd
```
Vervang elke `instance`-guid consistent (dezelfde oude waarde → dezelfde nieuwe `uuid4()`, overal) via een simpele tekstvervanging over het hele bestand — geen enkele schema-guid komt toevallig overeen met een 36-tekens-GUID-patroon op een andere plek, dus dit is veilig.

Zonder deze stap krijg je twee objecten met identieke interne guid's naast elkaar in het project; het gevolg was dat `GetVisualisationContent`/`ListVisualisations` het NIEUWE object niet meer als eigen visualisatie herkende (bleef "not found" geven), terwijl een `RunScript`-boomwandeling het object wél gewoon vond.

## De volledige workflow

1. **Zoek een werkend voorbeeld-element** elders in het project (`GetVisualisationContent` op een gelijkaardige visu) en isoleer het via ElementTree. Neem er meteen één per soort die je nodig hebt: kader, titelbalk, kolomkop, waarde-element, invoerveld, togglende knop, drukknop, lampje, navknop.
2. **Bouw/wijzig** het nieuwe element/scherm door gerichte `(Id, Value)`-paren te zetten (zie kaart hierboven) — hergebruik de rest van het gekloonde element ongewijzigd.
3. **Vervang alle tekstuele echo's van het oude doel** binnen een gekloond frame-element (`ContainedVisualizations33`, beide `VisNodeRefs33`, de interfacevariabele-naam, het structtype, en het `BasicTypeNodeValue`-voorbeeld) — zie `replace_text_everywhere` in het referentiescript, met een `assert` op het verwachte aantal treffers zodat een onverwachte structuur meteen opvalt in plaats van stilletjes een verkeerd scherm te laten staan.
4. **GUID-remap** toepassen (zie hierboven) op het volledige geserialiseerde bestand.
5. **Structureel nakijken vóór de import** — dit is de goedkoopste stap van allemaal en spaart
   telkens een volledige import+heropen-ronde: de drie identiteitsvelden uniek (zie hierboven),
   elk element met een `TextVariable` heeft een `%`-patroon in `Text` en omgekeerd, `CX`/`CY`
   kloppen met `Left+W/2` en `Top+H/2`, niets valt buiten het canvas, en er staan geen
   variabelenamen van het gekloonde origineel meer in.
6. `RunScript`: `projects.primary.import_native(pad)`. (Zonder script kan het ook met de tool `ImportNativeObject(path='<…;8_Visualisations;Naam>', file=pad, replace=true)`: die importeert meteen in de juiste map, en bij een bestaand object vervangt hij het met behoud van de GUID. De omweg via `CreateVisualisation` →
   meteen `DeleteVisualisation` bleek niet nodig: `import_native` op een naam die nog niet
   bestaat werkt rechtstreeks. Jouw geëxporteerde XML draagt zijn eigen naam en guid al.)
7. **`import_native` op het PROJECT landt altijd in de project-ROOT**, ongeacht wat
   `ParentGuid` zegt. Roep je het op de **doelmap** aan, dan landt het object er meteen in en
   hoef je niet te verplaatsen — dat scheelt de hele `.move()`-toestand hieronder:

   ```python
   doelmap = proj.find('8_Visualisations', True)[0]   # vers opzoeken, na elke remove/import
   doelmap.import_native(pad)
   ```
   Doe je het toch via het project: Zoek het object nadien via een recursieve naam-wandeling (`get_children()` vanaf `projects.primary`) en `.move()` het naar de juiste map.

   **Haal de doelmap opnieuw op na élke import.** Bewaar je die referentie een keer voor een lus van meerdere imports, dan is ze na de eerste remove/import verouderd en faalt `.move()` met *"The object GUID '...' is not valid."* — waarbij het object al geimporteerd is en gewoon in de root blijft staan. Zoek de map dus telkens vers op, vlak voor de move.
8. **Een BESTAAND scherm vervangen** gaat met dezelfde mechaniek: zoek het object, `.remove()`
   het, en `import_native` je gewijzigde versie. Omdat je de originele naam en guid behoudt,
   blijven verwijzingen vanuit andere schermen intact. Bewaar wel eerst de onveranderde export
   als bestand op schijf — dan kan je bij een mislukte import meteen het origineel terugzetten:
   ```python
   try:
       proj.import_native(nieuw)
   except:
       proj.import_native(origineel)   # terugvalpad
   ```
9. `SaveProject`. **Kijk na welke bestandsnaam eruit komt** — de MCP volgt de doelnaam die in
   Machine Expert ingesteld staat, niet die van het geopende project. Bij ons werd een project
   dat als `..._V20` open stond opgeslagen als `..._V22_TG`.
10. **Heropenen is niet meer verplicht**: de native plugin leest bij elke aanroep rechtstreeks uit ME; de desktop-app (sinds 1.1.0.13 / 1.1.16.5) ververst zijn objectmodel na elke `RunScript` en import, dus `ListVisualisations`/`GetVisualisationContent` zien het nieuwe object meteen. Vroeger bleef de tool "not found" geven tot een heropening. Gebeurt dat toch nog: eerst een aanroep met `refresh=true` (bv. `GetCode`), pas dan `OpenProject` opnieuw.
11. Verifieer met `GetVisualisationContent` (structurele checks zoals hierboven — tel/vergelijk, vertrouw niet op `Compile`).

### Het heropenen zelf: let op de bevestigingspopup

Bij het (her)openen van een project kan een popup verschijnen die manueel bevestigd moet worden (zie [[Team-Codesys--mcp]] → sectie "Popups"). Blijft die onbevestigd staan, dan lijkt `OpenProject` minutenlang te "hangen" — dat is geen traagheid van de tool of van de visu-inhoud, gewoon een popup die wacht op een klik. Bevestig hem tijdig (of via `GetPopup`/`FormInfoMCP`) en het heropenen verloopt vlot, ongeacht hoeveel elementen de visu telt.

- **Bundel wijzigingen** vóór je importeert — test zoveel mogelijk structureel (zie verificatiescript) vóór de eerste import in plaats van na elke kleine aanpassing opnieuw te importeren.

## Een bestaand scherm herindelen

Voor een scherm dat al bestaat en dat je in zijn geheel wil verschuiven of herschikken —
bijvoorbeeld om ergens ruimte vrij te maken — werk je niet met `GetVisualisationContent`
maar met een export naar schijf. Die kent geen groottelimiet en je hebt meteen je vangnet:

```python
proj.export_native(list(proj.find('Visu_Naam', True)), pad)   # 2,5 MB is niets bijzonders
```

Parseer daaruit per element `VisualElementName` + de L/T/W/H-paren en **zoek eerst uit waar er
ruimte is** in plaats van te gokken. Een bezettingsprofiel per beeldrij is daarvoor genoeg:

```python
bezet = [False] * doekhoogte
for naam, l, t, w, h in elementen:
    for y in range(t, t + h):
        bezet[y] = True
# aaneengesloten reeksen False = vrije horizontale stroken
```

Dat vertelt je meteen of een blok ergens bij kan, of dat je moet schuiven. Bij ons bleek er
in een vol scherm nog precies één lege strook van 84 px te zitten, net boven de navbalk; door
alles tussen twee y-grenzen 84 punten te laten zakken kwam die ruimte te liggen waar ze nodig
was en bleef het doek even groot. Voor een gerichte vraag („past dit blok hier?”) gebruik je
dezelfde lijst met een rechthoek-overlaptest — die is x-bewust, het rijprofiel niet.

Bij zo'n bulkverschuiving:

- **Verschuif `CY` mee met `T`** (en `CX` met `L`). Vergeet je dat, dan tekent het element op
  zijn nieuwe plaats maar draait/schaalt het rond zijn oude middelpunt.
- **Kijk na welke elementen de schuifgrens overspannen** (`T < grens < T+H`). Een verbindend
  element — bij ons de bocht tussen twee bandsegmenten — mag niet mee zakken maar moet
  langer worden, anders valt de tekening uit elkaar.
- Laat vaste elementen (navbalk, kop) expliciet buiten het bereik in plaats van op een
  `else`-tak te vertrouwen, en **tel achteraf** hoeveel er verschoven zijn en hoeveel niet.

## Referentiescript

[visu_element_builder.py](visu_element_builder.py) bevat de herbruikbare helpers (`get_memberlist`, `set_pair`, `replace_text_everywhere`, `make_text_element`, `make_frame_element`, `build_visu`, `check_visu`, GUID-remap) zoals hierboven beschreven, plus een voorbeeld onderaan (in commentaar) van hoe `VIS_Frame_DetectionBufferRow` + de 20 plaatsingen in `VIS_DetectionBuffer_2` ermee gebouwd zijn. Kopieer/pas aan per geval — het script verwacht dat je zelf eerst `GetVisualisationContent` haalt voor je eigen skeleton- en element-templates (paden bovenaan invullen).

`check_visu(pad, canvas=(1912, 1196))` is de controle uit stap 5 van de workflow: dubbele
identiteitsvelden, `TextVariable` zonder `%`-patroon, verkeerde centers en elementen buiten het
canvas. Draai hem altijd vóór de import — hij kost niets en vangt precies de fouten die je
anders pas na een volledige import+heropen-ronde ziet.

[dump_property_ids.py](dump_property_ids.py) is het IronPython-script
voor `RunScript` dat de memberboom van een elementtype dumpt, met het property-Id (de CRC32)
naast elk pad. Gebruik het zodra je een eigenschap nodig hebt die nog niet in de tabellen
hierboven staat, in plaats van te gaan vergelijken of te gokken.
