---
name: reference_open_library_source_via_second_instance
description: "How to read the ST source inside a referenced CODESYS .library (e.g. AUT_PD3Control / PRG_GCodeMotion) via MCP when it isn't visible in the main project"
metadata: 
  node_type: memory
  type: reference
  originSessionId: 3a7f0e34-0987-498b-85da-160c5627273d
  modified: 2026-09-21T07:58:46.966Z
---

GetCode/FindInCode on a running project instance only search that project's own POUs — code
that lives inside a referenced library (e.g. `PRG_GCodeMotion`, part of
`AUT_PD3Control_Vx.x.x.x.library`, itself wrapping the Schneider `GCodeMotion_SE_vx.x.x.x`
library) is invisible there, even though `ReadVariables`/`WriteVariables` on the live instance
still work fine (the library POU is instantiated at runtime, just not source-editable from the
app project).

**Fix: open the `.library` file directly as a "project" in a second LogicBuilder/MCP instance.**
`mcp__CodesysServer__OpenProject` accepts a `.library` path directly, not just `.project`:

1. Launch a second instance: see [[reference_headless_logicbuilder_launch]] for the exact
   launch command (or the shared skill `Team-Codesys-tools--project-replicator` §2).
2. `ListInstances` until the new port (e.g. 52302) shows "(no project loaded)".
3. `OpenProject(projectName="52302", filePath="W:\Libs\AUT_PD3Control_V1.2.1.5_ME222.library")`
   — opens the library itself as the "project": `GetProjectInfo` then shows Title/Version/
   Namespace of the library, and `FindInCode`/`GetCode` on port 52302 now work normally across
   every POU/DUT/GVL inside it (including nested libraries it itself references, e.g.
   `GCodeMotion_SE_v1.6.1.0;FB_GCodeMotion`).
4. GetCode path filters for actions/properties nested under a POU need the exact intermediate
   segment shown by FindInCode's result path, e.g. `PRG_GCodeMotion;Private;Cycle_active` or
   `FB_UserCode;stFeedback;Get` (property getter) — a plain `POUName;MemberName` guess often
   returns nothing if the real path has an extra segment (`Private`, `Tools`, ...).
5. Cross-reference: read the LIVE values of that library POU's internal variables from the
   *original* production instance (e.g. `PRG_GCodeMotion.fbRobot.etDiagExt` on port 52301) —
   ReadVariables works there even though the source doesn't; the second instance is only for
   reading the ST logic itself.

Keep the two instances role-separated: source project stays the live/production one (read-only
for values), the `.library`-opened instance is disposable and never downloaded/logged in to a
PLC.
