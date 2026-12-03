# AUT_SimpleRobot_PD

| | |
|---|---|
| **Namespace** | `AUT_SIMPLE_ROBOT` |
| **Error source** | `SOURCES.SIMPLEROBOT` = 62 |
| **Merged version** | 1.1.1.0 (temp: 1.1.0.1017) |
| **Migration approach** | Full |
| **Key dependencies** | `AUT_Error`, `AUT_Trajectories` (`ST_TRAJECTORY`), `AUT_Diagnostics`, ROB/RM/TPL/GD |

## Purpose

A thin robot-control wrapper over the Schneider ROB stack (`FB_Robot`). `FB_SimpleRobot` enables/starts the robot,
drives a trajectory, handles pause/abort/tracking-deviation, and exposes `q_xError`/`q_sError`.

## Structure

- `FB_SimpleRobot` — the main cyclic FB (state machine `uiStepNr`).
  - `Init` (config), `UpdateStructs` (interfaces + EMCY/tracking-limit config), `SetStatus`, `ForDebug`.
  - Previously: a `PRIVATE/SetError` method (see below).
- `Errors/` (added) — `ET_Error_SIMPLEROBOT`, `FC_GetErrorText_SIMPLEROBOT`, `FB_Error_SIMPLEROBOT`.

## Error architecture

**Before:** a private `SetError(i_sError : STRING)` method set `q_sError := i_sError`, `q_xError := TRUE`, and logged
to `fbDiag`. Called with string literals and with `MergeStrings('Config error 'X''…)` for the many config-step
failures. A handful of sites also set `q_sError` directly (`'Robot not enabled. Could not go to auto'`, …).

**After (this round):**
- `ET_Error_SIMPLEROBOT` — **7 values**: `Maximum_tracking_deviation_exceeded`,
  `Robot_not_enabled_Could_not_go_to_auto`, `Robot_in_pause_Could_not_go_to_auto`,
  `Robot_not_enabled_Could_not_start`, `Robot_in_pause_Could_not_start`, `Aborted`, and one **generic `Config_error`**
  used for all `SetError(MergeStrings('Config error 'X'…))` sites — the config-step name (`'X'`) + diagnostic text go
  into the **detail** argument.
- `FB_SimpleRobot` got `fbError : FB_Error_SIMPLEROBOT` + `q_stErrorInfo` output; `LinkFeedback` at the top of the
  main body.
- All `SetError(...)` calls → `fbError.SetError(ET_Error_SIMPLEROBOT.X, <detail>, __POUNAME(), __POSITION(),
  SOURCES.SIMPLEROBOT)`; the `q_xError:=TRUE`/`q_sError:=` pairs merged into single `SetError` calls; resets →
  `ClearError`. The **old `SetError` method was removed** (all callers refactored).

## Edge cases / decisions

- The **drive-assignment "waiting" checks** in `Init` (`SetStatus('Waiting for drive X assignment'); q_xError:=TRUE`)
  were **left untouched** — they set a status, not an error text, so they are not error-text sites.
- The `Config_error` generic value is deliberate: the 10 config sites differ only by *which* config step failed, and
  that belongs in the detail (the enum says "config error", the detail says which step + why).
- The root `ReleaseNotes` object was a non-POU stub — replaced with a fresh `ReleaseNotes` PRG; history came from the
  attached `ReleaseNotes.txt` (author `BG`, V1.0.0.0 → V1.1.0.1017).

## Version history (recent)

`1.1.0.1017` (ME2.0 base) → **`1.1.1.0`** (ME2.2.2 + new error system).
