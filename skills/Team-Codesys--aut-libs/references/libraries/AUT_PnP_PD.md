# AUT_PnP_PD

| | |
|---|---|
| **Namespace** | `AUT_PNP` |
| **Error source** | `SOURCES.PNP` = 61 |
| **Merged version** | 0.3.1.0 (temp: 0.3.0.1016) |
| **Migration approach** | Full |
| **Key dependencies** | `AUT_Error`, `AUT_Trajectories` (`ST_Trajectory`), `AUT_Diagnostics`, ROB/PDL/TPL |

## Purpose

Pick-and-place module. The main block `FB_PnP` drives a robot through pick/place cycles, tracking, buffers and
breakpoints, using an `AUT_Trajectories.ST_Trajectory` (`iq_stTraj`) for the actual motion.

## Structure

- `FB_PnP` — the FB has an **empty main body**; the cyclic logic lives in an action/method tree:
  - `PRIVATE/Logic_active` — general cyclic housekeeping (diagnostics, messages, references).
  - `PRIVATE/AutoCyclus/AutoCyclus_active` — the ~1190-line auto-cycle state machine (this is where the errors are).
  - `PRIVATE/Trajectory/IsLegalTargetPosition`, `ScrollBuffer/*`, `Template/*`, `PUBLIC/*`, etc.
- `Errors/` (added) — `ET_Error_PNP`, `FC_GetErrorText_PNP`, `FB_Error_PNP`.

## Error architecture

**Before:** errors were plain string assignments to the `q_sError` output inside `AutoCyclus_active`, with the state
machine jumping to an error step (9000) that set `q_xError:=TRUE` + logged to `fbDiag`. Two flavours:
- fixed-prefix errors (`'Wrong startposition ('+sLocalError+')'`, `'GoTo Pick position ERROR : '+iq_stTraj.q_sErrorTxt`, …);
- generic trajectory-consequence errors (`Mergestrings3(q_sStatus,' ERROR : ',iq_stTraj.q_sErrorTxt)`).

**After (this round):**
- `ET_Error_PNP` — **11 values**: `Wrong_startposition`, `Wrong_pick_waiting`, `Start_position_trajectory_error`,
  `To_startposition_ERROR`, `To_infeed_position_ERROR`, `GoTo_Wait_for_product_ERROR`, `GoTo_Pick_position_ERROR`,
  `GoTo_Place_position_ERROR`, `Restore_after_tracking_ERROR`, `Restore_after_trackingError_ERROR`,
  `End_Of_Cycle_Traject_started_ERROR`.
- `FB_PnP` got `fbError : FB_Error_PNP` + a `q_stErrorInfo : AUT_Error.ST_ErrorInfo` output.
- `AutoCyclus_active`: `LinkFeedback` at the top (after `q_xBusy:=TRUE`); then
  - **13× `SetError`** — the fixed errors: `fbError.SetError(ET_Error_PNP.<enum>, <detail>, __POUNAME(), __POSITION(), SOURCES.PNP)` (detail = the trajectory error text or `sLocalError`);
  - **10× `ForwardError`** — the generic trajectory-consequence errors: `fbError.ForwardError(0, iq_stTraj.q_stErrorInfo, __POUNAME(), __POSITION(), SOURCES.PNP, 0)`;
  - **2× `ClearError`** (the reset points), **1× `LinkFeedback`**.

## Edge cases / decisions

- **`IsLegalTargetPosition` left unchanged** — it returns the position-limit strings (`'X<minimumX'`, …) as `q_sError`;
  these are used as *detail text* by the caller, not migrated to enum values.
- The `ForwardError` calls depend on **`AUT_Trajectories.ST_Trajectory` exposing `q_stErrorInfo`**, which the
  Trajectories **full** error system produces with real per-error numbers (see
  [AUT_Trajectories_PD.md](AUT_Trajectories_PD.md)).
- The release-notes history (V0.1.0.0 → V0.3.0.1016) was **recovered from the original ME20 lib's attached
  `ReleaseNotes.txt`** (it had been dropped by an intermediate save); it is now in the ReleaseNotes POU body.

## Version history (recent)

`0.3.0.1016` (ME2.0 base) → **`0.3.1.0`** (ME2.2.2 + new error system + ReleaseNotes POU).
