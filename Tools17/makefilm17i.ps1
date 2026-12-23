$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$exe=Join-Path $PSScriptRoot 'blender-4.5.18-windows-x64\blender.exe'
$env:BLENDER_USER_RESOURCES=Join-Path $PSScriptRoot 'tmp\vse17i'
$env:TEMP=Join-Path $PSScriptRoot 'tmp'
$env:TMP=$env:TEMP
$arg='--background --factory-startup --threads 3 --python-exit-code 5 --python "'+$PSScriptRoot+'\film17i.py"'
$p=Start-Process -FilePath $exe -WorkingDirectory $root -ArgumentList $arg -WindowStyle Hidden -RedirectStandardOutput "$PSScriptRoot\film17i.out" -RedirectStandardError "$PSScriptRoot\film17i.err" -PassThru -Wait
Get-Content "$PSScriptRoot\film17i.out" -Tail 4
if ($p.ExitCode){throw "Video creation failed with $($p.ExitCode)"}
