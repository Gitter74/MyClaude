# Een PLC-project vertalen

Wij vertalen PLC-teksten **op StringID**, niet op tekst. Elke zichtbare literal in de
ST-code wordt in de code zelf gemarkeerd met zijn ID; de controller zoekt bij runtime
de vertaling op in een taalbestand. De basistekst blijft gewoon in de code staan en is
meteen de fallback (taal 0 = Engels).

De vertaling is **uitgesteld**: `FC_TRANS(716,'Start load language {1}')` levert geen
tekst op maar een gecodeerde string `<716>Start load language {1}`. Variabelen worden
er met `FC_MakeText_EXT{N}` als extra delen achter geplakt, en pas op het punt van
tonen decodeert `FC_GetText` (of `FC_GetTextNoTrans`) alles naar leesbare tekst — mét
de juiste woordvolgorde van de doeltaal. Wie dat decoderen vergeet, ziet `<716>…` op
het scherm. Volledig mechanisme: [helper-plc-runtime.md](helper-plc-runtime.md).

## De drie delen

| Deel | Wat | Waar |
|---|---|---|
| **PLC-library `AUT_Translation`** | `FC_TRANS`, `FC_MakeText*`, `FC_GetText*`, `FB_TranslationManager`, types `TRANSLATIONSTRING`/`TRANSLATIONWSTRING` | referentie in het project (bij het schrijven: v1.1.1.7, ME2.2.2) |
| **PC-tool `AUT_TranslationHelper`** | Machine Expert-add-in die de ST-code scant, literals omzet naar `FC_TRANS(id,'tekst')`, CONCAT's naar `FC_MakeText{N}` en de tekstlijst exporteert/importeert | start je op het **geopende** ME-project |
| **Taalbestanden** | platte tekst, één regel `ID;tekst` per string, één bestand per taal | op de controller onder `Languages/<taal>/` |

Het contract tussen de drie is exact één ding: **het nummer in `FC_TRANS(<id>, ...)`**.
Raakt dat nummer los van de tekstlijst, dan is de vertaling stuk — vandaar dat het
grootste deel van de werkvolgorde hieronder over ID-beheer gaat.

> Het voorbeeldproject `ME2220_CU` is enkel een *voorbeeld* van hoe je dit in code
> toepast. Kopieer het patroon, niet de projectspecifieke namen (`CU.plc`, `PRG_X`, …).

Dit blad gaat over de **PLC-kant**. Het vertalen van de tekstlijst naar andere talen
gebeurt met de **TranslationManager** ([manager-language-files.md](manager-language-files.md)), en het
bijhorende PC-programma heeft zijn eigen tool
([helper-c-project.md](helper-c-project.md)). Hoe de drie samenhangen:
[SKILL.md](../SKILL.md).

## Eenmalige opzet in een nieuw project

1. **Library `AUT_Translation` toevoegen** aan de Library Manager.
2. **Een `PRG_Translations` maken** die een `FB_TranslationManager` aanstuurt: taalmap,
   bestandsnaam, extensie en separator zetten, laden, en bij succes
   `GVL_Translation.G_uiActiveLanguage` zetten. Volledig patroon + alle in-/uitgangen:
   [helper-plc-runtime.md](helper-plc-runtime.md).
3. **Een `FB_TranslationInterfaces` maken** die `IF_Translate`, `IF_ErrorTranslate` en
   `IF_ErrorText` implementeert en doorschakelt naar de FC's. Daarmee kunnen andere
   libraries (AUT_Error, AUT_Diagnostics) vertalen zonder de translation-library te
   kennen. Zie hetzelfde detailblad.
4. **De rest inhaken:** waar `PRG_Translations` aangeroepen wordt, de adapter in een GVL,
   de fouttekst-CASE, de HMI-tekstcache en de `GPL_Check`-bewaker →
   [helper-plc-project-wiring.md](helper-plc-project-wiring.md).
5. **Eerste start van de add-in** maakt vanzelf het programma
   `AUT_TranslationHelper_Settings` in de projectwortel aan. Vul daar `#Exclude` in met
   alles wat niet gescand mag worden (libraries, templates, generated code). Formaat en
   valkuilen: [helper-plc-translation-files.md → Instellingen in het project](helper-plc-translation-files.md#instellingen-in-het-project).

## De vaste volgorde van een vertaalronde

Deze volgorde is niet vrijblijvend — stap 3 vóór stap 4 is het verschil tussen
"bestaande vertalingen blijven werken" en "alles opnieuw laten vertalen".

0. **Eerst een projectarchief, dan akkoord.** De add-in herschrijft de code ter plaatse,
   zonder backup of undo (al vanaf stap 2). Maak vóór je de add-in start een
   projectarchief (of commit), zeg de gebruiker waar het staat, en wacht op zijn akkoord
   vóór je code laat herschrijven. **`Renew all IDs` (stap 5) vraagt altijd een apart,
   uitdrukkelijk akkoord**: het hernummert alles en koppelt elke bestaande vertaling los.
1. **Project openen in Machine Expert** en de add-in starten. Ze werkt rechtstreeks op
   het geopende project; er is geen apart bestand.
2. **Concats laten omzetten.** Bij het opstarten vraagt de tool of `CONCAT`/
   `MERGESTRINGS` vervangen mogen worden door `FC_MakeText{N}`. Doen — aan elkaar
   geplakte stukken tekst zijn niet vertaalbaar (zie de regel over woordvolgorde in
   [helper-plc-code-conventions.md](helper-plc-code-conventions.md)).
3. **`Load/Show Existing Trans File`** → de tekstlijst van de vorige ronde inladen.
   Hierdoor herkent de tool bestaande ID's en hergebruikt ze. **Sla je dit over, dan
   krijgen bestaande teksten nieuwe nummers en matcht geen enkele bestaande vertaling
   nog.**
4. **Beslissen wat vertaald wordt.**
   - In de **boom**: een POU uitvinken = niet vertalen → de tool zet `(*NOTRANSPOU*)`.
   - In de **lijst**: per tekst `Translated` / `NotTranslated` / `Undecided`
     (rechtsklik: "Change all shown to …"). `NotTranslated` → `(*NOTRANS*)` achter de
     literal.
   - Wat je op `Undecided` laat staan wordt bij het updaten alsnog op `Translated`
     gezet als de instelling *Auto Translate All Undecided* aanstaat (standaard aan).
5. **`Update Translation In Code`.** Er komt eerst een conflictscherm (dubbele ID's /
   dezelfde tekst met verschillende ID's). Los dat op, kies een *Start ID*, en pas dan
   `Update IDs`. **`Renew all IDs` hernummert álles** — alleen bij een bewuste
   totale hernummering. Daarna herschrijft de tool de code.
6. **Handmatige nabewerking:** `_EXT` zetten waar een `FC_TRANS(...)` in de argumenten
   van een `FC_MakeText{N}` staat. **De tool doet dit niet.** Zie
   [helper-plc-code-conventions.md](helper-plc-code-conventions.md).
7. **Project compileren** — de tool herschrijft ruwe tekst, dus dit is de enige
   controle dat de rewrite klopt.
8. **Tekstlijst exporteren** (`Load/Show Existing Trans File` → `Save`, standaard
   `TextList.txt`). Wat er in dat bestand staat: [helper-plc-translation-files.md](helper-plc-translation-files.md).
9. **De lijst in de referentiemap `zu` zetten**, onder de naam die het PC-programma naar
   de controller uploadt (`CU.plc.txt`, `Common.plc.txt`, …) — dus
   `Languages\zu\<naam>.plc.txt` bij het PC-programma. Van daaraf neemt de
   **TranslationManager** het over: die maakt en beheert alle andere talen en levert de
   Excel aan de vertaler. Zie [manager-language-files.md](manager-language-files.md).
10. **Uitrollen doet het PC-programma zelf** (FTP naar `Languages/<CODE>/` op de
   controller). Vanuit Machine Expert zet je niets op de machine. Het volledige plaatje:
   [SKILL.md](../SKILL.md).

## Gouden regels

- **Het ID is het contract.** Wijzig een basistekst gerust, maar hergebruik nooit een
  ID voor een andere tekst en hernummer nooit "voor de netheid".
- **Respecteer de ID-bovengrens van je library-build**
  (`Gp_uiMaxNrOfLanguageFileLines`; wat jouw project verwacht staat in zijn `GPL_Check`).
  Een taalbestandregel met een hoger ID wordt bij het laden **stil genegeerd** en die
  tekst blijft Engels. Controleer na het laden `q_dwMaxID` tegen het aantal teksten dat de
  tool in `AUT_TranslationHelper_Settings` noteert.
- **Decodeer vóór je toont.** Een `TRANSLATIONSTRING` onderweg is geen leesbare tekst:
  altijd `FC_GetText` (scherm) of `FC_GetTextNoTrans` (log, diagnose, telegram) als
  laatste stap.
- **Eén tekst = één ID.** De tool groepeert alle identieke literals over het hele
  project op één ID. Twee plaatsen met dezelfde zin krijgen dus dezelfde vertaling —
  wil je dat niet, maak de teksten dan verschillend.
- **Laad altijd eerst de bestaande tekstlijst** (stap 3).
- **Variabelen horen in `{1}`-plaatshouders**, nooit in een `CONCAT`. Een vertaler moet
  de woordvolgorde kunnen omdraaien.
- **Alleen ST wordt gescand, en alleen de code — niet de declaratie.** Een
  `sTekst : STRING := 'Fout';` in het VAR-blok wordt niet gevonden. FBD/LD/SFC-code
  evenmin.
- **Wat naar diagnose/log/lijncommunicatie gaat, vertaal je niet mee** — gebruik
  `FC_GetTextNoTrans`, zodat een logregel niet meebeweegt met de taalkeuze van de
  operator.

## Detailbladen

- **Codeconventies** — `FC_TRANS`, `FC_MakeText{N}` vs `FC_MakeText_EXT{N}`,
  `FC_GetText`/`FC_GetTextNoTrans`/`FC_GetTextFromHMI`, de drie NOTRANS-markers, en wat
  de scanner wel/niet ziet → [helper-plc-code-conventions.md](helper-plc-code-conventions.md)
- **PLC-runtime** — het codeer-/decodeerformaat, `FB_TranslationManager`, de stapketen,
  taalbestand-paden, de grenzen uit `GPL_Translation`, het openstaande WSTRING-punt →
  [helper-plc-runtime.md](helper-plc-runtime.md)
- **Inbouw in een project** — aanroepketen, de adapter in een GVL, fouttekst-CASE, de
  HMI-tekstcache met `ET_TransStrings`, idiomen (gecodeerd bewaren, coded strings
  vergelijken) en `GPL_Check` →
  [helper-plc-project-wiring.md](helper-plc-project-wiring.md)
- **Tekstlijsten & ID-beheer** — bestandsformaat, conflictsoorten en hoe je ze
  oplost, de `AUT_TranslationHelper_Settings`-POU →
  [helper-plc-translation-files.md](helper-plc-translation-files.md)

Werk je aan de **add-in zelf** (C#), dan is dat een ander blad:
[helper-plc-internals.md](helper-plc-internals.md).
