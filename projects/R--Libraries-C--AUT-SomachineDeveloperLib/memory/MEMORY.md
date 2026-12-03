# Auto Memory - Automotion.SomDeveloperLib

## Known Issues & Fixes

### Compilation Messages Missing Location Information

**Problem**: `CompilerMessage` only has `Severity` and `Text` properties - no Source/Position information.

**Root Cause**: `NewProjectType.compile_application()` creates `CompilerMessage` objects from `IMessage` objects but only copies Severity and Text, discarding location information.

**Solution**: Access `IMessage` objects directly from `APEnvironment.MessageStorage` instead of using the `NewProjectType` wrapper. The enhanced `Compile()` method in `SomApplication.cs` now:
1. Uses reflection to access `APEnvironment.MessageStorage.GetMessages()`
2. Creates `SomSystemMessage` from `IMessage` objects (which have Location property)
3. Extracts Source and Position from `IMessage.Location` properties
4. Falls back to text parsing if location properties aren't available
5. Falls back to old method if reflection fails

**Files Modified**:
- `_Nodes.Application\SomApplication.cs` - Enhanced Compile() method
- `SystemHandling\SomSystemMessage.cs` - New constructor taking IMessage

## Build Commands

**MSBuild Location**: `C:\Program Files\Microsoft Visual Studio\2022\Professional\MSBuild\Current\Bin\MSBuild.exe`

**Build Project**:
```bash
cd "R:\Libraries\C#\AUT_SomachineDeveloperLib\Automotion.SomDeveloperLib"
"C:\Program Files\Microsoft Visual Studio\2022\Professional\MSBuild\Current\Bin\MSBuild.exe" Automotion.SomDeveloperLib.csproj //p:Configuration=Debug //v:minimal
```

**Note**: Use `//p:` and `//v:` (double forward slashes) for MSBuild parameters on Windows to avoid escaping issues.

## Patterns

### Accessing Compiler Messages with Location Info
To get compilation errors with POU name and line number, use `primaryProject.CompileApplication(application)` which now returns messages with Source and Position populated by accessing IMessage objects directly from APEnvironment.MessageStorage.
