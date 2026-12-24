param([string]$Source,[string]$Title,[int]$Rate=30,[int]$Width=1280,[int]$Height=720,[int]$Skip=0,[int]$End=0)
$ErrorActionPreference='Stop'
$blender=Join-Path $PSScriptRoot 'blender-4.5.18-windows-x64\blender.exe'
$run=Start-Process -FilePath $blender -WorkingDirectory $PSScriptRoot -ArgumentList "--background --factory-startup --disable-autoexec --python-exit-code 1 --python cut17p.py -- $Source $Title $Rate $Width $Height $Skip $End" -WindowStyle Hidden -PassThru -Wait -RedirectStandardOutput "$PSScriptRoot\cut_$Title.out" -RedirectStandardError "$PSScriptRoot\cut_$Title.err"
if($run.ExitCode -ne 0){Get-Content "$PSScriptRoot\cut_$Title.err" -Tail 10; Get-Content "$PSScriptRoot\cut_$Title.out" -Tail 9;throw "Video 17P2 $Title"}
Get-Content "$PSScriptRoot\cut_$Title.out"|Select-String 'VIDEO17P2'| Select-Object -Last 1 -ExpandProperty Line
