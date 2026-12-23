param([string]$Version="17h",[string]$Name="InsightsH3")
$ErrorActionPreference='Stop'
$loc=Split-Path $PSScriptRoot -Parent
$dir="$loc\Rayon1992_$Version\Windows"
$case="$PSScriptRoot\run17_$Name"
$bin="$PSScriptRoot\Engine\Binaries\Win64"
# This Trace writer expects a plain ASCII path even when user names use Cyrillic.
$plain=(New-Object -ComObject Scripting.FileSystemObject).GetFolder($PSScriptRoot).ShortPath
if ($plain -match '[^\x21-\x7e]'){throw 'Trace needs a local ASCII path'}
$tr=Join-Path $plain "run17_$Name"

$env:TEMP="$PSScriptRoot\tmp";$env:TMP=$env:TEMP
if(!(Test-Path -LiteralPath "$tr.utrace")){
 $params="-RayonBench -RayonPreset2 -NoSound -nosplash -nop4 -NoScreenMessages -NoSteam -NoCrashDialog -NoCrashReportClient -unattended -NoLogTimes -abslog=$case.log -UserDir=$case -dx11 -RenderOffscreen -windowed -ResX=1920 -ResY=1080 -NoTraceServer -trace=cpu,frame,gpu,bookmark -tracefile=$tr.utrace"
 $r=Start-Process -FilePath "$dir\Rayon1992.exe" -WorkingDirectory $dir -WindowStyle Hidden -ArgumentList $params -Wait -PassThru -RedirectStandardOutput "$case.stdout" -RedirectStandardError "$case.err"
 if($r.ExitCode){throw 'game'}
}
$record=Get-Content "$case.log" -Raw
if(!$record.Contains('Test.Complete') -or !$record.Contains('LogExit: Exiting') -or $record -match '(?im)^Log\w+: Error:'){throw 'Trace test failed'}
Get-Item "$tr.utrace"|Select-Object Length
$cmd="-OpenTraceFile=$tr.utrace -AutoQuit -NoUI -ExecOnAnalysisCompleteCmd=""TimingInsights.ExportTimerStatistics $tr.csv"" -NoTraceServer -UserDir=$case -NoSplash -Unattended -NoCrashDialog -NoCrashReportClient -NullRHI -abslog=$case.insights.log -stdout -fullstdoutlogoutput"
$r=Start-Process -FilePath "$bin\UnrealInsights.exe" -WorkingDirectory $bin -WindowStyle Hidden -ArgumentList $cmd -Wait -PassThru -RedirectStandardOutput "$case.insights.stdout" -RedirectStandardError "$case.insights.err"
if($r.ExitCode){Get-Content "$case.insights.stdout" -Tail 10;throw "Insights exit $($r.ExitCode)"}
Get-Content "$tr.csv" -First 2
