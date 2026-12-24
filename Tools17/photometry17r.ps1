# Read three unmodified captures at the same camera. Rectangle in viewport pixels.
param([string]$Case='rDistrict17R',[int]$Left=0,[int]$Top=0,[int]$Right=1280,[int]$Bottom=720)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$frames=@(foreach($idx in 4,5,6){
    $path=Join-Path $PSScriptRoot ("run17_{0}\Saved\Screenshots\Windows\ScreenShot{1:D5}.png" -f $Case,$idx)
    [Drawing.Bitmap]::new($path)
})
try{
    if($frames[0].Width -ne 1280 -or $frames[0].Height -ne 720 -or $Left -lt 0 -or $Right -gt 1280 -or $Top -lt 0 -or $Bottom -gt 720 -or $Left -ge $Right -or $Top -ge $Bottom){throw 'Check viewport rectangle'}
    $sum=@(0.0,0.0,0.0)
    $delta=@(0.0,0.0,0.0)
    $high=@(0,0,0)
    $samples=0
    for ($y=$Top;$y -lt $Bottom;$y+=4){
        for ($x=$Left;$x -lt $Right;$x+=4){
            for ($k=0;$k -lt 3;$k++){
                $v=$frames[$k].GetPixel($x,$y)
                $p=(0.2126*$v.R+0.7152*$v.G+0.0722*$v.B)
                if($k -eq 0){$ref=$p}
                $sum[$k]+=$p
                $delta[$k]+=[math]::Abs($p-$ref)
                if($p-$ref -gt 20){$high[$k]++}
            }
            $samples++
        }
    }
    foreach($k in 0,1,2){
        [ordered]@{beam=@('off','dipped','high')[$k];rectPx=@($Left,$Top,$Right,$Bottom);pixels=$samples;meanLuma=[math]::Round($sum[$k]/$samples,3);meanAbsChange=[math]::Round($delta[$k]/$samples,3);brighterBy20=$high[$k]}
    }
}finally{
    foreach($frame in $frames){$frame.Dispose()}
}
