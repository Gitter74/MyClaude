# Reading TM5 power slices and module status online

Read-only, one batch, a few samples (`count` 5, 1 s). It shows the **current** state; a past dip is gone.

**Find the objects:** walk the device tree with `RunScript`, list devices whose name contains `SPS` (`TM5SPS3` = bus + I/O
supply, `TM5SPS2` = I/O supply) per coupler `BC_x`; for each, `connector.host_parameters` with `io_mapping.variable` and
`automatic_iec_address`.

**Bit names come from the device description** — each host parameter is iterable and its sub-elements carry a
`description`. On the power slices seen so far:
- `ModuleOK` byte: bit0 = supply voltage valid, bit2 = TM5 bus OK, bit3 = 0 valid. Healthy = `16#F5` (245).
- Second `ModuleOK` byte: bit0 = **bus power warning** (> 2.3 A or < 4.7 V), bit2 = **I/O power warning** (24 V). Healthy = 0.
- `DiagIn` (SPS3, function group "SupplyCurrent, SupplyVoltage"): byte0 = bus supply current, byte1 = bus supply voltage,
  ×0.1 A / ×0.1 V (inferred from the B&R twin; ~5.3 V fits) — say "inferred" when reporting.
- The measured value is the **5 V TM5 bus** supply, not the 24 V; the 24 V only has the warning and voltage-valid bits.

**Reading:** unmapped channels via `%IB<n>` in `ReadVariables`; mapped ones as `IoConfig_Globals.<name>`.
**All zeros = "not refreshed" until proven otherwise:** a mapped variable no code uses isn't updated unless "Always update
variables" is on. Check `BC_x.WorkingState`, `BC_x.DiagCode/.DiagMsg`, `Sercos_Master.State` before believing a 0.
