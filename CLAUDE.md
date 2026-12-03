# Global Claude Instructions

## CODESYS / LogicBuilder

- **Always use MCP tools** for any work involving CODESYS or the LogicBuilder (reading code, writing code, compiling, device tree, libraries, etc.).
- Never open or manipulate CODESYS project files (`.project`, `.library`, etc.) directly via the filesystem.
- If no MCP connection is available (i.e., the `mcp__CodesysServer__*` tools are not present), **stop and inform the user** before attempting any LogicBuilder task. Do not try to work around this by falling back to direct file access.
- Start with `mcp__CodesysServer__ListInstances` to see which LogicBuilder instances are running and which project each one has loaded; use that project name as the `projectName` parameter for the other tools.

<!-- AUT_Claude-werkafspraken: onderstaande twee regels worden beheerd door Skills\LinkSkills.cmd - niet met de hand bewerken -->
De AUT_Claude-map staat op deze machine in `G:\AUT_Claude`. <!-- AUT_Claude-werkafspraken -->
@G:\AUT_Claude\Rules\Werkafspraken.md
