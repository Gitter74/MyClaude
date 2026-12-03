# Valkuilen uit de praktijk

## 1. Timers herstarten: zet `IN` minstens 1 cyclus op FALSE

Een `TON`/`TOF`/`TP` herstart **alleen** wanneer de ingang `IN` eerst minimaal **één PLC-cyclus FALSE**
is geweest vóór hij weer TRUE wordt. Wie een timer (her)gebruikt zonder die FALSE-flank krijgt een
timer die blijft doortellen vanaf z'n vorige waarde i.p.v. opnieuw vanaf 0 — een veelvoorkomende,
moeilijk te vinden bug.

Het standaardpatroon (vóór de `CASE`, zoals in het sjabloon):

```iecst
(*- Timer ---------------------------------------------------------------------------------------*)
IF uiStepNr<>uiPrevStepNr THEN
	tDelay.IN:=FALSE;
	tonPusher.IN:=FALSE;		(*elke timer die over stappen heen hergebruikt wordt, hier toevoegen*)
	xFirstLoopInStep:=TRUE;
END_IF
uiPrevStepNr:=uiStepNr;
tDelay();
```

Hierdoor is er bij elke `uiStepNr`-overgang precies één cyclus waarin `IN=FALSE`, en telt de timer
in de nieuwe stap van nul af.

**Concreet voorbeeld — `FB_Aanvoer_TB1`:** dezelfde timer-instantie werd gebruikt in de stap "duwer
vooruit" (wachten op sensor duwer voor) én in de stap "duwer terug" (wachten op sensor duwer achter).
Zonder herstart bij de stapwissel liep de maximale-tijdbewaking van de tweede stap verder op de reeds
verstreken tijd van de eerste.

**Vuistregels:**
- Roep elke timer **elke cyclus** aan (anders telt hij niet). Stuur het herstarten via `IN`.
- Eén timer over meerdere stappen → herstart op stapwissel via het patroon hierboven.
- Vermijd het rechtstreeks dezelfde cyclus FALSE→TRUE pulsen zonder tussenliggende FALSE-cyclus;
  dat is géén herstart.

## 2. Pointers: enkel in het begin van de FB testen

Test een `POINTER TO ...`-ingang (of interface) **één keer, bovenaan de FB**, met `RETURN`. Slaagt die
test, dan gaan we ervan uit dat de pointer de **rest van de cyclus** geldig is en derefereer je hem
zonder verdere guards. Strooi dus **geen** `IF (i_pX<>0)`- of `(i_pX<>0) AND_THEN ...`-checks door de
hele code.

```iecst
(*- Check requirements --------------------------------------------------------------------------*)
IF (i_pstAxis=0) THEN
	q_xError:=TRUE;
	q_sErrorTxt:='No axis assigned';
	RETURN;
END_IF

(*Vanaf hier veilig dereferencen zonder herhaalde nullcheck*)
i_pstAxis^.stCmd.xStartRel:=TRUE;
```

**Vuistregels:**
- Eén nullcheck bovenaan; bij `=0` → fout zetten + `RETURN`.
- Daarna geen defensieve `<>0`-guards meer; de FB verlaat dat punt enkel met een geldige pointer.
- Test je meerdere pointers, doe ze allemaal in datzelfde blok bovenaan.

## 3. `ADR()`-buffers: controleer TYPE en GROOTTE samen

`ADR()` levert een **ongetypeerde** pointer. CODESYS controleert dus niet of de buffer waar je naar
wijst past bij het type dat de consument dereferencet. Een `pList`/`pBuffer`-veld dat je met
`ADR(mijnArray)` vult, **compileert altijd** — ook als `mijnArray` het verkeerde elementtype heeft.
Staat er daarnaast een apart `uiListSize`/`uiCount`-veld met het **aantal** elementen, dan is het
gevolg stille geheugencorruptie: de consument schrijft `aantal × SIZEOF(verwacht type)` bytes in een
buffer van `aantal × SIZEOF(werkelijk type)`. Alles wat in de GVL achter die buffer ligt, wordt
overschreven. Dat geeft sporadische, onverklaarbare fouten in plaats van een nette crash.

**Loop bij elk nakijkwerk alle `ADR(`-plaatsen in het project na** (er zijn er meestal maar een
handvol) en controleer per stuk:

1. Is het **elementtype** van de array hetzelfde als wat de consument verwacht?
2. Komt het meegegeven **aantal** overeen met de werkelijke arraygrenzen?
3. Wijs je naar een rij van een 2D-array (`ADR(arr[i,1])`), dan moet het aantal met de **rijlengte**
   kloppen, niet met het totaal.
4. Idem voor `FC_MemoryMove`/`MemCpy`: gebruik `SIZEOF(bron)` en verifieer dat bron en bestemming
   even groot zijn.

**Sterkste aanwijzing:** hetzelfde pointer-veld dat op twee plaatsen met **verschillende** types
gevuld wordt. Die twee kunnen niet allebei kloppen.

**Concreet voorbeeld — ME2120_552, diagnostiekbuffer (stond fout in álle voorgaande machineversies):**

```iecst
(*PRG_Main.Motion_Action — CORRECT*)
G_afbAxis[i].i_stDiagnostics.pList:=ADR(G_astMotionDiagnostics[i,1]);	(*ARRAY ... OF ST_DiagLine*)
G_afbAxis[i].i_stDiagnostics.uiListSize:=DIAGNOSTICSLISTSIZE;

(*PRG_Main.UpdateStructs en PRG_Slow — FOUT: buffer was ARRAY[1..500] OF DIAGSTRING*)
G_stDiagnostics.pList:=ADR(G_asDiagnostics);			(*moet ARRAY ... OF ST_DiagLine zijn*)
G_stDiagnostics.uiListSize:=Gc_iMaxDiagListSize;		(*500*)
```

`DIAGSTRING` is één tekstregel, `ST_DiagLine` is de volledige regelstruct. `FB_Diagnostics` schreef dus
ver buiten de buffer, precies over `G_xStateESM_Ok`, `G_iStateESM`, `G_xEmergencyStopOk` en
`G_xWatchdogProfinet_Ok` heen — net de bits waar de machine op afgaat.

**Vuistregels:**
- De naamgevingsconventie verraadt dit soort fouten: `G_asDiagnostics` (`as` = array of **s**tring)
  klopte niet met een lijst van structs; na de fix `G_astDiagnostics` (`ast` = array of **st**ruct).
  Botst het prefix met het gebruik, ga dan altijd kijken. Zie [[Team-Codesys--naming-conventions]].
- Librarytypes kan je via de MCP niet altijd inlezen; leun dan op de interne tegenspraak (punt
  hierboven) en op de naamgeving, en laat de gebruiker het type in de library bevestigen.

## 4. Voorwaarden: alle operanden worden geëvalueerd → gebruik `OR_ELSE`/`AND_THEN`

CODESYS evalueert standaard **álle** operanden van een `OR`/`AND`-uitdrukking (géén
short-circuit). Bevat een voorwaarde een **array-index** of **pointer-dereferentie** die enkel
geldig is wanneer een eerdere deelvoorwaarde waar is, dan wordt die toch geëvalueerd → runtime-fout
(array-bounds / null-deref), ook al "zou" de logica hem moeten overslaan.

Gebruik dan de short-circuit-operatoren **`OR_ELSE`** en **`AND_THEN`**: die evalueren de
rechteroperand enkel als dat nog nodig is.

```iecst
(*FOUT: arBoxPos[0] wordt aangesproken als uiNrOfBoxes=0 (array is [1..Gc_uiMaxNrOfBoxes])*)
IF (uiNrOfBoxes=0)
	OR ((rPos-arBoxPos[uiNrOfBoxes])>=rMinDistance) THEN

(*GOED: bij uiNrOfBoxes=0 wordt de array-toegang overgeslagen*)
IF (uiNrOfBoxes=0)
	OR_ELSE ((rPos-arBoxPos[uiNrOfBoxes])>=rMinDistance) THEN
```

**Concreet voorbeeld — een aanvoerband** (opstart-herstel): de test op een lege band gebruikte
`OR` met een array-toegang op de index van de laatste doos; bij leeg geheugen werd index 0 aangesproken.
Opgelost met `OR_ELSE`.

**Tweede voorbeeld — `FB_EQ_Xyz.Oee`**: bij een refactor werd een wachtvoorwaarde
met `afbLift[x].iq_pstFromStopper^` uit de auto-tak gehaald en liep ze voortaan **elke cyclus**, ook in de
eerste cycli na een opstart, toen de pointers nog 0 waren → PLC stopte bij de eerste boot (access violation).
Opgelost met de guard vooraan: `(afbLift[1].iq_pstFromStopper<>0 AND …) AND_THEN (…)`.
Les: **code verplaatsen verandert wanneer ze loopt** — kijk bij elk verplaatst blok de derefs en indexen na.

**Vuistregels:**
- Index/deref afhankelijk van een eerdere check → `AND_THEN`/`OR_ELSE` gebruiken (de "guard" eerst).
- `AND_THEN`: rechterkant enkel als linkerkant TRUE. `OR_ELSE`: rechterkant enkel als linkerkant FALSE.
- Plaats de guard (bv. `uiNrOfBoxes=0`, `pX<>0`, `i<=Gc_uiMax`) als **eerste** operand.

## 5. REAL/LREAL nooit vergelijken met `=` of `<>`

`REAL`/`LREAL` mogen nooit op exacte gelijkheid getest worden: afrondingsfouten maken `x = 0.0` of
`x = y` onbetrouwbaar — een waarde die "in theorie" 0 zou moeten zijn, is in de praktijk vaak
`0.0000001` of `-0.0000003`. Gebruik altijd een grensvergelijking (`>`/`<`/`>=`/`<=`), typisch met
`ABS(...)` rond het verschil.

```iecst
(* FOUT: onbetrouwbaar door afrondingsfouten *)
IF (lrRefSortingTableZ = 0) THEN ...
IF (lrPositionX <> lrPositionY) THEN ...

(* GOED: tolerantie-vergelijking *)
IF (ABS(lrRefSortingTableZ) < 0.01) THEN ...
IF (ABS(lrPositionX - lrPositionY) > 0.01) THEN ...
```

**Concreet voorbeeld — `PRG_CheckLoaderSettings`:** een validatie die controleerde of
settings-posities "niet 0" waren, gebruikte aanvankelijk `lrRefSortingTableZ = 0`. Dat is
onbetrouwbaar en werd herschreven naar `ABS(lrRefSortingTableZ) < 0.01`.

**Vuistregels:**
- Nooit `=` of `<>` op REAL/LREAL, ook niet tegen 0.0.
- Vergelijk met een marge: `ABS(a-b) < c_lrTolerantie` (gelijk) of `ABS(a-b) > c_lrTolerantie` (verschillend).
- Kies de tolerantie bewust (mm, seconden, ...) i.p.v. een willekeurig getal; `0.01` is een gangbare
  waarde voor mm-posities in dit project.
- Geldt ook voor een exacte grenswaarde die zelf een berekende REAL/LREAL is — reken ook dan met een
  kleine marge in plaats van een scherpe `>=`/`<=`.

## 6. Online foutzoeken: eerst de CheckBounds/ImplicitCheck-PRG's nakijken

Zijn er **implicit-check-POU's** in het project toegevoegd (bv. `CheckBounds`, `CheckRangeSigned`,
`CheckRangeUnsigned`, `CheckDivByZero`, `CheckPointer` — de "ImplicitCheck"-PRG's), dan vangen die
array-bounds-, range-, deel-door-nul- en pointer-fouten **tijdens runtime** op. Zoek je **online**
naar een fout, **kijk dan eerst of/welke van die PRG's actief getriggerd worden** (en op welke
variabele/positie): dat wijst meteen de echte oorzaak en de plaats aan, in plaats van te gokken op
symptomen elders. Pas daarna verder diagnosticeren.

## 7. Structs tussen PLC's via Modbus (of elke byte-kopie): layout en adressen

Modbus verplaatst enkel registers; wat erin zit, is de geheugenlayout van de struct. Tussen een M2xx (ARM)
en een PacDrive LMC (x86) kan de padding verschillen (o.a. de uitlijning van `LINT`/`LREAL`) — dan schuift
elk veld erachter, zonder één foutmelding. Regels die op beide compilers dezelfde layout geven, zonder
`pack_mode`:
- velden geordend op grootte: `LINT`/`LREAL` eerst, dan `REAL`/`DINT`, dan 2-byte types (ook enums met
  basistype `INT`/`UINT`), dan `BOOL`s, dan `STRING`s, dan een `abyReserve : ARRAY[1..n] OF BYTE` die de
  struct op een **vaste grootte, veelvoud van 8 bytes** brengt;
- **dezelfde tekst** van de types in elk project (één bronbestand), nieuwe velden enkel uit de reserve;
- **nooit** een bestaande struct van het ene project byte-voor-byte op de andere kant leggen als de
  definities verschillen — dan veld per veld mappen.

**M241: een struct-variabele op een vast adres moet op `%ML` staan**, niet op `%MW` ("Bad declaration, use
'%ML'"). `%MLn` is hetzelfde geheugen als `%MW(4·n)`: kies `%MW`-adressen die een veelvoud van 4 zijn, dan
blijft de Modbus-registerkaart (`%MW` = holdingregister) gewoon kloppen (`%ML250` = `%MW1000`). Laat ruimte
tussen de blokken, zodat een blok kan groeien zonder de andere te verschuiven.
