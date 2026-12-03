---
name: Boschert-LaserMachine--plc-teksten-vertalen
description: Vertaalronde op een Boschert PLC-project (FiberLaser, CombiLaser, M4020) - teksten naar de HMI vertaalbaar maken met FC_TransC (map BOS_Common), FC_TransP (map PortalLoader) en FC_Trans (rest), nieuwe teksten (zonder FC_Trans of met nummer 0) nummeren, wat niet vertaald wordt (AddToList/diagnose, //NOTRANS, (*NOTRANS*), (*NOTRANSBLOCK*), (*NOTRANSPOU*), communicatie, codes, "{1} {2}"), Merge binnen een vertaaltekst omzetten naar FC_MakeText_EXTn, de PLC-tekstbestanden Fiber.plc.txt / Common.plc.txt / Loader.plc.txt ("ID;tekst") in bin\Debug\languages schrijven, conflicten rapporteren, een volledige wijzigingslog maken en de tabelgrootte (library-parameter Gp_uiMaxNrOfLanguageFileLines) controleren. Ook hoe de PLC de bestanden laadt (PRG_FileHandling.ChangeTranslations, G_dwOffsetTransC/P, fout Translation_table_too_small). Gebruik bij elke vertaalronde, "tekst blijft Engels op de HMI", "[C12]"/"[P5]" in teksten, een FC_Trans-nummer of een .plc.txt van de PLC.
---

# Teksten vertalen in een Boschert PLC-project

**Kernidee:** elke tekst die naar de HMI gaat (status, fout, vraag, IO-naam, asnaam) staat in
de code in een vertaalfunctie met **een nummer en de Engelse tekst**:
`FC_Trans(690,'Illegal machinetype')`. Uit die aanroepen worden drie tekstbestanden
(`ID;tekst`) gemaakt. De PLC laadt per taal de vertaalde bestanden en `FC_Trans*` geeft de
vertaling terug; zonder vertaling blijft de Engelse tekst uit de code. **Het nummer is de
sleutel** van de vertaling.

Dit gaat over het **PLC-programma**. De `zu`-map en de `.resx`/`.resources.dll` horen bij
het PC-programma en worden in een PLC-ronde niet gebruikt of aangepast. Algemene
vertaaltools (TranslationManager, Excel naar vertaler): [[Team-Translation--overview]].

## 1. Functie, map en bestand

| Map op het hoogste niveau van de POU-pool | Functie | Bestand | Offset in de PLC |
|---|---|---|---|
| `BOS_Common` | `FC_TransC(id,'tekst')` | `Common.plc.txt` | `G_dwOffsetTransC` |
| `PortalLoader` | `FC_TransP(id,'tekst')` | `Loader.plc.txt` | `G_dwOffsetTransP` |
| al de rest (`Application`, ...) | `FC_Trans(id,'tekst')` | `Fiber.plc.txt` | geen |

- Het is de map **op het hoogste niveau** (`<pool>;BOS_Common;...`, `<pool>;PortalLoader;...`).
  Een submap die toevallig `PortalLoader` heet binnen `Application` (bv.
  `Application;...;PRG_TeachMode;PortalLoader`) hoort bij "de rest" → `FC_Trans`.
- **`Fiber.plc.txt` is altijd het hoofdbestand**, ook op een CombiLaser of een M4020. De
  vroegere `Combi.plc.txt` is op 16/11/2026 samengevoegd met Fiber tot één set; de PLC laadt
  hem niet meer.
- Elke functie heeft een **eigen nummering vanaf 1**. **0 is geen geldig nummer.**
- Nummers worden zoveel mogelijk **behouden** (anders zijn bestaande vertalingen waardeloos).
  Uitzondering: op 16/11/2026 is eenmalig alles hernummerd (samenvoegen Combi+Fiber,
  Loader nieuw). Vanaf dan: bestaande nummers houden, nieuwe teksten achteraan.
- Met `G_xShowTransNumbers := TRUE` (`GVL_Trans`, expert-modus) tonen `FC_TransC` en
  `FC_TransP` hun eigen nummer vóór de tekst: `[C12] ...`, `[P12] ...`.

## 2. Wat is een nieuwe tekst, wat wordt (niet) vertaald

**Nieuwe tekst** = een tekst die naar de HMI gaat en ofwel **zonder `FC_Trans*`** in de code
staat, ofwel als **`FC_Trans*(0,...)`**. Beide krijgen in de ronde een geldig nummer.

**Wel vertalen** - teksten op een HMI-bestemming:
- toewijzing aan `q_sStatus`, `sStatus`, `q_sError`, `sError`, `q_sMessage`, `q_sWarning`
  (ook `xxx.sStatus :=`);
- tweede argument (fouttekst) van `fbError.SetError(...)`;
- tekst en titel van `G_fbMessageBox.Show(id, tekst, titel, type)`;
- IO-namen (`PRG_IO_Names`) en asnamen (`PRG_InitAxisNames`);
- de eerste parameter van `FC_MakeText_EXTn(...)` als het resultaat naar zo'n bestemming gaat.

**Niet vertalen:**

| Wat | Herkenning |
|---|---|
| diagnose | alles binnen `AddToList`, `AddToList2` en de private wrappers `AddToDiag`, `AddToDiagList`, `AddToDiagList2`, `AddToDiagnostics`. Een `FC_Trans*` daarbinnen wordt weggehaald (literal blijft). Let op: `PRG_Homing.AddToText` bouwt een statustekst, is géén diagnose |
| gemarkeerde tekst | `'tekst'(*NOTRANS*)` direct na de string, of `//NOTRANS` op de lijn |
| gemarkeerd blok | tussen `(*NOTRANSBLOCK*)` en `(*/NOTRANSBLOCK*)` |
| gemarkeerd object | `(*NOTRANSPOU*)` in de body **of in het declaratiedeel** van een FB/PRG/actie/methode/property-accessor; geldt per object (niet voor zijn kinderen) |
| communicatie | protocolteksten met externe toestellen (bv. Voith via UDP), commando's, paden, bestandsnamen. Statussen van die modules naar de HMI wel vertalen |
| codes | enkel 1-2 letters + cijfers (`'X1'`, `'DI20'`) |
| geen woorden | enkel plaatshouders/leestekens (`'{1} {2}'`, `' ('`) |

## 3. Variabelen in een tekst: FC_MakeText_EXTn, nooit Merge

Binnen een `FC_Trans*`-tekst - en in een tekst die naar de HMI gaat - geen `MergeStrings*()` of
`FB_ManipulationStrings.Merge*()`. Omzetten naar een sjabloon met `{n}`:

```iecst
// voor
fbError.SetError(0,fbManip.Merge5('Loader setting',' $'',i_sDescription,'$'',' to low'),...);
// na
fbError.SetError(0,FC_MakeText_EXT1(FC_Trans(692,'Loader setting $'{1}$' to low'),i_sDescription),...);
```

Literal-delen worden aan elkaar geplakt, elke niet-literal wordt `{1}`, `{2}`, ... en gaat als
parameter naar `FC_MakeText_EXTn` (n = aantal variabelen, max 8). Bevat een literal-deel al
`{`/`}`, dan niet automatisch omzetten maar melden.

### Vereenvoudigen (gebruikersregel van 16/11/2026)

Een tekst die niet vertaald wordt en die je zelf toevoegt (sjabloon, cijfer, naam), krijgt altijd
`(*NOTRANS*)` direct achter de literal. Zo slaat geen tool hem op als vertaalbare tekst.

| Geval | Regel | Voorbeeld na |
|---|---|---|
| tekst met `$R$N` | opsplitsen in losse vertaalteksten zonder regeleinde. Een reeks regeleinden (`$R$N$R$N`) blijft samen in het sjabloon. Spaties rond de breuk vallen weg | `FC_MakeText_EXT2('{1}$R$N$R$N{2}'(*NOTRANS*),FC_Trans(n,'Clamps are closed'),FC_Trans(m,'Press continue'))` |
| deel met een variabele | dat deel wordt een eigen `FC_MakeText_EXT1` binnen het sjabloon | `FC_MakeText_EXT1(FC_TransP(n,'Expected : {1}'),str(x,2))` |
| teksten die alleen in een nummer of naam verschillen | één tekst met `{1}`. Het nummer of de naam gaat als `'..'(*NOTRANS*)` mee | `FC_GetText(FC_MakeText_EXT1(FC_Trans(n,'Inpos {1}'),'2'(*NOTRANS*)))`, `'The {1} function is in manual mode!'` met `'LaserGenerator'(*NOTRANS*)` |
| te korte teksten zoals asletters `X`, `Z` | niet vertalen | `'X'(*NOTRANS*)` |
| tekst volledig tussen `()` | de haakjes staan in de code, in de lijst alleen de tekst | `FC_MakeText_EXT1('({1})'(*NOTRANS*),FC_Trans(n,'wait till done'))`. Met variabelen: rond de hele `FC_MakeText_EXTk` |
| `Label : {1}` (label + scheidingsteken + één variabele) | alleen het label vertalen. Het scheidingsteken blijft zoals het was (`' : '`, `': '`, `' :'`) | `FC_MakeText_EXT2('{1} : {2}'(*NOTRANS*),FC_Trans(n,'Error'),q_sError)`. Alleen als de tekst het sjabloon van `FC_MakeText_EXT1` is. Vult `ForwardError`/`SetError` de `{1}` zelf in (`'Error positioning die: {1}'`), dan blijft de tekst ongewijzigd |
| `{1} (ERROR)` | het vaste woord vertalen, de rest in de code | `FC_MakeText_EXT2('{1} ({2})'(*NOTRANS*),sStatus,FC_TRANS(n,'ERROR'))` |
| een vaste term in meerdere zinnen (`Error sercosIII. Reset errors to continue`) | de term apart zetten. Teksten met dezelfde betekenis (`Sercos error`) gebruiken dezelfde term | `FC_MakeText_EXT2('{1}. {2}'(*NOTRANS*),FC_Trans(n,'Error sercosIII'),FC_Trans(m,'Reset errors to continue'))` |

Na zo'n omzetting ontstaan dubbele teksten (`Error` bestond al). **Normaliseren:** zelfde tekst
→ één nummer (het laagste), daarna de gaten vullen met de hoogste nummers. Scripts: `parens.py`
(haakjes), `labels.py` (label + normaliseren; vaste vervangingen in `PRE`) en `difflog.py`
(volledige log door de export van vóór en na te vergelijken; schrijft ook de bestanden).

Zo zoek je kandidaten: in de tekstbestanden de cijfers vervangen door `#` en groeperen. Groepen
met 2 of meer teksten zijn kandidaten.

Script: **`splits.py`** (naast deze skill). Dat is de ronde van 16/11/2026, met de lijst
vervangingen vast in de code (bovenaan `LIT` en `RX`). Pas die lijst aan voor een nieuw project.
Nummering: een nieuwe deeltekst krijgt het nummer van een bestaande identieke tekst, anders een
vrijgekomen nummer, anders hoogste + 1. Overblijvende gaten worden gevuld door de hoogste
nummers naar beneden te schuiven, zodat de bestanden geen gaten hebben. Dat mag alleen zolang er
nog geen vertalingen op de nummers bestaan. De log maak je met **`maaklog2.py`**
(`<outdir> <taalmap> <log.md>`).

Valkuil bij regex-vervangingen in een script: na elke vervanging verschuiven de posities. Bouw
het commentaarmasker opnieuw op de huidige tekst, anders worden echte codelijnen voor
commentaar aangezien en overgeslagen.

## 4. Werkwijze vertaalronde (via de CodesysServer-MCP)

De scripts staan naast deze skill: **`vertaalronde.py`** (analyse / apply / check) en
**`maaklog.py`** (bestanden wegschrijven + log). Gebruik ze bij elke ronde; draai Python met
`-I`. Werk in de scratchpad.

1. **Export:** `GetCode('*')` → JSON-bestand (pad staat in het antwoord).
2. **Analyse:** `python -I vertaalronde.py analyse <export.json>` - toont aanroepen met
   niet-literal tekst, `FC_Trans*` in NOTRANS-gebied, verkeerde functie voor de map en de
   **kandidaten voor nieuwe teksten**. Kijk die kandidaten na (zijn het echt HMI-teksten?
   communicatie? diagnose?) en pas zo nodig de regels in het script aan voor je verdergaat.
3. **Proefrun:** `python -I vertaalronde.py apply <export.json> <outdir>` maakt
   `writecode.json`, de 3 `.plc.txt` en `log.json`; nog niets aan het project gewijzigd.
   Kijk de conflicten en een steekproef van de wijzigingen na.
   > Het script nummert **alle** teksten opnieuw vanaf 1 in volgorde van voorkomen. Moeten
   > bestaande nummers behouden blijven (de normale regel, §1), pas dan eerst de
   > nummertoekenning in `cmd_apply` aan: bestaande `Fiber/Common/Loader.plc.txt` inlezen,
   > gekende tekst → bestaand nummer, nieuwe tekst → hoogste + 1.
4. **Toepassen:** eerst `WriteCode` met één blok testen, dan `WriteCode` met het pad van
   `writecode.json`; daarna `Compile` (errors) én `Compile` met `includeUnreferenced=true`
   (de gewone build slaat ongebruikte objecten over).
5. **Controle:** nieuwe export, dan `python -I vertaalronde.py check <export.json> <outdir>`
   → moet `problemen: 0` geven (geen nummer 0, één tekst per nummer, functie past bij de map,
   geen `FC_Trans*` in diagnose, geen onvertaalde HMI-literal, bestanden = code).
6. **Bestanden + log:** `python -I maaklog.py <outdir> <taalmap> <export-na-WriteCode.json>
   <taalmap>\Vertaallog_<datum>_<uur>.md [manual.json]`. Dit leest eerst de oude bestanden
   (voor de log) en overschrijft dan `Fiber/Common/Loader.plc.txt` in de taalmap. Handmatige
   codewijzigingen buiten het script geef je mee in `manual.json`
   (`[pad-einde, sectie, zoektekst, origineel]`).
7. Project **niet opslaan** zonder akkoord van de gebruiker.

**Taalmap (PLC-tekstbestanden):** `R:\Projects\Boschert\BOSHERT_LaserMachine\bin\Debug\languages\`.
Enkel `Fiber.plc.txt`, `Common.plc.txt` en `Loader.plc.txt` worden daar geschreven; andere
bestanden (`Combi.plc.txt`, `AllLanguages.csv`, ...) niet aanraken. De bestanden staan niet in
git: de log is de enige kopie van de vorige inhoud.

**Formaat:** één regel per tekst `ID;tekst`, gesorteerd, CRLF, codepage 1252. De tekst staat
zoals in de ST-literal, met escapes (`$'`, `$R$N`).

## 5. Verplicht bij elke ronde: log, conflicten, tabelgrootte

**Volledige log** (`Vertaallog_<datum>_<uur>.md` in de taalmap), met:
- elke gewijzigde codelijn: plaats (objectpad), sectie (Variables/Code), lijnnummer in die
  sectie, origineel, nieuw, soort wijziging - ook handmatige wijzigingen buiten het script;
- elke gewijzigde lijn van de tekstbestanden: bestand, lijnnummer, origineel, nieuw.

**Conflicten rapporteren** (in de log én in het antwoord aan de gebruiker), niet stil oplossen:
- zelfde nummer met verschillende teksten (oude nummering);
- `FC_Trans*` met een niet-literal tekst (bv. `FC_TRANSC(9,FC_TRANSC(285,'Ready'))` - wordt
  samengevoegd tot één aanroep en gemeld);
- `FC_Trans*` rond een NOTRANS-tekst (wordt weggehaald en gemeld);
- `FC_Trans*` in een `(*NOTRANSPOU*)`-object (bv. `FB_CanManagerControl`): blijft vertaald,
  gemeld zodat de gebruiker beslist;
- Merge die niet automatisch om te zetten is, tekens buiten codepage 1252.

**Tabelgrootte melden.** De vertaaltabel in de PLC heeft
`AUT_TRANS.Gp_uiMaxNrOfLanguageFileLines` plaatsen - een **library-parameter** van
`AUT_Translation` (Library Manager; niet uitleesbaar via `GetLibraryParameters`). De drie
bestanden komen na elkaar in de tabel, dus nodig is
**hoogste ID Fiber + hoogste ID Common + hoogste ID Loader + 1** (de library geeft het hoogste
tabelindex nooit terug). Is de parameter kleiner: **meld dit aan de gebruiker**. In een
coredump van 03/10/2026 was de tabel `[1..500]`; na de ronde van 16/11/2026 is 1498 nodig
(964 + 326 + 207 + 1).

## 6. Hoe de PLC de bestanden laadt

`PRG_FileHandling.ChangeTranslations` (actie, cyclisch vanuit de body van
`PRG_FileHandling`) met `fbTranslationManager : FB_TRANSLATIONMANAGER`:

| Stap | Wat |
|---|---|
| 0 | wacht tot de HMI een andere taalcode in `PCComm.InterfaceS[1]` zet (leeg = `EN`) |
| 50/60/70 | `<FILES.sLanguageDirectory>/<taal>/Fiber.plc.txt` als nieuwe lijst (`i_stExt.xNew := TRUE`); `CheckTranslationTableSize()`; `G_dwOffsetTransC := q_dwMaxID` |
| 100/110/120 | `Common.plc.txt` erbij (`xNew := FALSE`); `CheckTranslationTableSize()`; `G_dwOffsetTransP := q_dwMaxID` |
| 150/160 | `Loader.plc.txt` erbij; `CheckTranslationTableSize()` |
| 200 | actieve taal zetten, `PRG_IO_Names()`, `PRG_InitAxisNames()`, `g_xUpdateTransStrings := TRUE` |

- `CheckTranslationTableSize` (actie van `PRG_FileHandling`): als
  `q_dwMaxID >= AUT_TRANS.Gp_uiMaxNrOfLanguageFileLines` → `fbError.SetError(
  ET_Error_PRG.Translation_table_too_small (205), 'Translation file {1} does not fit in the
  translation table ({2} >= {3})', 'Gp_uiMaxNrOfLanguageFileLines', ...)`.
- Een fout bij het laden van een bestand (bv. ontbreekt) springt naar 200: wat al geladen
  was blijft, de rest blijft Engels.
- `FC_TransC`/`FC_TransP` tellen hun offset op bij het nummer; bij nummer 0 niet (veiligheid;
  0 hoort na een ronde niet meer voor te komen).
- **Afgeleid, niet in de library-code gelezen:** dat `q_dwMaxID` na een bijgeladen bestand het
  hoogste ID **inclusief** offset geeft, en dat regels boven de tabelgrens in `q_dwMaxID`
  meetellen. Te bevestigen online (lees `fbTranslationManager.q_dwMaxID`,
  `G_dwOffsetTransC`, `G_dwOffsetTransP`, en test met een te groot bestand).

**HMI-kant (buiten deze skill, stand 16/11/2026):** `ControllerTools` (BoschertCNC) uploadt
automatisch alle `*.plc.txt` uit `<exe-map>\<taalcode>\` naar `Languages/<taalcode>/` op de
PLC. De knop in `Popup_Languages` (BOSCHERT_Common) uploadt per machinetype vaste namen
(CombiLaser: Common + Combi; LaserMachine: Common + Fiber; geen case voor MPL4020) en moet nog
aangepast worden aan Fiber + Common + Loader.

## 7. Waar zoeken bij een concrete vraag

| Vraag | Waar |
|---|---|
| welke functie / welk bestand? | §1 (map op het hoogste niveau) |
| moet deze tekst vertaald worden? | §2 |
| tekst met variabele | §3 |
| een ronde uitvoeren | §4 + §5 |
| tekst blijft Engels op de machine | §6: bestand op de PLC? fout `Translation_table_too_small`? nummer 0? tekst in diagnose? |
| welke aanroep geeft deze HMI-tekst? | `G_xShowTransNumbers` → `[Cn]`/`[Pn]`, dan zoeken op het nummer in de juiste map |

## Geanalyseerd

Project `CombiLaser4020_ME2.2.2_V2.29.0.1_Temp` (MCP 52301; POU-pool
`CombiLaser4020_ME2.2.2_V2.29.0.2_Temp`), 16/11/2026: `BOS_Common;3_Functions;Translations`
(`FC_TransC`, `FC_TransP`, `GVL_Trans`), `PRG_FileHandling` (body, `Init`,
`ChangeTranslations`, `CheckTranslationTableSize`), `ET_Error_PRG`, alle `FC_Trans*`-aanroepen
(volledige export, 510 blokken); library `AUT_Translation` v1.1.1.7 (enkel via coredump).
HMI: `BOSCHERT_Common\9_Main\Popup\Popup_Languages.cs`, `BOSCHERT_Common\1_Classes\Settings\Languages.cs`,
`BOSHERT_LaserMachine\1_Classes\Static\ControllerTools.cs`.
Vertaalronde 16/11/2026: log `bin\Debug\languages\Vertaallog_20261116_1840.md`.
