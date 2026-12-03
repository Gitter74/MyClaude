# Plan: vertaalronde PLC CombiLaser4020 + skill bijwerken

## Context
Het PLC-project `CombiLaser4020_ME2.2.2_V2.29.0.1_Temp` (MCP 52301, M4020) moet een volledige vertaalronde
krijgen. Uit de analyse van de geëxporteerde code (2418 aanroepen):

| Functie | Aanroepen | Nummer 0 | Verschillende nummers | Hoogste | Nummers met 2 teksten |
|---|---|---|---|---|---|
| `FC_Trans` (rest) | 1740 (waarvan 19 in de map PortalLoader) | 115 | 741 | 1039 | 127 |
| `FC_TransC` (BOS_Common) | 403 | 13 | 313 | 882 | 1 |
| `FC_TransP` (PortalLoader) | 275 | 15 | 184 | 670 | 2 |

`FC_Trans` volgt deels de nummering van Combi.plc en deels die van Fiber.plc. `FC_TransP` komt uit de FiberLaser.

**Beslissingen van de gebruiker:**
- Combi en Fiber worden samengevoegd tot één set: **Fiber.plc.txt**. De PLC laadt altijd Fiber.plc → Common.plc → Loader.plc.
- **Alles wordt opnieuw genummerd**, per functie vanaf 1. Teksten die exact gelijk zijn, delen één nummer.
- Nummer 0 is geen geldig nummer. Een nieuwe tekst = een literal zonder `FC_Trans*`, of `FC_Trans*(0,...)`.
- Enkel de 3 PLC-tekstbestanden in `R:\Projects\Boschert\BOSHERT_LaserMachine\bin\Debug\languages\` worden geschreven: `Fiber.plc.txt`, `Common.plc.txt` en `Loader.plc.txt` (nieuw). Ze krijgen de Engelse teksten uit de code. De map `zu` (PC-programma) blijft onaangeroerd, en `Combi.plc.txt` ook.
- `Gp_uiMaxNrOfLanguageFileLines` is een library-parameter. Ik meld het als die te klein is, en het PLC-programma geeft een fout bij overschrijding.
- Er komt telkens een volledige log van elke aangepaste lijn (plaats, lijnnummer, origineel, nieuw). Conflicten worden gerapporteerd.

## Stap 1 – PLC-aanpassingen vooraf (ChangeCode, dan Compile)
- `PRG_FileHandling.ChangeTranslations`: `'Combi.plc'` → `'Fiber.plc'`, en de diagnoseteksten mee aanpassen.
- In de stappen 60, 110 en 160 een controle na een geslaagde load: als `fbTranslationManager.q_dwMaxID >= Gp_uiMaxNrOfLanguageFileLines` (de library aanvaardt het hoogste ID niet, de off-by-one), dan volgt `fbError.SetError(ET_Error_PRG.Translation_table_too_small, FC_Trans(0,'Translation file {1} exceeds the translation table ({2} >= {3})') via FC_MakeText_EXT3, ...)`. De exacte GPL-naam (`AUT_TRANS.GPL_...`) bevestig ik met een compile.
- `ET_Error_PRG`: nieuwe waarde `Translation_table_too_small := 205`.
- De zero-guard die al in `FC_TransC` en `FC_TransP` zit, blijft staan als veiligheid.
- De nieuwe fouttekst krijgt in stap 3 automatisch een nummer.

## Stap 2 – Opnieuw exporteren
`GetCode('*')` levert het JSON-bestand met alle blokken. Dat is de basis voor het script, zodat er niets verloren gaat sinds stap 1.

## Stap 3 – Script (Python, in de scratchpad) dat analyseert en genereert
1. Per blok (Code en Variables, met lijnnummer) alle `FC_Trans[C|P]?(n,'literal')` zoeken. De literal blijft letterlijk, inclusief `$'`.
2. **Functie ↔ map**: BOS_Common → `FC_TransC`, PortalLoader → `FC_TransP`, de rest → `FC_Trans`. Een verkeerde functie wordt verbeterd (bv. de 19 `FC_Trans` in PortalLoader) en gelogd.
3. **Merge in een vertaaltekst** (`MergeStrings*`, `.Merge*` binnen `FC_Trans*`) wordt omgezet naar `FC_MakeText_EXTn(FC_Trans*(n,'..{1}..'),var)`. Kan dat niet eenduidig, dan rapporteer ik het en verander ik niets.
4. **Nieuwe literals zonder `FC_Trans*`** die naar de HMI gaan, zoek ik als kandidaten: toewijzingen aan `q_sStatus`/`q_sError`/`sStatus`/`sError`, de teksttussenkomst in `SetError(...)`, `FB_MessageBox.Show`, IO- en asnamen, en de eerste parameter van `FC_MakeText_EXTn` als het resultaat naar zo'n bestemming gaat. Uitgesloten zijn: `AddToList*`, `//NOTRANS`, `(*NOTRANS*)`, `(*NOTRANSBLOCK*)`…`(*/NOTRANSBLOCK*)`, `(*NOTRANSPOU*)`, communicatie- en protocolteksten, codes (1-2 letters + cijfers) en teksten zonder woorden. Ik kijk de lijst met kandidaten na voor ik iets inwikkel. Twijfelgevallen worden gerapporteerd en niet gewijzigd.
5. **Opnieuw nummeren**: per functie, in volgorde van eerste voorkomen in de projectboom, van 1 tot N. Exact dezelfde tekst krijgt hetzelfde nummer.
6. **Uitvoer**:
   - een JSON-bestand voor `WriteCode` met enkel de gewijzigde blokken;
   - `Fiber.plc.txt`, `Common.plc.txt` en `Loader.plc.txt` (formaat `ID;tekst`, gesorteerd, CRLF);
   - de log (zie hieronder).
7. **Conflictrapport**: oude nummers met twee teksten (ter info), een `FC_Trans*` met een niet-literal tekst, een `FC_Trans*` binnen NOTRANS/NOTRANSPOU, teksten langer dan de maximale lengte, en twijfelachtige kandidaten.
8. **Tabelgrootte**: vereist = maxFiber + maxCommon + maxLoader + 1, te vergelijken met `Gp_uiMaxNrOfLanguageFileLines`. In de coredump van 03/10 is die 500, en de verwachte nood is ongeveer 1500. Is de waarde te klein, dan meld ik dat expliciet.

## Stap 4 – Toepassen
`WriteCode` met het JSON-pad, dan `Compile` (alleen fouten). Daarna exporteer ik opnieuw en draai ik het script in controlemodus: geen nummer 0 meer, één tekst per nummer, functie past bij de map, en de 3 bestanden komen 1-op-1 overeen met de code. Het project wordt **niet** opgeslagen zonder akkoord.

## Stap 5 – Bestanden en log
- De 3 bestanden worden overschreven in `bin\Debug\languages\`. Combi.plc.txt, AllLanguages.csv en de andere bestanden blijven onaangeroerd. Let op: de huidige Common.plc.txt en Fiber.plc.txt daar bevatten **Franse** tekst en staan niet in git. De log bewaart van elke lijn het origineel, en is daarmee de enige back-up.
- De log komt in `bin\Debug\languages\Vertaallog_20261116_HHMM.md` (sessiemap) met:
  - een tabel met de codewijzigingen (POU-pad, sectie Code/Variables, lijnnummer, origineel, nieuw);
  - een tabel met de wijzigingen in de bestanden (bestand, lijnnummer, origineel, nieuw);
  - het conflictrapport en de tabelgrootte.

## Stap 6 – Skill bijwerken
In `...\SOMM\Skills\Boschert-LaserMachine--plc-teksten-vertalen\SKILL.md`:
- Fiber.plc.txt is altijd het hoofdbestand (Combi samengevoegd; de PLC laadt altijd Fiber → Common → Loader).
- De PLC-tekstbestanden staan in `bin\Debug\languages`. `zu` hoort bij het PC-programma en is niet aan te raken.
- Nieuwe tekst = zonder `FC_Trans*` of met nummer 0. Nummer 0 is ongeldig en moet een nummer krijgen.
- Elke ronde: de tabelgrootte berekenen en melden als `Gp_uiMaxNrOfLanguageFileLines` (library-parameter) te klein is. Het PLC-programma geeft dan ook de fout `Translation_table_too_small`.
- Elke ronde: een verplichte volledige log (formaat zoals hierboven) en een conflictrapport.
- Nummers behouden blijft de regel. De volledige hernummering van 16/11/2026 vermelden als eenmalig.
- Het script uit stap 3 opnemen als bijlage `vertaalronde.py`, met een regel "gebruik dit bij een ronde".

## Te melden (buiten scope, enkel rapporteren)
De HMI (`Popup_Languages`) uploadt voor CombiLaser `Combi.plc.txt`, en heeft geen case voor MPL4020. Fiber.plc.txt en Loader.plc.txt moeten er nog bij.

## Verificatie
- Compileren zonder fouten na stap 1 en na stap 4.
- Het script in controlemodus op een nieuwe export: 0 problemen.
- Steekproef met `GetCode` op 3 POU's (één per map): de nummers kloppen met de bestanden.
- Online, in simulatie, als de gebruiker dat wil: de 3 bestanden naar de PLC (`Languages/<taal>/`), een taal kiezen, en `fbTranslationManager.q_dwMaxID`, `G_dwOffsetTransC` en `G_dwOffsetTransP` lezen. Met `G_xShowTransNumbers` de prefix controleren. Met een bewust te groot bestand testen of de fout `Translation_table_too_small` komt. Dat test meteen ook of `q_dwMaxID` overgeslagen regels meetelt.
