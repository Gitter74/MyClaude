# AUT_MultiCarrier

| | |
|---|---|
| **Namespace** | `AUT_MCR` |
| **Error source** | `SOURCES.MCR` = 65 |
| **Merged version** | 1.0.1.0 (temp: 1.0.0.1008) |
| **Migration approach** | Full (coexistence with the existing error list) |
| **Key dependencies** | `AUT_Error`, `AUT_Diagnostics`, `MCR.FB_Multicarrier`, TPL/GD/SystemConfiguration |

## Purpose

Wraps the Schneider Multicarrier stack (`MCR.FB_Multicarrier`) to handle enabling/disabling, manual control,
crash-prevention and HMI for a multicarrier track. `FB_AUT_MultiCarrier` is driven via pointer inputs to a set of
structs (`ST_MULTICARRIER_CMD/STAT/CONFIG/ERROR`) + a TPL exception list.

## Structure

- `FB_AUT_MultiCarrier` — main FB. Error-related members: `AddToErrorList`, `ResetErrorList`, `SetStatus`,
  `CheckDiagnostics`, the `ExceptionHandling` action.
- Pre-existing: `ET_DiagExt_MCR` + `FC_EtDiagExtToString_MCR` (crash-prevention/hardware diag texts) and
  `ST_MULTICARRIER_ERROR` (an HMI error-string list).
- `Errors/` (added) — `ET_Error_MCR`, `FC_GetErrorText_MCR`, `FB_Error_MCR`.

## Error architecture

**Before:** `AddToErrorList(i_sMsg : STRING, i_xReportException : BOOL)` is the error choke-point — it pushes the text
into the HMI error-string list (`i_pstError^.asErrorStr[]`), sets `i_pstStat^.xError`/`sErrorstring`, logs to `fbDiag`,
and (optionally) raises a **TPL exception** via `FC_SetException`. Called at 13 sites.

**After (this round):** `AddToErrorList` is **kept intact** (it does much more than raise text), and
`fbError.SetError(...)` was added **alongside** at all 13 sites (the same coexistence pattern as `fbDiag`):

- `ET_Error_MCR` — **11 values**: `Timeout_Disable/Enable/Start_MultiCarrier`, `i_ifAutMultiCarrier_not_valid`,
  `Carrier_not_supporting_IF_SercosIdentificationAccess` / `_IF_SegmentEnableAccess` / `_IF_SegmentGeometryAccess`,
  `Segment_is_0`, `Segment_not_supporting_IF_SercosIdentificationAccess` / `_IF_SegmentEnableAccess`, and
  `Module_exception`.
- `FB_AUT_MultiCarrier` got `q_stErrorInfo` output + `fbError : FB_Error_MCR` + dummy locals; `LinkFeedback` at the
  top of the main body; `fbError.ClearError()` in `ResetErrorList`.
- The 4 timeout sites, 8 `Init` sites (via `FC_makeText1('… {1} …', TO_STRING(udiBase))` — the carrier/segment index
  goes into the detail), and 1 `ExceptionHandling` site each got a matching `fbError.SetError`.

## Edge cases / decisions

- The `ExceptionHandling` site **aggregates external module exceptions** (from `iq_stException`) into the error list;
  it is surfaced via the `Module_exception` enum with the exception message as detail. (These come from the TPL
  exception system, which is non-AUT, so `SetError` rather than `ForwardError`.)
- The FB reports errors via **struct pointers** (`i_pstStat^`, `i_pstError^`) that can be null, so `LinkFeedback`
  targets a real FB **output** `q_stErrorInfo` (with dummy `q_xError`/`q_sError`) rather than a dereferenced struct
  field.

## Version history (recent)

`1.0.0.1008` (ME2.1, added `xStopAll`/`xEMCYStopAll`) → **`1.0.1.0`** (ME2.2.2 + new error system).
