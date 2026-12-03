# Het element-XML van een visualisatie, ontcijferd

Alles hier is uitgelezen uit bestaande visualisaties en op de machine bevestigd — een
gegenereerd scherm van 550 elementen met werkende knoppen, invoervelden, kleurvariabelen
en sprongen tussen schermen.

## Opbouw van een visualisatie

```
<ExportFile>
  <StructuredView …>                      kop: profiel (grote base64-blob), MetaObject
    <Single Name="Guid">…</Single>        de object-GUID van DEZE visualisatie
    <Single Name="Name">Visu_Main</Single>
    …
    <List Name="VisualElementList" …>     ← alleen dit vervang je bij het genereren
      <Single Type="{f86c2928-…}">…       één per element
    </List>
    <Single Name="BackgroundColor" …>     staart: achtergrond
    <Single Name="GeneratedLMMDescriptions" …>   wordt door CODESYS zelf herzien
```

De kop is ongeveer 38 KB, waarvan het meeste een base64-profiel. Laat die met rust.

`UniqueIdGenerator` in de kop moet hoger staan dan het hoogste `VisualElementId`.

## Eén element

Type-GUID `{f86c2928-8614-4cca-824b-e819ac4d58c4}` = `VisuFbElemSimple`: rechthoek,
afgeronde rechthoek en cirkel. Dat dekt knoppen, lampen, velden, panelen en tabellen.

```
<Single Type="{f86c2928-…}" Method="IArchivable">
  <Array Name="ConfiguredComplexInputs" …/>      ← de klikafhandeling; zie onder
  <List Name="Elements" …/>
  <Null Name="VisualElementDescription" />
  <Single Name="VisualElemMemberList" …>
    <List Name="VisualElemMemberList" …>
      <Single Type="{c694e3a2-…}" Method="IArchivable">
        <Single Name="Id" Type="long">1649127785</Single>
        <Single Name="Value" Type="int">322</Single>
      </Single>
      …                                          één paar per property
    </List>
  </Single>
  <Single Name="VisualElementName" …>            vrije naam, handig om later terug te vinden
  <Single Name="VisualElementTypeName">VisuFbElemSimple</Single>
  <Single Name="VisualElementIsRectangle" Type="bool">True</Single>
  <Single Name="VisualElementIdentifier">GenElemInst_42</Single>
  <Dictionary … Name="VisualElementInputActions" …>   ← invoerdialoog / visu-sprong
  <Single Name="VisualElementIdentification">…uuid…</Single>     uniek per element
  <Single Name="VisualElementOwningObjectGuid">…</Single>        = de object-GUID
  <Single Name="VisualElementId" Type="int">42</Single>
  …
</Single>
```

`VisualElementOwningObjectGuid` moet bij **elk** element gelijk zijn aan de object-GUID
van de visualisatie zelf.

## De property-id's

| Id | Type | Betekenis |
| --- | --- | --- |
| 1649127785 | int | x |
| 357335551 | int | y |
| 2422045748 | int | breedte |
| 2134141914 | int | hoogte |
| 550940142 | int | midden x — moet meebewegen met x + breedte/2 |
| 1473355128 | int | midden y |
| 2812299069 | uint | vulkleur (ARGB) |
| 494569607 | uint | randkleur |
| 493260384 | uint | vulkleur in de alarmtoestand |
| 135947015 | uint | randkleur in de alarmtoestand |
| 2678395525 | uint | lijndikte |
| 564465120 | string | vorm: `VISU_ST_RECTANGLE` / `VISU_ST_ROUNDRECT` / `VISU_ST_CIRCLE` |
| 390574330 | string | tekst; mag `%s`, `%d`, `%5.1f` bevatten |
| 2477733581 | string | variabele die in die tekst ingevuld wordt |
| 1999528970 | string | BOOL-variabele: waar = de alarmkleuren gelden |
| 2167032090 | string | vulkleur als DWORD-**variabele** (ARGB) i.p.v. vast |
| 1186196937 | string | toggle/tap-variabele van een knop |
| 2880254039 | string | expressie die het element onzichtbaar maakt, bv. `G_xOk=0` |
| 2340015797 | string | horizontaal: `HCENTER` / `LEFT` / `RIGHT` |
| 2565699834 | string | verticaal: `VCENTER` / `TOP` / `BOTTOM` |
| 4253639993 | short | lettergrootte |
| 1603690730 | string | lettertype, bv. `Arial` |
| 3488306084 | uint | tekstkleur |
| 2164770859 | bool | bij een toggle-ingang: waarde omgekeerd |
| 3560616238 | string | absolute beweging X: INT-variabele die het element in beeldpunten opschuift |
| 2738717112 | string | absolute beweging Y |
| 3528305787 / 2773130477 | string | relatieve beweging van de hoek linksboven, X / Y |
| 874137650 / 1126004900 | string | relatieve beweging van de hoek rechtsonder, X / Y |

Niet alle properties hoeven aanwezig te zijn; wat ontbreekt krijgt de standaardwaarde.

**Kleuren zijn ARGB** — `0xAARRGGBB`, dus ondoorzichtig zwart is `4278190080`.
Niet ABGR. Verwissel je het, dan wordt `#12467a` bruin in plaats van donkerblauw.

Een **kleurvariabele** (2167032090) werkt alleen als de toggle-variabele (1999528970)
TRUE is: de variabele stuurt de vulkleur van de *alarmtoestand*. Wil je hem altijd laten
gelden, bind de toggle dan aan een globale BOOL die altijd TRUE staat.

## Beweging — een doorlopend beeld in plaats van springen

Met **absolute beweging** (3560616238 / 2738717112) schuift de PLC een element in beeldpunten
op vanaf zijn vaste plaats. Dat is wat je nodig hebt om een transportband vloeiend te tonen:
teken de vakken op hun vaste roosterplaats en laat ze meeschuiven met de fase van de band. Het
blokje kruipt één vaklengte op, en precies wanneer het schuifregister een slot opschuift staat
de verschuiving weer op 0 — het beeld sluit naadloos aan, zonder sprong.

De PLC moet dus **beeldpunten** produceren, geen millimeter. Zet de omrekening (pixels per vak
per rij van de tekening) als constanten in de PLC met een verwijzing naar het generatiescript,
anders loopt de tekening ooit uit de pas met de code.

> **Deze id's staan nergens beschreven.** Ze zijn afgelezen uit een rechthoek die met de hand
> in de IDE gemaakt is met *Absolute movement → Movement X/Y*, daarna geëxporteerd met
> `export_native` en vergeleken met een rechthoek zonder beweging. Zoeken in de MCP-DLL's
> levert niets op: de property-id's zitten daar niet in. Kom je een eigenschap tegen die je
> nog niet kent: vraag ze eerst op met het dumpscript (zie "Waar de id's vandaan komen"
> hieronder) — dat is sneller dan met de hand exporteren en diffen.

## De klikafhandeling — `ConfiguredComplexInputs`

**Dit is de valkuil van het formaat.** Een variabele onder 1186196937 zetten is niet
genoeg. Zonder onderstaande ingang maakt CODESYS geen handler aan: in de editor staat de
variabele netjes ingevuld, en er gebeurt bij het klikken niets.

```xml
<Array Name="ConfiguredComplexInputs" Type="{1de566f6-72a7-494c-9353-9a418172c96e}">
  <Single Type="{1de566f6-72a7-494c-9353-9a418172c96e}" Method="IArchivable">
    <Null Name="DescriptionTree" />
    <Single Name="VisualElemMemberList" Type="{17e26cd1-…}" Method="IArchivable">
      <List Name="VisualElemMemberList" Type="{a4b83bea-…}">
        <Single Type="{c694e3a2-…}" Method="IArchivable">
          <Single Name="Id" Type="long">1186196937</Single>
          <Single Name="Value" Type="string">G_stMachine.xStart</Single>
        </Single>
      </List>
    </Single>
    <Single Name="SignatureName" Type="string">Visu_ToggleInput</Single>
    <Single Name="Name" Type="string">Toggle</Single>
    <Single Name="Description" Type="string">Configure the toggling of a Boolean variable</Single>
  </Single>
</Array>
```

| SignatureName | Name | Description | gedrag |
| --- | --- | --- | --- |
| `Visu_ToggleInput` | `Toggle` | `Configure the toggling of a Boolean variable` | bit blijft staan tot de volgende klik |
| `Visu_TapInput` | `Tap` | `Configure the tapping of a Boolean variable` | bit staat aan zolang je drukt |

Neem **tap** voor alles wat zichzelf hoort af te zetten — reset, "voer uit", "leer in" —
en **toggle** voor start/stop en keuzeknoppen.

Elementen zonder klikafhandeling krijgen `<Array Name="ConfiguredComplexInputs" … />`.

## `VisualElementInputActions`

Een aparte dictionary, gesleuteld op `OnMouseClick` of `OnMouseDown`. Twee die je nodig hebt:

### Getal intikken

```xml
<Dictionary Type="System.Collections.Hashtable" Name="VisualElementInputActions">
  <Entry><Key><Single Type="string">OnMouseClick</Single></Key><Value>
    <Array Type="{69265815-ba9d-4bec-bfcb-427fb9172844}">
      <Single Type="{e8e7e747-f76f-4dee-ab1c-b9637e41ac26}" Method="IArchivable">
        <Single Name="InputBoxVariable" Type="string"></Single>
        <Single Name="InputType" Type="string">Edit</Single>
        <Single Name="InputBoxMin" Type="string"></Single>
        <Single Name="InputBoxMax" Type="string"></Single>
        <Single Name="InputBoxDialogTitle" Type="string"></Single>
        <Single Name="Password" Type="bool">False</Single>
        <Single Name="UseTextOutputVariable" Type="bool">True</Single>
        <Single Name="TextOutputVariableInitialized" Type="bool">True</Single>
        <Single Name="OtherVarConversion" Type="string"></Single>
        <Single Name="Format" Type="string"></Single>
        <Single Name="DialogPosition" Type="{16f3f59a-…}">UseGlobalSetting</Single>
        <Single Name="DialogXPos" Type="string"></Single>
        <Single Name="DialogYPos" Type="string"></Single>
      </Single>
    </Array>
  </Value></Entry>
</Dictionary>
```

`UseTextOutputVariable = True` stuurt de invoer naar de **tekstvariabele** (2477733581).
Het element heeft dus ook een tekst met formaat nodig, bv. `Snelheid = %5.1f`.
`InputBoxMin` / `InputBoxMax` begrenzen de invoer als je ze invult.

### Springen naar een andere visualisatie

```xml
<Dictionary Type="System.Collections.Hashtable" Name="VisualElementInputActions">
  <Entry><Key><Single Type="string">OnMouseDown</Single></Key><Value>
    <Array Type="{69265815-ba9d-4bec-bfcb-427fb9172844}">
      <Single Type="{b4c3a27b-74e5-4a67-bfa9-12f8c8cda31f}" Method="IArchivable">
        <Single Name="AssignExpr" Type="string"></Single>
        <Null Name="Assign" />
        <Single Name="Assign33" Type="string">Visu_Data</Single>
        <Single Name="Type" Type="{a418300c-…}">Assignment</Single>
      </Single>
    </Array>
  </Value></Entry>
</Dictionary>
```

`Assign33` is de **naam** van de doelvisualisatie. Deze twee mechanismen bijten elkaar
niet: een element kan tegelijk een toggle-ingang en een input-action hebben.

## Waar de id's vandaan komen: CRC32 van het IEC-memberpad

**Een property-Id is de gewone CRC32 van het pad van die eigenschap in het IEC-functieblok
van het element.** Voorbeelden, allemaal nagerekend met `zlib.crc32(pad.encode())`:

```
m_StaticType                                 564465120   vorm-type
m_StaticPosition.iX                         1649127785   Left
m_pColorVariables..ToggleColor              1999528970   kleurvariabele
m_pAbsoluteAnimation..Data.MoveBy.iX        3560616238   beweging X
```

Het dubbele punt (`..`) is geen tikfout: zo staat het pad van een pointer-member in de boom.
Je hoeft een Id dus nooit meer te raden of af te leiden door elementen met elkaar te
vergelijken. Vraag de memberboom op aan Machine Expert zelf met
[references/dump_property_ids.py](dump_property_ids.py) (via `RunScript`, resultaat
naar een bestand). Dat script werkt voor elk geïnstalleerd elementtype: `VisuFbElemSimple`,
`VisuFbFrame`, `VisuFbElemLine`, `VisuFbElemPolygon`, `VisuFbElemBarDisplay` …

Hoe het gevonden is (Machine Expert 2.2.2, 2026-09-24): `VisualElem.plugin` →
`APEnvironment.VisualElementRepository` → `FindInstalledElement('VisuFbElemSimple')` →
`GenericElementTree.TypeNodes`. Elke knoop heeft `CompletePath` en `CRCIdNumber`, en die laatste
is exact het Id uit de export.

Id's uit die dump die in de hoofdtabel hierboven nog ontbraken en die in de praktijk
gebruikt zijn (een klantproject: `Visu_VakkenLijn`, V25):

| Id | Pad | Waarvoor |
|---|---|---|
| `3560616238` | `m_pAbsoluteAnimation..Data.MoveBy.iX` | absolute beweging X, een INT-expressie in beeldpunten |
| `2738717112` | `m_pAbsoluteAnimation..Data.MoveBy.iY` | absolute beweging Y |
| `2858320360` | `…Data.RotateInteriorBy` | dynamische rotatie rond het eigen middelpunt |
| `2277200375` | `…Data.RotateBy` | dynamische rotatie rond het middelpunt (`m_StaticCenter`) |
| `1097714728` | `…Data.ScaleBy` | dynamische schaal |
| `3719097617` | `m_StaticPosition.m_iAngle` | **vaste hoek** in graden (staat standaard op 0 in elk element). Een dunne rechthoek met een hoek is een schuine lijn, zonder dat je een lijn- of polygoonsjabloon nodig hebt. |
| `2880254039` | `m_pStateVariables..State.bInvisible` | BOOL-expressie: element verbergen |
| `2496894244` | `m_pStateVariables..State.bInputDeactivated` | invoer uitschakelen |
| `2167032090` | `m_pColorVariables..ColorVars.AlarmColors.dwFillColor` | vulkleur uit een DWORD-variabele (samen met een kleurvariabele die altijd TRUE is) |
| `1782330054` | `m_StaticElementLook.dwFillFlags` | vulling, als **tekst**: `BS_SOLID` of `BS_HOLLOW` (geen vulling). Met een getal crasht de editor bij het openen (*Assertion Failed: tnt != null*). Alfa 0 in de vulkleur wordt genegeerd, dus dat is geen alternatief. |
| `2827249010` | `m_StaticElementLook.dwFrameFlags` | rand, als **tekst**: `PS_SOLID` of `PS_HOLLOW` (geen rand). |
| `3549563837` | `m_nIsotropicType` (bij `VisuFbFrame`) | de scaling van een frame, zie "De maat van een frame" in [frames-en-guids.md](frames-en-guids.md) |

Voeg je zo'n paar toe aan een gekloond element, dan komt het **enkel in de memberlist** van het
element (niet ook onder `ConfiguredComplexInputs` zoals de toggle). Beweging, hoek en
onzichtbaarheid zijn zo gebouwd, compileren schoon en staan er na opslaan en opnieuw exporteren
nog in. De `wValid…`-vlaggen uit de boom hoef je niet zelf te zetten: de codegeneratie leidt ze af.

> **Wat hier NIET onder valt: de binding van een frame-interfacevariabele** (`1379344399`,
> `1799116603`, `636622265` in [frames-en-guids.md](frames-en-guids.md)). Die hangt aan de interface van het doelscherm, niet
> aan de memberboom van `VisuFbFrame`, en eenvoudige combinaties van scherm- en
> variabelenaam gaven geen CRC32-treffer. Die Id's blijf je dus per geval uit een export halen.

### Als het dumpscript geen antwoord geeft

Voor een eigenschap die niet in de memberboom staat (zoals de frame-binding hierboven) blijft
de oude werkwijze: maak in de IDE één element met precies die property gezet, exporteer, en
vergelijk met hetzelfde element zonder. Het verschil is één `(Id, Value)`-paar.
