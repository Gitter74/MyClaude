# MCP CODESYS Server Project Memory

## Version Convention
- MachineExpertMCPServer: increment LAST number only (e.g., 1.0.0.2 → 1.0.0.3)
- Version is in `MachineExpertMCPServer\Properties\AssemblyInfo.cs`

## Build Instructions
- MachineExpertMCPServer: .NET Framework 4.8.1 → build with MSBuild (not `dotnet build`)
  - `"/c/Program Files/Microsoft Visual Studio/2022/Professional/MSBuild/Current/Bin/MSBuild.exe" MachineExpertMCPServer/MachineExpertMCPServer.csproj -p:Configuration=Debug -verbosity:minimal`
- McpCodesysServer: .NET 8.0 → `dotnet build McpCodesysServer/McpCodesysServer.csproj`
- McpTestClient: .NET 8.0 → `dotnet build McpTestClient/McpTestClient.csproj`

## Deployment
- MachineExpertMCPServer runs as a CODESYS/Machine Expert plugin inside LogicBuilder.exe
- Deployed location: `C:\Program Files\Schneider Electric\EcoStruxure Machine Expert\V2.2\LogicBuilder\Script Commands\MachineExpertMCPServer.exe`
- Build output: `MachineExpertMCPServer\bin\Debug\MachineExpertMCPServer.exe`
- Must copy build output to deployed location and restart CODESYS to take effect
- API server runs on port 52301

## Key Architecture
- Path separator in CODESYS tree: `;` (semicolon)
- POU full path = `Path;Name` (e.g., `Application;9_Main;Tools;PRG_GlobalCmd`)
- Child objects (METHOD/ACTION/PROPERTY/FOLDER) use parent POU/folder full path as their Path
- `FindPOUByFullPath` has name-only fallback for convenience

## Library Manager
- `GetLibraryManager(false)` = **device** libraries
- `GetLibraryManager(true)` = **POU/application** libraries
- `AddManagedLibraryToApplication` always adds to **device** level — use as last resort only
- "Always use newest version" (`*`) cannot be set via the scripting API — only through the CODESYS IDE UI
- `AddLibrary(IF_ManagedLibrary)` often returns false; `AddManagedLibraryToApplication` is the reliable fallback for device libs