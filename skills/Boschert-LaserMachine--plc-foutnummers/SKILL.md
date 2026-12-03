---
name: Boschert-LaserMachine--plc-foutnummers
description: Foutnummers en fout­teksten in het Boschert PLC-project (CombiLaser/FiberLaser 4020, CODESYS via MCP) - fbError.SetError / fbError.ForwardError / SetSafetyMsg met FB_Error2 (AUT_Error), de drie enums ET_Error_COMMON (map BOS_Common), ET_Error_PORTAL (map BOS_PortalLoader) en ET_Error_PRG (de rest), de tekstfuncties FC_GetErrorText_COMMON/PORTAL/PRG, de regels (geen foutnummer 0, juiste enum per map, één tekst per enumwaarde, geen dubbele teksten, geen ongebruikte waarden, bron SOURCES._PROGRAM/SOURCES.COMMON/SOURCE_PORTALLOADER) en de scripts om een project na te kijken of op te kuisen. Gebruik bij elke nieuwe of gewijzigde SetError/ForwardError, een "foutnummer opkuis-ronde", een fout met nummer 0 of een los getal (7, 207, 225...), een enumwaarde met verkeerde of meerdere teksten, "Illegal_clamp_combination" bij fbDiag, FC_GetErrorText_PORTAL, het verschil FB_Error vs FB_Error2, of de vraag welke fout een nummer op de HMI ("200.17: ...") is.
---

# Foutnummers in het Boschert PLC-project

**Kernidee:** elke fout die de PLC opwerpt gaat via een `fbError : FB_Error2` (library `AUT_Error`)
en krijgt een **foutnummer = een waarde van de enum van de map** waarin de POU staat, plus een
**vertaalde fouttekst**. Per enumwaarde bestaat **precies één tekst**, en die tekst staat ook in
`FC_GetErrorText_<MAP>`. Foutnummer 0 komt niet voor. Zo is `<bron>.<nummer>` op de HMI altijd
terug te vinden en is de tekstlijst de volledige foutencatalogus.

## 1. FB_Error vs FB_Error2

Beide komen uit `AUT_Error` (project refereert v1.0.1.11) en erven van `FB_Error_Base`
(`ClearError`, `LinkFeedback`, `q_xError`, `q_sError`, `q_stErrorInfo`).

| | `FB_Error` | `FB_Error2` (gebruikt in dit project) |
|---|---|---|
| `SetError` | `(nr, info, POU, pos, bron, prio)` | `(nr, TEKST, info, POU, pos, bron, prio)` |
| `ForwardError` | `(nr, errInfo, POU, pos, bron, prio)` | `(nr, TEKST, errInfo, POU, pos, bron, prio)` |
| fouttekst | opgezocht via `i_ifErrorText.GetErrorText(bron, nr)` - vraagt een eigen `FB_Error_<SUFFIX>` met `GetErrorText` | de aanroeper geeft de tekst mee; `i_ifErrorText` wordt op 0 gezet, er wordt niets opgezocht |
| bedoeld voor | libraries (elke lib een eigen FB + tekstfunctie) | projecten |

Gevolgen voor dit project:
- **De tekst in de aanroep is wat de HMI toont.** `FC_GetErrorText_<MAP>` wordt door niets
  aangeroepen; het is de catalogus/referentie, maar moet wel exact dezelfde tekst bevatten.
- `ForwardError` met **lege tekst** en nummer > 0 toont het nummer als tekst → altijd een tekst meegeven.
- `ForwardError(0, ...)` neemt bron+nummer+tekst van de doorgegeven fout ongewijzigd over. In dit
  project is 0 **niet toegelaten**: geef een eigen enumwaarde + tekst; de doorgegeven fout komt dan
  in de info (`q_sError`/`sInfo`) terecht.
- Prioriteit `>= 100` = waarschuwing (`q_xError` blijft FALSE, fout wel in de lijst).
- Meer gedrag van de basis (geen latch, `q_xErrorSet` wordt nooit TRUE, `ClearError`):
  [[Team-Codesys--aut-libs]] → `references/error-system-core.md` (gelezen in v1.0.1.9/1.0.1.10;
  v1.0.1.11 niet apart nagelezen).

## 2. Map → enum, tekstfunctie, vertaling, bron

De map **op het hoogste niveau** van het object bepaalt alles (zelfde indeling als bij het vertalen,
[[Boschert-LaserMachine--plc-teksten-vertalen]]):

| Map (pad bevat) | Enum | Tekstfunctie | Vertaling | Bron (6e argument) |
|---|---|---|---|---|
| `;BOS_Common;` (POU-pool) | `ET_Error_COMMON` | `FC_GetErrorText_COMMON` | `FC_TransC` | `SOURCES.COMMON` |
| `;BOS_PortalLoader;` (POU-pool) | `ET_Error_PORTAL` | `FC_GetErrorText_PORTAL` | `FC_TransP` | `SOURCE_PORTALLOADER` |
| al de rest (`Application;...`) | `ET_Error_PRG` | `FC_GetErrorText_PRG` | `FC_Trans` | `SOURCES._PROGRAM` |

Plaats van enum + functie: `BOS_Common;3_Functions;Errors`, `BOS_PortalLoader;DataTypes;Errors`,
`Application;3_Functions;Errors`.

Bronnen: `SOURCES.COMMON` en `SOURCES._PROGRAM` komen uit de GVL `SOURCES` van `AUT_Error`.
`SOURCE_PORTALLOADER` is een projectvariabele in `BOS_PortalLoader;GVL_IO_Portal`:
`ST_ErrorSource:=(uiSourceID:=251,sSourceName:='PORTALLOADER')` (geen `CONSTANT`). Een `SOURCES.<lib>`
in een vergelijking (bv. `FB_Main_ErrorCalls.OnAddError`: `stFirstError.uiSourceID=SOURCES.LXM32.uiSourceID`)
is geen fout: daar wordt een library-fout herkend, niet opgeworpen. Ook loader-code die in `Application` staat (bv.
`FB_UserCode.WaitLoader*`, `PRG_TeachMode`-acties) gebruikt dus `ET_Error_PRG`.

## 3. De regels

1. **Eerste argument = `ET_Error_<MAP>.<naam>`** - nooit 0, nooit een los getal, geen enum van een andere map.
   Uitzondering in de vorm: een variabele die net een enumwaarde kreeg (`dwCode:=ET_Error_PRG.X; sText:=...;`
   in `FB_UserCode.WaitLoaderCommand/Accept/Resume`) en de wrapper `SetSafetyMsg(i_dwErrorNumber,...)`.
2. **Tweede argument = de fouttekst**, vertaald: `FC_Trans*(id,'tekst')`, eventueel binnen
   `FC_MakeText_EXTn(FC_Trans*(id,'... {1}'),...)`, of een variabele die vlak ervoor zo'n tekst kreeg
   (`q_sError:=FC_TransP(25,'...'); fbError.SetError(ET_Error_PORTAL.X,q_sError,...)`). Nooit `''`.
   Een dynamische tekst (foutstring van een FB, `q_sCmdError`, ...) is geen fouttekst: vaste tekst als
   2e argument, de dynamische string als info (3e argument).
3. **Eén enumwaarde = één tekst** (de basistekst, met `{n}`-plaatshouders). Zelfde betekenis op
   meerdere plaatsen → zelfde enumwaarde én zelfde tekst-ID. Andere tekst → andere enumwaarde.
4. **Geen dubbele teksten** binnen een enum, ook niet als ze enkel in hoofdletters of een spatie
   achteraan verschillen (`'Error homing stripper'` / `'Error homing Stripper'`, `'... started '`).
5. **`FC_GetErrorText_<MAP>`** bevat voor elke enumwaarde exact dezelfde `FC_Trans*(id,'tekst')` als de
   aanroep (literal + `(*NOTRANS*)` als de aanroep een onvertaalde literal gebruikt), `ELSE ''`,
   returntype `STRING(255)` (lange teksten passen niet in `STRING`).
6. **Geen ongebruikte enumwaarden**; nummering doorlopend vanaf 1, geen 0-waarde (`unknown`).
   Hernummeren mag: de HMI (C#) gebruikt de nummers nergens (gecontroleerd 17/11/2026: geen
   `ErrorNumber` in de C#-code). Nummers zijn enkel zichtbaar in foutmeldingen/historiek.
7. **Bron** (6e argument) volgt de map (tabel §2).
8. **Enumnamen**: korte Engelse naam afgeleid van de tekst (`Error_positioning_stamp`); een bestaande
   goede naam blijft behouden. Namen voor teksten met plaatshouders kies je zelf
   (`'{1}-error'` → `Axis_error`, `'Error {1}: {2}'` → `Loader_motor_error`).

## 4. Vaste patronen in dit project

| Patroon | Wat hoort er |
|---|---|
| bovenaan bijna elke POU: `IF (fbDiag.q_xError) THEN fbError.ForwardError(...,fbDiag.q_stErrorInfo,...,100)` | `ET_Error_<MAP>.Diagnostics_error`, tekst `'Diagnostics error'` (PRG `FC_Trans(1298)`, COMMON `FC_TransC(375)`), prio 100 blijft. Vroeger stond hier copy-paste `Illegal_clamp_combination`, `Fwd_57` of 0. |
| doorgeven fout van een as: `ForwardError(..., STAT[i].stErrorInfo, ...)` | `Axis_error`, tekst `FC_MakeText_EXT1(FC_Trans(731,'{1}-error'),CONFIG[i].stInit.sAxisName)` |
| doorgeven van `PRG_PositionStamp` / `PRG_PositionDie` / `PRG_PositionStripper` / `PRG_OpenCloseStamp` / `PRG_ToolChange` | `Error_positioning_stamp` (756) / `Error_positioning_die` (894) / `Error_positioning_stripper` (760) / `Open_Close_stamp_error` (1024) / `Toolchange_error` (822) |
| `SetSafetyMsg(nr, tekst, info, POU, pos, bron)` (acties in `PRG_Main` en `HWCopy_Outputs`) | zelfde regels als `SetError`; de wrapper zelf (`fbError.SetError(i_dwErrorNumber, i_sError, ...)`) niet aanpassen |
| `dwCode:=...; sText:=...;` + later `fbError.SetError(dwCode,sText,...)` in `FB_UserCode` | enum in `dwCode`, `sText:=FC_Trans(id,'tekst')` |
| startup-fouten in `PRG_Main.Start_Action` / `Init` (`'Fatal error : ...'`, `'GPL error'(*NOTRANS*)`) | blijven onvertaalde literals (vertalingen zijn dan nog niet geladen); tekst in FC als literal + `(*NOTRANS*)` |

## 5. Een nieuwe fout toevoegen (met de hand)

1. Bepaal de map (§2) → enum, vertaalfunctie, bron.
2. Bestaat dezelfde tekst al in `FC_GetErrorText_<MAP>`? Gebruik die enumwaarde en dat tekst-ID.
3. Zo niet: nieuwe waarde **achteraan** de enum (hoogste + 1), zelfde regel in `FC_GetErrorText_<MAP>`,
   nieuw tekst-ID = hoogste in het `.plc.txt`-bestand + 1 (en de regel `ID;tekst` toevoegen, zie
   [[Boschert-LaserMachine--plc-teksten-vertalen]]).
4. `fbError.SetError(ET_Error_<MAP>.<Naam>, FC_Trans*(id,'tekst'), <info>, __POUNAME(), __POSITION(), <bron>);`
5. `Compile` én `Compile(includeUnreferenced=true)`.

## 6. Opkuisronde met de scripts

Scripts in `scripts/` naast deze skill (Python, draaien met `-I`, werkmap = scratchpad).
Voorbeeldinvoer van de ronde van 17/11/2026 in `scripts/voorbeeld-2026-11-17/`.

1. `GetCode(projectName, '*')` → JSON-export (pad staat in het antwoord).
2. In een lege werkmap: `config.json` = `{"export":"<export.json>","taalmap":"R:/Projects/Boschert/BOSHERT_LaserMachine/bin/Debug/languages"}`
   plus `manual.json`, `nameovr.json`, `textnorm.json` (mogen `{}` zijn).
3. `python -I scripts/flat.py <export.json>` → `flat.json`.
4. `python -I scripts/apply.py` (roept `xform.py` op):
   - stopt met **UNRES**-regels voor aanroepen waarvan de tekst niet te bepalen is → per geval in
     `manual.json`: `"<POU-naam>|<lijn>": {"T":"tekst","text":"TR","info":"<expressie>"}`
     (`"TR"` = nieuwe `FC_Trans*`-aanroep met die tekst; `info` vervangt het 3e argument);
   - `nameovr.json`: `{"tekst": "Enumnaam"}` voor eigen namen; `textnorm.json`: `{"MAP|tekst":"nieuwe tekst"}`;
   - schrijft `plan.txt` (enum per tekst, met de oude nummers), `writecode.json`, `log.json`,
     `plan.json` (nieuwe vertaalteksten in `newtr`) en meldt `PROBLEMS` (verwijzingen naar enumwaarden
     die verdwijnen, buiten commentaar).
5. `plan.txt` nalezen (vooral teksten met meerdere oude nummers en de `_2`-namen), dan `WriteCode`
   met één blok testen, daarna `WriteCode` met het pad van `writecode.json`.
6. `Compile` (errors) en `Compile(includeUnreferenced=true)`.
7. Nieuwe export → `python -I scripts/check.py <export.json>` moet `problemen: 0` geven. Controleert:
   enum per map, geen 0/getal, geen lege tekst, bron, één tekst per enumwaarde, FC-tekst = aanroeptekst,
   geen ongebruikte waarden, geen dubbele teksten, geen dubbel nummer of 0 in de enum.
8. Nieuwe teksten uit `plan.json` → `newtr` toevoegen aan `Fiber/Common/Loader.plc.txt` (cp1252, CRLF,
   gesorteerd) en een log `Foutnummers_<datum>_<uur>.md` in de taalmap schrijven (enumlijst +
   elke gewijzigde codelijn).
9. Project **niet opslaan** zonder akkoord van de gebruiker.

Een tweede run op een opgekuist project geeft `edits 0` en identieke enums/FC's (getest 17/11/2026).

## 7. Valkuilen

- **Property-accessors heten allemaal `Get`/`Set`.** Sleutel objecten op `Path;Name` (het pad bevat de
  propertynaam), niet op ouder+naam - anders overschrijven ze elkaar en worden edits op de verkeerde
  plaats gezet.
- **Commentaar maskeren** voor je zoekt: uitgecommentarieerde `fbError.SetError(ET_Error_PRG....)`
  (bv. in `PRG_Main.Output_Action`) mogen geen fout of hernoeming opleveren.
- **Uitgesloten objecten** (`PRG_PositionStripper_old`, `PRG_PortalLoader.TestCyclus`) worden mee
  opgekuist; hun enumwaarden (bv. `Error_Stripper_not_homed`) blijven dus bestaan.
- `Compile` zonder `includeUnreferenced` slaat `FC_GetErrorText_*` over (niets roept ze aan).
- `PRG_SafetyRelais_Fiessler` bestaat twee keer (in `Application` en in `BOS_Common`) → zelfde fout
  in `ET_Error_PRG` én `ET_Error_COMMON`; dat is correct per map.
- Diagnoseregels `INT_TO_STRING(TO_INT(ET_Error_PRG.X))` in `FB_UserCode` verwijzen ook naar enumnamen;
  bij een hernoeming meenemen (`apply.py` doet dat als de oude naam op één nieuwe naam afbeeldt).
- Een tekst in een variabele (`q_sError`) wordt enkel herkend als de toewijzing hoogstens 12 lijnen
  vóór de aanroep staat en een `FC_Trans*` of literal bevat.

## 8. Stand na de ronde van 17/11/2026

- 667 aanroepen; 116 met nummer 0 en ~80 met een los getal omgezet; 57 loader-fouten van
  `ET_Error_PRG` naar `ET_Error_PORTAL`; `FC_GetErrorText_PORTAL` was een kapotte kopie van COMMON.
- `ET_Error_PRG` 289, `ET_Error_COMMON` 83, `ET_Error_PORTAL` 44 waarden, alle gebruikt.
- Teksten samengevoegd: `Toolchange ERROR`→`Toolchange error`, `Error homing stripper`→`Stripper`,
  `Negative/Positive HW Limit`→`limit`, `Laser controller could not be started ` (spatie),
  `Error stopping axis during homing ` (nieuw ID 1304). Fout gecorrigeerd: `PRG_PositionStripper`
  gebruikte `'New die position to high'` → `'New Stripper position to high'` (1302).
- Nieuwe tekst-ID's: Fiber 1298-1304, Common 375-376, Loader 211. Log:
  `bin\Debug\languages\Foutnummers_20261117_1702.md`.
- **Open:** onvertaalde literals in de foutteksten van `Start_Action`/`Init`; `IF (fbError.q_xErrorSet)`
  in 22 POU's werkt niet (bug in `AUT_Error`, zie [[Team-Codesys--aut-libs]]).

## Geanalyseerd

Project `CombiLaser4020_ME2.2.2_V2.29.0.4_Temp` (MCP poort 52301), 17/11/2026: alle POU's met
`fbError : FB_Error2` (57), `ET_Error_PRG/COMMON/PORTAL`, `FC_GetErrorText_PRG/COMMON/PORTAL`,
`FB_UserCode` (`ExecuteCode`, `CheckCode`, `WaitLoader*`, `SetLoaderCommandError`),
`PRG_Main` (`Output_Action`, `Safety_Action`, `SetSafetyMsg`, `CheckAllSignals`, `Start_Action`),
`HWCopy_Outputs`, `PRG_PortalLoader` en acties, `PRG_Homing_PortalLoader`, `FB_StandardHoming`;
library-referenties (AUT_Error v1.0.1.11). C#: zoektocht op `ErrorNumber` in BoschertCNC.
