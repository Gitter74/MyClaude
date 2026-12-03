# AUT_Toolbox

| | |
|---|---|
| **Namespace / short** | `AUT_TBX` |
| **Error source** | `SOURCES.TOOLBOX` = 58 |
| **Merged version** | 1.0.2.0 |
| **Migration type** | Temp-variant merge — **the reference library** (done first) |

## Purpose

General-purpose toolbox of reusable function blocks and utilities (string manipulation, math helpers, camera
calibration, etc.). Broad low-level dependency.

## Error approach

Carries the new error system (source id 58).

## Merge notes

The **reference library** for the whole merge round — done first, then reviewed by the user before the full rollout.
Key merge actions:
- Ported the **`CameraCalibration`** subtree from the official V1.0.0.2005 (after fixing an accidental duplicate
  `AUT_Toolbox` folder created during the port — the `CameraCalibration` folder was moved back into the original
  `AUT_Toolbox/FunctionBlocks`).
- A full **structural diff** (not just release-notes comparison) caught `VIS_Frame_Sensor` (a Visualisation under
  FunctionBlocks/Sensor) that the release notes never mentioned — this established the "structural diff is mandatory"
  rule (see [../conventions-background.md](../conventions-background.md)).
- Added `Mathematics` + `GeoMath` references (forward-compatible Schneider libs).

> Internal-structure detail to be expanded when the library is next opened.
