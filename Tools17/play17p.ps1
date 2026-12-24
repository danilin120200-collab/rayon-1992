[CmdletBinding()]
param([string]$Tag='p2',[string]$Unpacked='CheckP2',[switch]$Pack,[string[]]$Modes=@('Vector17P','WalkP','Shift','Road17P','Wash134','Move134','Apple17C','Props14','Given','Parkour132','Balcony134','Air15','Trees16','Pace','Gate','Deck'))
$ErrorActionPreference='Stop'
$py=Join-Path $PSScriptRoot 'Engine\Binaries\ThirdParty\Python3\3.13\Win64\python.exe'
if ($Pack){
  & "$PSScriptRoot\pack17p.ps1" -Task Pack *> "$PSScriptRoot\pack17p2.log"
  Get-Content "$PSScriptRoot\pack17p2.log" -Tail 1
  & "$PSScriptRoot\verify17p.ps1" -Tag $Unpacked *> "$PSScriptRoot\verify17p2.log"
  Get-Content "$PSScriptRoot\verify17p2.log" -Tail 2
}
if ($Modes -contains 'Given' -and !(Test-Path -LiteralPath "$PSScriptRoot\run17_$($Tag)Given\Saved\SaveGames\RayonSlot1.sav")){
  & $py -B "$PSScriptRoot\given17p.py" "$($Tag)Given"
  if($LASTEXITCODE){throw 'Isolated test slot not created'}
}
foreach($mode in $Modes) {
 if(Test-Path -LiteralPath "$PSScriptRoot\hold-$Tag.flag"){break}
 & "$PSScriptRoot\qa17p.ps1" -Tag $Tag -Version 17p2 -Modes $mode -FromZip -Folder $Unpacked
}
