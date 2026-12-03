# Memory Index

- [Modbus Server Test - in-progress session](project_modbus_server_test.md) — FB_ModbusServer fixed in Untitled1.project, TestPlcComm built; login + test still pending
- [Image sizing preference](feedback_image_sizing.md) — "half the size" means halve pixel dimensions literally; user prefers compact camera views
- [Arduino serial bridge](project_arduino_bridge.md) — energy pulse counters + water sensors over USB serial; protocol contract + deferred analog alarm wiring
- [Marstek battery integration](project_marstek_integration.md) — 2 home batteries, per-battery REST(UDP)/Modbus TCP transport; register map, unverified sign assumptions, devices had no open ports
- [Solar-Log endpoints](reference_solarlog_endpoints.md) — device 192.168.1.252: min_day.js=today only, days_hist.js=daily totals; flaky keep-alive
- [Solar-Log backfill feature](project_solarlog_backfill.md) — configurable Influx write-interval, today-backfill on (re)connect + graph view, Graphs date picker
- [PLC comm reconnect](reference_plc_comm_reconnect.md) — Connect() is one-shot non-blocking; fixed infinite busy-wait that never reconnected
- [Config List append gotcha](reference_config_list_append_gotcha.md) — IConfiguration appends to defaulted List<T>; doubled counters/batteries, crashed Settings page
