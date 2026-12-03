---
name: Previous HomeApp V1 - code reference
description: Key classes, patterns, and file locations in the previous HomeApp (G:\Privé\HomeApp) to reuse in V2
type: reference
---

## Previous HomeApp at G:\Privé\HomeApp

### PLC Communication
- `Services/PLCCommService.cs` — BackgroundService, ControllerComm.dll, Modbus TCP (10.0.0.206:502), 200ms cycle
- `plc.G_stComm` (SOMM_ST_Comm) — communication struct with stIO.abyInputs[], stIO.abyOutputs[], abyOutputs_Set[], abyOutputs_Mask[]
- OnUpdateValues event for notifying UI

### Heatpump (Luxtronik)
- `Classes/HeatPump/LuxtronikReader.cs` — TCP socket to 192.168.1.6:8888, binary big-endian
- Commands: 3002 (set param), 3003 (read params), 3004 (read calculations)
- Split files: Data.cs (properties), Enums.cs (OperationMode/State), Parameters.cs, Calculations.cs
- `Services/HeatPumpService.cs` — 5s cycle BackgroundService

### Smart Meter
- `Classes/ElektricityCounter/SmartGatewaysService.cs` — HTTP polling (192.168.68.64:82) or MQTT (port 1883)
- SmartGatewaysData: tariffs, power delivered/returned per phase, voltage, current, gas, quarter-hour peak, monthly peak
- `Services/SmartGatewayService.cs` — 1s cycle, switchable HTTP/MQTT

### IO Widgets
- `Components/Widgets/Manual_Output_Widget.razor` + `Services/Widgets/ManualOutputsService.cs` — 8 outputs per byte, toggle/force
- `Components/Widgets/Manual_Input_Widget.razor` + `Services/Widgets/ManualInputsService.cs` — 8 inputs per byte, display only

### Data Logging (InfluxDB)
- `Services/DataLogger.cs` — Orchestrator with RegisterStrategy pattern
- `Logging/PowerMeasurement/PowerMeasurementLogStrategy.cs` — power_measurement (power_netto, quarter_hour_peak, monthly_peak)
- `Logging/HeatPump/HeatPumpMeasurementLogStrategy.cs` — heatpump_measurement (operating_state, hotwater, flow, return, outside temp)
- Query services: PowerDataService.cs, HeatPumpDataService.cs (Flux queries)
- InfluxDB config: localhost:8086, Org=Home, Bucket=MyHome

### Frontend
- Blazor Server (.NET 8), InteractiveServer render mode, port 5000
- MainLayout.razor + NavMenu.razor (sidebar), responsive grid (280px min)
- ApexCharts for graphs

### Config
- `Configuration/DeviceSettings.cs` — binds PLC, HeatPump, SmartGateway sections
- `appsettings.json` — DeviceSettings, Influx, ConnectionStrings, AllowedNetworks

### NuGet: Blazor-ApexCharts, MQTTnet 4.3.7, InfluxDB.Client 2.0.0
### DLLs: ControllerComm.dll (R:\Libraries\C#\ControllerComm\), Home.dll
