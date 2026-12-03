# Hoe vertaling in een project hangt

Patronen zoals ze in het referentieproject `ME2220_CU` staan, geabstraheerd. **De namen
zijn projectspecifiek — het patroon is wat je overneemt.**

## 1. De aanroepketen

```
PRG_FileHandling            (trage/bestands-PRG, elke cyclus)
├─ Init(): stap 2  → PRG_Translations.Init()          // zet i_xExecuteLoad, laadt bij opstart
├─ PRG_Translations(i_stDiagnostics := G_stDiagnostics,
│                   i_sRequestLanguage := PCComm.InterfaceS[1])   // taalkeuze komt van de PC/HMI
└─ GPL_Check()                                        // zie §6
```

- `PRG_Translations` draait **elke cyclus** mee; de CASE-keten binnenin doet het werk
  alleen bij een taalwissel (zie [helper-plc-runtime.md](helper-plc-runtime.md)).
- De **gevraagde taal komt van buiten** als een gewone interfacestring (bij CU:
  `PCComm.InterfaceS[1]` uit de PD3Control-communicatie met het PC-programma).
- Zet de vertalingen **vroeg in de initketen** — voor alles wat teksten opbouwt.

## 2. De adapter in een GVL

```iecst
// GVL_Program_Variables
G_fbTranslationITF : FB_TranslationInterfaces;
```

en één keer koppelen bij het initialiseren (bij CU in `PRG_Main.UpdateStructs`, dat elke
cyclus loopt):

```iecst
G_ifErrorTranslate := G_fbTranslationITF;
```

Zo krijgt het foutsysteem (AUT_Error) zijn vertaler zonder de translation-library te
kennen. Zie de methodetabel in [helper-plc-runtime.md](helper-plc-runtime.md).

## 3. Fouttekstenr: één CASE per foutenum

```iecst
METHOD TranslateError : DIAGSTRING
VAR_INPUT i_etError : ET_UserError; END_VAR

CASE i_etError OF
    ET_UserError.NoError                          : TranslateError := '';
    ET_UserError.E001_GCodeMotion_stopped         : TranslateError := FC_TRANS(808,'GCodeMotion stopped because not busy');
    ET_UserError.E003_External_Stop               : TranslateError := FC_TRANS(117,'External stop');
    …
END_CASE
```

Aangeroepen vanuit `FB_TranslationInterfaces.GetErrorText`, gefilterd op
`i_stSource.uiSourceID` zodat elke bron zijn eigen tekstentabel houdt. Deze POU is één
groot blok `FC_TRANS`-teksten — precies wat de add-in vanzelf onderhoudt.

## 4. De HMI-cache: decodeer één keer, niet overal

Decoderen kost tijd, en de HMI-structs mogen niet elke cyclus herschreven worden. Daarom
een tabel met vaste plaatsen, geïndexeerd door een enum:

```iecst
{attribute 'qualified_only'}
{attribute 'strict'}
TYPE ET_TransStrings : (
    Unknown := 0,
    FB_Messagebox_sTitle,
    FB_Messagebox_sMessage,
    PCCOMM_Stat_sStatus,
    PCCOMM_Stat_sError,
    lastElement );
END_TYPE
```

met drie arrays in de GVL:

| Array | Inhoud |
|---|---|
| `G_asTransStrings[]` | de **gecodeerde** tekst, geschreven door de applicatiecode |
| `G_asLastTransStrings[]` | vorige waarde, enkel voor verandering-detectie |
| `G_asTranslatedStrings[]` | het **gedecodeerde** resultaat |

De verwerking staat in één methode die elke cyclus loopt:

```iecst
FOR i:=1 TO ET_TransStrings.lastElement DO
    IF (G_asLastTransStrings[i]<>G_asTransStrings[i]
        OR (G_asTranslatedStrings[i]='' AND G_asLastTransStrings[i]<>'')) THEN
        G_asTranslatedStrings[i] := FC_GetText(G_asTransStrings[i]);
        G_asLastTransStrings[i]  := G_asTransStrings[i];
    END_IF
END_FOR

// pas daarna, en enkel bij verschil, naar de HMI-structs
IF (G_asTranslatedStrings[ET_TransStrings.PCCOMM_Stat_sStatus] <> PCComm.Stat.sStatus) THEN
    PCComm.Stat.sStatus := G_asTranslatedStrings[ET_TransStrings.PCCOMM_Stat_sStatus];
END_IF
```

**De cache invalideren bij een taalwissel** — anders blijft alles in de oude taal staan:

```iecst
IF (g_xUpdateTransStrings) THEN
    g_xUpdateTransStrings := FALSE;
    FOR i:=1 TO ET_TransStrings.lastElement DO G_asLastTransStrings[i] := ''; END_FOR
END_IF
TransStrings();
```

`g_xUpdateTransStrings` wordt gezet door `PRG_Translations` na een geslaagde laadactie.
Schrijf je nieuwe code, overweeg dan `FB_TranslationManager.AddLanguageUpdatedListener`
(pointer naar een eigen UINT-teller) in plaats van een globale vlag.

Voeg je een nieuwe HMI-tekst toe, dan komt er dus **één enum-waarde en één kopieerregel**
bij — niet een `FC_GetText` verspreid door de code.

## 5. Idiomen die uit de codering volgen

- **Bewaar de gecodeerde vorm, decodeer bij het tonen.** De retentieve foutenlijst bewaart
  `<id>tekst` en decodeert elke cyclus:
  ```iecst
  G_stErrorList.astError[i].sError := FC_GetText(G_stRetain.astErrorList[i].sError);
  ```
  Daardoor volgt een fout van gisteren de taal van vandaag.
- **Gecodeerde strings mag je vergelijken.** De codering is deterministisch, dus dit is
  een taalonafhankelijke test op "welke melding":
  ```iecst
  IF (PRG_CNC.q_sError = FC_TRANS(75,'Aborted')) THEN
  ```
- **Diagnose en logging altijd via `FC_GetTextNoTrans`:**
  ```iecst
  fbDiagMain(i_sName := FC_GetTextNoTrans(FC_TRANS(894,'MAIN')), i_stDiagnostics := G_stDiagnostics);
  fbDiag.AddToList(FC_GetTextNoTrans(sStatus));
  ```
  Het standaard `sStatus`-property-patroon in onze FB's doet dat al.
- **Infrastructuur-POU's krijgen `(*NOTRANSPOU*)`** als eerste teken van de declaratie —
  bij CU o.a. `PRG_FileHandling` en zijn `Init`/`GPL_Check`. Daar staan paden,
  gebruikersnamen en wachtwoorden in, geen operatorteksten.

## 6. `GPL_Check` — de bewaker op de bibliotheekconstanten

De GPL-waarden van de libraries zijn **compile-time constanten per library-build**, geen
projectinstelling. Om te vermijden dat een project stil op een verkeerde build draait,
staat er in `PRG_FileHandling` een methode die elke cyclus de verwachte waarden test en
bij afwijking een fout zet:

```iecst
//AUT_TRANS
ELSIF (Gp_uiTransStringsMaxLength    <> 300 ) THEN SetError(… i_sExtendedMsg:='Gp_uiTransStringsMaxLength' …);
ELSIF (Gp_uiMaxNrOfLanguageFileLines <> 1500) THEN SetError(… i_sExtendedMsg:='Gp_uiMaxNrOfLanguageFileLines' …);
```

Neem dat over in elk project: het is de enige plek waar zwart op wit staat welke
tekstlengte en hoeveel StringID's je project nodig heeft.

⚠ **Controleer of de verwachte waarden overeenkomen met de library die je effectief
referentieert.** In de werkkopie van `AUT_Translation_V1.1.1.7` staat
`Gp_uiTransStringsMaxLength = 299` en `Gp_uiMaxNrOfLanguageFileLines = 500`, terwijl
`ME2220_CU` 300 en 1500 verwacht — en dat project telt 922 teksten, dus het heeft die
1500 ook echt nodig. Klopt het paar niet, dan zet `GPL_Check` elke cyclus
`E002_GPL_Check`, en teksten met een ID boven de grens blijven stil onvertaald.
