# AUT_PD3Control

| | |
|---|---|
| **Namespace / short** | `AUT_PD3CTRL` |
| **Error source** | `SOURCES.PD3CTRL` = 55 |
| **Merged version** | 1.2.2.0 |
| **Migration type** | Temp-variant merge (motion stack) |

## Purpose

PD3 (PacDrive 3) control.

## Error approach — the reference for `fbError` usage

`AUT_PD3Control` is the **reference example** for how the standardized error system is used in code. Patterns copied
from it into the migrated libraries:

- `fbError.SetError(ET_Error_PD3CTRL.ILLEGAL_INDEX_FOR_ASSIGNAXIS, CONCAT(INT_TO_STRING(i_iAxisIndex),'<1'), __POUNAME(), __POSITION(), SOURCES.PD3CTRL);`
- `fbError.LinkFeedback(i_rxError:=q_xError, i_rsError:=q_sError, i_rstErrorInfo:=q_stErrorInfo);`
- `IF (fbDiag.q_xError) THEN fbError.ForwardError(0, fbDiag.q_stErrorInfo, __POUNAME(), __POSITION(), SOURCES.PD3CTRL, 100); END_IF;` — forwarding an `fbDiag` error into `fbError`.

Its `Errors` folder (`ET_Error_PD3CTRL`, `FC_GetErrorText_PD3CTRL`, `FB_Error_PD3CTRL`) is the template all the
migrated libraries follow.

## Merge notes

Merged from the temp branch (+1 SP). Removed an empty `1_Execution` folder.

## Cross-reference note

Part of the **motion stack** (see [AUT_Motion_Shared](AUT_Motion_Shared.md)); cross-refs deferred to the final pass.

> Internal-structure detail to be expanded when the library is next opened.
