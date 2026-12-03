# The diagnostics file (.pdi)

Convert: `python -I <skill>/scripts/pdi_to_text.py <file.pdi> <debug folder>\scratch\pdi_<PLC>_<date>` → `controller_log.txt`,
`safety_log.txt`, `summary.txt`. (A `.pdi` is a zip with one `pdinfo` XML; the script only reads it.)

- **Controller log timestamps are the controller's local time.** They run a few hundred ms ahead of the DiagViewer stamp
  of the same event (the application logs later). Group repeats (same code on 50 drives = one line).
- **Safety logbook:** the entry time is the header `timestamp/dec`, Unix seconds in the high 32 bits (the script decodes
  it); seen as local time. **Header 1970-01-01 = the SLC had no time from the controller** — seen exactly during an outage
  (Sercos down), not only at a reboot. SLC entries (body format 2) carry a **second time, `timeDec`** (ms since 1970, same
  local clock) that stays valid then — use it, don't guess from `entryNumber`. Check both readings ("lost the modules at the
  event" vs "modules not there yet during start-up") against it.
- **Did anything reboot?** The SLC: its clock and the hourly AF60/AF61 counters keep running → no reboot. A safety module:
  module entries (format 3) carry `bootCount` — the same value before and after the event → the module kept its supply.
  A `0xC089` burst with unchanged `bootCount`s = the SLC lost **contact** (network), not the modules' power.
- **Code texts** for the safety logbook are in the ME offline help on the PC: `…\EcoStruxure Machine Expert\OnlineHelp\
  Machine Expert\<ver>\en\SafeLog\SafeLog\Safe_Logger_Diagnostics_and_Troubleshooting\` (grep the `0x…` code). The
  online help site blocks scripted access.
- The logbook holds 500 entries; a burst of module start-ups can push an earlier event out — say so when the oldest
  entry is after the event.
