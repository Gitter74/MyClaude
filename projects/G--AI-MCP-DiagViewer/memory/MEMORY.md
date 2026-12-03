# DiagViewer MCP - Project Memory

## MCP Tool
- Tool name: `mcp__diagviewer__fetch_diagviewer_data`
- Skill file: `~/.claude/skills/diagviewer.md`

## Data Record Fields (DataLine)
- `Id`, `Timestamp`, `Machine`, `Header`, `Counter`, `Message`
- **No `level` field** — filtering by `level == "error"` returns 0 results

## Query Conventions
- **Errors**: When asked about errors/fouten, filter on `Header == "app_error"`

## Key Gotchas
- Large result sets overflow context. Use small `intervalSize` (1–50) for exploratory queries.
- To get "last" record: use `intervalSize: 1` with recent time range; last item in `data[]` is newest.
- Expression filter on `Header` or `Message` for severity/category filtering.
- `intervalSize` controls records per batch, not total. Tool fetches all batches and returns combined result.

## Project Structure
- `DiagviewerMCP/Tools/DiagViewerTools.cs` — MCP tool implementation
- `TestCommunication/Models/Results/DataLine.cs` — DataLine model
- `TestCommunication/Services/DiagViewerService.cs` — service layer
- `DiagviewerMCP/appsettings.json` — DiagViewer API URL and auth config

## Known Sources
- `boschert` — confirmed source name, contains ~11k records (as of 2026-01)
