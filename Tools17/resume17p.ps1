[CmdletBinding()]
param([switch]$AfterEdit,[switch]$Benchmark)
$ErrorActionPreference='Stop'
$py=Join-Path $PSScriptRoot 'Engine\Binaries\ThirdParty\Python3\3.13\Win64\python.exe'
if ($AfterEdit) {
 $report=Get-Content "$PSScriptRoot\polish17p.log" -Raw
 if($report -notmatch 'Graph verified' -or $report -notmatch 'PASS apply'){throw 'Map edit has not finished'}
 & "$PSScriptRoot\arm17p2.ps1" -Task cook -Name 17p2 -Iterative
 & "$PSScriptRoot\play17p.ps1" -Pack -Modes Vector17P,WalkP,Shift,Road17P,Move134,Wash134,Props14,Apple17C,Given *> "$PSScriptRoot\route17p2.log"
 Get-Content "$PSScriptRoot\route17p2.log" -Tail 4
}
if ($Benchmark) {
 foreach($key in 'benchCheckP2a','benchCheckP2b') {
   & "$PSScriptRoot\profile17.ps1" -Version '17p2' -Name $key -FromZip -Unpacked CheckP2 -Measure -Preset 2 -Extra '-ExecCmds="r.ScreenPercentage,r.AntiAliasingMethod,r.MotionBlurQuality,r.Streaming.PoolSize,r.SSR.Quality"'
   & $py -B "$PSScriptRoot\measure17.py" $key
   if($LASTEXITCODE){throw "No valid measurement for $key"}
 }
}
