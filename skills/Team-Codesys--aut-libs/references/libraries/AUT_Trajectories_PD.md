# AUT_Trajectories_PD

| | |
|---|---|
| **Namespace** | `AUT_TRAJ` |
| **Error source** | `SOURCES.TRAJ` = 64 |
| **Merged version** | 2.3.1.0 (temp: 2.3.0.1016) |
| **Migration approach** | **Full** (per-error numbered enum) |
| **Key dependencies** | `AUT_Error`, `AUT_Diagnostics`, `AUT_Toolbox` (`FB_StringManipulation`), ROB/PDL/GEM/SER |

## Purpose

The core robot **trajectory execution** library. `ST_Trajectory` is the public struct a consumer holds; it bundles
the "add" command FBs (`AddPoint`, `AddPointS`, `AddBreak`, `AddBit`, `AddMarker`, `SetTracking`, `StartAdditional`,
`FinishAdditional`, …), the execution FB (`Execute : FB_Execute`), configuration, and the status/error outputs
(`q_xError`, `q_sErrorTxt`, and `q_stErrorInfo`).

## Why this was hard (context)

Trajectories is exceptionally large and its error handling is intricate:

- **~219 error sites** across ~15 FBs, most originally building a free-text string with no numeric code.
- **Two internal error channels + accumulator:** each "add" FB writes both its own `q_sError` output *and* a shared
  `pstInternal^.sAddErrorTxt` (add phase) / `pstInternal^.sErrorTxt` (execute phase). `FB_Execute.Update`
  consolidates them into `q_sErrorTxt`.
- **Pointer-registered outputs:** `FB_Execute` exposes its outputs to `ST_Trajectory` via a registration mechanism —
  `ET_RegisterParameter` (enum of registerable outputs) + `RegisterOutput(param, pxOutput)` (stores a pointer) +
  `UpdatePointers()` (writes `q_x → px^`). `InitTrajectory` (PRG) registers `ST_Trajectory`'s field addresses.

The lib was **first** merged with a single-generic **bridge** (one `Trajectory_error` code) to get `q_stErrorInfo`
flowing quickly (that interim build was version 2.3.1.0-bridge and has since been **deleted**). It was then taken to a
**full per-error migration** — the shipped 2.3.1.0.

## What the full migration added

1. **`ET_Error_TRAJ`** — one numbered value per distinct error: `IllegalInternalInterface`(1) … `RobotMotionError`(32),
   plus `NoValidSoftwareLicense`(33) and `Unclassified_error`(999). **`FC_GetErrorText_TRAJ`** maps each enum → its text.
2. **Number + info carriers** on `ST_TrajectoryInternals`: `dwErrorNr`/`sErrorInfo` (execute phase) and
   `dwAddErrorNr`/`sAddErrorInfo` (add phase), reset in `FB_Clear`.
3. **Two latch helpers** (`Errors/`), each `: STRING(200)` and first-wins-latching:
   - `FC_SetTrajErrorAdd(i_pstInternal, i_dwErrorNr, i_sInfo)` — latches `dwAddErrorNr`/`sAddErrorInfo`/`sAddErrorTxt`.
   - `FC_SetTrajError(i_pstInternal, i_dwErrorNr, i_sInfo)` — latches `dwErrorNr`/`sErrorInfo`/`sErrorTxt`.
   Both compose the human text once via `FB_StringManipulation.Merge4(<enum text>, ' (', i_sInfo, ')')` and return it,
   so the existing `q_sErrorTxt` behaviour is preserved.
4. **The error sites** now call the helpers with `(number, info)` instead of building a string: the **main message**
   comes from the enum, the **dynamic detail** (index, position, limit value, tracking-system number, …) goes into the
   info of `q_stErrorInfo`. Per-type errors are kept distinct (e.g. `MaxPointsOverrun_Point` / `_Bit` / `_Break` / … ),
   the type is out of the bracket text and only the count/detail sits in the info.
5. **`q_stErrorInfo`** wired through the **same pointer mechanism** as the interim build:
   `ET_RegisterParameter` += `reg_stErrorInfo`; `FB_Execute` += `pstErrorInfo`, `q_stErrorInfo`, `fbError : FB_Error_TRAJ`,
   dummy locals `xDummyErr`/`sDummyErr`; `RegisterOutput`/`UpdatePointers`/`InitTrajectory` cases.
6. **`FB_Execute.Update`** (the single consolidation point) now:
   - rebuilds `q_sErrorTxt` from `pstInternal^.sErrorTxt` (fallback `sAddErrorTxt`);
   - picks the active number/info (`dwErrorNr`/`sErrorInfo` else `dwAddErrorNr`/`sAddErrorInfo`), falling back to
     `Unclassified_error` (with the text as info) if a text is present but no number;
   - raises `fbError.SetError(<real number>, <info>, __POUNAME(), __POSITION(), SOURCES.TRAJ)` — **edge-gated** on
     `fbError.q_xErrorSet`, and `ClearError()` on the falling edge (no longer every cycle);
   - keeps the `LinkFeedback` **dummy** locals so `q_xError`/`q_sErrorTxt` are preserved and only `q_stErrorInfo` is
     newly driven.

## Code cleanup done in the same release

- **Removed the obsolete DiagDump / DiagNG debug logging entirely** — `fbDiagNG`/`fbDiagDump`, the
  `DiagDump`/`DiagDumpExt`/`AddValueComp2` methods, the `xDiagDumpActive`/`xCreateNGDiag` flags and the
  `stDiagDump`/`stDiagNG` carriers. The real motion command dispatch (`CmdNG *_int` methods) and the normal diagnostics
  (`fbDiagLoad`/`fbDiagPoints`/…) are unchanged.
- **Replaced all `CONCAT`** with `FB_StringManipulation.Merge2..Merge4` (one call per concatenation, no nested CONCATs).
  An `fbStringManipulation` instance was added to `FB_TrajectoryBaseFB` (inherited by the point-add FBs and `FB_Execute`),
  to `FB_SetTrajectoryBits`, `FB_UserDelta3Ax_Autonox` and the two error helpers.

## Why it matters

A consumer keying on `(source, number)` can now distinguish individual trajectory errors, not just "some trajectory
error". **`AUT_PnP_PD`** (and any other consumer) does `fbError.ForwardError(0, iq_stTraj.q_stErrorInfo, …)` — the
trajectory error carries a standardized `ST_ErrorInfo` with a real per-error number and dynamic detail.
