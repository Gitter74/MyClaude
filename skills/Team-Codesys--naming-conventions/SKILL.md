---
name: Team-Codesys--naming-conventions
description: Naamgevingsconventies voor PLC-code (IEC 61131-3) volgens de Automotion Coding Standards V6.0 - scope-, datatype- en POU-prefixen, de volgorde bij pointers/arrays/references, hoofdletters en underscores.
when_to_use: Telkens je in CODESYS/ME een variabele, POU, struct, enum, property of interface declareert, hernoemt of nakijkt; ook bij twijfel over de prefixvolgorde (POINTER TO ARRAY OF, REFERENCE TO).
---

# PLC naming conventions (IEC 61131-3, Automotion)

Bron: **Automotion Coding Standards V6.0** (`Knowledge Database\CodingStyleGuidelines\Automotion
Coding Standards V6.0.docx`, 17/02/2026). Bij twijfel of tegenspraak wint dat document.

Pas deze conventies toe bij elke declaratie die je schrijft of aanpast. Bij een
bestaande naam die afwijkt: meld het en stel de correctie voor, maar hernoem niet
ongevraagd bestaande code.

## Algemene regels

- Relevante, korte namen die duidelijk maken wat de variabele betekent.
- Na de prefix begint elk woord met een hoofdletter, de rest in kleine letters (`xFileSize`).
- **Underscores enkel om aan te geven dat een variabele tot een groep behoort**:
  `uiExecute_SubCycleX`, `etCommandState_SubCycleX`, `uiStepNr_SubCycleX`. Niet om
  gewone woorden te scheiden (`lrRef_Velocity` is fout).
- Respecteer de hoofdletters ook bij het **gebruik** in code: `iq_stprogramInterface` is fout,
  `iq_stProgramInterface` is goed. (De compiler is NIET hoofdlettergevoelig — het is enkel voor
  de leesbaarheid.)
- **Declareer NOOIT persistent- of retain-variabelen in een PROGRAM, FUNCTION of FUNCTION_BLOCK.**
  Dat leidt tot overmatig geheugengebruik. Retains horen globaal (`Gr_`).

## Datatypeprefixen (met bitgrootte: references/naming-details.md)

| Prefix | Type | Prefix | Type | Prefix | Type |
|---|---|---|---|---|---|
| `b` | BIT | `x` | BOOL | `by` | BYTE |
| `w` | WORD | `dw` | DWORD | `si` | SINT |
| `i` | INT | `di` | DINT | `li` | LINT |
| `ui` | UINT | `udi` | UDINT | `uli` | ULINT |
| `r` | REAL | `lr` | LREAL | `dat` | DATE |
| `t` | TOD | `dt` | DT | `ti` | TIME |
| `s` | STRING | `ws` | WSTRING | `et` | enumeratie |
| `st` | struct | `if` | interface | `fb` | function block |
| `rTrig` | R_TRIG | `fTrig` | F_TRIG | `ton` / `tof` | TON / TOF |

Niet in het document, wel af te leiden: `usi` (USINT), `lw` (LWORD).

**Let op `t` en `r`:** `t` is **TOD**, niet TIME (TIME = `ti`). `r` als **laatste** typeprefix is
REAL (`rSpeed`); `r` **vóór** een andere typeprefix is REFERENCE TO (`rstData`) — zie hieronder.

## Pointer, reference, array — en combinaties

| Prefix | Betekenis | Voorbeeld |
|---|---|---|
| `p` | POINTER TO (vóór de typeprefix) | `pxSomeVar` = pointer naar BOOL |
| `r` | REFERENCE TO (vóór de typeprefix) | `rstData` = reference naar struct |
| `a` | ARRAY OF (vóór de typeprefix) | `arPositions` = array van REAL |

Combineren mag; de prefixen volgen de **declaratievolgorde** (lees het type van links naar rechts):

| Declaratie | Naam |
|---|---|
| `ARRAY OF POINTER TO BOOL` | `apxPowerOn` |
| `POINTER TO ARRAY OF BOOL` | `paxPowerOn` |
| `REFERENCE TO ARRAY OF BOOL` | `raxPowerOn` |
| `REFERENCE TO ARRAY OF POINTER TO BOOL` | `rapxPowerOn` |

## Scope- en parameterprefixen (altijd eerst)

| Prefix | Scope | Voorbeeld |
|---|---|---|
| `i_` | VAR_INPUT | `i_xEnable` |
| `q_` | VAR_OUTPUT | `q_sState` |
| `iq_` | VAR_IN_OUT | `iq_stSettings` |
| `c_` | VAR CONSTANT (lokaal) | `c_lrPi` |
| `G_` | VAR_GLOBAL | `G_xEmcyStopOk` |
| `Gc_` | VAR_GLOBAL CONSTANT | `Gc_uiMaxNrOfEntities` |
| `Gr_` | VAR_GLOBAL RETAIN / PERSISTENT | `Gr_uiStartupCounter` |
| `Gi_` / `Gq_` | globale variabelen die hardware-in/uitgangen configureren | `Gq_byTM7_4_30_QB_0` |

## POU-prefixen

Behalve methodes, acties en properties krijgt elke POU de letters van zijn type + underscore:

| Prefix | Type | Prefix | Type | Prefix | Type |
|---|---|---|---|---|---|
| `PRG_` | Program | `FB_` | Function block | `FC_` | Function |
| `IF_` | Interface | `ST_` | Structure | `ET_` | Enumeration |
| `LE_` | Logical encoder | `GVL_` | Global variable list | `GPL_` | Global parameter list |
| `RCP_` | Recipe | `DRV_` | Drive object | `Task_` | Task |
| `Trace_` | Trace | | | | |

Voorbeeld: `PRG_Name`, `FB_Name`, `GVL_Name`.

- **Acties en methodes** krijgen geen prefix.
- **Properties** beginnen met de typeprefix van de waarde die ze voorstellen (`uiStepNr`, `sState`).
- Wordt een POU maar in één deel van het programma gebruikt, zet dat in de naam:
  `FB_U55_PickUpUnit` wordt enkel in unit 55 gebruikt.

## Vaste namen

- De stapvariabele van een switch case heet **altijd `uiStepNr`**; bij een subcyclus met suffix:
  `uiStepNr_SubCycleX`.
- **Communicatiestructuren** (zie [[Team-Codesys--programming]], communicatie):
  - type: `ST_ComUnitAToUnitB` en `ST_ComUnitBToUnitA`;
  - de variabelen heten `FromUnitB` / `ToUnitB` met de juiste prefixen: `rstFromUnitB`, `rstToUnitB`;
  - velden binnenin krijgen **geen** `i_`/`q_`: `rstFromUnitB.xExecute`, `rstToUnitB.etCommandState`.
- Enumeratiewaarden altijd gekwalificeerd gebruiken: `etCommandState:=ET_CommandState.Done`.
- Globale variabelen altijd met hun GVL ervoor: `GVL_Program.G_xEmcyStopOk`.

## Een naam samenstellen

Volgorde: **scope/parameter-prefix → p/r/a in declaratievolgorde → datatypeprefix → woorden**
(→ eventueel `_Groep`). Is het datatype of de scope niet af te leiden uit de context, vraag het
dan in plaats van te gokken.

## Referenties

| Bestand | Lees wanneer |
|---|---|
| [references/naming-details.md](references/naming-details.md) | Je een bestaande naam nakijkt (checklist, goed-vs-fout-tabel, waarom een foute prefix vaak een echte bug is), oudere prefixen tegenkomt (`tim`, `ref`, `Gp_`, `in_`/`out_`, …), of de bitgrootte van een type nodig hebt. |

---
*Versie 1.0.0 — historiek: [RELEASENOTES.md](RELEASENOTES.md)*
