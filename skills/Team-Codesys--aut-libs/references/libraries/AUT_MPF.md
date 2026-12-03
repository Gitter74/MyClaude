# AUT_MPF (MultiPickerFramework)

| | |
|---|---|
| **Namespace** | `AUT_MPF` |
| **Error source** | none (method-return errors — no `SOURCES` id) |
| **Merged version** | 0.0.1.0 (temp: 0.0.0.1023) |
| **Migration approach** | Method-return (extend the existing enum) |
| **Key dependencies** | ROB/SER/PDL/SystemConfiguration/SystemUserFunctions (no `AUT_Error`) |

## Purpose

A framework for multi-picker robot applications: a base-entity/target-buffer model, a robot controller, a motion-robot
abstraction, a doubly-linked-list target buffer, and a digital-twin implementation.

## Why "method-return" (no `fbError`)

MPF reports errors as **method outputs**, not FB state: `q_etError : ET_Error_MPF` and `q_sError` are `VAR_OUTPUT` of
individual **methods** (`GetDistanceToWorkingEnvelope`, `AddTargetBuffer`, `AddEntity`, …), returned per call. The
`FB_Error`/`fbError`/`ST_ErrorInfo`/`LinkFeedback`/`SOURCES` machinery is FB-instance-based and binds FB outputs, so it
does **not** fit. The library already had a started enum (`ET_Error_MPF`) and `FB_MotionRobot_MPF` already used the
pattern `q_etError := ET_Error_MPF.X; q_sError := FC_MakeText2('{1}: {2}', TO_STRING(q_etError), detail)`.

## What was done (this round, user-approved scope)

- Extended `ET_Error_MPF` from **6 → 14 values** (kept 0-based numbering, PascalCase names, and the existing
  `qualified_only` / `strict` / `to_string` attributes). New values: `TargetBufferArrayFull`, `InvalidEntityType`,
  `MotionRobotInterfaceNotSet`, `MaximumNumberOfTargetBuffersReached`, `InvalidEntityTypeForTargetBuffer`,
  `InvalidLEOrVelocitySource`, `InvalidBufferID`, `AddTrackingSystemFailed`.
- Created **`FC_GetErrorText_MPF(i_etError : ET_Error_MPF) : STRING`** — the central enum → text source (input is the
  enum, matching MPF's style, not a DWORD).
- Migrated the string-error sites in **6 main methods** to `q_etError := ET_Error_MPF.X;
  q_sError := FC_GetErrorText_MPF(q_etError)` (adding a `q_etError` output where the method lacked one):
  `FB_EntityManager.AddEntity`, `FB_DigitalTwinHandler.Config.AddEntity`, `FB_RobotController_MPF.AddTargetBuffer`,
  `FB_MotionRobot_MPF.AddTrackingSystem` / `SetMotionConfig` / `SetMotionSettings`.

## Edge cases / decisions

- **`FB_DoublyLinkedList` was intentionally left as plain `q_sError` strings** (~40 low-level internal validation
  asserts on a generic reusable data-structure FB — developer-facing debug checks, not library errors).
- The dynamic Modbus-style texts (`q_sError := sMsgBuffer` in `AddTrackingSystem`) keep the dynamic message and set
  `q_etError := ET_Error_MPF.AddTrackingSystemFailed`.
- No `AUT_Error` dependency and no `SOURCES.MPF` — the enum-return errors are self-contained.

## Version history (recent)

`0.0.0.1023` (ME2.2.2 / ME222, EncoderConveyor + LE improvements) → **`0.0.1.0`** (error-system scope migration).
