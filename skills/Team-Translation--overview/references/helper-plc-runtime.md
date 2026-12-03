# De runtime-kant: library `AUT_Translation`

Geverifieerd tegen **`AUT_Translation_V1.1.1.7_ME2.2.2.library`** (Automotion NV).

De library werkt met **uitgestelde vertaling**: `FC_TRANS` vertaalt niet, ze *codeert*.
Pas op het moment dat de tekst getoond wordt, decodeert `FC_GetText` (of
`FC_GetTextNoTrans`) hem naar leesbare tekst. Dat verklaart alle conventies in
[helper-plc-code-conventions.md](helper-plc-code-conventions.md) — lees eerst dit hoofdstuk, dan volgt de rest
vanzelf.

## Het formaat van een `TRANSLATIONSTRING`

`TRANSLATIONSTRING` is `STRING(Gp_uiTransStringsMaxLength)` = **`STRING(299)`**. Zolang
een tekst onderweg is, staat er niet de zichtbare tekst in, maar een gecodeerde vorm:

```
FC_TRANS(716,'Start load language {1}')
   →  <716>Start load language {1}

FC_MakeText_EXT1( FC_TRANS(716,'Start load language {1}'), 'CU.plc' )
   →  <716>Start load language {1}|CU.plc

FC_GetText( … )   →  "Taal laden gestart CU.plc"      (vertaald, {1} ingevuld)
FC_GetTextNoTrans( … ) → "Start load language CU.plc" (basistekst, {1} ingevuld)
```

- `<` en `>` (`Gp_byStartMarker` / `Gp_byEndMarker`) omsluiten het **StringID** in
  decimale cijfers; daarachter staat de **basistekst**.
- `|` (`Gp_bySeparator`) scheidt de **variabele delen** die er achteraan geplakt zijn.
- `{1}`…`{n}` blijven staan tot het decoderen; **daar** worden ze pas door de delen
  vervangen.

**Gevolg:** een `TRANSLATIONSTRING` is geen toonbare tekst. Gaat hij ongedecodeerd naar
de HMI, een bestand of een socket, dan ziet de klant `<716>Start load language {1}|CU.plc`.
Dat is precies de fout die je krijgt als je `FC_GetText`/`FC_GetTextNoTrans` vergeet.

## Wat er in de library zit

| Object | Rol |
|---|---|
| `FC_Trans(i_dwStringID, i_sBaseString) : TRANSLATIONSTRING` | **codeert**: `<ID>` + basistekst |
| `FC_MakeText_EXT1..9` | plakken `\|var1\|var2…` achter een gecodeerde tekst (géén directe substitutie) |
| `FC_GetText(s)` | **decodeert + vertaalt** (`GetText(..., i_xTranslate:=TRUE)`) |
| `FC_GetTextNoTrans(s)` | **decodeert zonder te vertalen** → de basistekst, met `{n}` ingevuld |
| `FC_GetTextFromHMI(s)` | zet HMI-formaat om naar codeformaat (STRING vs WSTRING, via `Gp_xVijeoIsWstring`) |
| `FC_TransDirect(id, base)` | **slaat de codering over**: zoekt meteen de vertaling op en geeft toonbare tekst terug (of de basistekst) |
| `FB_TranslationManager` | laadt de taalbestanden in de globale tabel |
| `GVL_Translation` | `G_asTranslationList`, `G_uiActiveLanguage`, `G_uiLoadedLanguage`, … |
| `GPL_Translation` | alle grenzen en tekens als `VAR_GLOBAL CONSTANT` |
| `FB_TranslationOptimised` (private) | de eigenlijke motor: `Trans`, `AnalyseString`, `GetText` |
| `FB_Error_TRANS`, `FC_GetErrorText_TRANS`, `ET_Error_TRANS` | de fouttak (AUT-foutsysteem) |
| `TRANSLATIONSTRING` / `TRANSLATIONWSTRING` | `STRING(299)` / de grootste WSTRING die daarin past |

⚠ **`FC_MakeText{N}` zonder `_EXT` zit niét in deze library** — dat is een algemene
string-helper uit een andere lib. Zie de `_EXT`-regel in
[helper-plc-code-conventions.md](helper-plc-code-conventions.md).

`FC_Trans` en `FC_GetText*` zijn functies en kunnen geen toestand houden; ze lenen een
instantie uit `G_afbTranslationIntern[1..20]` en zetten `i_uiBeingUsed` als slot. Is er
geen enkele vrij (diep geneste aanroepen in één cyclus), dan komt er een **lege string**
terug — de lus eindigt gewoon zonder resultaat.

## Grenzen (`GPL_Translation`, `VAR_GLOBAL CONSTANT`)

⚠ **Deze waarden horen bij een library-build, niet bij je project.** Ze staan als
`VAR_GLOBAL CONSTANT` ín `AUT_Translation` — je kan ze niet per project overschrijven, en
verschillende builds hebben verschillende waarden. Overal in de code staat een
uitgecommentarieerde `(*GPL_Translation_Klant.*)`-prefix: er hebben klantspecifieke
varianten bestaan. **Elk project legt daarom in zijn `GPL_Check` vast welke waarden het
verwacht** — zie [helper-plc-project-wiring.md § GPL_Check](helper-plc-project-wiring.md#6-gpl_check--de-bewaker-op-de-bibliotheekconstanten).

Onderstaande kolom is wat er in de werkkopie van **v1.1.1.7** staat; `ME2220_CU` verwacht
in zijn `GPL_Check` 300 en 1500. **Ga dus altijd kijken wat de build die jij
referentieert er zelf van maakt.**

| Constante | v1.1.1.7 | Betekenis |
|---|---|---|
| `Gp_uiTransStringsMaxLength` | **299** | totale lengte van tekst **inclusief** `<ID>`-tag en alle aangeplakte variabelen; wat er niet in past wordt afgekapt |
| `Gp_uiMaxNrOfLanguageFileLines` | **500** | grootte van de vertaaltabel = **de hoogst bruikbare StringID** |
| `Gp_uiMaxNrOfStringParts` | 30 | aantal delen waarin één tekst uiteen mag vallen bij het decoderen |
| `Gp_uiMaxNrOfLanguages` | 10 | grootte van `i_asLanguageInfo` |
| `Gp_uiMaxNrOfReadLinesPerCycle` | 10 | leestempo tijdens het laden |
| `Gc_uiNrOfFbTranslationIntern` | 20 | pool voor herbetreding |
| `Gp_byStartMarker` / `EndMarker` / `Separator` / `OpenBracket` / `CloseBracket` | `<` `>` `\|` `{` `}` | de gereserveerde tekens |
| `Gp_xVijeoIsWstring` | FALSE | of de HMI in WSTRING werkt |

Wil je meer teksten of langere strings dan de build aankan, dan is dat een **wijziging
aan de library** (nieuwe build met andere constanten), niet een instelling.

### De gevolgen van `Gp_uiMaxNrOfLanguageFileLines`

`FB_TranslationManager.ProcessReadLine` doet:

```iecst
IF (dwID>0) AND ((dwID+dwIdOffset)<=Gp_uiMaxNrOfLanguageFileLines) THEN
    G_asTranslationList[dwID] := sValue;
ELSE
    uiOutOfBoundID := uiOutOfBoundID+1;      // stille teller, geen uitgang
END_IF
```

- Een regel met ID 0 of een ID boven de grens wordt **stil weggegooid**. Die tekst blijft
  gewoon Engels, zonder fout, zonder waarschuwing — `uiOutOfBoundID` is een interne
  variabele, geen uitgang.
- Controleer na het laden de uitgang **`q_dwMaxID`** (hoogste geladen ID) tegen het aantal
  teksten dat de PC-tool rapporteert in `AUT_TranslationHelper_Settings`
  (`Number of texts`). Wijken die af, dan valt een deel van je project buiten de tabel.
- ⚠ **Off-by-one:** de loader aanvaardt `dwID <= Gp_uiMaxNrOfLanguageFileLines`, maar
  `FC_AUT_TRANS_GetTranslationLen` en `FC_AUT_TRANS_GetTranslationPointer` testen strikt
  `i_dwStringID <` diezelfde grens. **De hoogste ID wordt wel geladen maar nooit
  teruggegeven.** Blijf er één onder.
- Vertalen gebeurt alleen als `G_uiLoadedLanguage = G_uiActiveLanguage`. Zolang een laadactie
  bezig is of mislukt, valt alles terug op de basistekst.

## Taalbestanden

Het pad stelt de aanroeper volledig zelf samen:

```
<i_sDirName><i_asLanguageInfo[n].sLanguageFilename>.<i_sFileExtention>
```

Onze conventie (uit het voorbeeldproject):

```
Languages/<taalcode>/<projectnaam>.plc.txt      bv. Languages/nl/CU.plc.txt
```

- relatief t.o.v. de standaard bestandsmap van de controller;
- inhoud: één regel per tekst, `ID;vertaalde tekst`;
- de scheiding staat per taal in `ST_LanguageInfo.sSeperator`. **De default in de struct
  is `'|'`; wij zetten hem expliciet op `';'`** — logisch, want `|` is intern het
  scheidingsteken tussen tekstdelen;
- alles vóór het eerste scheidingsteken is het ID, alles erna de tekst (een tweede
  scheidingsteken in de regel hoort dus gewoon bij de tekst);
- **taal 0 = basistaal**: er wordt niets geladen en de literals uit de code worden
  getoond (bij ons Engels).

`i_stExt.xNew := FALSE` laadt een bestand **bij** de bestaande lijst in plaats van ze te
vervangen (meerdere bestanden in één tabel, met ID-offset). Ons referentiepatroon
gebruikt dat niet.

## `FB_TranslationManager` — in- en uitgangen

| Ingang | |
|---|---|
| `i_xEnable`, `i_xExecuteLoad` | vrijgave en laadopdracht (flank-handshake) |
| `i_sDirName`, `i_sFileExtention` | map en extensie |
| `i_asLanguageInfo[1..10]` | per taal: `sLanguageFilename`, `xWString`, `sSeperator` |
| `i_uiActiveLanguage` | 0 = basistekst |
| `i_stDiagnostics`, `i_xLoggingActive` | diagnose |
| `i_stExt` | `xNew` (nieuw laden of toevoegen) |

| Uitgang | |
|---|---|
| `q_xActive`, `q_xBusy` | |
| `q_xLoadDone`, `q_xError` | resultaat van de laadactie |
| `q_uiLoadedLanguage` | → naar `GVL_Translation.G_uiActiveLanguage` |
| **`q_dwMaxID`** | hoogste geladen ID — gebruik dit als controle (zie hierboven) |
| `q_sStatus`, `q_stErrorInfo` | status/fout |

**Verbruikers verwittigen bij een taalwissel** kan netjes via
`AddLanguageUpdatedListener(i_puiCallBackWhenUpdated : POINTER TO UINT)`: je geeft het
adres van een eigen UINT-teller mee (max 50 listeners), die bij elke taalupdate wordt
opgehoogd. Verkies dat boven een globale vlag als je nieuwe code schrijft. Teksten die je
één keer bij init opbouwt en cachet blijven anders in de oude taal staan.

## Het aanstuurpatroon (`PRG_Translations`)

Skelet zoals in het voorbeeldproject, geabstraheerd. **`CU.plc`, `Languages/` en de
taalcodes zijn projectspecifiek.**

```iecst
fbTranslationManager(
    i_xLoggingActive := TRUE,
    i_stDiagnostics  := i_stDiagnostics);

CASE uiStepNr OF
0:  // Taalwissel gevraagd?
    IF (i_sRequestLanguage <> sLastLanguage) THEN
        fbTranslationManager.i_asLanguageInfo[1].sLanguageFilename := '<naam>.plc'(*NOTRANS*);
        sLastLanguage := i_sRequestLanguage;
        IF (sLastLanguage='EN'(*NOTRANS*) OR sLastLanguage='en'(*NOTRANS*) OR sLastLanguage=''(*NOTRANS*)) THEN
            fbTranslationManager.i_uiActiveLanguage := 0;      // basistaal, geen bestand
        ELSE
            fbTranslationManager.i_uiActiveLanguage := 1;
        END_IF
        uiStepNr := 50;
    END_IF

50: // Bron instellen en laden starten
    fbTranslationManager.i_sDirName       := FC_MakeText2('{1}{2}/','Languages/'(*NOTRANS*),sLastLanguage);
    fbTranslationManager.i_sFileExtention := 'txt'(*NOTRANS*);
    fbTranslationManager.i_asLanguageInfo[1].xWString   := FALSE;
    fbTranslationManager.i_asLanguageInfo[1].sSeperator := ';';
    fbTranslationManager.i_xEnable      := TRUE;
    fbTranslationManager.i_xExecuteLoad := TRUE;
    uiStepNr := 100;

100: // Resultaat
    IF (fbTranslationManager.q_xLoadDone) THEN
        GVL_Translation.G_uiActiveLanguage := fbTranslationManager.q_uiLoadedLanguage;
        uiStepNr := 200;
    ELSIF (fbTranslationManager.q_xError) THEN
        uiStepNr := 200;
    END_IF

200: // Handshake lossen + verbruikers verwittigen
    fbTranslationManager.i_xExecuteLoad := FALSE;
    IF (fbTranslationManager.q_xLoadDone=FALSE AND fbTranslationManager.q_xError=FALSE) THEN
        g_xUpdateTransStrings := TRUE;   // of: AddLanguageUpdatedListener gebruiken
        uiStepNr := 300;
    END_IF

300: // Rustpauze (10 s) en terug naar 0
END_CASE
```

Aandachtspunten:

- **De laad-handshake moet gelost worden**: `i_xExecuteLoad` weer op FALSE tot
  `q_xLoadDone` én `q_xError` weg zijn, anders blijft de keten hangen.
- **Mislukt laden valt terug op de basistaal.** Normaal gedrag; log het wel.
- De keten draait door met een vertraging, zodat een taalwissel altijd opgepikt wordt
  zonder op de schijf te blijven pollen.

## De interface-adapter (`FB_TranslationInterfaces`)

Onze libraries (AUT_Error, AUT_Diagnostics, …) mogen `AUT_Translation` niet kennen. Ze
vertalen via interfaces; het project levert één FB die die implementeert en doorschakelt:

```iecst
FUNCTION_BLOCK FB_TranslationInterfaces IMPLEMENTS IF_Translate, IF_ErrorTranslate, IF_ErrorText
```

| Methode | Body |
|---|---|
| `GetText(i_sOrigTxt)` | `FC_GetText(i_sOrigTxt)` |
| `GetTextNoTrans(i_sOrigTxt)` | `FC_GetTextNoTrans(i_sOrigTxt)` |
| `GetTextFromHMI(i_sOrigTxt)` | `FC_GetTextFromHMI(i_sOrigTxt)` |
| `MakeText2(i_sText, i_sVar1, i_sVar2)` | `FC_MakeText_EXT2(...)` — **altijd de `_EXT`-variant**, de inputs zijn per definitie al gecodeerd |
| `MakeText3(...)` | `FC_MakeText_EXT3(...)` |
| `GetErrorText(i_dwErrorNumber, i_stSource)` | eigen fouttekstvertaling, gefilterd op `i_stSource.uiSourceID` |

De instantie komt in een globale variabelenlijst en wordt aan de libraries doorgegeven.
Voeg je een `MakeText{N}` toe voor een ander aantal argumenten, gebruik dan opnieuw de
`_EXT`-variant.

## Openstaand punt: WSTRING / Unicode

`TRANSLATIONWSTRING`, `i_asLanguageInfo[].xWString`, `ProcessReadLine_w` en de
`.wtxt`-extensie bestaan, maar de detectie staat in ons referentiepatroon
**uitgeschakeld**:

> *"Not able to make the switch yet between pc and plc comm string vs wstring (TG 31/03/2026)"*

Zolang dat zo is: `xWString := FALSE` en extensie `txt`. Tekens buiten de STRING-tekenset
(Cyrillisch, Chinees) kunnen dus nog niet. Let op dat `TRANSLATIONWSTRING` maar
`299/2-1` tekens groot is — een WSTRING-taalbestand kan dus kortere teksten aan.
