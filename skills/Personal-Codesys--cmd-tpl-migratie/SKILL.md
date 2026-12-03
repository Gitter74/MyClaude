---
name: Personal-Codesys--cmd-tpl-migratie
description: Zet oude CODESYS-programmacode die rechtstreeks op de CMD-structuur (ST_AXIS_CMD_TPL) schreef om naar de nieuwe FB_AXIS_CMD_TPL — commando's via methods (CMD[i].StartAbs(...)), status via property-reads (CMD[i].xStartAbs). Gebruik deze skill bij het porten/mergen van oudere machinecode (bv. Fiber→Combi) of zodra de compiler "'CMD[...].xStartAbs' is no valid assignment target" of "no valid assignment target" op CMD[...]-velden meldt.
---

# Migratie oude CMD-structuur → FB_AXIS_CMD_TPL (Montech/Automotion)

Werk altijd via de `mcp__CodesysServer__*` MCP-tools. Compileer na de wijziging
(`mcp__CodesysServer__Compile`, filter `errors`) en sla op met `mcp__CodesysServer__SaveProject`.

## Wat is er veranderd

Vroeger was `CMD[i]` een **structuur** (`ST_AXIS_CMD_TPL`): je zette de commando-bits en setpoints
er rechtstreeks in, en las diezelfde bits terug.

```iecst
(* OUD: struct — rechtstreeks schrijven én lezen *)
CMD[i].lrPosition     := 250.0;
CMD[i].lrVelocity     := 400.0;
CMD[i].lrAcceleration := 5000.0;
CMD[i].lrDeceleration := 5000.0;
CMD[i].xStartAbs      := TRUE;
...
IF (CMD[i].xStartAbs = FALSE) AND (STAT[i].xAbsmoveReady) THEN ...
```

Nu is `CMD[i]` een **functieblok** (`FB_AXIS_CMD_TPL`). De oude velden zijn **Get-only properties**
geworden en de commando's start je via **methods**:

```iecst
(* NIEUW: FB — schrijven via methods, lezen via property *)
CMD[i].SetTargetPosition(250.0, __POUNAME(), __POSITION());
CMD[i].SetVelocity(400.0,       __POUNAME(), __POSITION());
CMD[i].SetAcceleration(5000.0,  __POUNAME(), __POSITION());
CMD[i].SetDeceleration(5000.0,  __POUNAME(), __POSITION());
CMD[i].StartAbs(__POUNAME(), __POSITION());
...
IF (CMD[i].xStartAbs = FALSE) AND (STAT[i].xAbsmoveReady) THEN ...   (* ONGEWIJZIGD *)
```

## De gouden regel: alleen WRITES omzetten, READS blijven identiek

Omdat de velden nu **Get-only properties** zijn:

- **Schrijven** (`CMD[i].<veld> := <waarde>;`, veld links van `:=`) → **omzetten naar een method-call**.
  Doe je dit niet, dan geeft de compiler **`'...' is no valid assignment target`**.
- **Lezen** (`CMD[i].<veld>` in een voorwaarde of expressie, rechts van `:=`) → **laat exact staan**.
  Een read als `IF (CMD[i].xStartAbs=FALSE)` of `CMD[i].lrPosition` blijft ongewijzigd.

> Kernonderscheid bij elke regel: staat `CMD[i].<veld>` **links van `:=`** → method. Overal anders → laten staan.

## Mappingtabel

### Commando's (bit-write → method)

| Oud (write) | Nieuw (method) |
|---|---|
| `CMD[i].xStartAbs := TRUE;`     | `CMD[i].StartAbs(__POUNAME(), __POSITION());` |
| `CMD[i].xStartRel := TRUE;`     | `CMD[i].StartRel(__POUNAME(), __POSITION());` |
| `CMD[i].xStartHome := TRUE;`    | `CMD[i].StartHome(__POUNAME(), __POSITION());` |
| `CMD[i].xStop := TRUE;`         | `CMD[i].Stop(__POUNAME(), __POSITION());` |
| `CMD[i].xEMCYStop := TRUE;`     | `CMD[i].EmcyStop(__POUNAME(), __POSITION());` |
| `CMD[i].xEnable := TRUE;`       | `CMD[i].Enable(__POUNAME(), __POSITION());` |
| `CMD[i].xDisable := TRUE;`      | `CMD[i].Disable(__POUNAME(), __POSITION());` |
| `CMD[i].xResetErrors := TRUE;`  | `CMD[i].ResetErrors(__POUNAME(), __POSITION());` |
| `CMD[i].xBrakeRelease := TRUE;` | `CMD[i].ReleaseBrake(__POUNAME(), __POSITION());` |
| `CMD[i].xStartCamWS := TRUE;`   | `CMD[i].StartCAMWS(__POUNAME(), __POSITION());` |
| *(snelheids-jog / velocity-move)* | `CMD[i].StartVel(<ET_AXIS_MOVEDIRECTION_TPL>, __POUNAME(), __POSITION());` |

### Setpoints (waarde-write → setter-method)

| Oud (write) | Nieuw (method) |
|---|---|
| `CMD[i].lrPosition := X;`     | `CMD[i].SetTargetPosition(X, __POUNAME(), __POSITION());` |
| `CMD[i].lrVelocity := X;`     | `CMD[i].SetVelocity(X, __POUNAME(), __POSITION());` |
| `CMD[i].lrAcceleration := X;` | `CMD[i].SetAcceleration(X, __POUNAME(), __POSITION());` |
| `CMD[i].lrDeceleration := X;` | `CMD[i].SetDeceleration(X, __POUNAME(), __POSITION());` |
| *(jerk)*                      | `CMD[i].SetJerk(X, __POUNAME(), __POSITION());` |
| *(camtabelnummer)*            | `CMD[i].SetCamTableNr(byX, __POUNAME(), __POSITION());` |
| *(actuele positie zetten / encoder herref.)* | `CMD[i].SetPosition(X, __POUNAME(), __POSITION());` — let op: **niet** `SetTargetPosition` |
| *(commando's aan/uit zetten)*  | `CMD[i].SetAcceptCommands(xX, __POUNAME(), __POSITION(), sComment);` |
| *(bewegen toestaan)*           | `CMD[i].SetAllowToMove(xX, __POUNAME(), __POSITION(), sComment);` |

### Status (reads — ONGEWIJZIGD laten)

Deze blijven property-reads en worden **niet** aangepast:
`xStartAbs`, `xStartRel`, `xStartHome`, `xStartCamWS`, `xStop`, `xEnable`, `xDisable`,
`xResetErrors`, `xBrakeRelease`, `xSetPos`, `lrPosition`, `lrVelocity`, `lrAcceleration`,
`lrDeceleration`, `i_xAcceptCmds`, `i_xAllowToMove`.

## Regels & valkuilen

- **Trailing-argumenten:** elke method krijgt achteraan `__POUNAME(), __POSITION()` (CODESYS-operators
  voor diagnostiek/foutraceerbaarheid). Setter-methods krijgen de waarde als **eerste** argument,
  daarna `__POUNAME(), __POSITION()`. Bij `SetAcceptCommands`/`SetAllowToMove` volgt optioneel nog
  een `i_sComment : ERRORSTRING`.
- **Volgorde behouden:** zet de setpoints (`SetTargetPosition`/`SetVelocity`/`SetAcceleration`/
  `SetDeceleration`/`SetJerk`) **vóór** de start-method (`StartAbs`/`StartRel`/...). De oude code had
  al deze volgorde (waardes eerst, dan `xStartAbs:=TRUE`), dus behoud gewoon de regelvolgorde.
- **`:= FALSE`-writes verwijderen:** oude code die een commandobit expliciet weer op FALSE zette
  (bv. `CMD[i].xStartAbs := FALSE;`) heeft **geen** method-equivalent — het FB beheert dat zelf.
  Zulke regels **schrappen**.
- **`SetTargetPosition` vs `SetPosition`:** `SetTargetPosition` = doelpositie voor een move (oude
  `lrPosition := ...` vóór `StartAbs`). `SetPosition` = de **actuele** aspositie (her)zetten
  (encoder-referentie, hoort bij property `xSetPos`). Kies bewust; het gros van de gevallen is
  `SetTargetPosition`.
- **`StartVel` vereist een richting:** eerste argument is een `ET_AXIS_MOVEDIRECTION_TPL`.
- **Virtuele vs echte assen:** de as-index (`ax.X`, `ax.RealX`, `ax.Z`, `ax.Stamp`, ...) verandert
  **niet** door deze migratie. Zowel virtuele (`ax.X`) als echte (`ax.RealX`) assen aanvaarden de
  method-API. De compilefout "no valid assignment target" komt **uitsluitend** door de directe
  `:=`-write op een Get-only property, niet door de as-keuze.

## Uitgewerkt voorbeeld

```iecst
(* OUD *)
q_sStatus := FC_TRANS(327,'Move to start search position');
CMD[ax.X].lrPosition     := lrCheckPos;
CMD[ax.X].lrVelocity     := i_lrVelocity;
CMD[ax.X].lrAcceleration := CONFIG[ax.X].stMotion.lrMaxRamping;
CMD[ax.X].lrDeceleration := CONFIG[ax.X].stMotion.lrMaxRamping;
CMD[ax.X].xStartAbs      := TRUE;

(* NIEUW *)
q_sStatus := FC_TRANS(327,'Move to start search position');
CMD[ax.X].SetTargetPosition(lrCheckPos, __POUNAME(), __POSITION());
CMD[ax.X].SetVelocity(i_lrVelocity, __POUNAME(), __POSITION());
CMD[ax.X].SetAcceleration(CONFIG[ax.X].stMotion.lrMaxRamping, __POUNAME(), __POSITION());
CMD[ax.X].SetDeceleration(CONFIG[ax.X].stMotion.lrMaxRamping, __POUNAME(), __POSITION());
CMD[ax.X].StartAbs(__POUNAME(), __POSITION());

(* De wachtcheck erna blijft ONGEWIJZIGD: *)
IF (CMD[ax.X].xStartAbs=FALSE) AND (STAT[ax.X].xAbsmoveReady=TRUE) THEN ...
```

Referentievoorbeelden in dit framework: `PRG_ManualSearchClamps` (stap 200/310),
`PRG_HomingCombi_X` (stap 0/10/9000 — `StartHome`, `SetJerk`, `Stop`), en de vele
`PRG_...;Private;StartAbs`-methods.

## Werkwijze

1. Zoek de om te zetten writes op: `FindInCode` op `CMD[` in het doelblok, of laat de compiler ze
   aanwijzen (elke *"no valid assignment target"* op een `CMD[...]`-veld = één gemiste write).
2. Zet **alleen de writes** om volgens de tabel; laat reads staan; schrap `:= FALSE`-writes.
3. `Compile` (filter `errors`) tot de `CMD[...]`-fouten weg zijn. Let op: fouten over **niet-bestaande
   globals** (bv. bij een port van een andere machine) staan **los** van deze CMD-migratie en moeten
   apart opgelost worden.
4. `SaveProject`.
