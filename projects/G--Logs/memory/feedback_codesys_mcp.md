---
name: LogicBuilder/CODESYS — always use MCP
description: For any CODESYS/LogicBuilder work, use MCP tools exclusively; never touch project files directly; alert user if MCP is unavailable
type: feedback
originSessionId: 125b2c05-22dc-4082-bc93-9e3ab5adb03e
---
Always use `mcp__codesys-server__*` tools for all LogicBuilder/CODESYS tasks (reading code, writing code, compiling, device tree, libraries, parameters, etc.).

**Why:** Working directly with project files is error-prone and caused wasted time in a session where Claude did external research and file access instead of using the fast, direct MCP interface. MCP calls complete in <1 second; filesystem/research approaches wasted 12+ minutes.

**How to apply:** As soon as any CODESYS or LogicBuilder task begins, check that MCP tools are available. If they are not listed in the active toolset, immediately tell the user: "No MCP connection to CODESYS is available — please connect the CODESYS MCP server before I can proceed." Do not attempt any fallback via direct file access.
