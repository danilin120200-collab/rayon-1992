# Join unchanged captures from verified Win64 runs. The originals remain in the QA user directories.
param([string]$Pairs='pairs17r.json')
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$to=Join-Path (Split-Path $PSScriptRoot -Parent) 'lab17\QA\0.17\17R'
[void][IO.Directory]::CreateDirectory($to)
$set=Get-Content -LiteralPath (Join-Path $PSScriptRoot $Pairs) -Raw -Encoding utf8|ConvertFrom-Json
$proof=foreach ($pair in $set){
 if ($pair.base -notmatch '^[a-z0-9-]+$' -or $pair.images.Count -notin 2,4,6){throw 'Invalid comparison'}
 $rows=[int]($pair.images.Count/2)
 $out=[Drawing.Bitmap]::new(1536,470*$rows)
 $g=[Drawing.Graphics]::FromImage($out)
 $g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
 $g.TextRenderingHint=[Drawing.Text.TextRenderingHint]::AntiAliasGridFit
 $g.Clear([Drawing.Color]::FromArgb(19,23,26))
 $font=[Drawing.Font]::new('Segoe UI',13,[Drawing.FontStyle]::Bold)
 $sources=for($k=0;$k -lt $pair.images.Count;$k++){
  $q=$pair.images[$k];$mode=$q[0];$idx=[int]$q[1]
  if($mode -notmatch '^[A-Za-z0-9]+$'){throw 'Invalid mode'}
  $p="run17_$mode\Saved\Screenshots\Windows\ScreenShot{0:D5}.png" -f $idx
  $src=Join-Path $PSScriptRoot $p
  if(!(Select-String -Path "$PSScriptRoot\run17_$mode.log" -Pattern 'LogExit: Exiting' -Quiet)){throw "No clean exit $mode"}
  $im=[Drawing.Image]::FromFile($src)
  if($im.Width -ne 1280 -or $im.Height -ne 720){throw 'Unexpected viewport'}
  $left=($k%2)*768
  $top=[int]([Math]::Floor($k/2)*470)
  $g.DrawString($q[2],$font,[Drawing.Brushes]::White,$left+13,$top+6)
  $g.DrawImage($im,$left,($top+38),768,432)
  $im.Dispose()
  [ordered]@{path=$p;sha256=(Get-FileHash -LiteralPath $src -Algorithm SHA256).Hash;caption=$q[2]}
 }
 $file=Join-Path $to ($pair.base+'.jpg')
 $out.Save($file,[Drawing.Imaging.ImageFormat]::Jpeg)
 $font.Dispose();$g.Dispose();$out.Dispose()
 [ordered]@{file=$pair.base+'.jpg';sha256=(Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash;source=$sources}
}
$proof | ConvertTo-Json -Depth 7 | Set-Content -LiteralPath (Join-Path $to 'captures.json') -Encoding utf8
Get-ChildItem $to | Select-Object Name,Length
