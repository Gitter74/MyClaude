---
name: reference-serad-layout
description: How a SERAD project is laid out on disk and where to look for what
metadata: 
  node_type: memory
  type: reference
  originSessionId: 58be306f-1a0c-4c20-b3aa-b690729e7fca
---

A SERAD project (e.g. `L11R_V10.PRJ` + `L11R_V10.REP\`) is structured like this:

- `<NAME>.PRJ` — ini-style project file. `[TaskN]` blocks list the **active tasks** by name. Any `.TSK` file in `.REP\` that is *not* referenced in `[TaskN]` is dead/legacy code (e.g. in L11R_V10 the active tasks are SCHERMEN, OPSTART, ACTIONS, CANTSK, SAFETY, LOGBOEK, TAKTEN_Y, TAKTEN_X, ROBOT_XZ, HOMING, DOOS, LAYOUT, MANUEEL, SHOWERRO — so CYCLISCH/CYCLUS/CYCLUS1/2/3/HOMEXYZ/HOME/SIMU/SIMUL/Icla* are leftovers).
- `<NAME>.REP\*.TSK` — task source code (BASIC-like: `PROG…END PROG`, `SUB…END SUB`, `goto`, `jump`, `wait`, `delay`, `if…then…end if`).
- `<NAME>.REP\*.MAP` — generated symbol/cross-ref map.
- `<NAME>.REP\<NAME>.VAR` — variable storage (mostly binary, some readable strings).
- `<NAME>.REP\<NAME>.CFG` / `.CST` / `.BIN` / `.B0x` — compiled/config artefacts. Treat as binary.

**Why:** SERAD doesn't have a project explorer in the filesystem layout; the only reliable way to know which `.TSK` is live is to consult `[TaskN]` blocks in the `.PRJ`.

**How to apply:** when asked to analyse a SERAD project, first read the `.PRJ` to get the active task list, then read just those `.TSK` files. Don't waste tokens on `.VAR`/`.BIN`/`.MAP` unless specifically needed.

Common idioms in code:
- `WriteHome[axis]=C_LIMN` → home on negative limit switch.
- `WritePos[axis]=...; WriteStartAbs[axis]=TRUE; wait abs(WritePos[axis]-ReadActPos[axis])<VensterInPositie` → move-and-wait.
- `AxisEnabled[]`, `AxisHomed[]`, `AxisMoving[]`, `ReadActPos[]`, `ReadStatus[].bit` → drive status reads.
- `OUT(Q_…)` / `INP(I_…)` → discrete I/O.
- 4 CANopen MD drives are typical (e.g. C_ROBOT_X, C_ROBOT_Z, C_TAKT_X, C_TAKT_Y).
