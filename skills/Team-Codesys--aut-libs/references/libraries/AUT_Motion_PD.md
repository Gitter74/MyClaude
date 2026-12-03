# AUT_Motion_PD

| | |
|---|---|
| **Namespace / short** | `AUT_Motion` |
| **Error source** | `SOURCES.MOTION` = 54 |
| **Merged version** | 6.0.2.0 |
| **Migration type** | Temp-variant merge (motion stack) |

## Purpose

Motion control for PacDrive (Lexium / GMC drives). Uses the GMC Independent Schneider libraries (CANopen, Interfaces,
PLCopen MC, Lexium) — **not** the robotics (`ROB`/Robotic) stack.

## Error approach

Carries the new error system (source id 54).

## Build status (2026-07-13)

**Compiles clean** (`CheckAllPoolObjects` — no messages). Confirmed as a good ME2.2.2 baseline for the GMC/Lexium
Schneider library versions:
`GMC Independent CANopen 1.3.0.0`, `GMC Independent Interfaces 1.4.0.0`, `GMC Independent PLCopen MC 1.4.0.0`,
`GMC Independent Lexium 1.3.0.0`, `IoDrvEthernet Interfaces v*`. Its AUT cross-refs are still at temp versions
(`AUT_Motion_Shared 6.0.1.5`, `AUT_Toolbox 1.0.1.7`, `AUT_Diagnostics 1.0.2.8`) — part of the deferred reconciliation.

## Cross-reference note

Part of the **motion stack** (see [AUT_Motion_Shared](AUT_Motion_Shared.md)); cross-refs deferred to the final pass.

> Internal-structure detail to be expanded when the library is next opened.
