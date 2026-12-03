---
name: project_arduino_bridge
description: Arduino serial bridge feature (energy pulse counters + water sensors) added to HomeApp
metadata: 
  node_type: memory
  type: project
  originSessionId: a01eb84f-50fa-4be1-8b66-47f11380413f
---

Added 2026-06-06: an Arduino-over-USB-serial bridge — the first serial device in HomeApp (all others are TCP/MQTT/HTTP).

- **Firmware:** `Arduino/HomeApp_Bridge/HomeApp_Bridge.ino` (ATmega328). Counts 10 S0 pulse inputs via pin-change interrupts (PCINT0/PCINT2), reads 6 analog water sensors, persists counters in a wear-leveled EEPROM ring buffer. Old `Arduino/Analog2/Analog2.ino` kept as reference.
- **Serial protocol** (must stay in sync between both codebases): telemetry `@<seq>;D=<bits>;A=<csv>;C=<csv>;*<xorHex>$`; commands `C<n>=<v>` (set+persist counter), `T=<s>` (interval), `P` (ping) → `OK`/`ERR`. 115200 baud.
- **HomeApp side:** `Services/ArduinoService.cs` + `Classes/Arduino/*` + `Contracts/IArduinoService.cs`, page `/Tellers` (`Page_Arduino.razor`), Settings → "Arduino / Tellers" section. Config in `DeviceSettings.Arduino` (`appsettings.json` ships with `Enabled:false` so it doesn't grab COM3 until the user sets the real port).
- kWh = pulse count × per-counter `PulseValueKwh` (default 0.1), configurable in Settings.
- **Deferred ("for later"):** real alarm/notification wiring on analog threshold breach. Currently the breach only calls `IErrorService.SetError("arduino_analog_<n>", …)` as a placeholder hook. Hook into `AlertingService` / notification channels when building it out.
