[CmdletBinding()]
param([string]$Tag='CheckR2',[string]$Prefix='r2')
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
Set-Location $root
foreach($route in 'Pace','Meter17Q','PaceRepeat'){
    $cmd=if ($route -eq 'Meter17Q'){'Meter17Q'}else{'Pace'}
    $csv=if ($route -eq 'Meter17Q'){''}else{'csvprofile frames=340,'}
    if (!(Test-Path "$PSScriptRoot/run17_$Prefix$route.log")) {
        if (Get-Process -Name UnrealGame -ErrorAction SilentlyContinue) {
            throw 'Another copy of UnrealGame is running. Run the timing tests sequentially.'
        }
        & "$PSScriptRoot/profile17q.ps1" -Measure -Mode $cmd -FromZip -Unpacked $Tag -Name "$Prefix$route" -Width 2560 -Height 1080 -Preset 3 -Extra ('-RayonClear17Q -ExecCmds="'+$csv+'r.Streaming.FullyLoadUsedTextures,r.Streaming.PoolSize,r.CreateShadersOnLoad,r.Streaming.Boost,r.Streaming.MaxNumTexturesToStreamPerFrame"')
    }
}
$python="$PSScriptRoot/Engine/Binaries/ThirdParty/Python3/3.13/Win64/python.exe"
& $python -B -X utf8 "$PSScriptRoot/metrics17r.py" "${Prefix}Pace" "${Prefix}Meter17Q" "${Prefix}PaceRepeat"
if ($LASTEXITCODE) {throw 'Inspect performance data'}
& "$PSScriptRoot/profile17q.ps1" -FromZip -Unpacked $Tag -Mode Cockpit -Name "${Prefix}HornBusy" -Width 1280 -Height 720 -Preset 3 -Extra '-RayonGears17P -RayonHorn17N -AllowAudio -AudioMixer'
# Radio135 uses an external camera. Queue the short horn press before its first
# turn of the dial. -Measure keeps the audio mixer enabled here.
& "$PSScriptRoot/profile17q.ps1" -Measure -FromZip -Unpacked $Tag -Mode Radio135 -Name "${Prefix}RadioAudio" -Width 1280 -Height 720 -Preset 3 -Extra '-RayonHorn17N -AllowAudio -AudioMixer -ExecCmds="set BP_YardDriver17_C ToneTest17N 2.02"'
