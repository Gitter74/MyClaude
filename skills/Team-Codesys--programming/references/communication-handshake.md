# Communicatie tussen units — structuren en handshake (Automotion Coding Standards V6.0, §6)

Lees dit wanneer je een koppeling tussen twee units/modules/cycli schrijft, nakijkt of debugt
(Execute/Done, DoInit/InitDone, Abort, `ET_CommandState`).

## Structuren

- Twee POU's die communiceren gebruiken **altijd twee structuren**: één van A naar B en één van B naar A.
- Een unit **schrijft enkel in de ene** en **leest enkel uit de andere**.
- Types: `ST_ComUnitAToUnitB` en `ST_ComUnitBToUnitA`.
- POU **zonder** program interface: de structuur als reference-input of als VAR_IN_OUT declareren.
- POU **met** program interface: de structuur als reference in de program-interface-structuur;
  die references worden gezet in de logica van **MainMachine**.
- Variabelen heten `FromUnitB` / `ToUnitB` met de juiste prefixen: `rstFromUnitB`, `rstToUnitB`.
- Velden binnenin krijgen geen `i_`/`q_`: `rstFromUnitB.xExecute`, `rstToUnitB.etCommandState`.

## Protocol ("handshake")

- Communicatie gebeurt meestal omdat twee units op **hetzelfde object** werken (bv. een product).
- Eén handshake-instantie is tussen **maximaal twee** units. Een unit kan handshakes met meerdere
  units hebben, telkens een aparte instantie.
- Werken meer dan twee units op hetzelfde object, dan heeft één unit een handshake met elk van de
  andere en coördineert die het proces; de andere praten niet noodzakelijk met elkaar.
- Altijd **master-slave**. De master start de handshake. Een unit kan master zijn in de ene en slave
  in een andere handshake.
- Beperk de handshake tot het deel van het proces dat beide units gemeen hebben.
- Een unit betreedt de ruimte / werkt op het object van de handshake **nooit** zonder toestemming
  van de signalen.
- Handshakes kan je ook binnen één unit gebruiken (bv. hoofdcyclus is master van een asynchrone subcyclus).

## Signalen — basis

Alle signalen zijn **gesynchroniseerd**: elke wijziging wordt beantwoord door een wijziging van een
ander signaal van de andere kant. **Timing mag nooit een rol spelen.**

Normale flow:
1. Master zet `Execute` → slave weet dat hij zijn taak moet doen.
2. Slave zet `ExecuteDone` als hij klaar is.
3. Master reset `Execute` → hij heeft `ExecuteDone` ontvangen.
4. Slave reset `ExecuteDone` → hij heeft de reset van `Execute` gezien.
5. Opnieuw van voor af aan.

Regels:
- De master mag `Execute` enkel zetten als `ExecuteDone` FALSE is.
- Zodra de master `Execute` gezet heeft, mag hij de ruimte/het object **niet meer betreden**; hij
  wacht enkel op het antwoord.
- Is `Execute` niet gezet, of is `ExecuteDone` gezet, dan mag de **slave** de ruimte/het object niet betreden.
- De slave start enkel als `Execute` gezet is en `ExecuteDone` gereset.

Afbreken (`Abort`):
1. Master zet `Execute`.
2. Master zet `Abort` omdat hij wil stoppen.
3. Master wacht op `ExecuteDone` **of** `Aborted`.
4. Slave zet `ExecuteDone` als hij toch klaar was, of `Aborted` als hij voortijdig gestopt is.
5. Master reset `Execute` en `Abort`.
6. Slave reset `ExecuteDone`/`Aborted`.
7. Opnieuw van voor af aan.

De master wacht **altijd** op een antwoord van de slave.

## Signalen — in de praktijk

- Zoals hierboven, met één uitzondering: **`Execute` en `Abort` worden door de master gereset als
  de master gestopt wordt.**
- Tegen asynchroniteit: **`DoInit`** (master → slave) en **`InitDone`** (slave → master).
  Bij het starten zet de master `DoInit` en wacht tot de slave `InitDone` zet; dan weet hij dat de
  slave in sync is.
- De slave zet `InitDone` enkel als `DoInit` gezet is, hij **niet** in de ruimte van de handshake is,
  en hij **niet** meer bezig is met een vorige `Execute`.
- Meestal stuurt de master ook een **pointer naar data** mee (bv. het product/de drager), waarop de
  slave zijn voortgang op het object registreert.
- `ExecuteDone` is in de praktijk geen bit maar de enum **`ET_CommandState`**:

```iecst
TYPE ET_CommandState :
(
	None:=		0,
	Active:=	1,
	InfoDone:=	2,
	Error:=		3,
	Done:=		4,
	Aborted:=	5
);
END_TYPE
```

| Waarde | Betekenis |
|---|---|
| `None` | Slave doet niets (binnen de handshake) en is klaar voor een nieuw commando. |
| `Active` | Slave verwerkt het commando (optioneel, meestal niet gebruikt). |
| `InfoDone` | Slave werkt nog aan de `Execute`, maar heeft de **data** over wat hij deed al overgedragen. Bv. een robot die iets afzet: zodra de grijper opengaat, schrijft hij de data naar de ontvangende structuur, maar hij moet de grijper nog volledig openen en wegbewegen van de afzetpositie. Niet altijd gebruikt; meestal puur informatief — de master wacht nog steeds op `Done`. |
| `Aborted` | Slave heeft het commando afgebroken na een `Abort` van de master. |
| `Done` | Slave is klaar en wacht tot de master `Execute` reset. |
| `Error` | Slave kon niet afwerken en wacht tot de master `Execute` reset (optioneel, enkel als de master dit antwoord kan verwerken). |

## Wachtcondities (handig bij nakijken en debuggen — uit de praktijk, niet uit het document)

- **Master wacht** zolang `xExecute=TRUE AND etCommandState<>Done` (en `<>Aborted` bij een abort).
- **Slave wacht** zolang `xExecute=FALSE OR etCommandState=Done`.

## Transfer tussen transportunits (Request / Granted / Done)

Voor een product dat van een zender naar een ontvanger rijdt (band → band). Beide kanten zijn
gelijkwaardig; enkel deze signalen + de productdata:

- **Zender → ontvanger:** `xRequest`. TRUE zodra de zender klaar is om te sturen, los van de ontvanger.
  Valt weg om `Done` te bevestigen.
- **Ontvanger → zender:** `xGranted` (kan ontvangen) en `xDone` (product aangekomen), plus de pointer
  naar de tussen-struct.
- **Pauze:** valt `xRequest` of `xGranted` weg, dan stoppen beide; zijn beide terug hoog, dan gaan beide
  verder. Geen apart pauzesignaal. De transporttimer staat stil tijdens de pauze en loopt daarna verder
  (snelheid = motorbit).
- `xRequest` FALSE terwijl `xDone` FALSE → pauze; terwijl `xDone` TRUE → bevestiging.
- De ontvanger laat `xGranted` vallen **vóór** `xDone` gereset wordt; de zender start niet zolang
  `xDone` TRUE is.
- **Productdata verplaatsen, niet kopiëren:** bij de start schrijft de zender zijn product in de
  tussen-struct van de ontvanger (via pointer) en wist zijn eigen. Bij aankomst verplaatst de ontvanger
  het naar zijn eigen struct en wist de tussen-struct, **in de stap die `xDone` zet**. Zo staat een
  product altijd op één plek, ook na een stop.
- **Herstart beslist op de data, niet op de signalen:** product op de werkpositie → verder verwerken;
  eigen product in de tussen-struct → `xRequest` hoog en verder transporteren; anders wachten om te
  ontvangen.
- **Pass-through (relais):** een unit zonder eigen data tussen twee banden geeft `xRequest` door naar
  voren en `xGranted`/`xDone` naar achter, plus de pointer, en voegt zijn eigen enable toe. Band 1 →
  band 2 is dan één transfer; de transporttijd van band 2 dekt het stuk over het relais. Stopt het
  relais net nadat band 2 `xDone` zette, dan geeft het `xDone` eerst door, zodat band 1 niet blijft
  wachten.
