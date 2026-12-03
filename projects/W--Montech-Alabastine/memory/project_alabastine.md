---
name: project-alabastine
description: "W:\\Montech\\Alabastine contains SERAD PLC projects for Alabastine pot-palletizing machines, not CODESYS"
metadata: 
  node_type: memory
  type: project
  originSessionId: 58be306f-1a0c-4c20-b3aa-b690729e7fca
---

`W:\Montech\Alabastine` holds two SERAD (Serad Automation) PLC projects: `L11R_V10` and `L16L_V10`, both for Montech machines that palletize plastic pots ("lijmpotten") into cartons for Alabastine.

Comments and identifiers are in Dutch. Each project ships as a `.PRJ` ini-style file plus a `.REP` folder of `.TSK`/`.MAP` source files.

**Why:** the global CLAUDE.md says CODESYS work must go through MCP, but these are *not* CODESYS — `.PRJ`/`.TSK` are SERAD's native multitasking format and are plain text. The MCP server can't open them.

**How to apply:** read `.TSK` files directly with `Read`/`Grep`. Don't try `ListInstances`/`OpenProject` MCP calls for this directory — they will fail because no LogicBuilder instance is involved. See [[reference-serad-layout]] for which file does what.
