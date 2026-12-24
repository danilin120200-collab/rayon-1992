[CmdletBinding()]
param([string]$Tag='CheckR',[string]$Prefix='r',[switch]$WaitEditor,[switch]$SkipCook)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
Set-Location $root
$python=Join-Path $PSScriptRoot 'Engine\Binaries\ThirdParty\Python3\3.13\Win64\python.exe'
if ($WaitEditor) {
 while ((Get-Content "$PSScriptRoot\edit17r.log" -Tail 1) -notmatch 'Log file closed'){
    Start-Sleep -Seconds 10
    $tail=Get-Content "$PSScriptRoot\polish17r.log" -Tail 1
    if ($tail -ne $prev) {Write-Output $tail}
    $prev=$tail
    if (((Get-Date)-(Get-Item "$PSScriptRoot\edit17r.usage").LastWriteTime).TotalSeconds -gt 120){throw 'Editor stopped'}
 }
}
if ((Get-Content "$PSScriptRoot\polish17r.log" -Tail 1) -ne 'COMPLETE'){throw 'Editor pass failed'}
if (!(Test-Path "$PSScriptRoot\detail17r.json")){
 & "$PSScriptRoot\arm17r.ps1" -Task edit -Name detail17r
}
& $python -B -X utf8 "$PSScriptRoot\inventory17r.py"
if ($LASTEXITCODE -ne 0){throw 'Asset inventory failed'}
if (!$SkipCook) {
 & "$PSScriptRoot\arm17r.ps1" -Task cook -Name 17r -Iterative
 if (!(Test-Path "$root\Rayon1992_17r\Windows\Rayon1992.exe") -or !(Select-String -Path "$PSScriptRoot\uat17r.stdout" -Pattern 'BUILD SUCCESSFUL' -Quiet)){throw 'Invalid UAT output'}
}
& "$PSScriptRoot\pack17r.ps1"
& "$PSScriptRoot\verify17r.ps1" -Tag $Tag
& "$PSScriptRoot\qa17r.ps1" -Prefix $Prefix -Unpacked $Tag
