$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$py = if ($env:PYTHON) { $env:PYTHON } else { 'python' }
Start-Process -FilePath $py -ArgumentList '-X','utf8','relay.py' -WorkingDirectory $here -WindowStyle Hidden
Start-Sleep -Milliseconds 600
Start-Process -FilePath $py -ArgumentList '-X','utf8','server.py' -WorkingDirectory $here -WindowStyle Hidden
Start-Sleep -Milliseconds 800
Write-Host 'Commons running:'
Write-Host '  client  http://127.0.0.1:8898'
Write-Host '  relay   http://127.0.0.1:8899'
