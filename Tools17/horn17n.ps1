[CmdletBinding()]
param([string]$Tag='CheckN',[string]$Name='aud2Cockpit')
$ErrorActionPreference='Stop'
& "$PSScriptRoot\profile17n.ps1" -FromZip -Unpacked $Tag -Version 17n -Name $Name -Mode Cockpit -Width 1280 -Height 720 -Preset 3 -Extra '-AllowAudio -AudioMixer -RayonHorn17N -LogCmds="LogAudio Verbose"'
$log=Get-Content "$PSScriptRoot\run17_$Name.log" -Raw
if($log.Contains("all audio being disabled") -or $log -notmatch 'Test.Rim' -or ([regex]::Matches($log,'17N.Horn.On')).Count -ne 2 -or ([regex]::Matches($log,'17N.Horn.Release')).Count -ne 2){ throw 'No verified audio playback' }
"Win64 audio OK: a sustained note and a tap, two starts plus two releases."
