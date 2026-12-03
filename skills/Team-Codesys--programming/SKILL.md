---
name: Team-Codesys--programming
description: Codeerrichtlijnen (Automotion Coding Standards V6.0) en praktijkvalkuilen voor het schrijven, wijzigen en nakijken van Structured Text in Machine Expert/CODESYS, plus de CAA File-library voor bestanden op de PLC.
when_to_use: Een FB/POU/actie schrijven, aanpassen of reviewen, stappenmachine (uiStepNr), online een fout zoeken, handshakes/xSafeToMove, of bestanden lezen/schrijven op de PLC (CAA File, File.Open/Read).
---

# CODESYS — codeerrichtlijnen en valkuilen (Automotion)

Bron: **Automotion Coding Standards V6.0** (`Knowledge Database\CodingStyleGuidelines\Automotion Coding Standards V6.0.docx`, 17/02/2026); bij tegenspraak wint dat document. Namen: [[Team-Codesys--naming-conventions]]. MCP-mechaniek: [[Team-Codesys--mcp]].

- Werk altijd via de CodesysServer MCP-tools (nooit rechtstreeks op `.project`/`.library`). Geen MCP-verbinding → stop en meld het.
- Bestaande code volgt deze regels vaak niet. Nieuwe code wel; in bestaande code meld je afwijkingen maar herschrijf je niet ongevraagd.
- Compileer na elke wijziging (`Compile`, filter `errors`).
- Meertalige teksten: [[Team-Translation--overview]] (oudere projecten gebruiken `Trans('nl','fr','en')`).

## Stijlregels in het kort (volledig: references/style-rules.md)

**Declaraties**
- Volgorde: VAR CONSTANT → VAR_INPUT → VAR_IN_OUT → VAR_OUTPUT → VAR_INST → overige VAR. In constants/inst/VAR op type: BOOL → BYTE → WORD, DWORD → INT, UINT, DINT, UDINT → REAL, LREAL → STRING → enums → structs → timers, triggers → FB's, interfaces.
- Uitlijnen met **tabs** — niet met de hand: [[Team-Codesys--tools]] → references/line-out-variables.md. Commentaar achter inputs/outputs.
- Globale variabelen altijd met hun GVL ervoor (`GVL_Program.G_xEmcyStopOk`); enums hebben een `None`(=0), expliciete nummers, en worden gekwalificeerd gebruikt (`ET_CommandState.Done`).
- Arrays: ondergrens 1, bovengrens een constante/enum. **Nooit** persistent/retain in een PROGRAM/FUNCTION/FB.

**Switch case** (sjabloon: references/switch-case-template.md)
- Eén CASE per POU, stapvariabele `uiStepNr` (subcyclus: `uiStepNr_SubCycleX`), commentaar achter elk stapnummer, lege regel erboven en eronder.

| Bereik | Fase |
|---|---|
| `0` | Gestopt, wacht op enable |
| `20–999` | Init |
| `1000–49999` | Cyclus (volgende stap +20, gaten tussen sequenties) |
| `50000–50100` | Berichten (ouder: `55000–55100` — volg het project) |
| `60000–64000` | Einde cyclus |
| `65000–65500` | Stop — stoppen gaat **altijd via 65000** vóór 0 |

- De cyclus wordt altijd aangeroepen (ook inactief, dan in 0). Eén ding per stap; `sStatus` in wachtstappen.
- `FB_LogSteps` net boven en onder de CASE; `tDelay` + `xFirstLoopInStep` vóór de CASE; `xRedo` met `REPEAT … UNTIL`; stap-voor-stap via `xDoStep` (statussen vóór de check).

**Codeerstijl**
- Geen witruimte vóór `:=` (`xA:=TRUE;`), erachter enkel voor uitlijning. Enum: `None:=		0,`.
- **Nooit `NOT`** — schrijf `=FALSE`. Geen getallen in code (enum/constante; tijden `T#…` mogen letterlijk). Eén statement per regel.
- Minimale voorwaarden bovenaan met `RETURN`. Blokken > 30 regels → aparte actie/methode.
- Bugfix: commentaar wat/waarom, in andermans code met je initialen. Schrijft Claude de code: de naam van de gebruiker voor wie je werkt (uit CLAUDE.md/memory), **nooit 'Claude'**; naam niet zeker → vragen.
- Blokscheiders `(*- Titel ----*)` ± 180 tekens, binnen een POU even lang. Logische uitdrukking > 3 variabelen over meerdere regels, operator (`AND`/`OR`) vooraan de volgende regel. Geneste `IF/ELSIF/ELSE` voor feedback via `sStatus`.
- FB's: geen globale variabelen (behalve constanten), alles via in/outputs, zoveel mogelijk privé, commentaar onder de declaratie, running counter bovenaan, continu aangeroepen (execute/enable).
- Logging tijdens het schrijven, systematisch, enkel bij verandering; `uiStepNr`/`sState` als property met logging in de Set; eventhandlers + listeners.
- **Strings: geen `CONCAT`** (beperkte lengte, trager). Bouw teksten met `FC_MakeText{N}('… {1} {2}', a, b)` uit de toolbox; voor een vertaalbare tekst `FC_MakeText_EXT{N}` ([[Team-Translation--overview]]). Getal naar tekst: `STR(rWaarde, iDecimalen)`, niet `REAL_TO_STRING` (kan wetenschappelijke notatie geven).
- **Signalen bij voorkeur in de cyclus**; buiten de CASE enkel wat elke scan moet kloppen (toestandsbits, Done-resets, pointers, signalen die rechtstreeks uit andere signalen volgen).
- Communicatie tussen units: `ST_ComUnitAToUnitB`/`ST_ComUnitBToUnitA`, master/slave, `ET_CommandState`. Product doorgeven tussen transportunits: Request/Granted/Done. Mechanische overlap: handshakes + `xSafeToMove` in actie `SafeToMove`.

## Valkuilen (volledig met voorbeelden: references/pitfalls.md)

1. **Timer herstart** enkel na minstens één cyclus `IN=FALSE` → reset `IN` op elke stapwissel (patroon vóór de CASE); roep elke timer elke cyclus aan.
2. **Pointers** één keer bovenaan de FB testen (fout + `RETURN`), daarna geen `<>0`-guards meer.
3. **`ADR()`-buffers**: controleer elementtype én aantal (ook bij 2D-rijen en `MemCpy`). Loop bij elk nakijkwerk alle `ADR(` na; een prefix die botst met het gebruik (`as` vs `ast`) is een alarmsignaal.
4. **Geen short-circuit** in `AND`/`OR` → index/deref achter een guard met `AND_THEN`/`OR_ELSE`, guard als eerste operand. Code verplaatsen verandert wanneer ze loopt.
5. **REAL/LREAL** nooit met `=`/`<>` vergelijken, ook niet tegen 0.0 → `ABS(a-b) < tolerantie`.
6. **Online foutzoeken**: kijk eerst of/welke `CheckBounds`/`CheckRange*`/`CheckDivByZero`/`CheckPointer`-PRG's getriggerd worden.
7. **Structs tussen PLC's** (Modbus/byte-kopie): velden op grootte geordend, reserve tot veelvoud van 8 bytes, zelfde typetekst in beide projecten; M241: struct op `%ML` (= `%MW(4·n)`).

## Referenties

| Bestand | Lees wanneer |
|---|---|
| [references/style-rules.md](references/style-rules.md) | Je twijfelt over een stijlregel of een review grondig wil doen: volledige tekst van alle regels met voorbeelden. |
| [references/pitfalls.md](references/pitfalls.md) | Bij nakijkwerk, online foutzoeken, of als een van de valkuilen hierboven speelt (met concrete projectvoorbeelden). |
| [references/switch-case-template.md](references/switch-case-template.md) | Bij elke nieuwe stappenmachine: het volledige sjabloon van een cyclus. |
| [references/communication-handshake.md](references/communication-handshake.md) | Twee units die communiceren: structuren, master/slave, Execute/Done/Abort, DoInit/InitDone, `ET_CommandState`; product doorgeven tussen transportunits (Request/Granted/Done, pauze, data verplaatsen, relais). |
| [references/collision-prevention.md](references/collision-prevention.md) | Units die mechanisch in elkaars ruimte kunnen komen: de twee veiligheidslagen en `xSafeToMove`. |
| [references/caa-file.md](references/caa-file.md) | Bestanden lezen/schrijven op de PLC met CAA File (`File.Open`/`Read`/`Write`/`Close`, handles, CSV parsen) — o.a. de valkuil dat de outputs resetten zodra `xExecute` FALSE wordt. |

---
*Versie 1.0.2 — historiek: [RELEASENOTES.md](RELEASENOTES.md)*
