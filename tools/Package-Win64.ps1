[CmdletBinding()]
param(
    [string]$EngineRoot = 'C:\Program Files\Epic Games\UE_4.27',
    [Parameter(Mandatory)][string]$OutputRoot,
    [ValidateSet('Development', 'Shipping')][string]$Configuration = 'Development',
    [switch]$VerifyContentOnly
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Project = Join-Path $Root 'Rayon1992\Rayon1992.uproject'
$Map = '/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox'
$MapFile = Join-Path $Root 'Rayon1992\Content\Rayon1992\Maps\L_ApartmentCourtyard_Graybox.umap'
$Settings = Join-Path $Root 'Rayon1992\Config\DefaultEngine.ini'
$Uat = Join-Path $EngineRoot 'Engine\Build\BatchFiles\RunUAT.bat'

foreach ($Required in @($Project, $MapFile, $Settings, $Uat)) {
    if (-not (Test-Path -LiteralPath $Required -PathType Leaf)) { throw "Missing $Required" }
}
if (-not (Select-String -LiteralPath $Settings -SimpleMatch "GameDefaultMap=$Map" -Quiet)) {
    throw 'The packaged game must start at the expected playable map.'
}
$MapHeader = [System.IO.File]::ReadAllBytes($MapFile)
if ($MapHeader.Length -lt 4 -or [BitConverter]::ToUInt32($MapHeader, 0) -ne [uint32]2653586369) {
    throw 'The map is not a hydrated UE4 package. Run git lfs checkout.'
}
$Revision = (& git -C $Root rev-parse --short=12 HEAD)
if ($LASTEXITCODE -ne 0) { throw 'Cannot determine the Git revision.' }
$Dirty = & git -C $Root status --porcelain --untracked-files=normal
if ($LASTEXITCODE -ne 0 -or $Dirty) { throw 'Package a committed, clean checkout.' }
& git -C $Root lfs fsck
if ($LASTEXITCODE -ne 0) { throw 'Git LFS content verification failed.' }
if ($VerifyContentOnly) { Write-Output "Verified cooking inputs at revision $Revision"; exit 0 }

$OutputRoot = [System.IO.Path]::GetFullPath($OutputRoot)
$SourceRoot = [System.IO.Path]::GetFullPath($Root).TrimEnd('\') + '\'
$Destination = Join-Path $OutputRoot "Rayon1992-Win64-$Configuration-$Revision"
if ($Destination.StartsWith($SourceRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw 'Write the distributable outside the source checkout.'
}
if (Test-Path -LiteralPath $Destination) { throw "Refusing to overwrite $Destination" }
New-Item -ItemType Directory -Path $Destination -Force | Out-Null
$Args = @(
    'BuildCookRun', '-installed', '-nop4', '-unattended', '-utf8output',
    "-project=$Project", '-targetplatform=Win64', "-clientconfig=$Configuration",
    '-nocompile', '-nocompileeditor', '-skipbuild', '-cook', "-map=$Map",
    '-stage', '-pak', '-archive', "-archivedirectory=$Destination",
    '-prereqs', '-nodebuginfo'
)
# UE4 installed Launcher engines ship the precompiled Win64 game target used by this Blueprint-only project.
& $Uat @Args
if ($LASTEXITCODE -ne 0) { throw "UAT exited $LASTEXITCODE. See the UE4 AutomationTool log." }
$WindowsBuild = Get-ChildItem -LiteralPath $Destination -Directory | Where-Object Name -eq 'WindowsNoEditor' | Select-Object -First 1
if (-not $WindowsBuild) { throw 'No WindowsNoEditor directory was archived.' }
$Launcher = Join-Path $WindowsBuild.FullName 'Rayon1992.exe'
if (-not (Test-Path -LiteralPath $Launcher -PathType Leaf) -or
    -not (Get-ChildItem -LiteralPath $WindowsBuild.FullName -Recurse -File -Filter '*.pak' | Select-Object -First 1)) {
    throw 'Expected game launcher and cooked .pak were not found.'
}
[ordered]@{
    project = 'Rayon1992'
    engine = '4.27.2'
    configuration = $Configuration
    revision = $Revision
    map = $Map
    launcher = 'WindowsNoEditor/Rayon1992.exe'
    stage = 'standalone-local-build-not-published'
} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $Destination 'build-info.json') -Encoding ascii
Write-Output "Standalone launcher: $Launcher"
