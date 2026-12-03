# Het AUT-foutsysteem

Hoe foutafhandeling werkt in de Automotion-libs (`AUT_Error`). Voor verpakking/versie: [conventions.md](conventions.md). **Volledige achtergrond (SOURCES-registry, API-details, migratie-recepten): [error-system.md](error-system.md).**

> **Het foutsysteem in een PROJECT gebruiken** (consumeren i.p.v. in een lib inbouwen) — hoe je een centrale error-handler opzet, eigen projectfouten opwerpt met `SetError`, en lib-fouten doorgeeft met `ForwardError`: **Engelstalige handleiding [error-system-in-project.md](error-system-in-project.md).**

> **⚠️ Versie-afhankelijk — lees eerst [AUT_Error 1.0.1.9 en FB_Error2](#aut_error-1019-en-fb_error2-bron-gelezen-2026-10-02).** De "latch"-uitleg hieronder is NIET bevestigd in de broncode van `AUT_Error 1.0.1.9` (de versie die project 52301 gebruikt): daar latcht niets en herpubliceert `LinkFeedback` niets. `q_xErrorSet` wordt er nooit TRUE.

## Kernmechaniek — SetError LATCHT, ClearError is verplicht

Elke foutwerpende FB heeft een `fbError` die `AUT_Error.FB_Error` uitbreidt.

- **`fbError.SetError(...)` / `fbError.ForwardError(...)` LATCHEN** de fout in de `FB_Error`-basis: een reeds-actieve fout wordt **niet** overschreven door een latere SetError.
- **`fbError.LinkFeedback(...)` herpubliceert die latch **elke cyclus** naar `q_xError` / `q_stErrorInfo`.
- **Gevolg:** een kale `q_xError := FALSE` in een idle-stap maskeert de boolean maar één scan — het **klaart de latch niet**, en `q_stErrorInfo` blijft de laatste fout eeuwig tonen.
- **Daarom MOET elke FB die via `fbError` opwerpt, `fbError.ClearError()` aanroepen op zijn reset-punt.**

### Het juiste clear-punt is per-FB (niet altijd "stap 0")

Match de vorm van de FB:

- **Sequence-FB waarvan de foutstap TERUGKEERT naar idle** (bv. FB_DriveParameters, 9999→0): clear in de **idle-stap**, guarded: `IF (q_xError) THEN fbError.ClearError(); END_IF`.
- **Sequence-FB waarvan de foutstap TERMINAAL is** (bv. FB_TranslationManager, 9999 keert nooit terug): clear in het **disable/reset-pad** (`IF i_xEnable=FALSE THEN … ClearError`), het enige bereikbare herstel.
- **Cyclische (geen state-machine) FB** (bv. FB_AnalogSensor config-fout, FB_ModbusClient comm-fout): clear in de **succes / voorwaarde-geldig-tak**.
- **Afgeleide FB die de basis z'n fbError deelt** (bv. FB_AUT_AXIS_TPL_LXM32S via FB_AUT_AXIS_TPL.ResetError): erft de clear van de basis — geen aparte clear nodig.

Canoniek voorbeeld: `FB_AUT_AXIS_TPL/Private/Errorhandling/ResetError()` = `ResetErrorList(); fbError.ClearError(); + reset STAT-struct`.

**Detectie bij een sweep:** tel per FB de echte `fbError.SetError`/`ForwardError` vs `ClearError`. Een FB die opwerpt maar nooit cleart is een bug. (Let op: `FB_AUT_ExceptionHandler` gebruikt het Schneider `TPL.FC_SetException`-systeem, niet AUT `fbError` → buiten scope.)

## SetError vs ForwardError

- **`SetError(enum, detail, __POUNAME(), __POSITION(), SOURCES.<SUFFIX>, ...)`** — een NIEUWE fout die híer ontstaat.
- **`ForwardError(0, iq_stTraj.q_stErrorInfo, __POUNAME(), __POSITION(), SOURCES.<SUFFIX>, 0)`** — een fout die uit een diepere AUT-lib komt, doorgegeven (behoudt de originele bron-info).

## `ERRORSTRING`-type

`LinkFeedback(i_rsError)` is `REFERENCE TO AUT_Error.ERRORSTRING` (een lange string). Dummies en echte `q_sError`-outputs die hieraan gelinkt worden **moeten `AUT_Error.ERRORSTRING`** zijn, niet een gewone `STRING` (anders "too short").

## Migratiepatroon (lib → nieuw foutsysteem)

Per gemigreerde lib:

1. **Enum `ET_Error_<SUFFIX>`** — auto-genummerd vanaf 1, namen = de fouttekst met spaties→underscore.
2. **`FC_GetErrorText_<SUFFIX>`** — CASE enum → originele tekst (centrale tekstbron).
3. **`FB_Error_<SUFFIX>`** — `INTERNAL EXTENDS AUT_Error.FB_Error IMPLEMENTS IF_ErrorText`, met `GetErrorText` + `FB_Init`.
4. **Dependency `AUT_Error`** toevoegen + een **`SOURCES.<SUFFIX>`-id** (uniek nummer) in AUT_Error.
5. **Refactor de foutsites:** vervang oude `SetError(sString)`/`q_xError:=TRUE`+tekst door `fbError.SetError(ET_Error_<SUFFIX>.X, detail, …)`; voeg `fbError` + `q_stErrorInfo`-output + `LinkFeedback` (bovenaan de hoofd-body) toe; zet `ClearError()` op het juiste punt.

Een `SUFFIX` volgt uit de namespace (bv. `AUT_TRAJ` → `TRAJ`, `AUT_SIMPLE_ROBOT` → `SIMPLEROBOT`).

## Bridge-patroon (grote lib met bestaande foutaccumulator)

Voor een lib met een intricate eigen foutstroom (veel FB's, accumulators, pointer-geregistreerde outputs) kan een volledige migratie in eerste instantie te duur lijken. Als **tussenstap** kan je **bridgen in plaats van migreren:** voeg één `q_stErrorInfo:AUT_Error.ST_ErrorInfo` toe aan de output-struct, maak een minimale `ET_Error_<SUFFIX>` (één generieke waarde) + FC + FB_Error, en overbrug in de hoofd-Update:

```iecst
fbError.LinkFeedback(i_rxError:=xDummyErr, i_rsError:=sDummyErr, i_rstErrorInfo:=q_stErrorInfo);
IF q_xError THEN
    fbError.SetError(ET_Error_<SUFFIX>.<Generic_error>, q_sErrorTxt, __POUNAME(), __POSITION(), SOURCES.<SUFFIX>);
ELSE
    fbError.ClearError();
END_IF
```

`LinkFeedback` gebruikt **dummy**-locals voor `i_rxError`/`i_rsError` zodat de bestaande `q_xError`/`q_sErrorTxt`-outputs behouden blijven; enkel `q_stErrorInfo` wordt bijgevuld. De bestaande fouttekst wordt de SetError-detail.

> **Let op — dit is een tussenstap, geen eindtoestand.** `AUT_Trajectories_PD` is zo eerst gebridged en daarna **alsnog volledig gemigreerd** (per-fout genummerde `ET_Error_TRAJ` + `FC_SetTrajError`/`FC_SetTrajErrorAdd` die nummer + info latchen). Momenteel scheept geen enkele AUT_*-lib een pure bridge. Kies bridge dus enkel als bewuste tijdelijke stap.

## Uitzondering: method-return-fouten

Sommige libs (bv. AUT_MPF) gebruiken **method-return-fouten** (`q_etError:ET_Error_MPF` + `q_sError` als VAR_OUTPUT van een *method*, niet van de FB). Daar past het fbError/FB_Error/ST_ErrorInfo/SOURCES-systeem NIET → breid het bestaande enum-return-patroon uit (centrale `FC_GetErrorText_<SUFFIX>`), zonder AUT_Error-dependency.

## AUT_Error 1.0.1.9 en FB_Error2 (bron gelezen 2026-10-02)

Gelezen in `AUT_Error_V1.0.1.9_ME2.2.2.library` (poort 52302); project 52301 (CombiLaser4020) refereert exact deze versie. Alles hieronder komt uit de broncode, niet uit gedrag op de machine.

### Opbouw
```
FB_Error_Base  (IMPLEMENTS IF_ClearError)   <- state, ClearError, LinkFeedback, q_xErrorSet/q_xErrorCleared
 ├─ FB_Error   : SetError(nr, info, POU, pos, source, prio)  + ForwardError(nr, errInfo, POU, pos, source, prio)
 │               + SetError_WithCustomErrorString(nr, tekst, info, ...)
 │               tekst komt uit i_ifErrorText.GetErrorText(source, nr)  -> FB_Error_<SUFFIX> uit de lib-migratie
 └─ FB_Error2  : SetError(nr, TEKST, info, POU, pos, source, prio)  + ForwardError(nr, TEKST, errInfo, POU, pos, source, prio)
                 zet bij elke aanroep i_ifErrorText:=0 -> GEEN tekstopzoeking; de aanroeper levert de tekst
```
`FB_Error2` is de variant voor een **PROJECT** (geen eigen `FB_Error_<SUFFIX>`/`FC_GetErrorText` nodig): enum = `ET_Error_PRG.<naam>`, bron = `SOURCES._PROGRAM`, tekst = `FC_TransP(<id>,'<tekst>')`.

Aanroep in een project (zo staat het in 52301):
```iecst
fbError.LinkFeedback(i_rxError:=0, i_rsError:=0, i_rstErrorInfo:=q_stErrorInfo);   // bovenaan, elke cyclus
fbError.SetError(ET_Error_PRG.Homing_interupted, FC_TransP(959,'Homing interupted'), sName, __POUNAME(), __POSITION(), SOURCES._PROGRAM);
//             enum                               tekst (i_sError)                    info   POU           positie        bron
fbError.ForwardError(<nr>, '', fbDiag.q_stErrorInfo, __POUNAME(), __POSITION(), SOURCES._PROGRAM, 100);
//                   nr   tekst  doorgegeven info                                                         prio
fbError.ClearError();
```

### Wat de code werkelijk doet (verschilt van de "latch"-uitleg hierboven)
- **Geen latch.** `_setError`/`_forwardError` overschrijven bij elke aanroep `refxError`, `refstErrorInfo`, `refsError`. De check "zelfde fout opnieuw → negeren" staat uitgecommentarieerd (`TG 17/04/2026`). Een tweede `SetError` met een andere fout **overschrijft** dus de eerste.
- **`LinkFeedback` herpubliceert niets.** Het zet alleen de `REFERENCE`-pointers (`refxError`, `refsError`, `refstErrorInfo`) naar de meegegeven variabelen (of naar interne `*_Local`-variabelen als je `0` meegeeft) en roept `_bitExecution` aan. De fout-state staat in de gelinkte variabelen zelf.
  - Gevolg: `q_xError:=FALSE` op een gelinkte bool **wist de bool echt** tot de volgende `SetError`. `q_stErrorInfo` en `q_sError` blijven wel staan tot `ClearError()`.
  - Gevolg: met `i_rxError:=0` is `q_xError` van de PRG géén outputbit van `fbError`; zet die zelf (project doet `q_xError:=TRUE` in de foutstap) of lees `fbError.q_xError` (property).
- **`ClearError()`** zet `refxError:=FALSE`, `refsError:=''`, wist `refstErrorInfo` met `SysMemSet`, roept `_setError(0,…)` (wist `stLastErrorInfo`) en zet het event `q_xErrorCleared`. Het haalt de fout **niet** uit de globale foutlijst (`G_ifErrorInfo`).
- **`i_byPriority` bepaalt de fout-bit:** `refxError := (i_byPriority < 100)`. Prioriteit **≥ 100 = waarschuwing**: `q_xError` blijft FALSE, de fout komt wel in de lijst, maar `OnAddError` wordt niet gevuurd. `ForwardError(…, 100)` in 52301 is dus een bewuste (of toevallige) "alleen loggen".
- **`SetError`/`ForwardError` bij `i_dwErrorNumber=0` én bron 0** (alleen `_setError`) = reset, geen fout.
- **`ForwardError`:**
  - `i_dwErrorNumber = 0` → neemt bron, nummer, tekst en info van `i_stErrorInfo` ongewijzigd over (`uiLevel+1`, `uiErrorID` blijft).
  - `i_dwErrorNumber > 0` → nieuw nummer + nieuwe bron; tekst = `i_sError` (leeg → het nummer als tekst, want `i_ifErrorText=0` bij `FB_Error2`); info = tekst (+ info) van de doorgegeven fout.
- **Globale lijst:** `G_ifErrorInfo.AddError(...)` (alleen als `i_xKeepLocal=FALSE`). `AddError` weigert een lege `sError`, dedupliceert op bron+nummer (verhoogt `uiErrorRaise`), en neemt een semafoor. Een cyclische `SetError` vult de lijst dus niet vol, maar kost elke scan een semafoor + lijstscan, en vuurt `OnAddError` elke keer (prio < 100). Daarom blijft "nooit cyclisch SetError/ClearError" een goede regel — om **belasting en event-spam**, niet vanwege een latch.
- **Tekstopbouw:** `q_sMsg = "<bronID>.<nummer>: <tekst> (<info>)"`; met `G_ifErrorTranslate` gekoppeld via `MakeText`.
- **`i_sIdentification`** (extra input van `FB_Error_Base`, bv. de asnaam) komt mee in de `ST_ErrorInfoLine`. `i_xKeepLocal` houdt de fout buiten de globale lijst. `LinkFeedback(…, i_xGlobalClear)` laat de globale lijst deze instance wissen.

### ⚠️ `q_xErrorSet` wordt nooit TRUE (bug in AUT_Error 1.0.1.9)
`FB_Error_Base.xSetErrorRaised` wordt in **geen enkele** methode op TRUE gezet (enkel gelezen in `_bitExecution`). `q_xErrorSet` blijft dus altijd FALSE. `q_xErrorCleared` werkt wel (gezet in `ClearError`, één `_bitExecution`-ronde TRUE; die loopt in `LinkFeedback`, dus tot de volgende `LinkFeedback`-aanroep).

- **Niet gebruiken als voorwaarde** zoals `IF (fbError.q_xErrorSet) THEN …` — de tak draait nooit. In 52301 staat dat patroon in **22 POU's** (o.a. `PRG_HomingCombi_*`, `PRG_Homing`, `PRG_PositionStamp`, `PRG_PC_Commands`, `PRG_SetAllClamps`): `IF (fbError.q_xErrorSet) THEN q_sStatus:=fbError.q_sError; END_IF` zet de status nooit.
- **De "enkel op de rising edge"-gate** met `NOT fbError.q_xErrorSet` uit de referentie is dan altijd TRUE en dus géén gate.
- **Alternatief tot de lib gefixt is:** gate op een eigen bit of op `fbError.q_xError`, of zet de tekst op het moment van `SetError`:
  ```iecst
  fbError.SetError(...); q_sStatus:=fbError.q_sError; uiStepNr:=9000;   // in de foutstap zelf, één keer
  ```
- **Fix in de lib (voorstel, nog niet uitgevoerd):** in `_setError` en `_forwardError` (niet in de reset-tak van `_setError`) `xSetErrorRaised:=TRUE;` toevoegen.

### Aandachtspunten bij een sweep van een project dat `FB_Error2` gebruikt
1. `ClearError()` in stap 0 van een sequence **zonder voorwaarde** draait elke scan in idle (zie regel hierboven) en wist/herzet dan telkens `q_stErrorInfo`; gate op `IF (fbError.q_xError) …` of op een eigen bit.
2. Een POU die `SetError`/`ForwardError` aanroept maar nergens `ClearError` laat `q_stErrorInfo`/`q_sError` staan na herstel (de bool kan je wel zelf wissen).
3. Controleer dat het enum bij de fout past (in 52301 forward `PRG_HomingCombi_X` met `ET_Error_PRG.Illegal_clamp_combination`).
4. Prioriteit ≥ 100 maakt van de fout een waarschuwing (`q_xError` blijft FALSE) — bedoeld gebruik? 

### Versie 1.0.1.10 (vergeleken met 1.0.1.9, 2026-10-02)
- **Enige wijziging:** nieuwe bron `SOURCES.Syna_ActiL_S` (id 155, `'Syna_ActiL-S'`, Synapticon Actilink-S) in het hardwarebereik 150–199.
- `FB_Error_Base` (alle methods, actions en properties), `FB_Error2` en de release notes van 1.0.1.7–1.0.1.9 zijn tekstueel identiek. De release-note van 1.0.1.7 bevestigt het "geen latch"-gedrag: *"No more blockage of seterror in case of same as lasterror"*.
- **`q_xErrorSet` wordt nog steeds nooit TRUE** (`xSetErrorRaised := TRUE` komt nergens voor).

### Overige bevindingen in `FB_Error_Base` (1.0.1.9 en 1.0.1.10)
- `IF (i_sPOUName<>i_sPOUName)` in `_setError` is altijd FALSE (dode code).
- `_forwardError` met `i_dwErrorNumber>0` en een gekoppelde `i_ifErrorText` (dus `FB_Error`, niet `FB_Error2`) negeert `i_sError`; `_setError` geeft voorrang aan `i_sError`. Inconsistent.
- `_forwardError` zet `stLastErrorInfo` niet (`_setError` wel) en leest de `AddError`-returnwaarde niet.
- `AddError` laat een fout met lege tekst weg uit de globale lijst, terwijl `q_xError` wel TRUE wordt. Een `GetErrorText` die `''` teruggeeft verdwijnt dus stil uit de lijst.
