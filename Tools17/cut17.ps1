param([string]$Source,[string]$Title,[int]$Rate=30,[int]$Width=1280,[int]$Height=720,[int]$Skip=0,[int]$End=0)
$ErrorActionPreference='Stop'
$blender=Join-Path $PSScriptRoot 'blender-4.5.18-windows-x64\blender.exe'
$run=Start-Process -FilePath $blender -WorkingDirectory $PSScriptRoot -ArgumentList "--background --factory-startup --disable-autoexec --python-exit-code 1 --python cut17.py -- $Source $Title $Rate $Width $Height $Skip $End" -WindowStyle Hidden -PassThru -Wait -RedirectStandardOutput "$PSScriptRoot\cut17_$Title.out" -RedirectStandardError "$PSScriptRoot\cut17_$Title.err"
if($run.ExitCode -ne 0){Get-Content "$PSScriptRoot\cut17_$Title.err" -Tail 10; Get-Content "$PSScriptRoot\cut17_$Title.out" -Tail 9;throw "Video $Title"}
Get-Content "$PSScriptRoot\cut17_$Title.out"|Select-String 'VIDEO17'| Select-Object -Last 1 -ExpandProperty Line
