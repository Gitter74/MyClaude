# Codeconventies voor vertaalbare ST-code

Alles hieronder gaat over Structured Text in een project dat de library
`AUT_Translation` gebruikt. De add-in schrijft het meeste zelf; wat ze **niet** kan staat
met ⚠.

**Lees eerst het formaat in [helper-plc-runtime.md](helper-plc-runtime.md).** Kort: `FC_TRANS`
*vertaalt niet, maar codeert* — het maakt `<716>Start load language {1}`. De vertaling en
het invullen van `{n}` gebeuren pas bij het **decoderen** met `FC_GetText` /
`FC_GetTextNoTrans`. Alle regels hieronder volgen daaruit.

## De keten in één regel

```
FC_TRANS(id,'tekst')  →  FC_MakeText_EXT{N}(…, var)  →  FC_GetText…()  →  scherm
   coderen                  variabelen aanplakken         decoderen
```

## De functies

### `FC_TRANS(<id>, '<basistekst>')`

Koppelt een literal aan zijn StringID en codeert hem. Dit is wat de add-in schrijft:

```iecst
sStatus := FC_TRANS(743,'Load done');
```

- De **basistekst blijft in de code staan** en is meteen de fallback (taal 0, en ook bij
  een ontbrekende of niet-geladen vertaling).
- Je mag dit met de hand toevoegen met **ID 0**: `FC_TRANS(0,'Nieuwe melding')`. De
  volgende *Update Translation In Code* geeft er een echt nummer aan.
- ⚠ **De returnwaarde is geen toonbare tekst.** Zet ze nooit rechtstreeks op de HMI, in
  een bestand of op een socket — dan verschijnt `<743>Load done`.
- De naam van de functie is per project instelbaar met `#TransFunction=` in
  `AUT_TranslationHelper_Settings` (standaard `FC_TRANS`); de tool detecteert op die naam.

### `FC_MakeText{N}` versus `FC_MakeText_EXT{N}`

Twee verschillende dingen met bijna dezelfde naam:

| | herkomst | doet |
|---|---|---|
| `FC_MakeText{N}` | algemene string-helper, **niet** uit `AUT_Translation` | vult `{1}`,`{2}`… **meteen** in op de tekst die je meegeeft |
| `FC_MakeText_EXT{N}` | `AUT_Translation` | **plakt** de variabelen als extra delen achter de gecodeerde tekst (`…\|var1\|var2`); het invullen gebeurt pas bij het decoderen |

Daarom is `_EXT` geen cosmetische variant: gebruik je de gewone `FC_MakeText{N}` op een
`FC_TRANS`-resultaat, dan bak je de variabele in de gecodeerde string vóór de vertaling.
De vertaalde zin kan de woordvolgorde dan niet meer omdraaien en de `<ID>`-tag raakt
beschadigd.

```iecst
// fout
sStatus := FC_MakeText1(FC_TRANS(716,'Start load language {1}'), sNaam);
// juist
sStatus := FC_MakeText_EXT1(FC_TRANS(716,'Start load language {1}'), sNaam);
```

Regels:

- **Staat er een `FC_TRANS(` in de argumenten → `_EXT`.** Ook wanneer de al gecodeerde
  tekst ergens anders vandaan komt (een vertaalde globale, de returnwaarde van een
  functie die codeert).
- Naamgeving: `_EXT` komt **tussen** `FC_MakeText` en het cijfer.
  `FC_MakeText2` → `FC_MakeText_EXT2`. Het cijfer (= aantal variabelen, max 9) blijft.
- ⚠ **De add-in doet dit niet.** Ze schrijft altijd `FC_MakeText{N}`. Loop dit na elke
  ronde waarin concats zijn omgezet of `FC_TRANS` in een MakeText terechtkwam, zelf na.
- **Haal `_EXT` nooit automatisch weg.** Een `_EXT` zonder zichtbare `FC_TRANS` kan
  perfect kloppen. Enkel *Remove Translation From Code* mag opruimen.
- Gebruik nooit `CONCAT` / `MERGESTRINGS` voor tekst die de operator ziet: de
  woordvolgorde ligt dan vast in de code. De add-in biedt bij het opstarten aan om alle
  concats om te zetten — laat dat gebeuren. Letterlijke stukken gaan in het sjabloon,
  niet-letterlijke worden `{n}`; bestaat een concat **uitsluitend** uit literals, dan
  worden ze allemaal als variabele behandeld.

### `FC_GetText` / `FC_GetTextNoTrans` / `FC_GetTextFromHMI` / `FC_TransDirect`

Dit is de **verplichte laatste stap** vóór de tekst het systeem verlaat.

| Functie | Doet |
|---|---|
| `FC_GetText(s)` | decodeert **en vertaalt** → de tekst voor de operator |
| `FC_GetTextNoTrans(s)` | decodeert **zonder te vertalen** → de basistekst, met `{n}` ingevuld |
| `FC_GetTextFromHMI(s)` | zet HMI-formaat (STRING/WSTRING) om naar codeformaat |
| `FC_TransDirect(id, base)` | slaat de codering over en geeft meteen toonbare tekst; enkel waar je geen `{n}` of nesting nodig hebt |

**Gebruik `FC_GetTextNoTrans` voor alles wat niet naar het scherm gaat**: diagnoselijst,
logbestanden, telegrammen naar een MES of lijnbesturing. Zo blijft een logregel
taalonafhankelijk *en* raakt hij zijn `<ID>`-tag kwijt. Typisch patroon uit een
`sStatus`-setter:

```iecst
IF (sLastStatus <> sStatus) THEN
    fbDiag.AddToList(FC_GetTextNoTrans(sStatus));
    sLastStatus := sStatus;
END_IF
```

⚠ Ook deze zet de add-in **niet** automatisch; die zet je zelf.

## De drie NOTRANS-markers

| Marker | Waar | Effect |
|---|---|---|
| `(*NOTRANS*)` | direct achter een literal: `'CU.plc'(*NOTRANS*)` | die ene literal wordt nooit vertaald |
| `(*NOTRANSBLOCK*)` … `(*/NOTRANSBLOCK*)` | rond een stuk code | alle literals ertussen worden overgeslagen |
| `(*NOTRANSPOU*)` | ergens in de declaratie of de code van een POU | de hele POU wordt overgeslagen |

Gebruik ze voor bestandsnamen, extensies, protocolcodes, G-codes, taalcodes,
sleutelwoorden en formaatstrings — alles wat toevallig tekst *is* maar geen tekst
*betekent*:

```iecst
fbTranslationManager.i_sFileExtention := 'txt'(*NOTRANS*);
IF (sLastLanguage = 'EN'(*NOTRANS*)) THEN
```

De markers blijven staan; de tool herkent ze en laat ze met rust. In de add-in staan ze
onder het menu **Markers** (kopieert naar het klembord). De POU-marker zet je makkelijker
door het vinkje van de POU in de boom uit te zetten.

## Wat de scanner wél en niet ziet

**Wel:** literals `'…'` in de **code** van programma's, FB's, functies, acties, methodes
en property-accessors; `$'` als escape; teksten binnen `AddToList(...)`/`FbDiag(...)` en
binnen concats (apart gemarkeerd, wegfilterbaar in de lijst).

**Niet:**
- ⚠ **initwaarden in het declaratieblok** — `sTekst : STRING := 'Fout';` wordt niet
  gevonden. Wil je die tekst vertaalbaar, zet hem dan in de code.
- ⚠ **niet-ST-POU's** (FBD, LD, SFC-transities).
- teksten in **visualisaties** (die lopen via de textlists van Machine Expert zelf).
- alles in commentaar — commentaar wordt gemaskeerd vóór het zoeken, op de
  NOTRANS-markers na.
- objecten die in `#Exclude` staan.

## Schrijfregels voor de programmeur

- **Gereserveerde tekens: `<` `>` `|` `{` `}`.** Ze sturen de codering aan. Een `|` in een
  basistekst wordt bij het decoderen als scheiding tussen tekstdelen gelezen en breekt de
  zin. `{` en `}` alleen gebruiken als echte plaatshouder `{1}`, `{2}`, …
- **Blijf onder `Gp_uiTransStringsMaxLength`** (~300 tekens) voor de **hele** gecodeerde
  tekst: `<ID>` + basistekst + alle aangeplakte variabelen samen. Wat er niet in past
  wordt zonder waarschuwing afgekapt. Vergeet niet dat vertalingen doorgaans langer zijn
  dan het Engels. De tool markeert literals boven 255 tekens apart.
- **Houd StringID's onder `Gp_uiMaxNrOfLanguageFileLines`** — de grootte van de
  vertaaltabel in de library-build die je referentieert (welke waarde je project
  verwacht, staat in zijn `GPL_Check`). Een taalbestandregel met een hoger ID wordt stil
  genegeerd en die tekst blijft Engels. Zie de `q_dwMaxID`-controle in
  [helper-plc-runtime.md](helper-plc-runtime.md).
- **Eén zin = één literal.** Splits geen zin over meerdere strings die je aan elkaar
  plakt; de vertaler ziet dan losse fragmenten zonder context.
- **Variabel deel = `{1}`**, nooit een apart tekstje.
- **Zelfde zin, zelfde ID.** Identieke teksten in het hele project delen automatisch één
  ID en dus één vertaling. Moet het ergens anders klinken, schrijf het dan anders.
- **Zet eenheden en codes buiten de vertaalbare tekst** of markeer ze met `(*NOTRANS*)`.
- **Vermijd diep nesten van `FC_TRANS`/`FC_GetText` in één expressie**: er zijn 20 interne
  instanties; raken die op, dan komt er een lege string terug in plaats van een fout.
