---
name: Team-Codesys--motion
description: Assen aansturen met onze motion-libs (AUT_Motion_M2xx, AUT_Motion_PD, AUT_Template_PD) - per as een FB plus CONFIG/CMD/STAT/ERR/PARAM, arrays bij meerdere assen, initialisatie, en het commandoprincipe (CMD-bit, wachten, STAT).
when_to_use: As toevoegen of laten bewegen (FB_AXIS_LXM, FB_AUT_AXIS_TPL_LXM32S, CMD/STAT/CONFIG), stappenmachine met enable/homing/positioneren, CMD-bit blijft hoog, xCmdRejected, scanlist, CMD-wrapper.
---

# Motion-blokken gebruiken

Hoe je in een ME-project assen aanstuurt met onze motion-libs. Wat in de libs zelf zit, versies en uitbrengen: [[Team-Codesys--aut-libs]]. ST-stijl en stappenmachines: [[Team-Codesys--programming]]. Namen: [[Team-Codesys--naming-conventions]].

## Welke lib voor welke as

| As | Controller | Lib | As-FB |
|---|---|---|---|
| Veldbus (CANopen, Modbus TCP, EtherNet/IP) | M-controller (M241, M251, M262, ...) | `AUT_Motion_M2xx` | `FB_AXIS_LXM`, `FB_AXIS_ILX`, `FB_AXIS_SD328`, `FB_AXIS_SYNAPTICON_M2xx` |
| Veldbus | PacDrive (LMCx00, LMCx01, ...) | `AUT_Motion_PD` | `FB_AXIS_LXM`, `FB_AXIS_ILX`, `FB_AXIS_SD328`, `FB_AXIS_EIP_DPL`, `FB_AXIS_SYNAPTICON_PD` |
| Sercos (LXM32S) | PacDrive | `AUT_Template_PD` + Schneider `PD_AxisModule` | `FB_AUT_AXIS_TPL_LXM32S` |

- Alle drie steunen op `AUT_Motion_Shared` (structs, lijsten, `ST_Parameter`).
- De map `AUT_Motion` is identiek in M2xx en PD: zelfde FB's, structs en gedrag. Enkel de hardware-addon verschilt.
- Gebruik **altijd de nieuwste versie** van de lib. Neem velden en pins over uit de lib zelf, niet uit een oud project: de oude SoMachine-libs (v4) hebben andere namen (`pstCMD` i.p.v. `i_pstCMD`, `rPosition` i.p.v. `lrPosition`).
- Een aantal as-FB's staat in de lib op *exclude from build* (`FB_AXIS_CANopen`, `FB_AXIS_LXM_Sercos`, `FB_AXIS_LXM_SM`, `FB_AXIS_LMD_*`, `FB_AXIS_ILX_CANopen`). Gebruik ze niet. Een Sercos-as op PacDrive gaat via `AUT_Template_PD`.

## Opbouw per as

Elke as heeft één FB-instantie en vijf structs. Bij meerdere assen maak je van elk een **array met dezelfde index**, en de as-index is een constante (`Gc_iAxisX`).

| Variabele | Veldbus (`AUT_Motion_Shared`) | Sercos (`AUT_Template_PD`) | Rol |
|---|---|---|---|
| `G_afbAxes` | `FB_AXIS_LXM`, ... | `FB_AUT_AXIS_TPL_LXM32S` | de as-FB |
| `CONFIG` | `ST_Axis_CONFIG` | `ST_AXIS_CONFIG_TPL_LXM32S` | configuratie, gezet bij de init |
| `CMD` | `ST_Axis_CMD` | `ST_AXIS_CMD_TPL_LXM32S` | commando's en bewegingsparameters |
| `STAT` | `ST_Axis_STATUS` | `ST_AXIS_STATUS_TPL_LXM32S` | terugmelding |
| `ERR` | `ST_Errors` | `ST_AXIS_ERRORS_TPL` | laatste 10 fouten (optioneel) |
| `PARAM` | `ST_Parameter` | `ST_Parameter` (Shared) | parameters lezen/schrijven, (scan)lijsten (optioneel) |

- **`CONFIG`, `CMD`, `STAT`, `ERR`, `PARAM`** (en `_CMD`, zie de wrapper) heten altijd zo, zonder `G_`. Dat is een bewuste uitzondering op de naamgeving: collega's en visu's verwachten die namen. De rest volgt de naamgeving.
- De structs gaan via een pointer naar de FB: `i_pstCMD := ADR(CMD[i])`. De FB controleert het type en weigert een verkeerde struct (`q_sStatus` = 'Invalid CMD structure ...').
- Sercos-assen krijgen per as ook de Schneider-interfaces en een `AXM.FB_AxisModule`: zie [references/sercos-axes.md](references/sercos-axes.md).

## Het commandoprincipe

1. Zet de bewegingsparameters in `CMD` (`lrPosition`, `lrVelocity`, `lrAcceleration`, `lrDeceleration`; Sercos ook `lrJerk`).
2. Zet het commandobit (`CMD[i].xStartAbs := TRUE`).
3. **Wacht tot het bit weer FALSE is**: de FB heeft het commando opgepakt (gestart of geweigerd).
4. **Kijk dan in `STAT`** of het gelukt is (`xAbsmoveReady`, `xEnabled`, `xHomed`, ...) en of `STAT.xError` hoog staat. Zet in elke wachtstap een timeout.

Regels die altijd gelden:

- De FB zet het commandobit terug, niet jouw code.
- Een bit dat valt betekent niet bij elk commando "klaar". `xStop`, `xEMCYStop` en `xResetErrors` blijven hoog tot ze uitgevoerd zijn. Bij Sercos geldt dat ook voor `xEnable`, `xDisable`, `xStartHome` en `xSetPos`. Lees daarom altijd `STAT` na het vallen van het bit. Per commando: [references/commands.md](references/commands.md).
- **Geweigerd commando.** Veldbus: het bit valt en `STAT.xError` gaat hoog (fout *NotAllowedToMove* / *CommandNotAccepted*). Sercos: het bit valt en `STAT.xCmdRejected` staat **maar één cyclus** hoog; vang het op met een R_TRIG in dezelfde taak als de as-FB.
- `CMD.i_xAcceptCmds` en `CMD.i_xAllowToMove` zijn de vergrendelingen. AcceptCmds = FALSE weigert nieuwe commando's maar stopt de as niet. AllowToMove = FALSE stopt (en disablet) de as, volgens `CONFIG.stMotion.etNotAllowToMoveMode`.
- Kijk voor een start naar `STAT.xDriveReady`, `STAT.xEnabled` en `NOT STAT.xError`.

## Initialisatie in het kort

- **Veldbus:** één keer bij het opstarten (`G_xInitDone`) `CONFIG` invullen per as (actie `Init_<as>`) en de (scan)lijsten aanmaken in `PARAM`. Cyclisch de hardware koppelen (`i_pbyAxis := ADR(<device>)`, PDO-pointers) en de FB oproepen. Zie [references/fieldbus-axes.md](references/fieldbus-axes.md).
- **Sercos:** een eigen programma `Init_<as>` per as dat de AxisModule-interfaces zet, gevolgd door `G_afbAxes[i].InitDrive(DRV_<as>)`. Cyclisch roep je de as-FB en `AXM.FB_AxisModule` op. Zie [references/sercos-axes.md](references/sercos-axes.md).
- **`Update()`** van elke as in een tragere taak oproepen is optioneel, en aangeraden bij meerdere assen. Doe je het niet, dan roept de FB het zelf om de seconde op vanuit de hoofdtaak. De gebruiker beslist.

## Optioneel: CMD-wrapper

Een projecteigen `FB_AXIS_CMD_TPL` (zit in geen enkele lib). Daarbij is `CMD[i]` een FB met methodes (`StartAbs`, `SetVelocity`, ...) die elk commando loggen, en `_CMD[i]` de echte struct. Gebruik hem alleen als de gebruiker erom vraagt; standaard werk je met de gewone `CMD`-struct. Zie [references/cmd-wrapper.md](references/cmd-wrapper.md).

## Referenties

| Bestand | Lees wanneer |
|---|---|
| [references/commands.md](references/commands.md) | Je een commando geeft of erop wacht: per commando de parameters, wanneer het bit valt en welk STAT-bit het bevestigt (veldbus en Sercos); voorbeeld-stappenmachine; parameter lezen via `PARAM`. |
| [references/fieldbus-axes.md](references/fieldbus-axes.md) | Je een veldbus-as (M2xx of PD) toevoegt: declaraties, init van `CONFIG`, scanlist/lijst, hardware koppelen, aanroep, `Update()`. |
| [references/sercos-axes.md](references/sercos-axes.md) | Je een Sercos-as (`AUT_Template_PD`) toevoegt: declaraties met de AXM/TPL-interfaces, het `Init_<as>`-programma, `InitDrive`, aanroep van as-FB en AxisModule. |
| [references/structs.md](references/structs.md) | Je wil weten wat er in `CONFIG`, `CMD` of `STAT` zit (veldbus vs Sercos), of welke enums er zijn. |
| [references/cmd-wrapper.md](references/cmd-wrapper.md) | De gebruiker wil de CMD-wrapper: volledige FB, koppeling met `_CMD`, gebruik in sequenties. |

---
*Versie 1.0.0 — historiek: [RELEASENOTES.md](RELEASENOTES.md)*
