$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
if(!(Test-Path work/polish17q2.log)){
  & "$PSScriptRoot\arm17q2.ps1" -Task edit -Name 17q2 *> "$PSScriptRoot\studio17q2.txt"
}
if(!(Select-String 'PASS driver' work/polish17q2.log -Quiet)){throw 'check studio log'}
& "$PSScriptRoot\run17q2.ps1" *> "$PSScriptRoot\run17q2-status.txt"
foreach ($s in "Apple17C","Air15","Parkour132","Vector17P"){
  $n=@{Apple17C=12;Air15=24;Parkour132=20;Vector17P=0}[$s]
  $ext=if($s -eq 'Vector17P'){'-AllowAudio -AudioMixer'}else{'-RayonTrace17C'}
  & "$PSScriptRoot\profile17q.ps1" -FromZip -Unpacked CheckQ2 -Width 1280 -Height 720 -Seconds $n -Mode $s -Preset 3 -Name "q2$s" -Extra $ext *>> "$PSScriptRoot\run17q2-status.txt"
}
