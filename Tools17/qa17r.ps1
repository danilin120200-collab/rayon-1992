# Run from CheckR only. Each test has its own user directory and log.
# The fixed-step routes are for visual checks. Do not use their timings as FPS results.
[CmdletBinding()]
param(
    [Alias('Tag')][ValidatePattern('^[a-zA-Z0-9_-]+$')][string]$Prefix = 'r',
    [Alias('Modes')][string[]]$Mode = @('All'),
    [Alias('Folder')][ValidatePattern('^Check[a-zA-Z0-9]+$')][string]$Unpacked = 'CheckR',
    [switch]$Plan
)
$ErrorActionPreference = 'Stop'
# Upper bounds in seconds of game time at 30 Hz, with margin over the last
# latent action. Loading the map is covered by profile17q's process watchdog.
# Cockpit quits after Test.Rim and uses wall time because UE disables audio
# under -benchmark. It must exercise both a held horn and a short tap.
$routes = [ordered]@{
    Side17R = @{ Seconds=14; Extra=''; End='17R.Side.Back'; Shots=21 }
    Steps17R = @{ Seconds=13; Extra=''; End='17R.Steps.End'; Shots=21 }
    District17R = @{ Seconds=16; Extra=''; End='17R.District.End'; Shots=8 }
    Gate15 = @{ Seconds=17; Extra=''; End='Test.Gate15'; Shots=2 }
    Board = @{ Seconds=30; Extra=''; End='Test.Board'; Shots=7 }
    Reach17Q  = @{ Seconds=14; Extra='-RayonTrace17C -RayonClear17Q'; End='17Q.Reach17Q.End'; Shots=19 }
    Locker133 = @{ Seconds=23; Extra=''; End='Test.Locker133'; Shots=39 }
    Duel      = @{ Seconds=31; Extra=''; End='Test.Duel'; Shots=12 }
    Depot17Q  = @{ Seconds=21; Extra=''; End='17Q.Depot.Cashier'; Shots=48 }
    Fleet17Q  = @{ Seconds=15; Extra=''; End='Test.Fleet17Q'; Shots=6 }
    Cockpit   = @{ Seconds=0; Extra='-RayonHorn17N -AllowAudio -AudioMixer -LogCmds="LogAudio Verbose"'; End='Test.Rim'; Shots=6 }
    Workout   = @{ Seconds=35; Extra=''; End='Test.Workout'; Shots=18 }
    Glass     = @{ Seconds=11; Extra=''; End='Test.Glass'; Shots=6 }
    Wash134   = @{ Seconds=20; Extra=''; End='Test.Wash134'; Shots=13 }
    Radio135  = @{ Seconds=28; Extra='-RayonHorn17N'; End='Test.Radio135'; Shots=6 }
}
$selection = @($Mode -split ',')
if (!$selection.Count) { throw 'Specify a route or All' }
foreach ($request in $selection) {
    if ($request -ne 'All' -and !$routes.Contains($request)) { throw "Unknown route $request" }
}
$failed = @()
foreach ($route in $routes.Keys) {
    if ($selection -notcontains 'All' -and $selection -notcontains $route) { continue }
    $spec = $routes[$route]
    $name = $Prefix + $route
    $case = Join-Path $PSScriptRoot "run17_$name"
    $limit = if ($spec.Seconds) { "$($spec.Seconds)s at 30 Hz" } else { 'real time with audio' }
    Write-Output "$name $Unpacked -Rayon$route $($spec.Extra) -RayonPreset3 1280x720 ($limit)"
    if ($Plan) { continue }
    if (Test-Path -LiteralPath "$PSScriptRoot\hold-$Prefix.flag") { throw "Paused before $route" }
    if (!(Test-Path -LiteralPath "$case.log")) {
        if (Test-Path -LiteralPath $case) { throw "Existing user directory $case. Choose a fresh -Prefix." }
        $argsQA = @{
            FromZip=$true; Unpacked=$Unpacked; Version='17r'
            Name=$name; Mode=$route; Seconds=$spec.Seconds; Extra=$spec.Extra
            Width=1280; Height=720; Preset=3; fps=30
        }
        Write-Output "$route started $(Get-Date -Format 'HH:mm:ss')"
        & "$PSScriptRoot\profile17q.ps1" @argsQA
    } else {
        Write-Output "Checking existing log $case.log. Use a fresh -Prefix to run again."
    }
    try {
        $log = Get-Content -LiteralPath "$case.log" -Encoding UTF8 -Raw
        $expectedDir = "/delivery17/$Unpacked/Rayon1992/Game/Engine/Binaries/Win64/"
        if (!$log.Replace('\','/').Contains($expectedDir)) { throw "Expected a run from $Unpacked. Use a fresh -Prefix." }
        $errorsQA = @(Select-String -LiteralPath "$case.log" -Pattern 'LogScript: Warning|Log[^:]+: Error:|Fatal error:|Failed to compile Material|Failed to load /Game/|Can.t find file for asset|Assertion failed' | Select-Object -First 4 -ExpandProperty Line)
        if ($errorsQA.Count) { throw ($errorsQA -join ' ') }
        foreach ($marker in @("-Rayon$route ", '-RayonPreset3', '-ResX=1280', '-ResY=720', 'Video.Preset3', 'LogExit: Exiting', $spec.End)) {
            if (!$log.Contains($marker)) { throw "Missing $marker" }
        }
        $images = @(Get-ChildItem -LiteralPath "$case\Saved\Screenshots\Windows" -Filter '*.png' -File)
        if ($images.Count -lt $spec.Shots -or @($images | Where-Object Length -lt 100).Count) { throw "Check images ($($images.Count), expected at least $($spec.Shots))" }
        if ($log -match '17R.Nail.AttachFailed|NPC17.Viktor.Bound|Accessed None') { throw 'Check bindings' }
        if ($route -eq 'Side17R') {
            if ([regex]::Matches($log,'17R\.Side\.Transfer').Count -ne 2) { throw 'Expected transfers in both directions' }
        }
        if ($route -eq 'Steps17R' -and !$log.Contains('17R.Descend.Begin')) { throw 'No descending step' }
        if ($route -eq 'Duel' -and !$log.Contains('Hero17.Anim.A17_GloveRopesR')) { throw 'Rope entry not exercised' }
        if ($route -eq 'Gate15') {
            foreach ($point in 'OnFoot','Far','Approach','Crossing','Rear','Clear') {
                if (!$log.Contains("Gate15.$point.OK")) {throw "Gate state $point failed"}
            }
        }
        if ($route -eq 'Reach17Q') {
            foreach ($site in @('Deck','Street')) {
                $sitePoint = [regex]::Match($log,('(?s)17Q\.'+$site+'.*?(X=[-\d.]+ Y=[-\d.]+ Z=[-\d.]+)'))
                if (!$sitePoint.Success) { throw "Missing $site position" }
                Write-Output "$site $($sitePoint.Groups[1].Value)"
            }
        }
        if ($route -eq 'Locker133') {
            foreach ($binding in @('17R.Hook17R.Bound','17R.PartnerCollider17R.Bound','17Q.Bundle.Bound','17Q.Locker.Grip','Hero17.Anim.A17_LockerStoreR','Hero17.Anim.A17_LockerTakeR')) {
                if (!$log.Contains($binding)) { throw "Missing $binding" }
            }
        }
        if ($route -eq 'Depot17Q') {
            $contact = [regex]::Match($log,'(?s)17Q\.Depot\.Cashier.*?X=([-\d.]+) Y=([-\d.]+) Z=([-\d.]+)')
            if (!$contact.Success) { throw 'Missing cashier contact vector' }
            $x,$y,$z = 1..3 | ForEach-Object { [double]($contact.Groups[$_].Value) }
            Write-Output "Cashier contact XYZ $x $y $z"
            if ($x -le -5260 -or $x -ge -5228 -or [math]::Abs($y-24142) -ge 15 -or $z -le 74 -or $z -ge 115) { throw 'Check counter clearance and pawn input' }
        }
        if ($route -eq 'Cockpit') {
            if ($log.Contains('all audio being disabled')) { throw 'Audio disabled' }
            foreach ($soundEvent in @('17N.Horn.On','17R.Horn.PalmDelta')) {
                $countEvent = [regex]::Matches($log,[regex]::Escape($soundEvent)).Count
                if ($countEvent -ne 2) { throw "$soundEvent occurred $countEvent times, expected 2" }
            }
            $events = [regex]::Matches($log,'17N\.Horn\.(?:On|Release)|17R\.Horn\.Cancel') | ForEach-Object Value
            if (($events -join ',') -ne '17N.Horn.On,17R.Horn.Cancel,17N.Horn.On,17N.Horn.Release'){
                throw "Unexpected held and tapped horn events $events"
            }
            $shift=[regex]::Match($log,'\]\[\s*(\d+)\]LogBlueprintUserMessages:.*17P\.Shift\.FromTo')
            $cancel=[regex]::Match($log,'\]\[\s*(\d+)\]LogBlueprintUserMessages:.*17R\.Horn\.Cancel')
            if (!$shift.Success -or !$cancel.Success -or $shift.Groups[1].Value -ne $cancel.Groups[1].Value) { throw 'Horn outlived shift start' }
        }
        Write-Output "$name completed, $($images.Count) images in $case\Saved\Screenshots\Windows"
    } catch {
        $failed += $route
        Write-Warning "$name failed validation. $($_.Exception.Message)"
    }
}
if ($failed.Count) { throw "Inspect failed routes $($failed -join ', ')" }
