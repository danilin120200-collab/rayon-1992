[CmdletBinding()]
param([string]$Tag='CheckN',[string]$Run='nz1',[switch]$AlreadyVerified)
$ErrorActionPreference='Stop'
$np="$PSScriptRoot\blender-4.5.18-windows-x64\4.5\python\bin\python.exe"
if(!$AlreadyVerified){ & "$PSScriptRoot\verify17n.ps1" -Tag $Tag }
foreach($case in @("bench$Tag","bench$($Tag)2")){
  if(!(Test-Path -LiteralPath "$PSScriptRoot\run17_$case.log")){
    & "$PSScriptRoot\profile17.ps1" -FromZip -Unpacked $Tag -Version 17n -Name $case -Measure -Preset 2 -Extra '-ExecCmds="r.CreateShadersOnLoad,r.ScreenPercentage,r.AntiAliasingMethod,r.MotionBlurQuality,r.Streaming.PoolSize,r.SSR.Quality,r.HZBOcclusion,r.NumBufferedOcclusionQueries"'
  }
  & $np -B -X utf8 "$PSScriptRoot\measure17.py" $case
  if($LASTEXITCODE){throw "Missing timing from $case"}
}
& "$PSScriptRoot\horn17n.ps1" -Tag $Tag -Name ($Run+"AudioCockpit")
& "$PSScriptRoot\qa17n.ps1" -FromZip -Folder $Tag -Tag $Run -Modes Duel,Board,Pump14,Wash134,Apple17C,Parkour132,Stride133,Balcony134,Balcony133
