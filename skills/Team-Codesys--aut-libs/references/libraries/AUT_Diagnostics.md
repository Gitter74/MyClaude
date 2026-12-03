# AUT_Diagnostics

| | |
|---|---|
| **Namespace / short** | `AUT_DIAG` |
| **Error source** | `SOURCES.DIAGNOSTICS` = 50 |
| **Merged version** | 1.0.3.0 |
| **Migration type** | Temp-variant merge (new error system already in the fork) |

## Purpose

The diagnostics library: `FB_Diagnostics` (the `fbDiag` used throughout the other libraries), the diagnostics list,
view-list handling, and the `DIAGSTRING` type. It is a foundational dependency of almost every AUT library.

## Error approach

Carries the new error system (source id 50). In the reference pattern, `fbDiag` and the standardized `fbError`
coexist: a library forwards a `fbDiag` error into `fbError` via `ForwardError` where relevant (see
[../error-system.md](../error-system.md#coexistence)).

## Merge notes

Merged from the temp branch (+1 SP). Ported the `FR_DiagToFile` visualisation that the official branch had added
after the fork. Note during the merge round: version `1.0.2.6` was missing from the repository (repo had 1.0.2.5,
1.0.2.7, 1.0.2.8) which briefly caused build errors until the user installed the missing dependency.

> Internal-structure detail to be expanded when the library is next opened.
