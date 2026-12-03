---
name: reference_plc_comm_reconnect
description: ControllerComm/PlcComm (SOMM.Communication.plc) connection semantics + PLC auto-reconnect fix
metadata: 
  node_type: memory
  type: reference
  originSessionId: ef7336e8-461d-4d9f-9de8-ef34361f9a04
---

The PLC comm library lives in `Info\Comm\PlcComm.dll` (`SOMM.Communication.plc`) + `Info\Comm\ControllerComm.dll` (`class_ControllerCommunication` → `class_ModbusTCPIP` → `SocketConnection`). Decompiled behavior (2026-07):

- **`Connect()` is a non-blocking one-shot.** It spawns a background `DeviceConnectionThread` that calls `ConnectToDevice()` **once** (ping, then `new TcpClient(addr,port)`), then sets `connecting=false`. It does **not** retry internally. While `connecting` is true, `Connect()` is a **no-op** (guarded) — so overlapping calls are naturally deduped.
- **`ConnectToDevice()` never throws** — catches ArgumentNull/Socket/Exception, sets `mvarConnected=false` and returns. So `connecting` always resets; the client never wedges via exception.
- **`Connected()`** = `mvarConnected && tcpClient.Client.Connected`.
- On a mid-session drop, the library's read/write/Update paths call `Disconnect()` internally (sets `mvarConnected=false`), so `Connected()` flips false. `Update()` returns bool (ignored by our service) rather than throwing.

**Bug fixed in `PlcCommService.ExecuteAsync`:** the reconnect branch called `_plc.Connect()` **once** then `while(!Connected()) await Delay(100)` — an infinite busy-wait. Since Connect() is one-shot, a single failed attempt (PLC briefly unreachable) meant it **never reconnected**, even after the PLC returned. Fix: bounded ~3 s wait, then fall through so the outer loop re-issues `Connect()` each cycle until connected. Verified read-only against an unreachable IP: repeated Connect() keeps retrying cleanly, no wedge/throw. Do NOT reintroduce a single-Connect-then-wait-forever pattern.

**Audit of the other network services (2026-07): all reconnect fine, no one-shot bug.** Alfen (`AlfenService`) makes a fresh `TcpClient` each loop iteration + 5 s backoff, Disconnect() nulls `_tcp` on I/O error. HeatPump (`LuxtronikReader.ReadAllAsync`) opens a throwaway `TcpClient` (`using`) per read/write cycle. SmartGateway (`SmartGatewaysClient`, HTTP mode) uses `ConnectionClose=true` + short `PooledConnectionLifetime` (same dead-socket mitigation as SolarLog/Waterput); MQTT mode is a broker. The PLC was unique because ControllerComm keeps stateful one-shot connect state. Minor (not fixed): Alfen/HeatPump `ConnectAsync` have no connect timeout → ~21 s OS default block per attempt against an unreachable host, but they still recover.
