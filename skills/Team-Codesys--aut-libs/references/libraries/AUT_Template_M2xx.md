# AUT_Template_M2xx

| | |
|---|---|
| **Namespace** | `AUT_TPL_M2xx` |
| **Error source** | `SOURCES.TPL_M2XX` = 63 |
| **Merged version** | 3.0.1.0 (temp: 3.0.0.0) |
| **Migration approach** | Full (Modbus errors — special case) |
| **Key dependencies** | `AUT_Error`, ROB/GD/GEM, Sysmem, Schneider Modbus (`ADDM`/`READ_VAR`/`WRITE_VAR`) |

## Purpose

Application template for M2xx controllers: manual-mode programs (`PRG_Manual_Inputs/Outputs/AI/AO`, `PRG_ManualAxes`,
`PRG_ManualATV`), an RTC block, HMI base structs (`ST_HMI_System`, `ST_Alarms`, `ST_ErrorText`), and a **Modbus TCP
client** (`FB_ModbusClient`).

## Error landscape (why this is a special case)

Most of this library **consumes/displays** errors rather than raising its own:

- `ST_Alarms` / `ST_ErrorText` are HMI **display** structs for errors coming from other modules.
- `PRG_ManualAxes`/`PRG_ManualATV` read axis error text from the motion feedback (`i_stSTAT.stError.sError`).
- `PRG_RTC` has one local `sError:='Error setting time to …'`.

The only real, library-owned error texts live in **`FB_ModbusClient`**, which is **explicitly marked obsolete**
(`// obsolete from 03/2023: use the FB_Modbusclient from AUT_ModbusTCP library`). It has **no** `q_xError` output — it
maps the Schneider `ReadVar`/`WriteVar` `CommError`/`OperError` **codes → text** via `privGetCommError` /
`privGetOperatingError` and stores the text into feedback structs.

## What was done (user decision: migrate the Modbus functions anyway)

- `ET_Error_TPL_M2XX` — **27 values** (`MB_` prefix), one per Modbus comm/operating text (incl. the "OK"/valid
  states, so the code→enum functions are total).
- `FC_GetErrorText_TPL_M2XX` — enum → the original Modbus texts (the migrated text source).
- `privGetCommError` / `privGetOperatingError` — return type changed `STRING → ET_Error_TPL_M2XX`; bodies now map the
  Schneider byte/dword code → the enum. The 8 struct-fill callers were wrapped with
  `FC_GetErrorText_TPL_M2XX(privGet…(…))`.
- `FB_ModbusClient` got `q_xError`/`q_sError`/`q_stErrorInfo` outputs + `fbError : FB_Error_TPL_M2XX`; `LinkFeedback`
  at the top of the body; and **2 `fbError.SetError`** raises at the read/write failure points
  (`fbError.SetError(privGetCommError(code), FC_GetErrorText_TPL_M2XX(privGetOperatingError(opcode)), …)` — enum = comm
  error, detail = operating-error text).

## Edge cases / decisions

- The Modbus errors originate in a **non-AUT** deeper library (Schneider driver), which does not provide an
  `ST_ErrorInfo`, so they are surfaced as **new** errors (`SetError`), not `ForwardError`.
- `PRG_RTC`'s local `sError` and `FB_ModbusClient`'s `q_sStatus` messages (`'Error resolving IP address'`,
  `'Wrong Configuration'`, …) were **not** migrated (status/local, not the target scope).
- The migrated `FB_ModbusClient` is obsolete — new applications should use `AUT_ModbusTCP_PD`.

## Version history (recent)

`3.0.0.0` (ME2.0, EOTE HMI struct changes) → **`3.0.1.0`** (ME2.2.2 + Modbus error migration).
