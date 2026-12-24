[CmdletBinding()]
param([ValidatePattern('^Check[A-Za-z0-9]+$')][string]$Tag='CheckQ2',[switch]$Benchmark)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$zip=Join-Path $root 'outputs\17Q2\Rayon1992_0.17_Win64.zip'
& "$PSScriptRoot\pack17q2.ps1" -Task Verify
$clean=Join-Path $PSScriptRoot "delivery17\$Tag"
if(Test-Path -LiteralPath $clean){throw 'Use a fresh destination'}
[void][System.IO.Directory]::CreateDirectory($clean)
[System.IO.Compression.ZipFile]::ExtractToDirectory($zip,$clean)
$dir=Join-Path $clean 'Rayon1992'
$exe=Join-Path $dir 'Rayon1992.exe'
$stage=Join-Path $root 'Rayon1992_17q2\Windows'
if(Test-Path -LiteralPath $stage -PathType Container){
    foreach($member in 'Engine\Binaries\Win64\UnrealGame.exe','Rayon1992\Content\Paks\Rayon1992-Windows.pak'){
        $source=Join-Path $stage $member
        $unpacked=Join-Path (Join-Path $dir 'Game') $member
        $expected=(Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash
        $actual=(Get-FileHash -LiteralPath $unpacked -Algorithm SHA256).Hash
        if($actual -ne $expected){throw "SHA256 mismatch for $member"}
        "Matched SHA256 $member $actual"
    }
}
$env:TEMP=Join-Path $PSScriptRoot 'tmp'
$env:TMP=$env:TEMP
$p=Start-Process -FilePath $exe -WorkingDirectory $dir -WindowStyle Hidden -ArgumentList '--check' -PassThru -Wait
$log=Join-Path $dir 'Game\QA\Check.log'
if($p.ExitCode -ne 0){throw "Check failed with code $($p.ExitCode)"}
$checks=Get-Content $log -Raw -Encoding utf8
if($checks -match '(?im)^(?:LogScript: Warning|Log\w+: Error:|Fatal error|Assertion failed)' -or $checks -notmatch 'LogExit: Exiting|Log file closed'){throw "Check errors in $log"}
foreach($signal in 'Hero17.Bound.Victor','NPC17.Viktor.Bound','NPC17C.Nina.Ready','17C.Fuel.Seam','17E.Neighbor.Optical','Hero17.Anim.BS_Sample17','17F.Boris.Bound','17F.Sergey.Bound','17P.Lever.Bound'){
    if(!$checks.Contains($signal)){throw "No $signal in $log"}
}
if($checks.Contains('17Q.Bundle.Bound')){'17Q.Bundle.Bound found in launcher check'}
"0.17 (17Q) validated $exe"
Select-String $log -Pattern 'BlueprintUserMessages:.*(17[CEF]?\.|Test\.)'|Select-Object -First 10 -ExpandProperty Line
if($Benchmark) {
  & "$PSScriptRoot\profile17q.ps1" -Version '17q' -Name "bench$Tag" -FromZip -Unpacked $Tag -Measure -Preset 2 -Extra '-ExecCmds="r.ScreenPercentage,r.AntiAliasingMethod,r.MotionBlurQuality,r.Streaming.PoolSize,r.SSR.Quality"'
}
