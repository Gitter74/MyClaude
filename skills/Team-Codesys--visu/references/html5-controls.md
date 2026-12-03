# Een eigen HTML5-control in de WebVisu

Een HTML5-control is een stuk JavaScript dat de WebVisu in een eigen vak toont en dat
PLC-variabelen krijgt als eigenschappen. Gebruik het voor wat de standaardelementen niet kunnen:
een 3D-beeld, een eigen grafiek, een bestaande webcomponent.

Alles hier is één keer ondervonden, op Machine Expert 2.6.1 (visu-plug-ins 4.10) met een PacDrive
LMC. De help beschrijft de stappen in de editor; wat hier staat is wat de help niet geeft.

## Waar het werkt en waar niet

| Waar | Gedrag |
| --- | --- |
| WebVisu op een controller | werkt: de control laadt, krijgt live waarden, muis en scrollen komen aan, WebGL werkt |
| TargetVisu | wordt niet getoond (help) |
| Ingebouwde visu van ME, online | het beeld van de control staat er, maar volgt de PLC niet |
| Simulatie van ME | geen WebVisu: het simulatiedoel start geen webserver |

Een control bestaat dus alleen zinvol waar een controller met webserver draait. Laat bij een scherm
dat ook zonder WebVisu bruikbaar moet zijn de gewone elementen staan.

## Voorwaarden

- In de Visualization Manager staat **Support client animations and overlay of native elements**
  aan. Zonder die optie verscheen de control niet in de toolbox; volgens de help geeft compileren
  dan een fout.
- De control staat in de repository van **de pc**, niet in het project. Elke pc die het project
  opent, heeft hem nodig.
- De HTML5 Control Editor waar de help naar verwijst, zit niet in de installatie van ME 2.6.1.
  Het beschrijvingsbestand schrijf je met de hand (zie hieronder).

## De bestanden van een control

Eén map, met:

| Bestand | Inhoud |
| --- | --- |
| `<Naam>.html5control.xml` | de beschrijving: naam, bedrijf, versie, bestanden, eigenschappen. UTF-8 met BOM, CRLF |
| `ElementWrapper.js` | de code. De bestandsnaam ligt vast; het object heet `<Naam>ElementWrapper` |
| `ElementImage.svg` | het pictogram in de toolbox |
| `ControlTexts.csv` | de teksten: UTF-16 LE met BOM, tab-gescheiden, kop `TextList	Id	Default	de	en` |
| overige `.js`, `.css` | bibliotheken; lever ze lokaal mee, een controllernetwerk heeft geen internet |

Het officiële voorbeeld met werkende controls: CODESYS Forge, project *HTML5 API Examples*
(`Html5DemoElements.zip`). Neem daar de vorm van over.

### Het beschrijvingsbestand

```xml
<?xml version="1.0" encoding="utf-8"?>
<Html5Control>
  <General>
    <Name>MijnControl</Name>
    <Company>Automotion</Company>
    <Description>Wat de control toont</Description>
    <Version>1.0.0.0</Version>
    <Image>ElementImage.svg</Image>
    <Category>Mijn categorie</Category>
    <ControlText>ControlTexts</ControlText>
    <Files>
      <File>bibliotheek.min.js</File>   <!-- in laadvolgorde -->
      <File>ElementWrapper.js</File>
    </Files>
  </General>
  <ControlProperties>
    <Single xml:space="preserve" Type="{af53e824-e51f-4be1-b210-d001ef8efbd1}" Method="IArchivable">
  <List2 Name="HierarchicalProperties">
    <!-- één blok per knoop, zie hieronder -->
  </List2>
</Single>
  </ControlProperties>
</Html5Control>
```

Elke knoop in `HierarchicalProperties` is dit blok. Nummer `NodeId` door vanaf 0.

```xml
<Single Type="{TYPE}" Method="IArchivable">
  <Single Name="HierarchicalPropertiesNodeBaseNodeId" Type="long">4</Single>
  <Single Name="HierarchicalPropertiesNodeBaseParent" Type="long">-1</Single>
  <Single Name="HierarchicalPropertiesNodeBaseNodeName" Type="string">NODENAME</Single>
  <Single Name="HierarchicalPropertiesNodeBaseDataEntry" Type="{36c29c7f-f2b6-44b2-b62f-0a5c394cfbfe}" Method="IArchivable">
    <Single Name="HierarchicalPropertiesDataEntryName" Type="string">NAAM</Single>
    <Single Name="HierarchicalPropertiesDataEntryTextId" Type="string"></Single>
    <Single Name="HierarchicalPropertiesDataEntryVariable" Type="string">METHODE</Single>
    <Single Name="HierarchicalPropertiesDataEntryDescriptionId" Type="string"></Single>
    <Single Name="HierarchicalPropertiesDataEntryPropertyType" Type="int">1</Single>
    <Single Name="HierarchicalPropertiesDataEntryVariableType" Type="string">IECTYPE</Single>
    <Single Name="HierarchicalPropertiesDataEntryMappingType" Type="int">0</Single>
    <Single Name="HierarchicalGenericValue" Type="{d0c829a1-7995-459f-862b-f92b21ac994f}" Method="IArchivable">
      <Single Name="HierarchicalGenericValue_Value" Type="string">STANDAARDWAARDE</Single>
      <Single Name="HierarchicalGenericValue_EditorType" Type="int">1</Single>
    </Single>
  </Single>
</Single>
```

| Soort knoop | `TYPE` | `NODENAME` en `NAAM` | `METHODE`, `IECTYPE` |
| --- | --- | --- | --- |
| standaardeigenschap (positie, zichtbaarheid) | `b53945e6-babc-4750-9a2d-8bb79e826e05` | beide gelijk: `m_StaticPosition`, `m_StaticCenter`, `m_pAbsoluteAnimation`, `m_pStateVariables` | leeg |
| eigen eigenschap | `1626d958-cc88-4833-ad94-2fe3d1ca1a4a` | `NODENAME` = `Property`, `NAAM` = de naam in het eigenschappenvenster | de methode in de wrapper (`setWaarde`) en het type (`BOOL`, `REAL`, `UDINT`, `STRING`; leeg = elk type) |

Neem de vier standaardknopen altijd op. `PropertyType` 1 is een variabele; 0 is een vaste waarde
die je in de editor invult.

Een array koppelen vraagt een eigen editortype (*ArrayRange*, zie de help). Eenvoudiger bij een
klein, vast aantal: één eigenschap per element (`Plaats1` … `Plaats12`).

### De wrapper

```js
var MijnControlElementWrapper;
(function () {
  MijnControlElementWrapper = function () {
    // opbouwen in document.body; de control heeft zijn eigen pagina (een iframe)
  };
  MijnControlElementWrapper.prototype = {
    setWaarde: function (value) { /* aangeroepen bij elke wijziging van de gekoppelde variabele */ }
  };
}());
```

- De WebVisu roept per eigenschap de methode uit `METHODE` aan, een eerste keer bij het laden en
  daarna bij elke wijziging. Waarden komen met het tempo van de WebVisu; vlak beweging zelf af in
  de tekenlus.
- Volg de grootte van het vak met een `ResizeObserver` op `document.body`.
- Terugschrijven naar de PLC: `window.CDSWebVisuAccess.sendSimpleValue('<METHODE>', waarde)`, met
  dezelfde naam als de set-methode; `checkSimpleValue` test vooraf. Beide geven een promise. Dit
  staat in de Developer's Reference en in het voorbeeld; op een controller is het hier niet gemeten.
- De omringende pagina kan niet in de control kijken (afgeschermd iframe). Debuggen: zet
  `?CFG_DebugHTML5=true` achter de URL van de WebVisu en open de console.
- Test de wrapper eerst los: een HTML-pagina die de bibliotheken en `ElementWrapper.js` laadt, het
  object aanmaakt en de set-methodes met proefwaarden aanroept.

## De vaste volgorde

1. **Schrijf en test de control los** in een browser. Klaar als de testpagina zonder fouten in de
   console alle eigenschappen toont.
2. **Zet de overlay-optie aan** in de Visualization Manager (met de hand; per script niet gevonden).
3. **Installeer, met ME offline** (`RunScript`, korte `timeoutSeconds`):
   ```python
   visuelemrepository.InstallHtml5Control("System", r"<pad>\<Naam>.html5control.xml")
   c = visuelemrepository.GetHtml5Control("<Bedrijf>", "<Naam>", "<versie>")   # c.Path = waar hij staat
   ```
   Klaar als `GetHtml5Control` de control teruggeeft. Een hogere versie vervangt de vorige; een
   element dat al op een visu staat, krijgt de nieuwe eigenschappen vanzelf.
4. **Sleep de control op de visu** uit de toolbox (categorie = `Category` uit de xml). Dit moet
   met de hand: `visual_element_list.add_element` kent alleen de standaardtypes. Verschijnt de
   categorie niet, sluit en heropen dan de visu; helpt dat niet, herstart ME.
5. **Bewaar het project.** Pas daarna ziet een script het nieuwe element.
6. **Koppel en plaats per script:**
   ```python
   e = list(proj.find('<Visu>', True)[0].visual_element_list)[-1]   # het laatst toegevoegde
   e.set_property('Element name', 'MijnControl_1')                  # zie valkuilen
   e.set_property('Waarde', 'GVL_Xyz.G_rWaarde')
   e.set_property('Position.X', 20); e.set_property('Position.Width', 600)
   ```
   Klaar als `get_property` voor elke eigenschap de gezette waarde teruggeeft.
7. **Compileer.** Verwacht één waarschuwing: *"An issue with the signature of the element … Unsigned"*.
   Die houdt de download niet tegen.
8. **Download en open de WebVisu** in een browser. Klaar als de control waarden toont die met
   `ReadVariables` overeenkomen, en meebeweegt als een variabele wijzigt.

Verwijderen: element van de visu met `visual_element_list.remove(e)`, control uit de repository
met `visuelemrepository.UninstallHtml5Control("System", "<Bedrijf>", "<Naam>", "<versie>")`.

## Valkuilen

| Symptoom | Oorzaak en oplossing |
| --- | --- |
| control staat niet in de toolbox | overlay-optie uit, of de visu-editor stond open bij het installeren |
| dialoog *"… cannot be moved or removed because it is used on a device you are currently logged into"*, script hangt | installeren terwijl ME online is. Log uit; sluit de dialoog met `GetPopup` en `FormInfoMCP` |
| compileerfout *"Element no. N already has the name <GenElemInst_M>"* | het gesleepte element kreeg een naam die al bestaat. Geef het een eigen `Element name` |
| script ziet het gesleepte element niet | project nog niet bewaard |
| control valt buiten beeld in de WebVisu | de WebVisu schaalt op de schermmaat van de visu; een element erbuiten wordt afgesneden. Zet het binnen het bestaande kader of geef de visu een vaste maat |
| waarschuwing over de signatuur blijft na het weghalen van het element | verdwijnt na verwijderen uit de repository en een volledige herbouw |
| WebVisu opent niet in de ingebouwde browser van Claude | de controller kan https met een eigen certificaat en een login vragen. Laat de gebruiker zelf inloggen in zijn browser en kijk daar mee |
| 3D-beeld staat stil in de ingebouwde visu van ME | daar krijgt de control geen live waarden; kijk in de WebVisu |

## Niet getest

Terugschrijven op een controller, ondertekenen van een control, een project openen op een pc zonder
de control, modellen laden uit een extra bestand (`getBinaryFile`), andere versies dan ME 2.6.1.

## Bronnen

- ME-help, boek CODESYS Visualization: *Developing an HTML5 Control*, *Linking and Using an HTML5
  Control*, *Profile and extension selection: HTML5 Controls*.
- CODESYS, HTML5 Control Developer's Reference (`VisuHtml5ControlsApi`), pagina
  *HTML5ControlsInteractIec* voor `CDSWebVisuAccess`.
- CODESYS Forge, *HTML5 API Examples*.
