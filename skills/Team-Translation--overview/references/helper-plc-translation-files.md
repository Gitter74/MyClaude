# Tekstlijsten, ID-beheer en projectinstellingen

## Twee bestanden, hetzelfde formaat

Beide zijn platte tekst met één regel per string: `<ID>;<tekst>`. Het verschil zit in
**welke tekst** erin staat.

| Bestand | Inhoud | Waar |
|---|---|---|
| **Brontekstlijst** (export uit de add-in, standaard `TextList.txt`) | `ID;basistekst` — de Engelse literals uit de code | bij het project, gaat naar de vertaler |
| **Taalbestand** (runtime) | `ID;vertaalde tekst` | op de controller, `Languages/<taal>/<naam>.plc.txt` |

De vertaler krijgt de brontekstlijst en levert per taal een bestand terug waarin **de
ID-kolom onaangeroerd** is en de tweede kolom vertaald. Dat bestand is meteen het
taalbestand.

Regels voor de vertaler:

- **De cijfers vooraan nooit aanpassen** — dat is de koppeling met de code.
- **De puntkomma is de scheiding.** Alleen de eerste telt: alles ervóór is het ID, alles
  erna de tekst. Een extra puntkomma verderop in de zin hoort dus gewoon bij de tekst,
  maar wij vermijden ze toch.
- **De tekens `<`, `>`, `|`, `{` en `}` zijn gereserveerd** door de library. `{1}`,
  `{2}`, … zijn plaatshouders; de rest hoort niet in een vertaling thuis. Een `|` breekt
  de zin bij het tonen.
- **Plaatshouders `{1}`, `{2}`, … letterlijk laten staan.** Ze mogen wel van plaats
  wisselen — dat is precies waarom we ze gebruiken.
- Lege of ontbrekende regels vallen terug op de basistekst.

## Exporteren en importeren

- **`Load/Show Existing Trans File`** opent het overzichtsscherm *Edit / Create
  Translation files*. Daar:
  - **`Open`** — een bestaande lijst inlezen. Bij het inlezen wordt op `;` gesplitst;
    is het eerste veld een getal, dan is dat het ID, anders komt de regel binnen met ID 0.
    Extra kolommen worden genegeerd.
  - **`Edit ID's`** — hetzelfde conflictscherm als bij *Update Translation In Code*.
  - **`Save`** — schrijft `ID;tekst` voor alle teksten uit code én bestand samen,
    gesorteerd op ID. Regels uit het bestand die niet (meer) in de code voorkomen
    blijven behouden.
- Teksten die enkel uit het bestand komen, worden in de lijst gemerkt met
  *(From File)* / *(In file)*.

**Volgorde die telt:** laad de bestaande lijst altijd vóór je *Update Translation In
Code* draait. Anders kent de tool bestaande ID's niet en deelt ze nieuwe uit.

## Hoe ID's worden toegekend

Bij *Update IDs* (in het conflictscherm):

- Teksten worden **gegroepeerd op identieke tekst**; elke groep krijgt één ID.
- **Zonder `Renew all IDs`**: alleen groepen met ID `0` of een ongeldig ID krijgen een
  nummer. De tool telt op vanaf *Start ID* en slaat elk nummer over dat al in gebruik
  is. Bestaande ID's blijven staan. **Dit is de normale werkwijze.**
- **Met `Renew all IDs`**: álles wordt hernummerd vanaf *Start ID*. Elke bestaande
  vertaling raakt los. Alleen doen als je bewust van nul herbegint.
- ID `0` betekent "nog niet toegekend" — je mag dus gerust met de hand
  `FC_TRANS(0,'tekst')` schrijven.

⚠ **De runtime heeft een bovengrens op het ID:** de vertaaltabel is
`ARRAY[1..Gp_uiMaxNrOfLanguageFileLines]` in de library-build die je referentieert, en de
leesfuncties testen strikt `<` die grens — het hoogste nummer is dus onbruikbaar. Alles
daarboven wordt bij het laden stil genegeerd en blijft Engels. Welke waarde je project
verwacht staat in zijn `GPL_Check` (`ME2220_CU`: 1500). Kies *Start ID* laag, hou het
aantal unieke teksten onder de grens, en controleer `q_dwMaxID` na het laden — zie
[helper-plc-runtime.md](helper-plc-runtime.md) en [helper-plc-project-wiring.md](helper-plc-project-wiring.md).

## De twee conflictsoorten

Het scherm *Update ID's / Resolve ID conflicts* toont ze naast elkaar. Je moet ze
oplossen voor je verder kan (of `Renew all IDs` aanvinken).

| Lijst | Betekenis | Oplossing |
|---|---|---|
| **Double ID conflicts** | hetzelfde ID staat bij verschillende teksten | vink de regel aan waarvan het ID **behouden** moet blijven; de andere teksten met dat ID gaan naar 0 en krijgen een nieuw nummer |
| **Double Txt conflicts** | dezelfde tekst heeft verschillende ID's | vink de regel aan met het ID dat je wil houden; alle instanties van die tekst krijgen dat ID |

- **`Select 'From file'`** vinkt in beide lijsten alles aan wat uit het ingelezen
  bestand komt. Dat is meestal de juiste keuze: bestaande ID's uit de vertaalde lijst
  winnen van wat er toevallig in de code staat.
- **`Refresh`** past je selectie toe en herberekent de conflicten. Herhaal tot beide
  lijsten leeg zijn.
- Pas dan `Update IDs`. Het scherm toont daarna een overzicht van oud → nieuw ID.

Ontstaan doen die conflicten vooral door: code kopiëren tussen projecten, twee mensen
die tegelijk een ronde draaien, of een handmatig getypt ID.

## Instellingen in het project

De add-in maakt bij de eerste start een programma **`AUT_TranslationHelper_Settings`**
in de projectwortel. De inhoud is één commentaarblok met directieven:

```
(*

#TranslationInfo
  Date : Wednesday, July 8, 2026 1:01:42 PM
  Project : ME2220_CU_4.2.1.1
  Number of texts : 922


#Exclude
  AUT_Diagnostics_V1.0.0.7
  AUTOMOTION.MOTION
  Project Information
```

- **`#Exclude`** — elke regel eronder is de **exacte naam** van een object dat niet
  gescand wordt. Sluit je een map of library uit, dan valt de hele onderliggende boom
  weg. Hier zet je libraries, templates en gegenereerde code in. De settings-POU zelf
  staat altijd automatisch in de uitsluitlijst.
- **`#TransFunction=FC_TRANS`** — overschrijft de naam van de wrapper-functie waarop de
  tool detecteert en die ze schrijft. Alleen nodig als een project een eigen
  vertaalfunctie heeft.
- **`#TranslationInfo`** — wordt door de tool zelf geschreven (datum, projectnaam,
  aantal teksten) bij elke *Update Translation In Code*. Puur informatief.

⚠ **Let op bij `#TransFunction`:** de tool leest de directieve wel, maar schrijft ze
**niet terug** wanneer ze de POU herschrijft — na een *Update Translation In Code* staat
er alleen nog `#TranslationInfo` en `#Exclude`. Gebruik je een afwijkende
vertaalfunctie, controleer die regel dan na elke ronde en zet ze opnieuw. Hetzelfde
geldt voor eigen commentaar dat je in die POU zou zetten: het overleeft de rewrite niet.
