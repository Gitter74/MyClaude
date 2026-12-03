---
name: Modbus Server Test - FB_ModbusServer optimization
description: Full context for Untitled1.project Modbus server work — login blocked, optimization analysis done, ready to implement
type: project
originSessionId: b99826bf-97db-4347-a25f-f5b3da03f2a9
---
## Status

### Blocker: LoginToPLC fails
`mcp__codesys-server__LoginToPLC` (all variants: empty name, "Application", "MyController", downloadAlways true/false) returns `Stack empty` every time.  
- Ping to 192.168.0.121 works.  
- Port 11740 (CODESYS Gateway) is open (TCP test succeeds).  
- Port 502 and port 5000 are both closed → PLC is running OLD code (Modbus server not enabled).  
- **User must manually press F11 in LogicBuilder, confirm download, then F5 to start application.**

### CODESYS project: `G:\Privé\HomeApp_V2\Info\TestSockets\Untitled1.project`

SR_Main fixes from previous session are confirmed still in place:
- `xEnableModbusTCP : BOOL := TRUE`
- `i_uiPort := 5000`
Compiled: 0 errors. Project saved. **Not yet downloaded to PLC.**

### Test program: `G:\Privé\HomeApp_V2\Info\TestSockets\TestPlcComm\`
Updated to accept port as CLI arg: `dotnet run -- 502` or `dotnet run -- 5000`

---

## FB_ModbusServer — Full Optimization Analysis

All 19 actions/methods read via MCP. Main FB body could not be isolated (path returns all 20 blocks, exceeds limit — but all individual items were read).

### Constants (GPL_ModbusTCP)
- `Gp_iMaxNumberOfClients = 30`
- `Gp_iMaxNumberOfDataPointers = 50`

### Bug: CheckNewConnections — error counter inflated
`udiErrorAcceptConnection` is incremented in the ELSE of `SysSockAccept`, which fires **every cycle** when no client is connecting (normal idle case). Fix: only increment on a real socket error.

### Performance: byte-by-byte FOR loops in all FC handlers (major fix)

Every FC action copies data via a byte loop instead of SysMemMove:

| Action | Path | Current hot loop | Fix |
|---|---|---|---|
| `FC_3` (read) | `...;Private;FunctionCodeHandling;FC_3` | `awValue → sendBuffer` byte loop | `SysMemMove(ADR(pabySendBuffer^[10]), pDataRead+wAddress*2, wLength*2)` — removes intermediate awValue copy too |
| `FC_16` (write multi) | `...;Private;FunctionCodeHandling;FC_16` | `receiveBuffer → awValue` byte loop | `SysMemMove(pDataWrite+wAddress*2, ADR(pabyReceiveBuffer^[lBytesProcessed+14]), wLength*2)` |
| `FC_23` (write+read) | `...;Private;FunctionCodeHandling;FC_23` | same as FC_3 + FC_16 | both loops → SysMemMove |
| `FC_116` (custom multi-write) | `...;Private;FunctionCodeHandling;FC_116` | inner loop per write block | SysMemMove per block |

Note: In FC_16 and FC_23, the data copy uses hardcoded index 13/14 without `lBytesProcessed`, while header parsing uses `lBytesProcessed+11`. **Possible latent bug if multiple Modbus frames arrive in one TCP packet.** Use `lBytesProcessed+14` in the fixed SysMemMove.

### Code duplication: authorization check
Identical 15-line block (check `pstAuthorisationList`, loop `asWriteEnable_IP`) in FC_6, FC_16, FC_23, FC_116. Extract to private method `CheckWriteAuthorisation(iDataPointer, sActualIPAddress) : BOOL`.

### Minor: header copy (2× SysMemCpy → 1× SysMemMove)
All FC actions do:
```
SysMem.SysMemCpy(ADR(pstHeaderTx^.wtransId), ADR(pstHeaderRx^.wTransID), 2);
SysMem.SysMemCpy(ADR(pstHeaderTx^.wProtID),  ADR(pstHeaderRx^.wProtID),  2);
```
TransID and ProtID are adjacent → can be one 4-byte SysMemMove.

---

## What to do next session

1. Ask user: does the server handle multiple Modbus frames per TCP packet? (affects whether lBytesProcessed fix is needed)
2. Implement optimizations (user said "go ahead and optimize"):
   - FC_3: remove byte loop + intermediate copy
   - FC_16: remove byte loop, use SysMemMove with correct offset
   - FC_23: both loops
   - FC_116: inner loops
   - CheckNewConnections: fix error counter
   - Optionally: extract auth check method
3. Compile via MCP
4. Ask user to do manual download (F11 → download → F5)
5. Run `dotnet run --project TestPlcComm -- 5000` to verify

---

## Path reference for GetCode

All paths under `Untitled1;ModbusTCP;Server;FB_ModbusServer`:
- Actions in `Private;FunctionCodeHandling`: FC_3, FC_6, FC_16, FC_23, FC_116
- Actions in `Private`: CheckNewConnections, UpdateListOfConnectedClients
- Action at FB root: ClearDataPointers
- Methods in `Private`: DisconnectClient, GetClientIndex, GetDataPointer, SendData, UpdateDataPointerFeedback
- Methods at FB root: AddDataPointer, AddDataPointerRW, UpdateDataPointer
- Methods in `Expert`: SetReadInterface, SetWriteInterface, ShiftModbusAddress
