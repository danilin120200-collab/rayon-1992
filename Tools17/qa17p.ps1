param([string]$Version="17p",[string]$Tag="p1",[string[]]$Modes=@("Duel","Cockpit","Repair","Pilot14","Ropes","Locker133","Workout","Gym132","Board","Wash134","Pump14","Move134","Apple17C","Parkour132"),[switch]$FromZip,[string]$Folder="CheckP")
$ErrorActionPreference='Stop'
$period=@{'Duel'=30;'Cockpit'=24;'Repair'=26;'Pilot14'=22;'Ropes'=32;'Locker133'=20;'Workout'=24;'Gym132'=30;'Board'=28;'Wash134'=26;'Pump14'=17;'Move134'=44;'Apple17C'=12;'Parkour132'=20;'Train'=35;'Fleet15'=22;'Climb135'=24;'Shop'=10;'Home'=26;'Street'=20;'Balcony134'=24;'Balcony133'=24;'Air15'=24;'Stride133'=32;'Record'=30;'Spar'=22;'Vector17P'=19;'Pace'=22;'ForgeF'=34;'WalkP'=27;'CarP'=21;'StreetP'=25;'Props14'=28;'Plant14'=40;'Plant134'=26;'Works14'=35;'City15'=28;'Trees16'=17;'Look16'=15;'Shift'=22;'Deck'=22;'Gate'=22;'Given'=7;'Road17P'=23;'Dent133'=30}
foreach($mode in $Modes) {
  if(!$period.ContainsKey($mode)){ throw "Unknown route $mode" }
  $name=$Tag+$mode
  $case="$PSScriptRoot\run17_$name"
  $params=if($mode -eq 'Cockpit'){'-RayonTrace17C -RayonHorn17N -RayonCabSweep17N'}elseif($mode -in 'Wash134','Pump14','Move134','Apple17C','Parkour132','Climb135','Balcony134','Balcony133','Air15','Stride133'){'-RayonTrace17C'}else{''}
  if($mode -eq 'Vector17P'){$params='-AllowAudio -AudioMixer -LogCmds="LogAudio Verbose"'}
  $scenario=$mode
  $sec=if($mode -eq 'Vector17P'){0}else{$period[$mode]}
  if ($mode -in 'Shift','Gate','Deck') {
    $id=@{Shift='Gears';Gate='Gate';Deck='Deck'}[$mode]
    $scenario='Cockpit'
    $params="-Rayon${id}17P -RayonTrace17C"
  }
  if($mode -eq 'Given'){
    if(!(Test-Path -LiteralPath "$case\Saved\SaveGames\RayonSlot1.sav")){throw 'Use given17p.py to create a disposable test slot first'}
    $scenario='Continue'
    $params='-RayonSlot1 -ExecCmds="Shot"'
  }
  if(!(Test-Path -LiteralPath "$case.log")){
    Write-Output ("Start "+$mode+" "+(Get-Date -Format 'HH:mm:ss'))
    & "$PSScriptRoot\profile17p.ps1" -Version $Version -Name $name -Mode $scenario -Seconds $sec -Width 1280 -Height 720 -Preset 3 -Extra $params -FromZip:$FromZip -Unpacked $Folder
  }
  $log=Get-Content "$case.log" -Raw
  $issues=Select-String -Path "$case.log" -Pattern 'LogScript: Warning|^Log[^:]+: Error:|Fatal error:|Failed to compile Material|Failed to load /Game/|Can.t find file for asset|Assertion failed'
  if($issues){$issues|Select-Object -First 4 -ExpandProperty Line;throw "Script or load error at $mode"}
  if($log -notmatch 'LogExit: Exiting' -or $log -notmatch '17N.Glove17N_L.Bound' -or $log -notmatch '17N.Glove17N_R.Bound'){throw "Check bindings/exit in $case"}
  $shots=(Get-ChildItem "$case\Saved\Screenshots\Windows" -Filter '*.png' -ErrorAction SilentlyContinue).Count
  $markers=[regex]::Matches($log,'(?:Hero17\.Anim\.|17[NP]\.)([A-Za-z0-9._]+)')|ForEach-Object {$_.Groups[1].value}|Sort-Object -Unique
  "$mode $shots shots. $($markers -join ' ')"
}
