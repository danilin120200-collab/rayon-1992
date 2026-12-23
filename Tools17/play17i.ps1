param([string]$Version="17i",[string]$Prefix="i1",[string]$MeasureAfter="Trees16",[string[]]$Modes=@("Works14","Gym132","ForgeF","ClubF","Trees16","Street","Climb135","City15","Balcony134","Grass16","Leaf16","Wind16","Shop","Apple17C","Cockpit","Wash134","Pump14","Look16"))
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$period=@{'Demo'=40;'Traffic'=25;'Crush'=24;'Fleet15'=14;'Pilot14'=19;'Train'=32;'Plant134'=60;'Places'=23;'Stair16'=12;'Route'=30;'Drive'=30;'Motion'=20;'Duel'=20;'Workout'=18;'Home'=18;'Fleet'=15;'Bench'=42;'ForgeF'=11;'ClubF'=11;'Trees16'=16;'Street'=16;'Grass16'=16;'Leaf16'=16;'Wind16'=16;'Balcony134'=16;'Wash134'=25;'Pump14'=15;'Cockpit'=18;'Apple17C'=9;'Climb135'=18;'Stride133'=16;'Works14'=16;'Board'=27;'Gym132'=25;'City15'=10;'Look16'=10;'Shop'=6;'Move134'=44;'Proof17'=14;'Parkour132'=20;'Fitting'=19}
foreach($mode in $Modes){
    if(!$period.ContainsKey($mode)){ throw "Unknown route $mode" }
    $name=$Prefix+$mode
    $case="$PSScriptRoot\run17_$name"
    $extra=if($mode -in 'Cockpit','Wash134','Pump14','Apple17C','Climb135','Stride133','Parkour132','Fitting','Move134'){'-RayonTrace17C'}else{''}
    if($mode -eq 'Climb135'){ $extra+=' -RayonContactFilm' }
    if(!(Test-Path -LiteralPath "$case.log")){
       Get-Date -Format o
       & "$PSScriptRoot\profile17.ps1" -Name $name -Version $Version -Mode $mode -Seconds $period[$mode] -fps 30 -Width 1280 -Height 720 -Preset 3 -Extra $extra
    }
    $content=Get-Content -LiteralPath "$case.log" -Raw
    $errors=Select-String -LiteralPath "$case.log" -Pattern 'LogScript: Warning|^Log[^:]+: Error:|Fatal error:|Failed to compile Material|Failed to load /Game/|Can.t find file for asset|Assertion failed'
    if($errors){$errors|Select-Object -First 4 -ExpandProperty Line;throw "Script or load error at $mode"}
    $actors=[regex]::Matches($content,'17F\.\w+\.Bound').Count
    $equipment=[regex]::Matches($content,'17F\.Kit17F_\w+\.Equipped').Count
    if($actors -ne 12 -or $equipment -ne 24){throw "Bindings failed $actors $equipment in $mode"}
    foreach($flag in 'Hero17.Bound.Victor','NPC17.Viktor.Bound','NPC17C.Nina.Ready','17C.Fuel.Seam','17E.Neighbor.Optical'){
        if(!$content.Contains($flag)){throw "No binding $flag in $mode"}
    }
    $shots=(Get-ChildItem -LiteralPath "$case\Saved\Screenshots\Windows" -Filter '*.png' -ErrorAction SilentlyContinue).Count
    $anims=[regex]::Matches($content,'Hero17\.Anim\.([A-Za-z0-9_]+)')|ForEach-Object {$_.Groups[1].value}|Sort-Object -Unique
    if($mode -eq $MeasureAfter -and $Prefix -eq 'i1' -and !(Test-Path -LiteralPath "$PSScriptRoot\run17_benchCheckI.log")){
         & "$PSScriptRoot\benchmark17i.ps1" -Tag CheckI -Version $Version
         & "$PSScriptRoot\benchmark17i.ps1" -Tag PrewarmI -Version $Version -Prewarm
    }
    "17I $mode $shots screenshots $actors new characters and $equipment attachments. $($anims -join ' ')"
}
