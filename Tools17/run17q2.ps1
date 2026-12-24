param([string]$Tag='CheckQ2',[ValidateSet('Cook','Stage','Pack','Verify','Visual','Perf')][string]$Step='Cook',[string]$Prefix='q2')
$ErrorActionPreference='Stop'
$loc=Split-Path $PSScriptRoot -Parent
Set-Location $loc
$py="$PSScriptRoot\Engine\Binaries\ThirdParty\Python3\3.13\Win64\python.exe"
function Report-Stage([string]$Task){ Write-Output ("{0:HH:mm:ss} {1}" -f (Get-Date),$Task) }
if($Step -in 'Cook','Stage'){
    Report-Stage 'Inventory'
    & $py -B -X utf8 work/inventory17q2.py
    if($LASTEXITCODE){throw 'No manifest'}
    Report-Stage $Step
    & "$PSScriptRoot\arm17q2.ps1" -Task $Step.ToLowerInvariant() -Name 17q2 -Iterative
    $Step='Pack'
}
if($Step -eq 'Pack'){
    Report-Stage 'Package'
    & "$PSScriptRoot\pack17q2.ps1" -Task Pack
    $Step='Verify'
}
if($Step -eq 'Verify'){
    Report-Stage 'Launcher'
    & "$PSScriptRoot\verify17q2.ps1" -Tag $Tag
    $Step='Visual'
}
if($Step -eq 'Visual'){
    Report-Stage 'QA'
    try{& "$PSScriptRoot\qa17q2.ps1" -Unpacked $Tag -Prefix $Prefix}catch{Write-Warning $_}
    $Step='Perf'
}
if($Step -eq 'Perf'){
  foreach($route in 'Pace','Meter17Q','PaceRepeat'){
    Report-Stage $route
    $cmd=if ($route -eq 'Meter17Q'){'Meter17Q'}else{'Pace'}
    $csv=if ($route -eq 'Meter17Q'){''}else{'csvprofile frames=340,'}
    & "$PSScriptRoot\profile17q.ps1" -Measure -Mode $cmd -FromZip -Unpacked $Tag -Name "$Prefix$route" -Width 2560 -Height 1080 -Preset 3 -Extra ('-RayonClear17Q -ExecCmds="'+$csv+'r.Streaming.FullyLoadUsedTextures,r.Streaming.PoolSize,r.CreateShadersOnLoad,r.Streaming.MaxNumTexturesToStreamPerFrame"')
  }
}
Report-Stage 'Menu'
& "$PSScriptRoot\profile17q.ps1" -Measure -Mode Menu -FromZip -Unpacked $Tag -Name "${Prefix}Menu" -Width 2560 -Height 1080 -Preset 3 -Extra '-ExecCmds="csvprofile frames=247"'
Report-Stage 'Complete'
