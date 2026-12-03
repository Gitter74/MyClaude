---
name: HomeApp V2 - OpenSpec proposals complete
description: All 12 capability proposals have been created and validated, ready for review and implementation
type: project
---

HomeApp V2 has all 12 OpenSpec change proposals created and validated (2026-03-17).

**Proposals (in dependency order):**
1. `add-plc-comm` — PLC communication (foundation)
2. `add-frontend-shell` — Blazor app shell, layout, nav
3. `add-event-logging` — Persistent event logging (PC + PLC transfer) [depends: plc-comm]
4. `add-data-logging` — InfluxDB data logging with strategy pattern
5. `add-heatpump` — Luxtronik heatpump integration [depends: plc-comm, data-logging]
6. `add-smart-meter` — Smart meter HTTP/MQTT [depends: data-logging]
7. `add-swimming-pool` — Pool pump, heating, water regulation [depends: plc-comm, data-logging]
8. `add-io-control` — I/O page with toggle/force [depends: plc-comm]
9. `add-graphs` — Time-series graphs with ApexCharts [depends: data-logging]
10. `add-alerting` — Email + WhatsApp alerts [depends: event-logging]
11. `add-automation-rules` — Backend automation engine [depends: plc-comm, data-logging]
12. `add-settings` — Settings page (PC + PLC) [depends: plc-comm]

**Next step:** User reviews and approves proposals, then implementation begins in dependency order.

**Why:** Spec-driven approach ensures all capabilities are well-defined before coding starts.
**How to apply:** Implementation should follow dependency order. Use `openspec:apply` skill for each approved change.
