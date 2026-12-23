param([string]$Version="17e",[string]$Prefix="e1",[string[]]$Modes=@("Cockpit","Wash134","Pump14","Apple17C","Stride133","Climb135","Look16","Works14","Gym132","City15","Shop","Move134","Board"))
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$period=@{'Wash134'=25;'Pump14'=15;'Cockpit'=18;'Apple17C'=9;'Climb135'=18;'Stride133'=16;'Works14'=16;'Board'=27;'Gym132'=25;'City15'=10;'Look16'=10;'Shop'=6;'Move134'=44;'Proof17'=14;'Parkour132'=20;'Fitting'=19}
foreach($mode in $Modes){
    if(!$period.ContainsKey($mode)){ throw "Unknown route $mode" }
    $name=$Prefix+$mode
    $case="$PSScriptRoot\run17_$name"
    $extra=if($mode -in 'Cockpit','Wash134','Pump14','Apple17C','Climb135','Stride133','Parkour132','Fitting','Move134'){'-RayonTrace17C'}else{''}
    if($mode -in 'Apple17C','Cockpit','Wash134','Pump14','Climb135'){ $extra+=' -RayonContactFilm' }
    if(!(Test-Path -LiteralPath "$case.log")){
       Get-Date -Format o
       & "$PSScriptRoot\profile17.ps1" -Name $name -Version $Version -Mode $mode -Seconds $period[$mode] -fps 30 -Width 1280 -Height 720 -Preset 3 -Extra $extra
    }
    $content=Get-Content -LiteralPath "$case.log" -Raw
    $errors=Select-String -LiteralPath "$case.log" -Pattern 'LogScript: Warning|^Log[^:]+: Error:|Fatal error:|Failed to compile Material|Failed to load /Game/|Can.t find file for asset|Assertion failed'
    if($errors){$errors|Select-Object -First 4 -ExpandProperty Line;throw "Script or load error at $mode"}
    foreach($flag in 'Hero17.Bound.Victor','NPC17.Viktor.Bound','NPC17C.Nina.Ready','17C.Fuel.Seam','17E.Neighbor.Optical'){
        if(!$content.Contains($flag)){throw "No binding $flag in $mode"}
    }
    $shots=(Get-ChildItem -LiteralPath "$case\Saved\Screenshots\Windows" -Filter '*.png' -ErrorAction SilentlyContinue).Count
    $anims=[regex]::Matches($content,'Hero17\.Anim\.([A-Za-z0-9_]+)')|ForEach-Object {$_.Groups[1].value}|Sort-Object -Unique
    "17E $mode $shots screenshots. $($anims -join ' ')"
}
