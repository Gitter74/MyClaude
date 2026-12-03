---
name: reference_solarlog_endpoints
description: What the Solar-Log device (192.168.1.252) actually exposes over HTTP — data endpoints and their resolution
metadata: 
  node_type: memory
  type: reference
  originSessionId: ef7336e8-461d-4d9f-9de8-ef34361f9a04
---

Probed the real Solar-Log at **192.168.1.252** (2026-07-14, extended 2026-07-16).

**Hardware:** a **Solar-Log 200** (~2008) running an **`IPC@CHIP`** web server (`Server: IPC@CHIP` header, `Hoofdmenu Solar-Log200`). The modern **JSON `getjp` API does NOT exist** on this model — a `POST /getjp {"801":{"170":null}}` just returns the main-menu HTML. JSON only arrived on Solar-Log 300/1200/2000. So this device is **`.js`-file only**. The live-values page chain is `index.html → index_pc.html → visu.html`, and `visu.html` (~100 KB) lists the real data files: `min_cur.js`, `min.js`, `min_day.js`, `days.js`, `days_hist.js`, `months.js`, `years.js`, `base_vars.js`.

Useful data endpoints:

- **`/min_cur.js`** — **~196 bytes**, live instantaneous values only: `var Pac=<W>`, `var aPdc=Array(...)`, `Datum`/`Uhrzeit`. Parsed by `SolarLogClient.GetMinCurAsync()` (regex on `var Pac=`). ~30× lighter than min_day.js — used for the frequent live poll (option D).
- **`/min_day.js`** — minute data for **today only** (5-min samples, e.g. `m[mi++]="16.07.26 16:45:00|Pac;Pdc;dayTotalWh;..."`), ~6 KB growing through the day. `SolarLogClient.GetMinDayAsync()`; feeds Influx logging, backfill and day aggregates. Newest-first in the file; `Parse()` sorts ascending.
- **`/days_hist.js`** — **daily totals** for ~1 year (`da[dx++]="13.07.26|dayYieldWh;..."`), NOT minute resolution.
- `/base_vars.js` — ~2 KB config/base values (plant kWp, inverter info), NOT live power.

Unknown paths return the device's ~6.7 KB fallback HTML page (HTTP 200), so "length 6697" == not-a-real-endpoint.

**Consequence:** minute-resolution history is only obtainable for the current day. Past days can only be had as daily totals. That's why past-day backfill was intentionally **not** implemented — the device has no per-past-day minute data. See [[project_solarlog_backfill]].

**Quirk:** the device has flaky HTTP keep-alive — reusing a pooled socket times out after 1-2 requests. Always force a fresh connection (`ConnectionClose = true` / `KeepAlive=$false`). Both `SolarLogClient` and `WaterputClient` already do this via SocketsHttpHandler with short PooledConnectionLifetime.

**Overload failure mode (confirmed 2026-07-16):** the bottleneck is **connection frequency/concurrency, not payload size**. Rapid back-to-back curl requests produced `http=000` connection resets, while any single spaced request (even 6 KB min_day.js) succeeded. This is why the fix is *fewer, well-spaced, never-concurrent* connections (poll 120 s, no 2nd backfill connection, min_cur.js for most ticks) — see [[project_solarlog_backfill]].
