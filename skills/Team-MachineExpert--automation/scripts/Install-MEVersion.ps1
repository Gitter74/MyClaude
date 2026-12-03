<#
.SYNOPSIS
  Installeert een Machine Expert-versie van een offline medium NAAST de bestaande versies,
  zonder gedeelde (systeembrede) componenten aan te raken.

.DESCRIPTION
  Analyze (standaard, geen admin nodig):
    leest <medium>\ProductList.sepl -> <PID>\ProductVersionList.xml -> versiespecificatie,
    kiest de componenten van een set (standaard "Standard") en laat weg:
      - InstallMode UniqueSystem (gedeeld over alle versies: Gateway, LicenseManager, DTM's, ...)
      - elk pakket waarvan de MSI-UpgradeCode al een geinstalleerd product heeft
        (bv. Vijeo 6.2.9 is "UniqueVersion" maar deelt de UpgradeCode met Vijeo 6.2.12)
    vult aan met de per-versie afhankelijkheden (Requires/Seco) en schrijft
    components.txt (seco-labels, ;-gescheiden) + analysis.json in -OutDir.

  -Install (vraagt UAC):
    herstart zichzelf elevated, controleert dat de installer-GUI dicht is, vraagt
    Get-AvailableComponents op en installeert ENKEL als elk label daarin voorkomt.
    Neemt voor en na een snapshot van de MSI-producten en schrijft het verschil.

  stdout: een JSON-regel met het resultaat. Diagnostiek naar stderr / install_log.txt.
  Exit codes: 0 ok | 1 installatie mislukt | 2 labels ontbreken | 3 installer-GUI draait |
              4 UAC geweigerd | 5 medium onleesbaar

.EXAMPLE
  .\Install-MEVersion.ps1 -Medium C:\Downloads\OfflineMedium2
  .\Install-MEVersion.ps1 -Medium C:\Downloads\OfflineMedium2 -Install -Languages en
#>
param(
  [Parameter(Mandatory)][string]$Medium,
  [string]$Set = 'Standard',
  [string[]]$Include = @(),     # extra pakketnamen (Name uit de spec) bovenop de set
  [string[]]$Exclude = @(),     # pakketnamen die er toch uit moeten
  [string]$Languages = 'en',
  [string]$OutDir,
  [switch]$Install,
  [switch]$Elevated             # intern: de elevated helft
)
$ErrorActionPreference = 'Stop'
$cli = 'C:\Program Files (x86)\Schneider Electric\Schneider Electric Software Installer\SchneiderElectricSoftwareInstaller.Cli.exe'

function Get-MsiSnapshot {
  $rows = foreach ($k in 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*',
                         'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*') {
    Get-ItemProperty $k -ErrorAction SilentlyContinue | Where-Object DisplayName |
      ForEach-Object { "{0}|{1}|{2}" -f $_.PSChildName, $_.DisplayName, $_.DisplayVersion }
  }
  $rows | Sort-Object -Unique
}

# --- medium lezen -------------------------------------------------------------
$sepl = Join-Path $Medium 'ProductList.sepl'
try {
  [xml]$pl  = Get-Content -LiteralPath $sepl -Raw -Encoding UTF8
  $pid_     = $pl.ProductList.Product.id
  [xml]$pvl = Get-Content -LiteralPath (Join-Path $Medium "$pid_\ProductVersionList.xml") -Raw -Encoding UTF8
  $ver      = @($pvl.ProductVersionList.Version)[0]
  $vId = $ver.id; $vBuild = $ver.buildNr
  $mm  = ($vId.Split('.')[0..1]) -join '.'
  $specPath = Join-Path $Medium "$pid_\V$mm\$($pid_)_$($vId)_$($vBuild).xml"
  [xml]$spec = Get-Content -LiteralPath $specPath -Raw -Encoding UTF8
} catch { [Console]::Error.WriteLine("Medium onleesbaar: $_"); exit 5 }

if (-not $OutDir) { $OutDir = Join-Path $env:TEMP "MEInstall_$($pid_)_$vId" }
New-Item -ItemType Directory -Force $OutDir | Out-Null
$log = Join-Path $OutDir 'install_log.txt'

# --- elevated helft -----------------------------------------------------------
if ($Elevated) {
  function L($t) { $t | Out-File $log -Append -Encoding utf8 }
  "=== START $(Get-Date -Format s)  $pid_ $vId $vBuild" | Out-File $log -Encoding utf8
  if (Get-Process -Name 'SchneiderElectricSoftwareInstaller' -ErrorAction SilentlyContinue) {
    L "Installer-GUI draait - eerst sluiten."; L "=== EXIT 3"; exit 3 }
  $comps  = (Get-Content (Join-Path $OutDir 'components.txt') -Raw).Trim()
  $common = @('--productId', $pid_, '--productVersion', $vId, '--productBuild', $vBuild, '--source', $sepl)
  $avail  = & $cli Get-AvailableComponents @common *>&1 | Out-String
  $avail | Out-File (Join-Path $OutDir 'available_components.txt') -Encoding utf8
  $missing = $comps.Split(';') | Where-Object { $avail -notmatch [regex]::Escape($_) }
  if ($missing) { L '--- ONTBREKENDE LABELS, niets geinstalleerd:'; $missing | ForEach-Object { L $_ }; L '=== EXIT 2'; exit 2 }
  Get-MsiSnapshot | Out-File (Join-Path $OutDir 'msi_before.txt') -Encoding utf8
  L "--- $($comps.Split(';').Count) labels gevonden; Install-Components"
  & $cli Install-Components @common --languages $Languages --components $comps *>&1 | Out-File $log -Append -Encoding utf8
  $rc = $LASTEXITCODE
  Get-MsiSnapshot | Out-File (Join-Path $OutDir 'msi_after.txt') -Encoding utf8
  L "=== EXIT $rc  $(Get-Date -Format s)"
  exit $(if ($rc -eq 0) { 0 } else { 1 })
}

# --- analyse ------------------------------------------------------------------
$msi = New-Object -ComObject WindowsInstaller.Installer
$installed = Get-MsiSnapshot
$pk = @{}; foreach ($p in $spec.SelectNodes('//SecoPackage')) { $pk[$p.Name] = $p }
$setNode = $spec.ProductVersion.Sets.Set | Where-Object { @($_.Name)[0].'#text' -eq $Set }
if (-not $setNode) { [Console]::Error.WriteLine("Set '$Set' niet gevonden"); exit 5 }
$wanted = @($setNode.Seco | ForEach-Object name) + $Include | Where-Object { $Exclude -notcontains $_ }

$excluded = @{}
function Test-Keep($name) {
  $p = $pk[$name]; if (-not $p) { $script:excluded[$name] = 'niet in spec'; return $false }
  if ($Exclude -contains $name) { $script:excluded[$name] = 'Exclude'; return $false }
  if ($p.InstallMode -eq 'UniqueSystem') { $script:excluded[$name] = 'UniqueSystem (gedeeld)'; return $false }
  if ($p.UpgradeCode) {
    $rel = @(); try { $rel = @($msi.RelatedProducts($p.UpgradeCode)) } catch {}
    if ($rel.Count) {
      if ($rel -contains $p.ProductCode) { $script:excluded[$name] = 'staat al geinstalleerd (zelfde ProductCode)'; return $false }
      $names = ($rel | ForEach-Object { $pc = $_; ($installed | Where-Object { $_ -like "$pc|*" }) -replace '^[^|]*\|','' -replace '\|',' ' }) -join ', '
      $script:excluded[$name] = "CONFLICT - zelfde UpgradeCode als geinstalleerd: $names"; return $false }
  }
  return $true
}
$sel = New-Object System.Collections.Generic.List[string]
$q = New-Object System.Collections.Queue; $wanted | ForEach-Object { $q.Enqueue($_) }
$sharedReq = @()
while ($q.Count) {
  $n = $q.Dequeue(); if ($sel.Contains($n) -or $excluded.ContainsKey($n)) { continue }
  if (-not (Test-Keep $n)) { continue }
  $sel.Add($n)
  foreach ($r in $pk[$n].SelectNodes('Requirements/Requires/Seco')) {
    $rp = $pk[$r.Name]
    if ($rp -and $rp.InstallMode -ne 'UniqueSystem') { $q.Enqueue($r.Name) }
    else { $sharedReq += "$n -> $($r.Name) min=$($r.MinVersion) max=$($r.MaxVersion)" }
  }
}
$labels = $sel | ForEach-Object { [IO.Path]::GetFileNameWithoutExtension($pk[$_].SecoFile.file) }
($labels -join ';') | Set-Content -Encoding UTF8 (Join-Path $OutDir 'components.txt')
$forced = $spec.SelectNodes('//SecoPackage') | Where-Object { $_.SelectionMode -eq 'Dependency' } |
  ForEach-Object { "$($_.Name) [$($_.InstallMode)]" }
$analysis = [ordered]@{
  product = $pid_; version = $vId; build = $vBuild; set = $Set; outDir = $OutDir
  selected = @($sel); excluded = $excluded
  sharedRequirements = @($sharedReq | Sort-Object -Unique)   # max leeg = elke nieuwere versie voldoet
  forcedDependencies = @($forced)                              # installer beslist zelf, niet uit te vinken
}
$analysis | ConvertTo-Json -Depth 4 | Set-Content -Encoding UTF8 (Join-Path $OutDir 'analysis.json')

if (-not $Install) {
  [ordered]@{ result = 'analyzed'; product = $pid_; version = $vId; build = $vBuild
              selected = $sel.Count; excluded = $excluded.Count; outDir = $OutDir } | ConvertTo-Json -Compress
  exit 0
}

# --- elevated starten ---------------------------------------------------------
$argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"",
             '-Medium', "`"$Medium`"", '-OutDir', "`"$OutDir`"", '-Languages', $Languages, '-Elevated')
try { $p = Start-Process powershell.exe -Verb RunAs -ArgumentList $argList -PassThru -Wait }
catch { [Console]::Error.WriteLine("UAC geweigerd: $_"); exit 4 }
$rc = $p.ExitCode
$diff = @()
if (Test-Path (Join-Path $OutDir 'msi_after.txt')) {
  $b = Get-Content (Join-Path $OutDir 'msi_before.txt'); $a = Get-Content (Join-Path $OutDir 'msi_after.txt')
  $diff = Compare-Object $b $a | ForEach-Object { "{0} {1}" -f $(if ($_.SideIndicator -eq '=>') { '+' } else { '-' }), $_.InputObject }
  $diff | Set-Content -Encoding UTF8 (Join-Path $OutDir 'msi_diff.txt')
}
[ordered]@{ result = @{0='installed';1='install-failed';2='labels-missing';3='installer-gui-running'}[$rc]
            exitCode = $rc; version = $vId; build = $vBuild
            msiAdded = @($diff | Where-Object { $_ -like '+*' }).Count
            msiRemoved = @($diff | Where-Object { $_ -like '-*' }).Count
            outDir = $OutDir } | ConvertTo-Json -Compress
exit $rc
