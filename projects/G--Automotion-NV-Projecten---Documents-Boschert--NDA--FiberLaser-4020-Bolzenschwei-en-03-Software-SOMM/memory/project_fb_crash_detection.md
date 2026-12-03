---
name: FB_CrashDetection — current state and session history
description: Complete state of FB_CrashDetection after multi-session refactor: inhibit logic, EMCY fix, and what still needs testing
type: project
originSessionId: b399e6f2-55fb-473e-addd-4f5a7b9884d8
---
## Current project version
`CombiLaser4020_ME2.2.2_V2.21.0.5_Temp` (project name as shown by ListInstances on port 52301)

**Why:** prior sessions were on V2.21.0.4_Temp; project was renamed. Always call ListInstances first.

## What FB_CrashDetection does
Three-level 2D bounding-box collision check for a stud welding machine:
- **Check 1** (`astObjects`, actual positions + 10 mm safety): `xCrashActive1` — objects overlapping now
- **Check 2** (`astObjectsAtStandstill`, projected normal-dec standstill + 10 mm): `xCrashActive2` — soft-stop needed
- **Check 3** (`astObjectsAtStandstillWithEMCY`, projected EMCY-dec standstill + 10 mm): `xCrashActive3` — EMCY-stop needed
- `xCrashWithoutDist1/3`: physical overlap with 0 mm safety — triggers `xEMCYCrash`
- Stopping distance formula: `lrDecY = (3 × T_cycle × |V|) + V² / (2 × |dec|)`
- dec_Y = 1500 mm/s², EMCY_dec ≈ 5000 mm/s², cycle = 5 ms
- `iMoveDirectionX/Y`: +1 positive, −1 negative, 0 stopped (based on position delta > 0.05 mm OR velocity > 1 mm/s)

## Changes made in this session (2026-04-30) — all in V2.21.0.5_Temp

### Fix 1 — i_xExecute=FALSE block: clear inhibits on disable
Added to the `i_xExecute=FALSE` block (before RETURN):
```st
stInhibitAtCrash := stEmptyInhibit;
q_stInhibit      := stEmptyInhibit;
```
**Why:** stInhibitAtCrash was never cleared when the FB was disabled, causing axes to remain inhibited after re-enable.

### Fix 2 — Inhibit accumulation: fresh-per-cycle instead of cross-cycle OR
Added new VAR: `stTempCycleInhibit : ST_CrashDetection_Inhibits`

Changed all three crash checks from accumulating into `stInhibitAtCrash` to accumulating into `stTempCycleInhibit` (reset to `stEmptyInhibit` at start of each cycle before check 1).

Changed the inhibit output section from:
```st
IF (q_xCrashActive=FALSE AND (iMoveDirectionX<0 OR ...)) THEN stInhibitAtCrash:=stEmptyInhibit; END_IF;
```
To direction-specific latch logic:
```st
IF (q_xCrashActive) THEN
    stInhibitAtCrash := stTempCycleInhibit;   // refresh each cycle — no historical accumulation
ELSE
    // Latch: clear individual directions only when axis moves away
    IF (iMoveDirectionX  < 0) THEN stInhibitAtCrash.X_positive  := FALSE; END_IF;
    IF (iMoveDirectionX  > 0) THEN stInhibitAtCrash.X_negative  := FALSE; END_IF;
    IF (iMoveDirectionY  < 0) THEN stInhibitAtCrash.Y_positive  := FALSE; END_IF;
    IF (iMoveDirectionY  > 0) THEN stInhibitAtCrash.Y_negative  := FALSE; END_IF;
    IF (iMoveDirectionX2 < 0) THEN stInhibitAtCrash.X2_positive := FALSE; END_IF;
    IF (iMoveDirectionX2 > 0) THEN stInhibitAtCrash.X2_negative := FALSE; END_IF;
    IF (iMoveDirectionY2 < 0) THEN stInhibitAtCrash.Y2_positive := FALSE; END_IF;
    IF (iMoveDirectionY2 > 0) THEN stInhibitAtCrash.Y2_negative := FALSE; END_IF;
END_IF;
q_stInhibit := stInhibitAtCrash;
```
**Why:** old cross-cycle OR caused X_positive AND X_negative to both get stuck TRUE from historical crash cycles at different Y positions, permanently blocking X even when no X crash existed at the current position.

### Fix 3 — EMCY suppressed when moving away
Changed:
```st
q_xEMCYStop := q_xCrashActive AND xEMCYCrash;
```
To:
```st
q_xEMCYStop := q_xCrashActive AND xEMCYCrash AND NOT xMovingAway;
```
**Why:** machine can end up physically overlapping (xCrashWithoutDist1=TRUE) while stationary or moving away. Old code fired EMCY and prevented any escape movement. `xMovingAway` is already computed by `_CheckMoveAway` for each crash pair — it is FALSE only when an object is actively moving toward another object, so safety is maintained.

## ST_CrashDetection_Inhibits struct fields
`X_positive, X_negative, Y_positive, Y_negative, X2_positive, X2_negative, Y2_positive, Y2_negative : BOOL`

## What still needs testing (as of end of session 2026-04-30)
- Download V2.21.0.5_Temp and verify:
  1. Y- movement escapes crash zone without EMCY
  2. After escaping, Y+ inhibit clears when iMoveDirectionY < 0 is detected, then all axes free
  3. Re-approach in Y+ → soft stop → inhibit Y+ persists → X free → Y- free

## Dead code still present
`xCrashLatch` variable is declared and computed in an IF-ELSIF block but is no longer used by `q_xCrashActive`. Can be removed in a future cleanup.

## How to apply
Always verify the above with GetCode before making changes — code may have evolved.
