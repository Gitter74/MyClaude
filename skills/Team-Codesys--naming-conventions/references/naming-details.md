# Naamgeving — volledige tabel, nakijken en oudere code

Aanvulling bij de SKILL.md van [[Team-Codesys--naming-conventions]].

## Datatypeprefixen (volledige tabel met grootte)

| Prefix | Type | Gebruik | Voorbeeld |
|---|---|---|---|
| `b` | BIT | bit (1 bit) | `bName` |
| `x` | BOOL | boolean (8 bit) | `xName` |
| `by` | BYTE | bitreeks (8 bit) | `byName` |
| `w` | WORD | bitreeks (16 bit) | `wName` |
| `dw` | DWORD | bitreeks (32 bit) | `dwName` |
| `si` | SINT | short integer (8 bit) | `siName` |
| `i` | INT | integer (16 bit) | `iName` |
| `di` | DINT | double integer (32 bit) | `diName` |
| `li` | LINT | long integer (64 bit) | `liName` |
| `ui` | UINT | unsigned integer (16 bit) | `uiName` |
| `udi` | UDINT | unsigned double integer (32 bit) | `udiName` |
| `uli` | ULINT | unsigned long integer (64 bit) | `uliName` |
| `r` | REAL | kommagetal (32 bit) | `rName` |
| `lr` | LREAL | kommagetal (64 bit) | `lrName` |
| `dat` | DATE | datum (32 bit) | `datName` |
| `t` | TOD | tijd van de dag (32 bit) | `tName` |
| `dt` | DT | datum en tijd (32 bit) | `dtName` |
| `ti` | TIME | duur (32 bit) | `tiName` |
| `s` | STRING | tekst ASCII | `sName` |
| `ws` | WSTRING | tekst unicode | `wsName` |
| `et` | enumeratie | | `etName` |
| `st` | struct | | `stName` |
| `if` | interface | | `ifMotion` |
| `fb` | function block | | `fbName` |
| `rTrig` | R_TRIG (stijgende flank) | | `rTrigName` |
| `fTrig` | F_TRIG (dalende flank) | | `fTrigName` |
| `ton` | TON-timer | | `tonName` |
| `tof` | TOF-timer | | `tofName` |

Niet in het document, wel af te leiden: `usi` (USINT), `lw` (LWORD).

## Goed vs fout

| Goed | Fout | Waarom |
|---|---|---|
| `diState` | `diSTATE` | na de prefix: enkel de beginletter van elk woord hoofdletter |
| `xInit` | `x_Init` | geen underscore na een typeprefix |
| `diCycleCounter` | `diCyclecounter` | elk woord begint met een hoofdletter |
| `lrRefVelocity` | `lrRef_Velocity` | underscore enkel voor een groep, niet tussen woorden |
| `c_lrMaxPosition` | `clrMaxPosition` | scope-prefix houdt zijn underscore |
| `FC_PidController` | `FC_PIDController` | ook afkortingen volgen de hoofdletterregel |


## Een bestaande naam nakijken

Loop deze punten af en licht de opbouw van de prefix toe bij je oordeel:

1. Klopt de scope-/parameterprefix?
2. Klopt de datatypeprefix, en bij samengestelde types de volgorde van `p`/`r`/`a`?
3. Volgt het hoofdlettergebruik de regels, ook op de plaatsen waar de naam gebruikt wordt?
4. Staan er underscores die geen groep aanduiden?
5. Staat er een retain/persistent-declaratie in een POU (verboden)?

**Een prefix die niet klopt, is vaak een echte bug — geen schoonheidsfoutje.** De prefix zegt welk
type er verwacht wordt; botst dat met hoe de variabele gebruikt wordt, ga dan kijken in plaats van
enkel de naam te corrigeren. Zo stond in ME2120_552 jarenlang
`G_asDiagnostics : ARRAY[1..500] OF DIAGSTRING` (`as` = array of **s**tring) terwijl de
diagnostiek-library er een lijst van structs in schreef: het moest
`G_astDiagnostics : ARRAY[1..500] OF ST_DiagLine` zijn (`ast` = array of **st**ruct). Omdat de buffer
via `ADR()` doorgegeven wordt, ziet de compiler daar niets van en schreef de library buiten de buffer.
Zie [[Team-Codesys--programming]] → references/pitfalls.md §3.

## Oudere code

Veel bestaande projecten gebruiken nog andere, oudere prefixen (bv. `tim` voor TIME, `ref` voor
REFERENCE TO, `Gp_` voor persistent, `I_`/`Q_` in GVL_IO, oudere projectstijl `in_`/`out_`, `b` voor BOOL).
In **nieuwe** code volg je bovenstaande regels. In bestaande code: meld de afwijking, hernoem niet
ongevraagd — een hernoeming raakt elke plaats waar de naam gebruikt wordt.
