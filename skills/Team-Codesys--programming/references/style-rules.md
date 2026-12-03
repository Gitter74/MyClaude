# Stijlregels (Automotion Coding Standards V6.0) — volledige tekst

Bron: Automotion Coding Standards V6.0 (bij tegenspraak wint dat document). Namen: [[Team-Codesys--naming-conventions]].

## Declaraties

**Volgorde van de groepen:** VAR CONSTANT → VAR_INPUT → VAR_IN_OUT → VAR_OUTPUT → VAR_INST → overige VAR.

- Binnen inputs, in/outs en outputs: de volgorde die praktisch is voor de functie van de POU.
- Binnen constants, inst en overige VAR, op type:
  BOOL → BYTE → WORD, DWORD → INT, UINT, DINT, UDINT → REAL, LREAL → STRING → enums → structuren →
  timers, triggers → function blocks, interfaces.

**Opmaak:**
- Namen en types in de declaratie met **tabs** uitgelijnd (de tool line-out-variables doet dit,
  zie [[Team-Codesys--tools]]).
- Commentaar achter inputs en outputs over hun functie, zoveel mogelijk; achter andere relevante variabelen mag.

```iecst
VAR_INPUT
	i_xEnable		: BOOL;		//When true the function block's code is called, when false it stops asap
	i_sName			: STRING;	//Name of this functionblock
END_VAR
```

**Gebruik:**
- Globale variabelen **altijd met hun GVL ervoor**: `GVL_Program.G_xEmcyStopOk`.
- Enumeraties hebben altijd een **`None`**-waarde, bij voorkeur `0`; geef de waarden bij voorkeur
  expliciete nummers (`None:=		0,`); gebruik ze altijd gekwalificeerd: `etCommandState:=ET_CommandState.Done`.
- Arrays: ondergrens **1** (tenzij iets anders verplicht is), bovengrens een **constante of enum**:
  `G_awBufferForDirectAddressing AT %MW0 : ARRAY[1..Gc_dwHMIMaxSizeDirectAddressing] OF WORD;`
- **Nooit** persistent/retain-variabelen in een PROGRAM, FUNCTION of FUNCTION_BLOCK.

## POU's plaatsen

- POU's die bij elkaar horen samen in een map (bv. een FB met de structs en enums van zijn in/uitgangen).
- Wordt een POU maar in één deel gebruikt, zet dat in de naam: `FB_U55_PickUpUnit`.
- Globaal gebruikte POU's in de map **`Tools`** van MainMachine.

## Switch case (stappenmachine)

Volledig sjabloon: [switch-case-template.md](switch-case-template.md).

**Stijl**
- **Eén switch case per POU.** Subcycli met een eigen CASE in een aparte POU (actie, methode, FB).
- De stapvariabele heet **`uiStepNr`**; bij een subcyclus met suffix: `uiStepNr_SubCycleX`.
- **Elke stap** heeft commentaar achter het stapnummer met een korte uitleg.
- Een lege regel boven en onder elk stapnummer.
- Code onder een stap inspringen; het stapnummer staat altijd minder ver ingesprongen.

**Stapnummers** — zo zie je in één oogopslag in welke fase de cyclus zit:

| Bereik | Fase |
|---|---|
| `0` | Cyclus gestopt, wacht op enable |
| `20–999` | Init-stappen |
| `1000–49999` | Cyclusstappen |
| `50000–50100` | Berichtstappen. Oudere templates gebruiken nog `55000–55100` (55000/55020) — volg in bestaande code wat het project gebruikt |
| `60000–64000` | Einde-cyclus-stappen |
| `65000–65500` | Stop-stappen |

- Binnen een reeks is de volgende stap **+20**.
- Tussen reeksen laat je **gaten** ("cyclusgebieden"): oppakken 1000..1200, testen 2000..2400,
  plaatsen 3000..3100. Zo zie je aan het nummer welke stappen bij dezelfde sequentie horen.

**Werking**
- Een **init-sequentie** initialiseert de cyclus voor de normale cyclus start.
- Stoppen gaat **altijd via 65000** vóór stap 0. In 65000 worden signalen/objecten gereset/gestopt
  zodat het proces stilstaat en alles schoon is voor een herstart.
- Is de cyclus niet enabled → naar 0, altijd via 65000.
- De cyclus wordt **altijd aangeroepen**, ook als de module niet actief is (dan in stap 0).
- Einde cyclus gevraagd → probeer netjes te stoppen (proces afwerken indien mogelijk) en ga dan naar 60000.
- **Eén ding per stap.**
- **Schrijf signalen bij voorkeur in de cyclus, in de stap waar ze veranderen.** In een stap zie je
  wanneer en waarom een signaal verandert; een signaal dat elke scan buiten de CASE berekend wordt, is
  moeilijker te volgen. Buiten de CASE horen wel: toestandsbits (bv. "started"), het automatisch resetten
  van Done-signalen, het verversen van pointers (`ADR`), en signalen die elke scan rechtstreeks uit andere
  signalen volgen. Twijfel je, zet het in de stap. **Herschrijf bestaande code hiervoor niet ongevraagd.**
- Schrijf de **status** (`sStatus`) in stappen waar het proces op iets wacht.
- Een **`FB_LogSteps`** per switch case, aangeroepen **net boven en net onder** de CASE.
- Een **`tDelay`**-timer en een **`xFirstLoopInStep`**, beheerd vóór de CASE (zie [pitfalls.md](pitfalls.md) §1).
- Een **`xRedo`**-variabele, zodat meerdere stappen in één PLC-cyclus doorlopen kunnen worden
  (`REPEAT … UNTIL (xRedo=FALSE)`).
- Berichten voor operatorinteractie kunnen in de switch case gezet worden, met verwijzing naar
  stapnummers afhankelijk van het antwoord van de operator.
- **Stap-voor-stap** (debuggen): de ontwikkelaar implementeert dit zelf door `xDoStep` aan het begin
  van elke stap te checken. Zorg dat externe zaken blijven werken in stap-voor-stap (bv. een motor
  die op een sensor stopt). Zet statussen **vóór** de stap-voor-stap-check.

## Codeerstijl

- **Nooit witruimte vóór `:=`**, en in de meeste gevallen ook niet erachter: `xSomeVariable:=TRUE;`
  Witruimte **achter** `:=` mag enkel wanneer uitlijning over meerdere regels de code leesbaarder maakt.
  Ook enumwaarden: `:=` direct achter de naam, uitlijnen met tabs **erna** — `None:=		0,`
  (zie `ET_CommandState` in [communication-handshake.md](communication-handshake.md)).
- **Gebruik nooit `NOT`** — schrijf `=FALSE`: `IF xDoorClosed=FALSE THEN`, niet `IF NOT xDoorClosed THEN`;
  `xResult:=(xA=FALSE) AND xB;`, niet `xResult:=NOT xA AND xB;`.
- **Geen getallen in code** — vervang ze door een enum of constante. **Uitzondering: tijden** (`T#…`) mogen letterlijk in de code; maak er pas een constante van als dezelfde tijd op meerdere plaatsen gebruikt wordt.
- Zet commentaar bij de code.
- Bij een bugfix: commentaar wat en waarom er veranderd is; in code van een andere programmeur met je **initialen**.
  Schrijft Claude de code, dan komt in dat commentaar de naam (of initialen) van de **gebruiker** voor wie Claude werkt, nooit 'Claude' —
  de gebruiker is verantwoordelijk voor de wijziging. Haal de naam uit CLAUDE.md of de user-memory; staat ze er niet of twijfel je, vraag ze
  (een naam afleiden uit een e-mailadres of uit oude notities gaf al verwarring).
- Codeblokken van **meer dan 30 regels** bij voorkeur naar een aparte actie/methode.
- Check minimale voorwaarden bovenaan met **`RETURN`** in plaats van lange IF's:
  `IF (pstSettings=0) THEN RETURN; END_IF; (*Settings not yet assigned*)`
- **Eén statement per regel.** Plak geen meerdere toewijzingen op één regel met `;` (teamvoorkeur 2026-08-13).

**Blokscheiders**
- Scheid blokken die samenhoren met een horizontale scheider `(*------*)`, lang genoeg om op te
  vallen (± 180 tekens), binnen één POU allemaal even lang.
- Commentaar in de scheider begint na het eerste streepje: `(*- Timer -------------*)`, of er net onder.
- Code van het blok bij voorkeur ingesprongen t.o.v. de scheider; een lege regel boven en onder.

**Logische uitdrukkingen**
- Meer dan 3 variabelen → over meerdere regels, ingesprongen.
- Een regel eindigt **nooit** op `AND`/`OR`; de operator staat vooraan de volgende regel.

```iecst
xResult:=xStatement1
	AND xStatement2
	OR xStatement3;
```

**IF**
- Code binnen een IF altijd ingesprongen; bij grote IF's een lege regel na de IF-regel.
- Gebruik waar mogelijk een geneste `IF/ELSIF/ELSE` voor betere feedback:

```iecst
IF xStatement1=FALSE THEN
	sStatus:='Waiting for statement 1';
ELSIF xStatement2=FALSE THEN
	sStatus:='Waiting for statement 2';
ELSIF xStatement3=FALSE THEN
	sStatus:='Waiting for statement 3';
ELSE
	sStatus:='Everything is ok';
	xResult:=TRUE;
END_IF;
```

**Function blocks**
- **Geen globale variabelen** in een FB (behalve constanten). Alle data via inputs/outputs.
- Zelfde stijl en volgorde van code in alle FB's.
- Enkel het nodige naar buiten communiceren; zoveel mogelijk privé.
- Net onder de declaratie kort commentaar wat de FB/functie doet of levert.
- Een **running counter** bovenaan de FB, zodat je ziet of hij aangeroepen wordt.
- FB's worden **continu aangeroepen**; hun werking hangt af van een execute- of enable-input.

**FOR-lussen**: geef de iteratievariabele een naam die zegt wat er geïndexeerd wordt.

**Strings**
- **Geen `CONCAT`** — beperkte stringlengte en trager. Bouw teksten met `FC_MakeText{N}('… {1} {2}', a, b)`
  uit de toolbox (`N` = aantal variabelen). Een vertaalbare tekst (`FC_TRANS`) gaat via `FC_MakeText_EXT{N}`,
  zie [[Team-Translation--overview]].
- **Getal naar tekst: `STR(rWaarde, iDecimalen)`** — niet `REAL_TO_STRING`, dat kan wetenschappelijke notatie geven
  en heeft geen vast aantal decimalen.

```iecst
sValue:=FC_MakeText2('{1} {2}', STR(rTemperature, 1), sUnit);	(*niet: CONCAT(CONCAT(REAL_TO_STRING(rTemperature), ' '), sUnit)*)
```

## Communicatie en botsingen

- Twee units die communiceren: twee structuren (`ST_ComUnitAToUnitB` / `ST_ComUnitBToUnitA`),
  master/slave-handshake, `ET_CommandState` → [communication-handshake.md](communication-handshake.md).
- Units die mechanisch in elkaars ruimte kunnen komen: handshakes + onafhankelijk `xSafeToMove`-mechanisme
  in een actie `SafeToMove` → [collision-prevention.md](collision-prevention.md).

## Logging

- Voeg logging toe **tijdens** het schrijven; denk bij elke cyclus/module na over wat je wil loggen.
- Systematisch, overal in dezelfde stijl.
- Ook in eigen functies en FB's, met een **input om logging aan/uit te zetten**.
- Geen spam: vergelijk met vorige waarden en log enkel bij verandering.
- Maak **`uiStepNr` en `sState` properties** en log hun waarde in de **Set** van de property.
- Log communicatiesignalen van/naar modules van derden, met instellingen om dat aan/uit te zetten.
- **Eventhandlers en listeners:** elke module heeft een eventhandler die events verzamelt (machine
  start, fout actief, product klaar, …). De module meldt wat er gebeurt aan de handler; listeners
  registreren zich erop en bevatten de logging-/rapportagecode. Zo blijft de code proper en komt alle
  data op één plek samen. OEE, logging, cyclustijdfuncties … worden listeners.
