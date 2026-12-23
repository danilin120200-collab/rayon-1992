# Pair the original screenshots at matched test indices. No generated content.
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$to=Join-Path (Split-Path $PSScriptRoot -Parent) 'lab17\QA\0.17\17M'
[void][IO.Directory]::CreateDirectory($to)
function Save-RayonProof([string]$Base,[string]$Left,[int]$A,[string]$Right,[int]$B){
 $out=[Drawing.Bitmap]::new(1536,432)
 $g=[Drawing.Graphics]::FromImage($out)
 $g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
 foreach($k in 0,1){
  $mode=@($Left,$Right)[$k]
  $idx=@($A,$B)[$k]
  $src=Join-Path $PSScriptRoot ("run17_$mode\Saved\Screenshots\Windows\ScreenShot{0:D5}.png" -f $idx)
  if(!(Select-String -Path "$PSScriptRoot\run17_$mode.log" -Pattern 'LogExit: Exiting' -Quiet)){throw "No clean exit $mode"}
  $im=[Drawing.Image]::FromFile($src)
  if($im.Width -ne 1280 -or $im.Height -ne 720){throw 'Unexpected viewport'}
  $g.DrawImage($im,[int]($k*768),0,768,432)
  $im.Dispose()
 }
 $file=Join-Path $to "$Base.jpg"
 $out.Save($file,[Drawing.Imaging.ImageFormat]::Jpeg)
 $g.Dispose();$out.Dispose()
 Get-Item $file|Select-Object Name,Length
}
Save-RayonProof locker mn0Locker133 1 n1Locker133 1
Save-RayonProof kit mn0Locker133 5 n1Locker133 5
Save-RayonProof ropes mn0Ropes 1 n1Ropes 1
Save-RayonProof round mn0Duel 7 n1Duel 7
Save-RayonProof bag mn0Duel 3 n1Duel 3
Save-RayonProof gauges mn0Cockpit 23 n1Cockpit 23
Save-RayonProof angles n1Cockpit 46 n1Cockpit 51
Save-RayonProof repair n1Repair 6 n1Repair 8

Save-RayonProof boarding nz1Board 3 nz1Board 13
Save-RayonProof hygiene nz1Wash134 16 nz1Wash134 29
Save-RayonProof transfer nz1Apple17C 3 nz1Apple17C 10
Save-RayonProof climb nz1Parkour132 4 nz1Parkour132 24
