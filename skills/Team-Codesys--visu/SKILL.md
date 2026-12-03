---
name: Team-Codesys--visu
description: 'CODESYS/Machine Expert visualisaties uit code genereren of grootschalig aanpassen buiten de IDE: het native XML-formaat ontcijferd (property-id''s, klikafhandeling, frames, GUID''s) plus de Python-bouwbibliotheek visu_lib.py.'
when_to_use: 'Visu met veel gelijkvormige elementen, frame per rij, navbalk op meerdere schermen; knop reageert niet, verkeerde kleur, GUID/verwijzing kwijt, "already has the name <GenElemInst_M>"; eigen HTML5-control (JavaScript, 3D, grafiek) in de WebVisu, html5control.xml, ElementWrapper.js.'
---

# Visualisaties genereren — het native formaat

Voor de kant-en-klare Python-bibliotheek (`scripts/visu_lib.py`, `add_navbar.py`, `plaats_visu.py`): [references/visu-builder.md](references/visu-builder.md). Voor de MCP-mechaniek: [[Team-Codesys--mcp]]. Losse helpers om een bestaand element te klonen en te hermappen: [references/visu_element_builder.py](references/visu_element_builder.py).

## Genereren of in de IDE werken

> Ouder advies in `Team-Codesys--mcp/references/objects-and-visualisations.md` luidde dat geometrie "ongelabeld numeriek onder een gehashte Id, dus fragiel" is en in de IDE hoort. **Dat is achterhaald.** De id's zijn ontcijferd en staan in [references/element-format.md](references/element-format.md); schermen van 150 tot 550 elementen zijn zo gebouwd en draaien.

Genereren loont wanneer een scherm **veel gelijkvormige elementen** heeft: een rij per vak, per as, per station. Een tabel van 43 × 5 is 215 elementen — met de hand onbegonnen werk, en één kolom erbij is dan een regel code in plaats van een uur klikken.

In de IDE blijf je werken voor eenmalige schermen, fijne uitlijning op het oog, en alles met trends, alarmtabellen of andere samengestelde elementen. **Frames zijn wél te genereren** — een herbruikbaar rij-frame met een eigen `VAR_IN_OUT`-interface, twintig keer geplaatst, staat in [references/frames-en-guids.md](references/frames-en-guids.md). Dit blad zelf gaat over `VisuFbElemSimple` — de rechthoek, de afgeronde rechthoek en de cirkel. Dat dekt knoppen, lampen, velden, panelen en tabellen.

## Het formaat in het kort

Een visualisatie is één `ExportFile` met een kop (profiel, object-GUID, naam), een `VisualElementList` met de elementen, en een staart (achtergrond, gegenereerde beschrijvingen). Genereren = de lijst vervangen, kop en staart onaangeroerd laten.

Elk element is een `VisuFbElemSimple` met een `VisualElemMemberList` van `(Id, Value)`-paren, waarbij `Id` een numerieke hash van de propertynaam is. De volledige tabel: [references/element-format.md](references/element-format.md).

## De referentiebladen

| blad | waarvoor |
| --- | --- |
| [element-format.md](references/element-format.md) | de volledige property-id-tabel: positie, kleuren, lettertype, beweging, knop- en zichtbaarheidsvariabelen |
| [werkwijze.md](references/werkwijze.md) | het import-ritueel: `remove()` vóór `import_native`, GUID behouden |
| [frames-en-guids.md](references/frames-en-guids.md) | rijframes (functieblok binden, scaling `FIXED`, canvasmaat), frames met een `VAR_IN_OUT`-interface, de drie unieke identiteitsvelden, input actions, een bestaand object klonen (GUID-classificatie en -remap), een bestaand scherm herindelen, en de volledige import→move→save-workflow |
| [visu_element_builder.py](references/visu_element_builder.py) | helpers om te klonen en te hermappen, plus `check_visu` — de structurele controle vóór elke import |
| [dump_property_ids.py](references/dump_property_ids.py) | `RunScript`-script dat de memberboom van een elementtype dumpt, met het property-id naast elk pad |
| [visu-builder.md](references/visu-builder.md) | de bouwbibliotheek `scripts/visu_lib.py` (knop, lamp, veld, paneel, navigatiebalk), `scripts/add_navbar.py` (balk in een bestaande visu, idempotent) en `scripts/plaats_visu.py` (RunScript-ritueel om XML in te brengen met behoud van GUID) — lees dit zodra je zelf een scherm bouwt |
| [html5-controls.md](references/html5-controls.md) | een eigen HTML5-control (JavaScript in de WebVisu) schrijven, installeren, op een visu zetten en koppelen; wat per script kan en wat met de hand moet |

## Identieke rijen: één frame, N plaatsingen

**Meer dan een handvol identieke rijen bouw je nooit als losse elementen.** Bouw één rijframe en plaats het N keer. Bij `Visu_Afduwers` (klantproject) werden 330 losse elementen zo 65 — en een kolom bijzetten of een breedte wijzigen gebeurt op één plaats in plaats van elf. Bind per plaatsing de **functieblokinstantie** van die rij (`PRG_Sequence.fbAfduwer[n]`), niet een gekopieerde weergavestruct, en zet de scaling van elke plaatsing op **`FIXED`**. Het hoe en waarom staat in [references/frames-en-guids.md](references/frames-en-guids.md).

## De dingen die tijd kosten als je ze niet weet

**Zo weinig mogelijk PLC-code, rekenen in de visu.** Een visu bouw je met zo weinig mogelijk aanpassingen aan de PLC-code. Positie, schaal, omrekening van mm naar beeldpunten, hoeken (`COS`/`SIN`), zichtbaarheid en kleur reken je uit in de expressies van de elementen zelf: beweging (`3560616238` / `2738717112`), onzichtbaar (`2880254039`) enzovoort. Je vertrekt daarbij van variabelen die al bestaan, zoals settings, assstatus en buffers. Voeg pas een PLC-variabele toe als het in een expressie echt niet kan, en vraag het eerst.

**Een knop heeft twee helften nodig.** De variabele onder id `1186196937` zetten is niet genoeg. Er moet daarnaast een ingang in `ConfiguredComplexInputs` staan met `SignatureName` = `Visu_ToggleInput` of `Visu_TapInput`, die diezelfde variabele herhaalt. Zonder die ingang maakt CODESYS geen klikafhandeling aan: in de editor staat de variabele netjes ingevuld, en bij het klikken gebeurt er niets. Dit is de meest kostbare valkuil van het hele formaat.

**Kleuren zijn ARGB** (`0xAARRGGBB`), niet ABGR. Verwissel je ze, dan wordt donkerblauw bruin en groen een andere tint — en je zoekt het in je paletcode.

**De GUID bepaalt of verwijzingen blijven kloppen.** `import_native` neemt de object-GUID uit het bestand over zolang er geen gelijknamig object meer in het project staat. Staat het er nog, dan krijgt het geïmporteerde object een nieuwe GUID en breken verwijzingen zoals de startvisualisatie van de webvisu. Dus: eerst `remove()`, dan importeren. Zie [references/werkwijze.md](references/werkwijze.md).

**Drie velden moeten per element uniek zijn**, niet één: `VisualElementIdentification` (guid), `VisualElementId` (int) **en `VisualElementIdentifier`** (`GenElemInst_<n>`). Die laatste vergeten geeft honderden compilefouten *"Element nr. N already has the name <GenElemInst_M>"*, waarbij N het nummer van het origineel is, niet van de kloon. Zie [references/frames-en-guids.md](references/frames-en-guids.md).

**Een property-id hoef je niet te raden.** Het is de CRC32 van het pad van die eigenschap in het IEC-functieblok van het element; [references/dump_property_ids.py](references/dump_property_ids.py) vraagt ze via `RunScript` op aan Machine Expert. Zie [references/element-format.md](references/element-format.md). Uitzondering: de binding van een frame-interfacevariabele — die haal je per geval uit een export.

**`Compile` controleert de expressies wél, de lay-out en frame-binding niet.** Zet bij een nieuwe constructie één kanarie-element met een onbestaande variabele in je set: geeft `Compile` daarop een fout, dan is een schone compile van de rest bewijs.

**Bouw schermen op een masterframe.** Achtergrond en kop staan in één master-visualisatie; elke pagina plaatst die master als frame en zet er enkel haar eigen inhoud op. Een andere achtergrond of kop is dan één aanpassing in plaats van één per scherm. Bij een omzetting van een ander HMI (bv. Vijeo) neem je de achtergrond van de bestaande webvisu over, niet het editorraster van het bronpakket.

**Een gekloond frame is niet vanzelf een gewoon frame.** Kloon je een *wisselframe* en verwijder je de wisselvariabele (`1311860368`), zet dan ook de vlag `1013868361` op `False` (en `2597686782` op `True`), anders krijg je bij runtime een *AccessViolation* in `VISU_TASK` (call stack `VisuFbGroup.ElementInfo`). `Compile` vangt dit niet.

**`m_References.iCount` moet gelijk zijn aan het aantal verwijzingen.** Voeg je verwijzingen toe aan een wisselframe, pas dan elke `iCount`-node aan. Anders toont het frame elke index ≥ de oude telling gewoon niet: geen fout, de PLC blijft in RUN.

**Het bovenste element krijgt de klik.** Een tekst of label boven op een knop slokt de klik op. Geef het label `2496894244` (invoer uitschakelen) = TRUE of dezelfde actie als de knop eronder.

**Webvisu-afbeeldingen gaan op de bestandsnaam van de bron.** De webvisu zet elke afbeelding op de PLC onder de basisnaam van het bronbestand, gedeeld over álle image pools heen; een online change stuurt gewijzigde afbeeldingen niet opnieuw door. Geef bronbestanden een unieke naam (bv. met een inhoudshash) en doe een volledige download na het vervangen van een afbeelding.

## Schermconventies

- **Webvisu**: kijk in het `WebVisualization`-object naar `StartVisu`, `ClientSizeX/Y` en `BestFit`. Bij 1280×1024 met BestFit werkt een scherm tot ongeveer **1200 hoog** zonder te scrollen.
- **Navigatiebalk** op alle schermen op dezelfde `y`, anders moet de bediener bij elk scherm opnieuw zoeken. De sprongactie is `{b4c3a27b-…}` met `Assign33` = de doelnaam.
- **Een letterlijk procentteken is `%%`**, want `%` begint een formaat in de tekst van een element.
- **Geen BOM** bij het wegschrijven van de XML.

## Als een gegenereerd scherm zich vreemd gedraagt

| symptoom | eerst kijken naar |
| --- | --- |
| knop doet niets bij klikken | ontbreekt `ConfiguredComplexInputs` |
| kleur klopt niet | ARGB versus ABGR |
| tekstvariabele toont niets | staat er een formaat (`%s`, `%5.1f`) in de tekst? |
| kleurvariabele werkt niet | de toggle-variabele (`1999528970`) moet TRUE zijn opdat de alarmkleur geldt |
| verwijzingen gebroken na import | het object kreeg een nieuwe GUID — zie hierboven |
| element ontbreekt volledig | id-botsing; `UniqueIdGenerator` en `VisualElementId` nakijken |
| veld blijft leeg terwijl de binding klopt | staat `Text` (`390574330`) op `%s`? Zonder formaat toont een `TextVariable` niets — zie [frames-en-guids.md](references/frames-en-guids.md) |
| frame wijst nog naar het oude doelscherm | de meegekopieerde `VisNodeRefs33` (tweemaal) niet vervangen — zie [frames-en-guids.md](references/frames-en-guids.md) |
| net geïmporteerde visu blijft "not found" | kan met de plugin niet (leest bij elke aanroep uit ME) en hoort bij de desktop-app sinds 1.1.0.13 niet meer te gebeuren; desktop-app: eerst een aanroep met `refresh=true`, anders project sluiten en heropenen |
| "Element nr. N already has the name <GenElemInst_M>" | `VisualElementIdentifier` niet uniek gemaakt bij het klonen — zie [frames-en-guids.md](references/frames-en-guids.md) |
| frame-inhoud staat ver buiten beeld of uitgerekt | scaling van de plaatsing (`3549563837`) staat niet op `FIXED` — zie [frames-en-guids.md](references/frames-en-guids.md) |
| navknop doet niets | gekloond van de knop die naar zijn eigen scherm wijst: die heeft geen `Assign33` |
| *AccessViolation* in `VISU_TASK`, call stack `VisuFbGroup.ElementInfo` | frame-vlag `1013868361` staat TRUE zonder wisselvariabele — zie hierboven |
| pagina's vanaf index N verschijnen niet in een wisselframe | `m_References.iCount` niet aangepast — zie hierboven |
| knop reageert niet terwijl de actie klopt | een label of tekst ligt erboven en krijgt de klik — zie hierboven |
| webvisu toont een oude of verkeerde afbeelding | zelfde bronbestandsnaam in twee pools, of enkel een online change gedaan — zie hierboven |
| editor crasht bij het openen: *Assertion Failed: tnt != null* in `VisualElementIecWrapper.AssignConfiguredValues` | een property met een waarde van het verkeerde type, bv. een getal in plaats van `BS_HOLLOW`. Vergelijk met een element uit een export die de IDE zelf maakte. |

Draait de PLC, gebruik dan `ReadVariables` om te controleren of het probleem in de visu of in de PLC-waarde zit. Dat scheelt een hoop giswerk: een veld dat "verkeerd" staat toont soms gewoon correct een waarde die niet klopt.

---
*Versie 1.0.2 — historiek: [RELEASENOTES.md](RELEASENOTES.md)*
