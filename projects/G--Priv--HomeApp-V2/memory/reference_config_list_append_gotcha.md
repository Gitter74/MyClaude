---
name: reference_config_list_append_gotcha
description: .NET IConfiguration binder APPENDS to default-initialized List<T> — caused Settings page crash + doubled devices
metadata: 
  node_type: memory
  type: reference
  originSessionId: ef7336e8-461d-4d9f-9de8-ef34361f9a04
---

**Gotcha (bit us 2026-07):** the .NET `IConfiguration` binder (`Configure<T>` / `.Bind()`) **appends** bound list items to any `List<T>` that a property initializer already populated — it does NOT replace. So a settings class that pre-seeds defaults AND has the same section in appsettings.json ends up with a **doubled** list.

In `Configuration/DeviceSettings.cs` this doubled: `ArduinoSettings.Counters` (10 default + 10 json = 20), `Analogs` (6+6=12), `MarstekSettings.Devices` (2+2=4). Symptoms:
- **Settings page crash**: `Page_Settings.razor` rendered `_counterSetValues[idx]` (a fixed `ulong[10]`) while looping over `Counters.Count` (20) → `IndexOutOfRangeException` in `BuildRenderTree` → circuit torn down → the pasted secondary NRE was `RemoteJSRuntime.EndInvokeDotNet` / SignalR `clientProxy` null. Reproduced by opening Settings (behind password).
- **4 phantom Marstek batteries**: `MarstekService` logged "Starting Marstek polling for 4 batter(y/ies)" and spammed timeouts for the 2 duplicates.
- Would also make `SaveArduino`/`SaveMarstek` grow the on-disk list every save.

**Fix:** initializers set to empty `new()`; defaults moved to public static `DefaultCounters()`/`DefaultAnalogs()`/`DefaultDevices()` applied via `PostConfigure<DeviceSettings>` in `Program.cs` only when the bound list is empty. Plus `_counterSetValues` sized to `_arduinoSettings.Counters.Count` instead of fixed 10. Verified by binding real appsettings.json: counts back to 10/6/2 (were 20/12/4). **Rule: never pre-populate a `List<T>` in a config-bound settings class's property initializer — use empty + PostConfigure defaults.** Related: [[project_marstek_integration]].
