# AUT_Template_PD

| | |
|---|---|
| **Namespace / short** | `AUT_TPL_PD` |
| **Error source** | `SOURCES.TPL_PD` = 59 |
| **Merged version** | 5.0.5.0 |
| **Migration type** | Temp-variant merge (motion stack / application template) |

## Purpose

The application template for PacDrive projects — the standard module/exception/HMI scaffolding an application starts
from. (The M2xx-controller equivalent is [AUT_Template_M2xx](AUT_Template_M2xx.md).)

## Error approach

Carries the new error system (source id 59).

## Merge notes

Merged from the temp branch (+1 SP). Ported the two V5.0.3.5 `ST_ProgramInterFace_ROBOT_Feedback` structs that the
official branch added after the fork.

## Build status (2026-07-13)

`CheckAllPoolObjects` returned only **1 error**, a *visualisation-table* array mismatch
(`GenElemInst_131`, `m_Axis.i_pstERR^.asErrorStr` — the error-struct array changed shape) — **ignored** per the
"visualisation errors may be ignored" rule. Otherwise clean. Compiler version already 2.2 (built in the ME2.2.2
branch).

## Cross-reference note

Part of the **motion stack** (see [AUT_Motion_Shared](AUT_Motion_Shared.md)); cross-refs deferred to the final pass.

> Internal-structure detail to be expanded when the library is next opened.
