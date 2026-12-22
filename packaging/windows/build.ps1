$ErrorActionPreference = "Stop"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Set-Location $Root

$Python = if (Test-Path ".venv-build\Scripts\python.exe") {
  (Resolve-Path ".venv-build\Scripts\python.exe").Path
} else {
  "python"
}

& $Python -m PyInstaller --version *> $null
if ($LASTEXITCODE -ne 0) {
  throw "PyInstaller is missing. Run: python -m pip install -r requirements-build.txt"
}

& $Python -m PyInstaller --noconfirm --clean --windowed --onedir --name TacOps `
  --add-data "client;client" --hidden-import server --collect-all cryptography `
  "tacops_app.py"
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

$App = Join-Path $Root "dist\TacOps\TacOps.exe"
if (-not (Test-Path $App)) { throw "TacOps.exe was not produced" }

if ($env:SIGNTOOL -and $env:TACOPS_SIGN_CERT) {
  & $env:SIGNTOOL sign /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 `
    /f $env:TACOPS_SIGN_CERT /p $env:TACOPS_SIGN_PASSWORD $App
  if ($LASTEXITCODE -ne 0) { throw "Signing failed" }
  & $env:SIGNTOOL verify /pa /v $App
}

foreach ($doc in "LICENSE", "README.md", "PRIVACY.md", "SECURITY.md", "LICENSING.md", "TACOPS.md") {
  Copy-Item -LiteralPath (Join-Path $Root $doc) -Destination (Join-Path $Root "dist\TacOps") -Force
}

$Zip = Join-Path $Root "dist\TacOps-windows-x64.zip"
if (Test-Path $Zip) { Remove-Item -LiteralPath $Zip -Force }
Compress-Archive -Path (Join-Path $Root "dist\TacOps\*") -DestinationPath $Zip

$Sums = Join-Path $Root "dist\SHA256SUMS.txt"
"$((Get-FileHash $App -Algorithm SHA256).Hash)  TacOps/TacOps.exe" | Set-Content $Sums -Encoding ascii
"$((Get-FileHash $Zip -Algorithm SHA256).Hash)  TacOps-windows-x64.zip" | Add-Content $Sums -Encoding ascii
Write-Host "Built $App"
Write-Host "Built $Zip"
Get-Content $Sums
