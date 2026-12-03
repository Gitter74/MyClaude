---
name: reference_headless_logicbuilder_launch
description: "Exact command to launch an extra scriptable LogicBuilder+MCP instance on this machine (bart's), for library inspection, ProjectReplicator, etc."
metadata: 
  node_type: memory
  type: reference
  originSessionId: 3a7f0e34-0987-498b-85da-160c5627273d
  modified: 2026-09-21T07:58:58.812Z
---

On this machine, installed Machine Expert versions live under
`C:\Program Files\Schneider Electric\EcoStruxure Machine Expert\<Vx.x>\`. The project on port
52301 (Boschert Combi/FiberLaser) is built for **V2.2** (library suffix `ME222` = Machine
Expert 2.2.2) — use that version's `LogicBuilder.exe` when you need source-compatible tooling
(e.g. opening its `.library` dependencies), not V2.3/V2.6.

The MCP runscript (installed per-user, shared across ME versions per
`Team-Codesys--tools`/`Command Scripts How To.md`) is at:
```
C:\Users\bart\AppData\Local\EcoStruxure Machine Expert\Script Commands\Machine Expert MCP.py
```

Launch command (PowerShell `Start-Process`, run in background):
```
"C:\Program Files\Schneider Electric\EcoStruxure Machine Expert\V2.2\LogicBuilder.exe" --runscript="C:\Users\bart\AppData\Local\EcoStruxure Machine Expert\Script Commands\Machine Expert MCP.py"
```

On this machine it came up cleanly without needing to dismiss an "Integrity Verification"
dialog (contrary to the general warning in `Team-Codesys-tools--project-replicator` §2 — that
dialog apparently isn't shown here, presumably already permanently accepted). Just poll
`ListInstances` every ~10s; the new instance appears as "(no project loaded)" on the next free
port (52302, then 52303, ...) once ME has finished starting, usually well under a minute.

No project is loaded automatically — follow with `OpenProject` (a `.project` **or** `.library`
path both work, see [[reference_open_library_source_via_second_instance]]).
