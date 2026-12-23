[CmdletBinding()]
param([string]$Tag='CheckG')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$folder=Join-Path $PSScriptRoot "delivery17\$Tag"
if(!(Test-Path -LiteralPath "$folder\Rayon1992\Game\QA\Check.log")){throw 'First check the extracted ZIP'}
$python=Join-Path $PSScriptRoot 'blender-4.5.18-windows-x64\4.5\python\bin\python.exe'
foreach($run in "bench$Tag","bench$($Tag)2"){
 if(Test-Path -LiteralPath "$PSScriptRoot\run17_$run.log"){throw 'Do not mix profiler logs'}
 & "$PSScriptRoot\profile17.ps1" -Version '17g' -Name $run -FromZip -Unpacked $Tag -Measure -Preset 2 -Extra '-ExecCmds="r.ScreenPercentage,r.AntiAliasingMethod,r.MotionBlurQuality,r.Streaming.PoolSize,r.SSR.Quality"'
 $trace=Get-Content -LiteralPath "$PSScriptRoot\run17_$run.log" -Raw
 if($trace -notmatch '-RayonPreset2\b' -or $trace -notmatch 'LogExit: Exiting' -or $trace -match '(?im)^(?:LogScript: Warning|Log\w+: Error:|Fatal error|Assertion failed)' -or [regex]::Matches($trace,'17F\.\w+\.Bound').Count -ne 12){throw 'Review benchmark trace'}
 & $python -B -X utf8 "$PSScriptRoot\measure17.py" $run
 if($LASTEXITCODE){throw 'Statistics extraction failed'}
}
