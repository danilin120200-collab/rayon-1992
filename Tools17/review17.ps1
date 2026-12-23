param([string]$Tag='a',[string[]]$Scenes=@('Proof17','Motion','Stair16','Studio'),[int]$Rate=30,[string]$Version="17")
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$bin="$root\Rayon1992_$Version\Windows\Rayon1992.exe"
if(!(Test-Path -LiteralPath $bin -PathType Leaf)){throw 'Build not ready'}
foreach($mode in $Scenes) {
 if($mode -notin 'Proof17','Motion','Walk16','Run16','Stair16','Studio','Clear14','Look16','Track16','Film'){throw $mode}
 $case=$Tag+$mode
 $out="$PSScriptRoot\run17_$case"
 $width=if($mode -eq 'Stair16'){960}elseif($mode -in 'Studio','Clear14','Look16'){1600}else{1280}
 $height=if($mode -eq 'Stair16'){864}elseif($mode -in 'Studio','Clear14','Look16'){900}else{720}
 $seconds=if($mode -eq 'Proof17'){15}elseif($mode -in 'Studio','Look16'){17}elseif($mode -eq 'Film'){15}else{10}
 if(!(Test-Path -LiteralPath "$out.log")){
  & "$PSScriptRoot\profile17.ps1" -Version $Version -Mode $mode -Name $case -Preset 3 -Width $width -Height $height -Seconds $seconds -fps $Rate
 }
 $diag=Select-String -LiteralPath "$out.log" -Pattern 'LogScript: Warning|^Log[^:]+: Error:|Fatal error:|Failed to compile Material|Failed to load /Game/|Can.t find file for asset|Assertion failed'
 if($diag){$diag|Select-Object -First 4 -ExpandProperty Line;throw "Script or loading error in $case"}
 $items=Get-ChildItem "$out\Saved\Screenshots\Windows" -Filter '*.png' -ErrorAction SilentlyContinue
 if(!$items){throw "No game frames in $case"}
 "Mode $mode captured $($items.Count) frames"
 foreach($flag in 'Hero17.Bound.Victor','NPC17.Viktor.Bound','Hero17.Anim.BS_Sample17'){
  if(!(Select-String -LiteralPath "$out.log" -SimpleMatch $flag -Quiet)){throw "No binding $flag"}
 }
 if ($mode -eq 'Proof17' -and !(Select-String -LiteralPath "$out.log" -SimpleMatch 'Proof17.End' -Quiet)){throw 'Proof recording incomplete'}
}
