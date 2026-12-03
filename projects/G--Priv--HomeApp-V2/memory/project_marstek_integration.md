---
name: project_marstek_integration
description: "Marstek home-battery integration in HomeApp — UDP Open API, field mapping, sign-convention assumption to verify"
metadata: 
  node_type: memory
  type: project
  originSessionId: ef7336e8-461d-4d9f-9de8-ef34361f9a04
  modified: 2026-08-02T20:09:10.968Z
---

Two Marstek home batteries integrated into HomeApp via the local **Open API (UDP JSON-RPC, port 30000)** — reference impl lives in `G:\Privé\Marstek\Marstek API`. Follows the sibling device-integration pattern (SolarLog/Waterput/Arduino): `Classes/Marstek/{MarstekData,MarstekClient}.cs`, `Services/MarstekService.cs`, `Contracts/IMarstekService.cs`, registered in `Program.cs`, config in `Configuration/DeviceSettings.cs` (`MarstekSettings` with a `List<MarstekDeviceSettings>`), appsettings `DeviceSettings:Marstek`. Shown on Home + Page_DigitaleTeller under "Elektriciteit"; editable under Settings → Marstek accordion. Influx: measurement `marstek_measurement`, tag `battery`=name, fields **bat_temp / soc / ongrid_power_w only**, written per battery at most once per `MarstekSettings.InfluxWriteIntervalSeconds` (default 60 s / 1 min), throttled via `_lastInfluxWrite` dict in MarstekService. Poll stays 30 s for live UI.

Field mapping (requested data → API method/field):
- SOC → `Bat.GetStatus`.`soc`; temperature → `.bat_temp`; remaining → `.bat_capacity` (Wh)
- on-grid power → `ES.GetStatus`.`ongrid_power`; battery power → `.bat_power`
- CT connected → `EM.GetStatus`.`ct_state` (0/1); laden/ontladen derived from `bat_power` sign

**Real devices (2026-07): Venus D `192.168.1.102`, Venus E 3.0 `192.168.1.103`, port 30000.** Both respond to the UDP API. Model-specific findings verified against the hardware:
- `Bat.GetStatus` works → soc / bat_temp / bat_capacity (remaining). ✓
- `ES.GetStatus` works → ongrid_power (+ bat_soc, bat_cap, energies) but **NO `bat_power` field** on these models → charge/discharge (bat_power) and thus `ChargeState` stay Unknown.
- `EM.GetStatus` is **unsupported** (no reply / timeout) → CT status not available on Venus D/E.
- The devices **rate-limit**: back-to-back UDP requests get dropped; requests must be spaced.

**Fix in `MarstekClient` (2026-07):** `GetDataAsync` is now **best-effort per method** (via `TryInvokeAsync`) — spaces requests by `InterRequestDelayMs=400`, retries a dropped Bat/ES up to 3×, EM once, and only throws (→ disconnected) if NOTHING answered. Default per-call timeout lowered to 2000 ms. Before this, the original all-or-nothing `GetDataAsync` failed the whole read (→ "disconnected") the moment ES or EM timed out, even though Bat/ES data was available. Verified: both batteries read reliably (SOC/temp/remaining/ongrid) across repeated polls.

**Auto-reconnect fix (2026-07-26):** batteries never reconnected after dropping off the LAN — app restart required. Root cause: the poll loop reused the same `MarstekClient`/UDP socket, and on Windows a *connected* UDP socket latches an ICMP port/host-unreachable as a hard `ConnectionReset` (10054), failing every later Send/Receive permanently. Fixed two ways: (1) `MarstekClient` ctor now disables `SIO_UDP_CONNRESET` (IOControl, Windows-only, before `Connect`) so the ICMP error no longer kills the socket; (2) `MarstekService` now keeps a `MarstekClient?[]` slot per device and, on any failed poll, disposes the socket and rebuilds it (`TryCreateClient`) on the next iteration. Same failure/recovery shape as [[reference_plc_comm_reconnect]].

**Two transports (2026-08-02):** `MarstekDeviceSettings.Protocol` (`RestApi` = Open API/UDP, `ModbusTcp`) picks the transport **per battery** in Settings → Marstek; `ModbusPort` (502) + `UnitId` (1) are the Modbus endpoint, `Port` (30000) stays the UDP one. Both clients implement `IMarstekTransport` (in `MarstekData.cs`) and fill the same `MarstekData`. `MarstekModbusClient` = hand-rolled Modbus TCP (no NuGet dep), FC03 only, three block reads (30001 / 32104×2 / 32202×2 — see the measured register truth below). Starting point was the reference dashboard `G:\Privé\Marstek\Marstek ModbusTCP`, but its map was largely wrong for this firmware. Verified both against a simulated device (framing, stale-frame resync, exception-response → dead-register parking, mid-poll reconnect, connect timeout, 120-poll run past the 255-tid boundary) **and live against the real Venus E**.

**ROOT CAUSE of "comm loopt niet" (2026-08-02): the Venus E moved to a new DHCP address — it is at `192.168.1.88`, not `.103`.** Found with UDP broadcast discovery (`Marstek.GetDevice` to 192.168.1.255:30000 — the reliable way to locate these devices; reference impl `MarstekClient.Discover` in `G:\Privé\Marstek\Marstek API`). On .88 both the Open API (UDP 30000) and **Modbus TCP (502) are open**. appsettings updated. `.102`/`.103` still answer ICMP but have zero open ports (likely proxy-ARP ghosts via the "Asus2" repeater). The **Venus D answers no discovery anywhere on the LAN** — off, on another network, or Open API disabled. Give both batteries a DHCP reservation.

**Modbus register truth on Venus E 3.0 fw 149 (measured, 2026-08-02) — most of the published map does NOT hold:**
- `32104` SOC % — the only rock-solid register, matched the Open API on every read.
- `32105` = **rated** capacity (5120 Wh), NOT remaining. Remaining is derived: SOC% × 32105 (76 % × 5120 = 3891 vs bat_capacity 3932, ~1 % off).
- `32202` int32 = on-grid power W, matches `ongrid_power`.
- `30001` int16 = battery power; corroborated (read −853 W while exporting 797 W → sign +charge/−discharge, magnitude = AC + inverter loss).
- **No usable temperature register.** 35000/35010/35011 answer but read 12.7/8.3/6.2 °C when bat_temp was 33.0. 37004 mirrors the on-grid power; 37006/37007 are unstable between consecutive reads. Temperature is REST-only.
- Two firmware quirks the client must handle: it **echoes only the LOW byte of the MBAP transaction id** (0x1234 → 0x0034, so a 16-bit counter wedges after 255 requests — keep the tid in 1..255 and compare the low byte only), and it **stops answering / drops the TCP connection after a burst of requests**, needing a reconnect.

**Poll-loop hardening (2026-08-02):** MarstekService now polls batteries **in parallel** (one dead device no longer delays the other), applies **exponential backoff per battery** on failure (retry next poll, then ×2 up to 2 min — the firmware rate-limits and wedges when hammered; appsettings polls every 5 s, not 30), logs the full stack **once per outage** + a short warning every 20th failure (the old code wrote the same stack every poll → 5000-line logs), and logs when a battery answers again. The Open API socket is rebuilt on the **same local UDP port** (`MarstekClient(preferredLocalPort:)` / `LocalPort`, falls back to ephemeral if the bind fails) because the device caches the requester's endpoint.

**Still open:** CT-connected is not obtainable on Venus D/E over either transport. Over Modbus, laden/ontladen IS available (30001) — the Open API omits bat_power on these models. IP/port/protocol changes need an app restart (settings snapshotted at service start).

Related: [[project_arduino_bridge]].
