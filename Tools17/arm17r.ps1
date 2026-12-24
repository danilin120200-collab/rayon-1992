param([string]$Task='edit',[string]$Name='17r',[string]$Mode='Workout',[int]$Width=1920,[int]$Height=1080,[int]$Length=45,[int]$FPS=30,[switch]$Iterative)
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.Encoding]::UTF8
$loc=(Split-Path $PSScriptRoot -Parent)
Set-Location $loc
$w=$PSScriptRoot
if($Task -eq 'cook' -and $Name -eq '17r'){
 & "$w\arm17r.ps1" -Task edit -Name rigid17r
 if (!(Select-String -Path "$w\editrigid17r.log" -SimpleMatch 'RIGID17R verified' -Quiet)){throw 'Missing map collision check'}
}
if ($Task -eq 'edit') {
    try { $editorLock=[System.IO.File]::Open("$w\stage17.lock",'OpenOrCreate','ReadWrite','None') }
    catch [System.IO.IOException] { Write-Output 'Editor already open'; return }
}
$pr="$loc\lab17\Rayon1992"
$ue="$w\Engine"
$prj="$pr\Rayon1992.uproject"
$dest="$loc\Rayon1992_$Name"
$log="$w\$Task$Name.log"
${env:UE-LocalDataCachePath}="$loc\Rayon1992\DerivedDataCache"
${env:UE-SharedDataCachePath}='None'
${env:UE-CloudDataCachePath}='None'
$env:UE_SDKS_ROOT=''
$env:UE_DISABLE_AUTOSDK='1'
$env:TEMP="$w\tmp"
$env:TMP=$env:TEMP
$env:DOTNET_CLI_HOME="$w\dotnet"
$env:DOTNET_NOLOGO='1'
$env:DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1'
function Run-Quiet([string]$Exe,[string]$Dir,[string]$Params,[string]$Out) {
 $result=Start-Process -FilePath $Exe -WorkingDirectory $Dir -WindowStyle Hidden -ArgumentList $Params -PassThru -RedirectStandardOutput "$Out.stdout" -RedirectStandardError "$Out.err"
 while (!$result.WaitForExit(20000)){ $result.Refresh(); ('{0:o} {1} {2} {3}' -f [datetime]::Now,$result.Id,$result.WorkingSet64,$result.TotalProcessorTime.TotalSeconds) | Add-Content -LiteralPath "$Out.usage" }; if ($result.ExitCode -ne 0) {Get-Content "$Out.stdout" -Tail 10; Get-Content "$Out.err" -Tail 7; throw "Exit $($result.ExitCode)"}
}
$maps=if($Name -eq '16qa'){'/Game/Street/Block+/Game/Street/RefStand'}else{'/Game/Street/Block'}
if ($Task -in 'edit','cook') {
 $params=if($Task -eq 'edit'){"-run=pythonscript -script=$w\polish17r.py -userdir=$pr\Saved\Studio17 -NoShaderCompile -DDC=(Local) -NoAssetRegistryCache"}else{"-userdir=$pr\Saved\Bakery -DDC=(Local,InstalledEnginePak) -DisablePlugins=MetaHumanCharacter,ChaosVehiclesPlugin -run=cook -targetplatform=Windows -Map=$maps -NoZenStore -NoLoadingScreen -NoShaderWorkerDebug -NoAsyncLoadingThread -NoScreenMessages -CookCultures=en+ru -SkipCookingEditorContent"}
 $params="$prj $params -unattended -NoSound -nosplash -nop4 -NoLiveCoding -NullRHI -LocalDataCachePath=$loc\Rayon1992\DerivedDataCache -NoCrashDialog -NoCrashReportClient -NoLogTimes -abslog=$log -stdout -fullstdoutlogoutput -NoAutoSDK -NoZenAutoLaunch -NoUba -NoSteam -NoHangDetection -NoTimeout -NoPythonPipInstall"
 if($Task -eq 'edit' -and $Name -in @('detail17r','rigid17r','shade17r')){$params=$params.Replace('polish17r.py',"$Name.py")}
 if($Task -eq 'cook' -and $Iterative){$params+=" -legacyiterative -ini:Editor:[CookSettings]:LegacyIterativeIgnoreIni=True"}
 try {Run-Quiet "$ue\Binaries\Win64\UnrealEditor-Cmd.exe" "$ue\Binaries\Win64" $params "$w\$Task$Name"}
 finally {if ($Task -eq 'edit') {$editorLock.Dispose()}}
 Get-Content $log -Tail 6
 if ($Task -ne 'cook' -or $Name -eq '16qa') {return}
}
if ($Task -in 'cook','stage') {


 $env:uebp_LOCAL_ROOT=$w
 $env:uebp_EngineSavedFolder="$w\uatsave${Name}137"
 $env:uebp_LogFolder="$w\uatlogs${Name}"
 $env:uebp_FinalLogFolder="$w\uatlogs${Name}"
 $env:uebp_UATChildInstance=0
 $env:DOTNET_ROOT="D:\Epic Games\UE_5.9\Engine\Binaries\ThirdParty\DotNet\10.0\win-x64"
 $env:PATH="$env:DOTNET_ROOT;$env:PATH"
 $argsUAT="$ue\Binaries\DotNET\AutomationTool\AutomationTool.dll -NoCompile -NoCompileUAT BuildCookRun -project=$prj -skipbuild -skipcook -stage -pak -compressed -package -skipbuildeditor -nocompileeditor -platform=Win64 -clientconfig=Development -noP4 -nodebuginfo -nocrashreporter -NoSign -NoXGE -stagingdirectory=$dest -installed -nop4 -NoAutoSDK -utf8output -unattended"
 Run-Quiet "$env:DOTNET_ROOT\dotnet.exe" $w $argsUAT "$w\uat$Name"
 Get-Content "$w\uat$Name.stdout" -Tail 4
 foreach($file in 'Start.cmd','Windowed.cmd','Demo.cmd','CREDITS.md','START_RU.txt'){
   $f=if(Test-Path "$pr\$file"){"$pr\$file"}else{"$loc\Rayon1992_13\Windows\$file"}
   Copy-Item -LiteralPath $f -Destination "$dest\Windows\$file"
 }
}
if ($Task -eq 'test') {
 foreach($m in $Mode.Split(',')){
   $case="$w\$m$Name"
   $extra=if ($m -eq 'Saves14'){'-RayonNew'}elseif ($m -eq 'Restore15'){
    $saveDir="$case\Saved\SaveGames"
    [void][IO.Directory]::CreateDirectory($saveDir)
    Copy-Item -LiteralPath "$w\Saves1415\Saved\SaveGames\RayonSlot1.sav" -Destination $saveDir -ErrorAction Stop
    '-RayonContinue -RayonSlot1'
   }else{''}
   $params="-Rayon$m -RayonPreset3 $extra -NoSound -benchmark -fps=$FPS -seconds=$Length -nosplash -nop4 -NoScreenMessages -NoSteam -NoCrashDialog -NoCrashReportClient -unattended -NoLogTimes -abslog=$case.log -UserDir=$case -dx11 -RenderOffscreen -windowed -ResX=$Width -ResY=$Height"
   Run-Quiet "$dest\Windows\Rayon1992.exe" "$dest\Windows" $params $case
   Select-String -Path "$case.log" -Pattern 'LogScript: Warning|: Error: |Test\.' | Where-Object { $_.Line -notmatch 'MachineId' } | Select-Object -Last 6 -ExpandProperty Line
   "Shots "+(Get-ChildItem -LiteralPath $case -Filter '*.png' -Recurse).Count
 }
}
