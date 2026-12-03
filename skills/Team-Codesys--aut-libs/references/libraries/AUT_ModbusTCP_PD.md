# AUT_ModbusTCP_PD

| | |
|---|---|
| **Namespace / short** | `AUT_MBTCP` |
| **Error source** | `SOURCES.MBTCP` = 52 |
| **Merged version** | 2.0.2.0 |
| **Migration type** | Temp-variant merge |

## Purpose

The current Modbus TCP client library (for PacDrive). **This is the replacement** for the obsolete `FB_ModbusClient`
that still lives inside `AUT_Template_M2xx` — new applications should use this library instead.

## Using `FB_ModbusClient` (seen in 2.0.0.1014)

- Inputs: `i_xEnable`, `i_sIPAddress`, `i_uiPort` (502), `i_byUnitID` (default 255 = the M2xx controller
  itself), `i_tTimeOut` (200 ms), `i_stDiagnostics`, `i_uiMaxNrOfWordsToHandle` (125). Outputs:
  `q_xConnectionActive`, `q_sStatus`, `q_stFeedback`. Call it every cycle.
- Register jobs once (and again after an online change — they hold addresses): `ClearData()`, then
  `AddReadData(i_etRegisterType:=ET_RegisterType.HoldingRegister, i_uiAddress, i_uiNumber, i_pData,
  i_tInterval, i_pxValid)` — **`i_uiNumber` is in bytes** for registers (`SIZEOF(struct)`), `T#0MS` = as fast
  as possible — and `AddWriteData(…, i_pData, i_pBuffer, i_tInhibit, i_pxValid, i_etInitMode)`: writes only
  **when the data differs** from `i_pBuffer` (last sent; give it a struct of the same type). Use
  `ET_InitMode_Write.Write` to push your values at start (`Read` would first copy the server's values in).
- **An M2xx Modbus server keeps answering while its application is in STOP** (verified: client
  `q_xConnectionActive` TRUE, reads valid, no timeouts, data frozen). Connection status alone is not enough — put a
  heartbeat in the data and check it on the client side too.
- **Write-on-change does not notice a server that lost its data** (verified): overwrite the
  registers on the server and the client never resends, because its `i_pBuffer` still matches. Only
  `ClearData()` + `AddWriteData(…Write)` again pushes everything. Re-register after a heartbeat loss, or keep a
  changing field (heartbeat) in every block that must survive a server restart.
- A changing heartbeat in the written block makes it go out every cycle; the server side cannot see a lost
  client on its own, so check that heartbeat there (see [[Team-Codesys--programming]] → references/pitfalls.md §7 for the
  struct layout rules between PLCs).
- The same library's `FB_ModbusServer` (`AddDataPointer`, `ShiftModbusAddress`, unit ids) is the HMI server in
  the PacDrive template (`PRG_COMM`).

## Error approach

Carries the new error system (source id 52).

## Merge notes

Merged from the temp branch (+1 SP). Note: the temp fork filename used the `_ME22` suffix; standardized to `_ME2.2.2`.

> Internal-structure detail to be expanded when the library is next opened. See also
> [AUT_Template_M2xx](AUT_Template_M2xx.md) for the obsolete client it supersedes.
