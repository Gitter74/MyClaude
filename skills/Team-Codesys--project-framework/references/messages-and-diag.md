# Operator messages and diag logging

## Operator messages (`FB_Message`, instance `fbMsg` in `FB_MainMachine`)

```iecst
udiId:=fbMsg.AddMsgReset(<text>, ADR(stMsg));	(*returns a message id; 0 = not added*)
udiId:=fbMsg.AddMsgOk(<text>, ADR(stMsg));
IF stMsg.xReset THEN ... END_IF			(*operator acknowledged a Reset message*)
IF stMsg.xOk THEN ... END_IF			(*operator acknowledged an Ok message*)
fbMsg.ClearMessage(udiId);				(*remove it again*)
```

- Keep the returned id (`0` = nothing active) and give **each concurrent message its own `ST_MsgType`**,
  otherwise `xReset` cannot be traced to one message.
- `AddMsgReset` latches until acknowledged. **Handle the answer of every message you raise** — keep its
  `ST_MsgType`, react on `xReset` (free the id, clear your latch). A message whose `xReset` nobody reads
  could not be cleared by the operator — it stays until something else calls `ClearMessage`.
- **Messages are two lines and character-limited — no `$N` line breaks.** One short line per item;
  show many items in small batches (e.g. five at a time, refill as they are reset).
- In a module's step machine, messages live in the **message steps** (50000–50100 in new templates,
  55000/55020 in older ones). Clear open messages in 65000.
- Helper FBs expose `q_xMessageActive` (and, with OEE, `q_udiMessageActiveForOeeComponenentIndex`).
  Their reset guards key on the message step range — an FB that raises a message on an **ad-hoc step**
  outside that range can lose the attribution.
- `FB_Message` lives in a **library**: `FindInCode` won't find its source. Learn it from usage sites.
- **A message outside the step machine** (a check that runs every cycle, a retry limit in a handshake
  block): `FB_IndependentMessage` (`Application;MainMachine;Message`, user code) instead of hand-rolled
  `AddMsgReset` + own `ST_MsgType` + wait flag. Pattern:
  ```iecst
  fbMsgX(i_rfbMsg:=fbMsg, i_sNewMessageText:=FC_MakeText1('{1} ...',fbSens_X.q_sName),
  	i_etNewMessageType:=ET_MessageType.Reset, i_xShowNewMessage:=xConditionLatched);
  IF fbMsgX.iq_etCurrentMessageAnswer=ET_MessageAnswer.Reset THEN
  	fbMsgX.iq_etCurrentMessageAnswer:=ET_MessageAnswer.None;	(*clear it yourself, else it keeps reporting the answer*)
  	xConditionLatched:=FALSE;
  END_IF
  IF fbMsgX.q_xCurrentMessageActive THEN xMessageActive:=TRUE; END_IF	(*module in message*)
  ```
  After an answer the FB shows the message again at once if `i_xShowNewMessage` is still TRUE — drive it
  from a latch that the answer clears. With OEE: add `fbMsgX.q_xCurrentMessageActive` as a message source
  in the unit's `Oee`, with the sensor's OEE id.
- **OEE id per message (if the project has OEE).** The base hook (`Base_Program_Final`) only sees the module's own message steps.
  - Step-machine message: same line, after the call — `udiMessageActiveForOeeComponenentIndex:=<dev>.i_stConfig.udiOeeId;` or
    `uiMessageActiveForOeeReason:=ET_OeeState.MessageSafetyNotOk;` (start blocked by EStop/Doors/Aux/Air). Reset is automatic.
  - Any other source (sub-cycle, `ExecuteBreakpoint`, `Logic_active`): its own `udiMessageActiveForOeeComponenentIndex_<Source>` set where
    the message/text is set, a reset when that source has no message any more (sub-cycle: `IF uiStepNr_<X><55000 OR >55020`; breakpoint:
    `xMessageActive_Break` next to each `xMessageActive:=TRUE`, cleared at the end of the method), and an `ELSIF … <>ET_OeeId.None` branch
    in `Oee`. A message handle in an FB variable can be used directly (`ELSIF udiMsgX<>0`).
  - Helper FB: output `q_udiMessageActiveForOeeComponenentIndex` (set at the message, reset outside the message steps) + one `Oee` branch
    per instance in each module that uses it.
  - Devices that are not in the TG configuration (e.g. hand-added analog sensors, a third-party unit) have no OEE id: give them a manual
    id in their sub after the generated devices (convention: from ..80) and set `udiOeeId` where their configuration is set.
    `FB_AnalogSensor`'s configuration is `i_rstConfig` (reference), not `i_stConfig`.

## Diag logging (`fbDiag`)

- `fbDiag.AddToList(<string>)` writes a line to the on-PLC log, which DiagViewer (if the project has
  it) serves afterwards. Header = the emitting module's (short) name; helper FBs log under **their own
  display name** (e.g. `Belt stopper (<tag>)`, `Stopper Lift1`, `<unit> TRAJ …`), not the parent's.
- Standard lines to anchor on: `StepNr changed <a> -> <b>`, `Breakpoint changed`, free-text status.
- **Robot units have a second step level: trajectory breakpoints.** A main step (e.g. "moving to place")
  covers a whole trajectory; the real waits (camera, request from a neighbour, gripper, handshake) happen
  at breakpoints, handled in the unit's **`ExecuteBreakpoint`** method
  (`CASE etBreakPoint OF … CASE uiStepNr_Break OF`). Both levels are logged:
  `Breakpoint changed:<old>=><new>` (number = `ET_BreakPoints_<unit>`, 0 = NoBreak) and
  `BreakStep changed:<old>=><new>`. To see what a robot waited on, read StepNr + Breakpoint + BreakStep
  together and time how long it stays in one break-step — a normal cycle vs a problem cycle often differs
  only there. Robot units also log `<module> TRAJ Points|Calc|Loaded|Execute|Executed` (high volume) — the
  header is the **module** name (base code sets `st<Robot>.TRAJ.i_stConfig.sModuleName := i_sModuleName`), not the
  robot name. Exclude them for steps/status; **include them when the question is what the robot physically did**
  (target coordinates, break IDs = the breakpoints, `Abort robot`, `Reset all`).
- **How a breakpoint runs:** the trajectory build inserts `…TRAJ.AddBreak(BreakId)`; when the robot reaches it, the library calls
  `ExecuteBreakpoint(BreakId)` **every cycle until `q_xContinue` is set**, then the trajectory continues. So code in the same branch as
  `q_xContinue:=TRUE` (e.g. an OEE count) runs **once per break**; code in a branch without it runs every cycle of the wait. Don't call
  such counts "per call" without checking that.
- House pattern for a producer that has many lines: park one line in a variable and let `Logic_active`
  drain **one line per cycle**.
- Build strings with **`FC_MakeText1..7('fmt {1} {2}', a1, a2, …)`**. Numbers with **`Str(lrValue, 2)`**
  (not `REAL_TO_STRING`, which can go scientific). If an edit must be online-changeable without new
  variables, `CONCAT` + `SEL(flag,'0','1')` inline is acceptable.
- The on-PLC log is a **small ring buffer** (APL library, ~500 entries). A high-rate repeating error
  (e.g. CheckBounds spam) rolls it over in seconds and **erases what came before** — including the cause
  of a freeze. Fix the spam first.
- The three channels are independent — a problem can be loud in one and silent in another:
  **diag/status** (`fbDiag`), **operator messages** (`fbMsg`), and — if present — **OEE reasons**.
