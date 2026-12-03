# AUT_ATV_PD

| | |
|---|---|
| **Namespace / short** | (ATV — no dedicated `SOURCES` entry recorded) |
| **Error source** | — (uses the shared motion sources / `ATV_LIB` 105 for the Schneider ATV lib) |
| **Merged version** | 6.0.2.0 |
| **Migration type** | Temp-variant merge (motion stack) |

## Purpose

ATV (Altivar) variable-speed-drive control for PacDrive.

## Error approach

Carries the new error system (via the shared motion error sources). The Schneider ATV library itself is source
`ATV_LIB` = 105.

## Cross-reference note

Part of the **motion stack** (see [AUT_Motion_Shared](AUT_Motion_Shared.md)); cross-refs deferred to the final
reconciliation pass (option B).

> Namespace / exact source usage and internal-structure detail to be confirmed when the library is next opened.
