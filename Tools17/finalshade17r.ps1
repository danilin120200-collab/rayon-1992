[CmdletBinding()]
param([string]$Tag='CheckR2',[string]$Prefix='r2',[switch]$SkipCook)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
Set-Location $root
$python=Join-Path $PSScriptRoot 'Engine\Binaries\ThirdParty\Python3\3.13\Win64\python.exe'
if(!(Test-Path "$PSScriptRoot\shade17r.json")){throw 'Missing shadow pass'}
if(!$SkipCook){
 & "$PSScriptRoot\arm17r.ps1" -Task cook -Name 17r -Iterative
 if (!(Select-String -Path "$PSScriptRoot\uat17r.stdout" -Pattern 'BUILD SUCCESSFUL' -Quiet)){throw 'Invalid UAT output'}
}
$older=Join-Path $root 'outputs\17R\Rayon1992_0.17_Win64.zip'
if(Test-Path -LiteralPath $older) {
 if((Get-FileHash -LiteralPath $older -Algorithm SHA256).Hash -ne '6b2e52eb37dacf4e4c1f00c7e7029c39823bc4c8d0aa281f8501d513717c551c'){throw 'Not the initial output'}
 Move-Item -LiteralPath $older -Destination "$PSScriptRoot\17r-pre-shadow.zip"
 Move-Item -LiteralPath "$older.sha256" -Destination "$PSScriptRoot\17r-pre-shadow.zip.sha256"
}
& "$PSScriptRoot\pack17r.ps1"
& "$PSScriptRoot\verify17r.ps1" -Tag $Tag
& "$PSScriptRoot\qa17r.ps1" -Prefix $Prefix -Mode District17R,Glass,Side17R,Gate15 -Unpacked $Tag
