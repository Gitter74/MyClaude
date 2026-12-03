# AUT_Motion_Shared (AUT_Motion library shared objects)

| | |
|---|---|
| **Namespace / short** | `AUT_MOTION_SHARED` |
| **Error source** | `SOURCES.MOTIONSHARED` = 53 |
| **Merged version** | 6.0.2.0 |
| **Migration type** | Temp-variant merge (motion stack) |

## Purpose

Shared motion objects (types, interfaces, helpers) used by the motion stack: `AUT_Motion_PD`, `AUT_ATV_PD`,
`AUT_PD3Control`, `AUT_Template_PD`.

## Error approach

Carries the new error system (source id 53).

## Merge notes

Merged from the temp branch (+1 SP). During the merge: kept the official `VISU_Outputs` and removed the temp
`VISU_Outputs_1` (the correct direction, after an initial mix-up).

## Cross-reference note

Part of the **motion stack**. The motion-stack libraries cross-reference each other and were left at temp
cross-reference versions pending the coordinated final reconciliation pass (option B — bumping a shared dependency
cascades). (The merge status report this pointed to was a local working file and is not in the repo.)

> Internal-structure detail to be expanded when the library is next opened.
