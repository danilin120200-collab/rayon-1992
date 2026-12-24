param([string]$Map="",[string]$Version="17",[string]$Name="base",[string]$Mode="Bench",[int]$Preset=2,[string]$Extra="",$Seconds=0,[int]$Width=1920,[int]$Height=1080,[int]$fps=30,[switch]$Measure,[switch]$FromZip,[ValidatePattern('^Check[A-Za-z0-9]+$')][string]$Unpacked='CheckA')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$dir="$root\Rayon1992_$Version\Windows"
$binary="$dir\Rayon1992.exe"
$ueProject=''
if($FromZip){
 $dir="$PSScriptRoot\delivery17\$Unpacked\Rayon1992\Game\Engine\Binaries\Win64"
 $binary="$dir\UnrealGame.exe"
 $ueProject='"../../../Rayon1992/Rayon1992.uproject" '
 if(!(Test-Path -LiteralPath $binary)){throw 'Missing unpacked runtime'}
}
$case="$PSScriptRoot\run17_$Name"
if (Test-Path "$case.log"){throw 'Pick a fresh profile'}
$timing=if($Seconds -gt 0){"-benchmark -fps=$fps -seconds=$Seconds"}else{""}
if($Measure -and $timing){throw 'No fixed performance tests'}
$env:TEMP="$PSScriptRoot\tmp";$env:TMP=$env:TEMP
$params="$Map -Rayon$Mode -RayonPreset$Preset -nosplash -nop4 -NoScreenMessages -NoSteam -NoCrashDialog -NoCrashReportClient -unattended -abslog=$case.log -UserDir=$case -dx11 -RenderOffscreen -windowed -ResX=$Width -ResY=$Height -csvGpuStats $timing $Extra"
if(!$Measure -and $Mode -notin "Cockpit","Vector17P","Depot17Q","Fleet17Q"){$params+=" -NoSound"};if($Measure){
 $proc=Start-Process -FilePath "$env:windir\system32\nvidia-smi.exe" -WindowStyle Hidden -ArgumentList '--query-gpu=timestamp,memory.used,utilization.gpu,clocks.gr --format=csv,noheader,nounits -lms 250' -RedirectStandardOutput "$case.smi" -PassThru
}
try{
 $r=Start-Process -FilePath $binary -WorkingDirectory $dir -WindowStyle Hidden -ArgumentList ($ueProject+$params) -PassThru -RedirectStandardOutput "$case.stdout" -RedirectStandardError "$case.err"
 if(!$r.WaitForExit(360000)){throw 'Runtime timeout'}
 if($r.ExitCode){Get-Content "$case.log" -Tail 6;throw "exit $($r.ExitCode)"}
}finally{if($Measure -and !$proc.HasExited){$proc.Kill()}}
Select-String -Path "$case.log" -Pattern 'LogCsvProfiler: Display: Capture Ended|LogBlueprintUserMessages:.*(Test\.Complete|Video\.Preset|16\.)|^Log[^:]+: Error:|LogScript: Warning'|Select-Object -Last 8 -ExpandProperty Line
Get-Date -Format HH:mm:ss
