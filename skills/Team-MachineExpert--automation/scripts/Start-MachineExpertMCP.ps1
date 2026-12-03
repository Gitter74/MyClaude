<#
  Start-MachineExpertMCP.ps1

  Starts one Machine Expert / SoMachine LogicBuilder WITH the Machine Expert MCP
  loaded, and waits until its REST API answers. Leaves already running instances
  alone: it reports the NEW port that came up.

  Which MCP server:
    - native plugin installed in that version (<install>\LogicBuilder\PlugIns\
      {5F1FB392-...}\<ver>\) and its AutoStart not false: plain LogicBuilder start,
      the plugin serves the REST API by itself (server = "plugin")
    - otherwise, or with -Desktop: --runscript="Machine Expert MCP.py" loads the
      desktop app (server = "desktop")

  stdout : one JSON line  {"success":true,"pid":..,"port":..,"version":..,"server":..,"seconds":..}
           or             {"success":false,"error":"..","hint":".."}
  stderr : progress
  exit   : 0 = MCP up, 1 = started but MCP did not come up / process died,
           2 = nothing to start (version not found, or no plugin and no script command)

  Usage:
    powershell -File Start-MachineExpertMCP.ps1 -Version V2.3
    powershell -File Start-MachineExpertMCP.ps1 -Version V2.3 -Desktop
    powershell -File Start-MachineExpertMCP.ps1 -List
#>
param(
    [string]$Version,
    [int]$TimeoutSec = 400,
    [switch]$List,
    [switch]$Desktop
)

$ErrorActionPreference = 'Stop'

$PlugInGuid = '{5F1FB392-0ED3-41F6-B07D-F8A2F5A06099}'

function Out-Result($obj, [int]$code) {
    Write-Output ($obj | ConvertTo-Json -Compress)
    exit $code
}

function Get-Installs {
    $roots = @(
        "$env:ProgramFiles\Schneider Electric\EcoStruxure Machine Expert",
        "${env:ProgramFiles(x86)}\Schneider Electric\SoMachine Software"
    )
    foreach ($r in $roots) {
        if (-not (Test-Path $r)) { continue }
        Get-ChildItem $r -Directory | ForEach-Object {
            $exe = Join-Path $_.FullName 'LogicBuilder.exe'
            if (Test-Path $exe) {
                # "V4.41 Motion" -> key "V4.41"
                $key = ($_.Name -split ' ')[0]
                [pscustomobject]@{ Key = $key; Dir = $_.FullName; Exe = $exe }
            }
        }
    }
}

function Find-ScriptCommand($install) {
    $name = 'Machine Expert MCP.py'
    $candidates = @(
        (Join-Path $install.Dir "LogicBuilder\Script Commands\$name"),
        (Join-Path $env:LOCALAPPDATA "EcoStruxure Machine Expert\Script Commands\$name"),
        (Join-Path $env:ProgramData "EcoStruxure Machine Expert\Script Commands\$name")
    )
    foreach ($c in $candidates) { if (Test-Path $c) { return $c } }
    return $null
}

# The plugin installed in this install, or $null. With "AutoStart": false in its config
# the server waits for Start in the AI tab, so a plain start brings no port.
function Find-Plugin($install) {
    $guidDir = Join-Path $install.Dir "LogicBuilder\PlugIns\$PlugInGuid"
    $dll = Get-ChildItem $guidDir -Recurse -Filter 'MachineExpertMCP.plugin.dll' -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $dll) { return $null }
    $cfg = Join-Path $guidDir 'Machine Expert MCP.json'
    $autoStart = -not ((Test-Path $cfg) -and ((Get-Content $cfg -Raw) -match '"AutoStart"\s*:\s*false'))
    return [pscustomobject]@{ Version = $dll.Directory.Name; AutoStart = $autoStart }
}

function Get-LivePorts {
    $live = @()
    foreach ($p in 52301..52320) {
        try {
            $null = Invoke-RestMethod "http://localhost:$p/api/ping" -TimeoutSec 1
            $live += $p
        } catch {}
    }
    return $live
}

$installs = @(Get-Installs)

if ($List -or -not $Version) {
    $rows = $installs | ForEach-Object {
        $pl = Find-Plugin $_
        [pscustomobject]@{ version = $_.Key; exe = $_.Exe;
            plugin = $(if ($pl) { $pl.Version } else { $null });
            pluginAutoStart = $(if ($pl) { $pl.AutoStart } else { $null });
            scriptCommand = (Find-ScriptCommand $_) }
    }
    $code = 0
    if (-not $List) { $code = 2 }
    Out-Result ([pscustomobject]@{ success = [bool]$List; installs = @($rows); error = $(if ($List) { $null } else { 'Pass -Version (one of the listed versions)' }) }) $code
}

$inst = $installs | Where-Object { $_.Key -ieq $Version } | Select-Object -First 1
if (-not $inst) {
    Out-Result ([pscustomobject]@{ success = $false; error = "Version '$Version' not installed"; available = @($installs | ForEach-Object Key) }) 2
}

$plugin = Find-Plugin $inst
$usePlugin = (-not $Desktop) -and $plugin -and $plugin.AutoStart
$py = $null
if (-not $usePlugin) {
    $py = Find-ScriptCommand $inst
    if (-not $py) {
        Out-Result ([pscustomobject]@{ success = $false; error = "No MCP for $Version - no plugin with AutoStart and no 'Machine Expert MCP.py' script command";
            hint = "Install the plugin (Plugins\Machine Expert MCP\Install.bat of the AUT_Claude repo) or run 'Script Commands\Install.bat'" }) 2
    }
}

$before = Get-LivePorts
[Console]::Error.WriteLine("Already live: $($before -join ', ')")

# Silent: otherwise the modal "Integrity Verification" dialog (unsigned MCP DLL) blocks startup.
$argList = @('--SignatureVerificationWarningLevel=Silent')
if ($usePlugin) {
    [Console]::Error.WriteLine("Starting $($inst.Exe) (native plugin $($plugin.Version))")
} else {
    [Console]::Error.WriteLine("Starting $($inst.Exe) with $py")
    # The path is quoted INSIDE the argument; unquoted, ME splits it on the first space.
    $argList = @(('--runscript="{0}"' -f $py)) + $argList
}
$proc = Start-Process -FilePath $inst.Exe -PassThru -ArgumentList $argList

$sw = [Diagnostics.Stopwatch]::StartNew()
while ($sw.Elapsed.TotalSeconds -lt $TimeoutSec) {
    Start-Sleep -Seconds 3
    if ($proc.HasExited) {
        Out-Result ([pscustomobject]@{ success = $false; pid = $proc.Id; error = "LogicBuilder exited (code $($proc.ExitCode)) before the MCP came up" }) 1
    }
    $new = @(Get-LivePorts | Where-Object { $before -notcontains $_ })
    if ($new.Count -gt 0) {
        Out-Result ([pscustomobject]@{ success = $true; pid = $proc.Id; port = $new[0]; version = $inst.Key;
            server = $(if ($usePlugin) { 'plugin' } else { 'desktop' }); exe = $inst.Exe; scriptCommand = $py;
            seconds = [int]$sw.Elapsed.TotalSeconds }) 0
    }
}

Out-Result ([pscustomobject]@{ success = $false; pid = $proc.Id; error = "MCP did not answer within $TimeoutSec s";
    hint = "First start after a plugin install rescans plugins (4-5 min). Plugin: no license (AI > Machine Expert MCP... > About / License). Otherwise a modal dialog blocks startup: check GetPopup / ask the user to look at the screen." }) 1
