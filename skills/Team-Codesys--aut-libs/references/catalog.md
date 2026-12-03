# Library Catalog

Per-library background. "Merged version" = the version produced in the `New libs` folder for the ME2.2.2 round.
Error approach: **full** / **bridge** / **method-return** (see [error-system-core.md](error-system-core.md)), **consumer** (only
displays others' errors), or **none**.

Skipped families (per user decision): `AUT_CAAFile`, `AUT_COMMON` (`AUT_Common`).

**Every library has a detailed page** in [`libraries/`](libraries/). The tables below stay as the one-line index;
the pages hold the structure, before/after error architecture, and per-lib decisions.

- Core: [AUT_Error](libraries/AUT_Error.md)
- Temp-variant merges: [AUT_Toolbox](libraries/AUT_Toolbox.md) ·
  [AUT_Translation](libraries/AUT_Translation.md) · [AUT_Diagnostics](libraries/AUT_Diagnostics.md) ·
  [AUT_Internal](libraries/AUT_Internal.md) · [AUT_Recipes](libraries/AUT_Recipes.md) ·
  [AUT_ModbusTCP_PD](libraries/AUT_ModbusTCP_PD.md) · [AUT_Motion_Shared](libraries/AUT_Motion_Shared.md) ·
  [AUT_Motion_PD](libraries/AUT_Motion_PD.md) · [AUT_ATV_PD](libraries/AUT_ATV_PD.md) ·
  [AUT_PD3Control](libraries/AUT_PD3Control.md) · [AUT_Template_PD](libraries/AUT_Template_PD.md)
- Non-temp (this round): [AUT_PnP_PD](libraries/AUT_PnP_PD.md) ·
  [AUT_SercosIIIComm](libraries/AUT_SercosIIIComm.md) · [AUT_CustomPage](libraries/AUT_CustomPage.md) ·
  [AUT_SimpleRobot_PD](libraries/AUT_SimpleRobot_PD.md) · [AUT_Template_M2xx](libraries/AUT_Template_M2xx.md) ·
  [AUT_Trajectories_PD](libraries/AUT_Trajectories_PD.md) · [AUT_MultiCarrier](libraries/AUT_MultiCarrier.md) ·
  [AUT_MPF](libraries/AUT_MPF.md)

## Core

### AUT_Error — `AUT_ERROR` — merged 1.0.1.9
The standardized error system itself: `FB_Error` base, `IF_ErrorText`, `ST_ErrorInfo`, `ST_ErrorSource`,
`ERRORSTRING`, and the **`SOURCES`** GVL (the source-ID registry — see error-system.md). New library only in the
new-error branch, so it keeps its version (no official counterpart). Source entries 61–65 (PNP, SIMPLEROBOT,
TPL_M2XX, TRAJ, MCR) were added this round; a version bump + cross-ref reconciliation is deferred to the final pass.

## Libraries migrated in the new-error branch ("temp-variant", merged earlier)

These already carried the new error system in the `Temp libs new error system` branch; the merge combined that with
post-fork official changes and bumped +1 SP.

| Library | Namespace | Source | Merged | Purpose / notes |
|---|---|---|---|---|
| AUT_Toolbox | (TBX) | 58 | 1.0.2.0 | General toolbox. Merge ported the `CameraCalibration` subtree + `VIS_Frame_Sensor`; added `Mathematics`+`GeoMath` refs. Reference library (done first). |
| AUT_Translation | (TRANS) | 60 | 1.1.2.0 | Language/text translation. `FC_TranslateError`→`FC_TranslateIOError` is a byte-identical rename. |
| AUT_Diagnostics | (DIAG) | 50 | 1.0.3.0 | Diagnostics list / `FB_Diagnostics`. Ported `FR_DiagToFile` visualisation. |
| AUT_Internal | (Internal) | 51 | 2.0.2.0 | Internal shared objects. **≥ 2.0.0.7 contains a PacDrive-only licence FB → not for M2xx** (see page). |
| AUT_Recipes | (Recipes) | 56 | 1.2.3.0 | Recipe management. |
| AUT_ModbusTCP_PD | (MBTCP) | 52 | 2.0.2.0 | Modbus TCP client (the current one — replaces the obsolete client inside AUT_Template_M2xx). |
| AUT_Motion_Shared | (MOTION_SHARED) | 53 | 6.0.2.0 | Shared motion objects. Kept official `VISU_Outputs`, removed temp `VISU_Outputs_1`. |
| AUT_Motion_PD | (Motion) | 54 | 6.0.2.0 | Motion control (PacDrive). |
| AUT_ATV_PD | — | — | 6.0.2.0 | ATV drive control. |
| AUT_PD3Control | (PD3CTRL) | 55 | 1.2.2.0 | PD3 control. Reference for the `SetError`/`ForwardError` usage pattern. Removed empty `1_Execution` folder. |
| AUT_Template_PD | (TPL_PD) | 59 | 5.0.5.0 | Application template for PacDrive. Ported the two V5.0.3.5 `ST_ProgramInterFace_ROBOT_Feedback` structs. |

> Motion stack cross-refs (Motion_PD / ATV_PD / PD3Control / Template_PD referencing shared Motion objects) were
> intentionally left at temp versions pending the final reconciliation pass.

## Non-temp libraries migrated this round (2026-07-10 → 13)

### AUT_PnP_PD — `AUT_PNP` — source 61 — merged 0.3.1.0 — **full**
Pick-and-place. `FB_PnP` (empty main body; logic in the `AutoCyclus` action tree). `ET_Error_PNP` (11 values);
`AutoCyclus_active` refactored to 13× `SetError` (fixed errors) + 10× `ForwardError` (trajectory-caused errors, via
`iq_stTraj.q_stErrorInfo`) + `LinkFeedback`/`ClearError`. `IsLegalTargetPosition` left as-is (returns position
strings as detail). Release-notes history was recovered from the original ME20 lib's attached `ReleaseNotes.txt`.
The `ForwardError` calls depend on `AUT_Trajectories` exposing `q_stErrorInfo` (now produced by the Trajectories full error system, with real per-error numbers).

### AUT_SercosIIIComm — `AUT_SIIIComm` — source 57 — merged 0.1.3.0 — **uniform only**
Sercos III async service-data read/write. No own error-raising to migrate. Release notes migrated from the attached
`ReleaseNotes.txt`. **Missing Library Information** — flagged to the user to add.

### AUT_CustomPage — `AUT_CUSTOMPAGE` — merged 0.3.7.0 — **uniform only**
HMI custom-page framework. Already had a full ReleaseNotes POU + Library Information; only the new version entry and
the ME2.2.2 retarget were applied.

### AUT_SimpleRobot_PD — `AUT_SIMPLE_ROBOT` — source 62 — merged 1.1.1.0 — **full**
Thin robot-control wrapper over the Schneider ROB stack. Had an old string-based `SetError(i_sError:STRING)` private
method — removed and replaced with `fbError`. `ET_Error_SIMPLEROBOT` (7 values, incl. one generic `Config_error`
used for all `SetError(MergeStrings('Config error 'X''...))` sites, config-step name in the detail). Drive-assignment
"waiting" checks (`SetStatus + q_xError:=TRUE`, no error text) left untouched.

### AUT_Template_M2xx — `AUT_TPL_M2xx` — source 63 — merged 3.0.1.0 — **full (special)**
Application template for M2xx controllers (manual IO/axes/ATV programs, RTC, an **obsolete** Modbus client). The only
real error texts are the Modbus `privGetCommError`/`privGetOperatingError` code→text methods in the obsolete
`FB_ModbusClient` (superseded by AUT_ModbusTCP). Per user decision, migrated anyway: `ET_Error_TPL_M2XX` = 27 Modbus
texts (`MB_` prefix), the priv functions now return the enum, `FB_ModbusClient` got `fbError` + `q_stErrorInfo` and
raises Modbus errors at the read/write fail points. `PRG_RTC`'s local `sError` and the `q_sStatus` messages were left.

### AUT_Trajectories_PD — `AUT_TRAJ` — source 64 — merged 2.3.1.0 — **full**
Core robot trajectory execution — large (`FB_Execute` + ~15 FBs, 219 error sites, accumulator + pointer-registered
error propagation). Full migration: `ET_Error_TRAJ` has one numbered value per distinct error (32 + `NoValidSoftwareLicense`
+ `Unclassified_error`), mapped by `FC_GetErrorText_TRAJ`. `ST_TrajectoryInternals` carries the error number + info per
phase (`dwErrorNr`/`sErrorInfo` for execute, `dwAddErrorNr`/`sAddErrorInfo` for add); helpers `FC_SetTrajError` /
`FC_SetTrajErrorAdd` latch (first-wins) and compose the text. The error sites now raise `(number, info)` — main message
from the enum, dynamic detail (index/position/limit) in the info. `FB_Execute.Update` raises
`fbError.SetError(<real number>, <info>, …)` and still wires `q_stErrorInfo` through the same
`RegisterOutput`/`UpdatePointers` mechanism (`reg_stErrorInfo`); existing `q_xError`/`q_sErrorTxt` are preserved. This is
what lets `AUT_PnP_PD.ForwardError(iq_stTraj.q_stErrorInfo, …)` work — now with real per-error numbers. Also removed the
obsolete DiagDump/DiagNG logging and replaced all CONCAT with `FB_StringManipulation.Merge`.

### AUT_MultiCarrier — `AUT_MCR` — source 65 — merged 1.0.1.0 — **full (coexist)**
Multicarrier (track/carrier) control. Error choke-point `AddToErrorList(i_sMsg, i_xReportException)` (HMI error list +
STAT `xError`/`sErrorstring` + TPL exception) was kept; `fbError.SetError(enum, detail)` added alongside at all 13
sites. `ET_Error_MCR` = 11 values (incl. `Module_exception` for aggregated external exceptions). Added `q_stErrorInfo`
output + `fbError`; `LinkFeedback` at top of the main body; `ClearError` in `ResetErrorList`.

### AUT_MPF (MultiPickerFramework) — `AUT_MPF` — no source — merged 0.0.1.0 — **method-return**
Multi-picker framework. Uses **method-return** errors (`q_etError : ET_Error_MPF` + `q_sError` are method outputs), so
the `fbError`/`SOURCES` system does not apply. Extended the pre-existing `ET_Error_MPF` from 6→14 values (0-based,
PascalCase, kept its `qualified_only`/`strict`/`to_string` attributes); added `FC_GetErrorText_MPF(i_etError)` as the
central text source; migrated the string sites in 6 main methods (EntityManager, RobotController, MotionRobot
AddTrackingSystem/SetMotionConfig/SetMotionSettings, DigitalTwinHandler). The generic `FB_DoublyLinkedList` (~40
low-level internal validation asserts) was intentionally left as plain `q_sError` strings.
