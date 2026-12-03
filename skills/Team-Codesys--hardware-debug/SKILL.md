---
name: Team-Codesys--hardware-debug
description: 'How to investigate a hardware or electrical stop on a Machine Expert (PacDrive) line — one timeline from the .pdi file, SLC safety logbook, DiagViewer and live IO, the first event, and the hardware knowledge base.'
when_to_use: 'Electrical/safety stop, not a hanging step: E-stop, low power, 24 V, power slice, DC bus low, Sercos, topology changed, TM5 module error, STO, contactor, SLC, safety logbook, .pdi file.'
---

# Debugging a hardware / electrical stop

Software debugging follows a step machine. A hardware stop is different: the cause is usually **outside the
code**, the code only reacts, and the evidence is spread over sources that don't line up by themselves — the
controller log, the safety logbook, system alarms, drive diag codes, IO status bits, the cabinet, and what the
operator or customer says. The job is to build **one timeline**, find the **first** event, and say what is verified
and what is inferred.

**Work from our side outward.** We build the PLC, drives and HMI; the cabinet hardware (supplies, breaker modules,
contactors) is someone else's. So:
- **Start from what our system showed** — the errors in the diagnostics file and DiagViewer. Then widen to our software,
  the drawings, and what the customer / technician tells.
- **Keep three things apart:** the **root cause** (what really went wrong), the **consequences** (everything our system
  reported because of it), and the **actions** (what was or will be done — on site, or in our code).
- **Name the cause in our terms first**, the third-party detail second. A colleague understands "the 24 VDC of the drives
  dropped out"; "go check the <brand> protection modules" means nothing to them. The device tags, brands and drawing pages are the
  evidence behind that sentence. When the translation isn't obvious, **ask the user** how to phrase it.
- **The customer's diagnosis is a lead, not a finding** — look for the evidence that would show it.

Related: [[Team-Codesys--debug-session]] (folder, investigation file, session settings — load first),
[[Team-Diagviewer--queries]] (query mechanics), [[Team-Codesys--mcp]] (MCP mechanics).

## Start: knowledge base + ask for the diagnostics file

1. **Search the knowledge base first** ([knowledge-base.md](references/knowledge-base.md)) for the codes and
   symptoms — has this happened before, here or elsewhere?
2. **Ask the user for a diagnostics file** of each PLC involved (ME: Online → Diagnostics → save, a `.pdi`), taken
   **before** anything is power-cycled — the logs are ring buffers (500 lines each) and roll over during restarts.
   It is the single richest source; don't wait until DiagViewer runs dry. Convert it with
   `python -I <skill>/scripts/pdi_to_text.py <file.pdi> <debug folder>\scratch\pdi_<PLC>_<date>`
   ([pdi-file.md](references/pdi-file.md)).

## Pin the time — two offsets, not one

1. **UTC vs local.** The DiagViewer UI shows local time, its API is UTC; the controller log is local. Convert, then
   confirm with a ±3 s query on a line the user quoted.
2. **Clock offset between PLCs / lines.** Each PLC stamps its own lines. **Measure it on a shared event** (a cross-line
   E-stop or safety signal that drops on both sides at once) and check it on a second one. Without that, "line A
   stopped 1.4 s before line B" means nothing.

## First event vs consequences (short)

Look at the **minutes before** the moment the user reports — the alarm they noticed is often from the recovery.
Everything in the same millisecond on **all** devices is a common cause (supply, network, safety chain). Recovery
alarms (DIAGQUIT, Sercos phases CP1→CP4, `8135 DC bus voltage low` at every acknowledge) are consequences.
Codes, queries and the electrical drawing: [first-event-and-codes.md](references/first-event-and-codes.md).

## Live-line rules

- **Read only.** No writes, no forcing, no login/logout of your own: the user logs in.
- **Online-device file functions** (`online.create_online_device(...).get_file_list_of_directory`, `upload_file`, …) via
  `RunScript`: seen once to raise "No connection to the device", drop the user's online session and leave ME hanging in
  "Executing script" until a restart (`StopScript` couldn't reach it). Possibly a one-off — don't use them on a live line
  without asking, and prefer the `.pdi` for the logs. The scripting API itself has no call for the controller log or the
  safety logbook.
- Batch online reads, a few samples, no polling loops. A live snapshot is "state now", never "state then".

## References

| File | Read when |
|---|---|
| [references/sources.md](references/sources.md) | choosing sources — what the `.pdi`, DiagViewer headers, live IO, device objects, operator and drawings each hold |
| [references/pdi-file.md](references/pdi-file.md) | reading a converted `.pdi`: controller-log and safety-logbook timestamps, 1970 headers, reboot or not, code texts |
| [references/first-event-and-codes.md](references/first-event-and-codes.md) | finding the first event; the meaning of drive/coupler/SLC codes (8957, 8506, 8999, 8791, 8134, 0xC089, …); who shares a supply in the drawing |
| [references/tm5-power-slices.md](references/tm5-power-slices.md) | reading TM5 power slices / module status online, bit meanings, "all zeros" |
| [references/verdict-and-report.md](references/verdict-and-report.md) | writing the timeline and verdict; proposing an IO-check FB when the fault left no trace |
| [references/knowledge-base.md](references/knowledge-base.md) | before investigating (search it) and after an incident (new entry + index line) — location, layout, categories |
| [references/skill-maintenance.md](references/skill-maintenance.md) | end of an investigation: sorting lessons into skill / knowledge base / project folder |
| [scripts/pdi_to_text.py](scripts/pdi_to_text.py) | converting a `.pdi` to `controller_log.txt`, `safety_log.txt`, `summary.txt` |

---
*Versie 1.0.1 — historiek: [RELEASENOTES.md](RELEASENOTES.md)*
