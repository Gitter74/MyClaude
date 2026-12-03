# Project Memory: Boschert CombiLaser PLC

## Project Type
Schneider Electric Machine Expert 2.2 PLC project. IEC 61131-3 Structured Text. Boschert CombiLaser (laser cutting + punching machine). PacDrive LMC controller.

## Active Project File
`G:/AI/Boschert_Combi/CombiLaser_ME2.2.2_V2.19.0.3.project`

## How to Work
- No build CLI. Use MCP tools: `mcp__codesys-server__*` (requires METools on localhost:52301)
- Workflow: OpenProject → GetCode → WriteCode → Compile → SaveProject
- Diagnostic logs: `mcp__diagviewer__*`
- **WriteCode rule:** Always include `"Type"` in every code block JSON (e.g. `"Type": "Program"`). The server rejects calls without it. The type is always shown in `GetCode` output.

## Key Docs
- `docs/CombiLaser/CombiLaser_Application.md` — Full architecture reference
- `docs/CombiLaser/CombiLaser_Troubleshooting.md` — Error codes
- `docs/CombiLaser/AUT_PD3Control_1.2.0.3.md` — CNC library API
- `docs/Machine Expert/00_INDEX.md` — ME docs index

## Architecture Highlights
- 11 tasks; core: Main_TASK (4ms) → HWCopy_Inputs → G_fbMain (FB_Main, 149KB, 15 actions) → HWCopy_Outputs
- CNC_Task calls PRG_GCodeMotion (AUT_PD3Control library)
- FileHandling_TASK is the ONLY task allowed to do file I/O
- Axis indices: ax.RealX/RealY/RealY2/Z/Stamp/Die/Chor/Cver/Crot/Brushes/X(virtual)/Y(virtual)
- Key GVLs: GVL_Program_Variables, GVL_IO, FILES, PersistentVars

## Known Issues
- Firewall error logging bug in Start_Action step 100 (diResult vs diResult2/3/4)
- Duplicate PRG_SafetyRelais_Fiessler (BOS_Common vs Boschert_CNC)
- PRG_ImplicitCheck should be disabled in production
