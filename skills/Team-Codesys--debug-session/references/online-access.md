# Online access and download preparation

Record project-specific paths in `reference\` of the debug folder. The general `ReadVariables` /
`RunScript` mechanics are in [[Team-Codesys--mcp]] → "Online lezen (ReadVariables)"; below is what a
debug session adds.

## Reading online
- `GetOnlineState` first (logged in? RUN?). `ReadVariables` with full paths incl. the GVL or POU prefix
  (`GVL_Program.G_x…`; a path whose first name is not a POU/GVL is reported as such). Several controllers:
  `applicationName` = `'Controller.Application'` or the controller name.
- **Structs, FB instances, arrays (also of structs) and `REFERENCE TO <struct>` are expanded** to all their
  scalar leaves; a bare GVL or program name reads everything in it. Leaves behind an unassigned
  `REFERENCE`/`VAR_IN_OUT` (e.g. an FB that is not called) give "Dereference of invalid pointer". A wrong
  member name is named in the error.
- **Drive objects are the best source for position/encoder:** `DRV_<name>.Position`, `.EncoderPosition`,
  `.WorkingMode` (1 = real, skip virtual), `.AxisState`, `.ControllerEnable`, `.TorqueEnable`, `.BrakeState`,
  `.Velocity`, `.Current`, `.MotorTemp`, `.DiagCode`, `.DiagMsg`, `.SerialNumber`, `.MotorType`, `.FeedConstant`,
  `.GearIn`, `.GearOut`, `.Direction`, `.ModuloValue`. Drive names come from the `:= DRV_…` lines in the base
  code `LinkConfig_EQ_*` actions.
- Thousands of leaves per call are fine (read in bulk); keep what comes back into the conversation small.
  A bulk read whose values you don't need to see (all drives of all PLCs) goes to a subagent writing CSVs.
- **Writes on the live line: the user does them in ME** (watch list → prepared value → Ctrl+F7). Give the
  exact path and value. (Claude Code's permission check refused an MCP `WriteVariables` on the line.)
- A dropped online session together with a DiagViewer timeout = network blip: wait, don't retry harder.

## Before a download / program swap

**Scope first:** run `tools\status.py --target DL-<date>` and go through it with the user — see
[tracker.md](tracker.md) → *Before a download*.

The PLC's own retain may not survive a new application. Before the swap, put a **baseline on disk**:
the retained references (read online, leaf by leaf) and the live drive values (`DRV_…`), per PLC, with
names, in `scratch\<topic>_baseline_<date>\`. Afterwards compare the startup values against the files,
not only against what the PLC still remembers.

Validation sequence that worked (several PLCs, app swap via FTP):
1. Old software: Save + Check (the Check's log lines are a baseline outside the PLC), read the retained
   references online, and a **drive snapshot** of every real drive to CSV.
2. Swap, restart. Startup check vs reference + drive-level compare vs the snapshot (per drive: moved > 0.1?
   did the encoder move too → physical movement, not a lost position; conveyors/endless axes explained apart).
3. New software: Save + Check (tests the new code paths; everything should say OK).
4. Full power cycle (drives too): fresh Save + snapshot first, then compare again.

**Drive snapshot by script, not through the chat:** `RunScript` with `read_value('<DRV_name>.Position')` per
drive, written to CSV — 150 drives in seconds (script pattern and the file-handle rule for several ME
instances: [[Team-Codesys--mcp]] → RunScript). ME may lose its online session at a power cycle (popup "No
connection to the device") → the user logs in again before reading.
