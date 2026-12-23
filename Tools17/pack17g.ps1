[CmdletBinding()]
param(
    [ValidateSet('Pack','Inspect','Verify','SourceCheck')]
    [string] $Task = 'Pack'
)
$ErrorActionPreference = 'Stop'
$script = Join-Path $PSScriptRoot 'portable17\previewG.py'
$python = @(
    (Join-Path $PSScriptRoot 'Engine\Binaries\ThirdParty\Python3\3.13\Win64\python.exe'),
    'D:\Epic Games\UE_5.9\Engine\Binaries\ThirdParty\Python3\3.13\Win64\python.exe'
) | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
if (-not $python) { throw 'Unreal Engine 5.9 Python runtime is missing.' }
& $python -I -B -X utf8 $script $Task.ToLowerInvariant()
if ($LASTEXITCODE -ne 0) { throw "0.17 Preview 3b $Task failed with code $LASTEXITCODE" }
