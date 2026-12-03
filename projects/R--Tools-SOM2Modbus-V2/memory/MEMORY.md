# SoM2Modbus Migration Memory

## .NET 8.0 Migration (2025-02-07)

Successfully migrated SoM2Modbus from .NET Framework 4.7.2 to .NET 8.0 (Test_NET8.0 branch).

### Key Changes Made

1. **Project File**: Converted from legacy .csproj to SDK-style targeting `net8.0-windows`
   - Maintained x86 platform for SGLock hardware licensing compatibility
   - Added `GenerateAssemblyInfo=false` to avoid duplicate attributes
   - Added NuGet packages: Microsoft.CodeAnalysis.CSharp 4.8.0, System.Text.Json 8.0.6, System.Management 8.0.0

2. **Modernized Code Generation** (PRIMARY GOAL):
   - Replaced legacy `CSharpCodeProvider` with Roslyn (Microsoft.CodeAnalysis)
   - Generated DLLs now explicitly target .NET 8.0 with proper metadata references
   - Added `GetNet8References()` helper method to provide .NET 8.0 runtime assemblies
   - Improved error reporting with line/column information from diagnostics

3. **Replaced Obsolete APIs**:
   - `BinaryFormatter` → `System.Text.Json` for library serialization
   - `AppDomain.AssemblyResolve` → `AssemblyLoadContext.Default.Resolving`
   - `Assembly.CodeBase` → `Assembly.Location`

4. **Fixed Dependencies**:
   - Added direct references to AutLicense.dll and BouncyCastle.Crypto.dll from embedded resources
   - Removed unused imports: System.Deployment.Application, System.Runtime.Remoting.Messaging, System.Management.Instrumentation
   - Removed non-existent app.manifest reference

### Build Status
- ✅ Builds successfully with 0 errors
- ⚠️ 884 warnings (CA1416 platform-specific API warnings - expected and safe for Windows-only app)
- ✅ Output: bin\Debug\net8.0-windows\SoM2Modbus.exe (478KB)
- ✅ Runtime config confirms targeting .NET 8.0

### Known Limitations
- Library files (.lib): Old binary format not supported - users must re-save using .NET Framework version to migrate to JSON
- ControllerComm.dll compatibility: May need updating if not .NET 8.0 compatible

### Testing Needed
- Application launch and license validation (SGLock)
- Import SoMachine export and generate C# DLL
- Verify generated DLL targets .NET 8.0
- Library save/load with new JSON format
- Full functional testing per verification plan
