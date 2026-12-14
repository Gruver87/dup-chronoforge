# Portable zip: ChronoForge.exe + bats + README + LICENSE + SHA256SUMS
[CmdletBinding()]
param(
    [string]$Version = ""
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

if (-not $Version) {
    $Version = (python -c "from chronoforge import __version__; print(__version__)").Trim()
}

$exe = Join-Path $Root "dist\ChronoForge.exe"
if (-not (Test-Path $exe)) { throw "Missing $exe — run build_exe.ps1 (+ smoke_exe.ps1) first" }

$stage = Join-Path $Root "dist\portable-stage"
$zipName = "ChronoForge-$Version-win64.zip"
$zipPath = Join-Path $Root "dist\$zipName"
Remove-Item -Recurse -Force $stage -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path $stage | Out-Null

Copy-Item $exe (Join-Path $stage "ChronoForge.exe")
Copy-Item (Join-Path $Root "LICENSE") (Join-Path $stage "LICENSE")
Copy-Item (Join-Path $Root "README.md") (Join-Path $stage "README.md")
if (Test-Path (Join-Path $Root "docs\INSTALL.md")) {
    Copy-Item (Join-Path $Root "docs\INSTALL.md") (Join-Path $stage "INSTALL.md")
}
if (Test-Path (Join-Path $Root "docs\MCP.md")) {
    Copy-Item (Join-Path $Root "docs\MCP.md") (Join-Path $stage "MCP.md")
}
if (Test-Path (Join-Path $Root "examples\cursor-mcp.json")) {
    Copy-Item (Join-Path $Root "examples\cursor-mcp.json") (Join-Path $stage "cursor-mcp.json")
}
if (Test-Path (Join-Path $Root "docs\BEGINNER.ru.md")) {
    Copy-Item (Join-Path $Root "docs\BEGINNER.ru.md") (Join-Path $stage "BEGINNER.ru.md")
}
if (Test-Path (Join-Path $Root "docs\honesty.html")) {
    Copy-Item (Join-Path $Root "docs\honesty.html") (Join-Path $stage "honesty.html")
}

@"
@echo off
cd /d "%~dp0"
if not exist "ChronoForge.exe" (
  echo ChronoForge.exe not found next to this .bat
  exit /b 2
)
"ChronoForge.exe" %*
exit /b %ERRORLEVEL%
"@ | Set-Content -Path (Join-Path $stage "Start ChronoForge.bat") -Encoding ASCII

@"
@echo off
cd /d "%~dp0"
set PYTHONHASHSEED=0
echo ChronoForge doctor — observed determinism only. Not PASS / not soak.
"ChronoForge.exe" doctor --seed 42
echo.
"ChronoForge.exe" honesty --lang ru
pause
"@ | Set-Content -Path (Join-Path $stage "Start ChronoForge (doctor).bat") -Encoding ASCII

@"
UNSIGNED BINARY
===============
ChronoForge.exe is a PyInstaller one-file build and is NOT Authenticode-signed.
Windows SmartScreen may warn «Unknown publisher». That is expected.
Verify SHA256SUMS before first run. Do not disable SmartScreen as a habit.
Matching doctor trace_hash ≠ PASS / ≠ soak / ≠ audited.
ready=false always.
"@ | Set-Content -Path (Join-Path $stage "HONESTY_UNSIGNED.txt") -Encoding ASCII

# SHA256SUMS for staged files (not including itself)
$sums = Join-Path $stage "SHA256SUMS"
$lines = @()
Get-ChildItem $stage -File | Where-Object { $_.Name -ne "SHA256SUMS" } | Sort-Object Name | ForEach-Object {
    $h = (Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLower()
    $lines += "$h  $($_.Name)"
}
$lines -join "`n" | Set-Content -Path $sums -Encoding ASCII

if (Test-Path $zipPath) { Remove-Item $zipPath -Force }
Compress-Archive -Path (Join-Path $stage "*") -DestinationPath $zipPath -Force

$zipHash = (Get-FileHash $zipPath -Algorithm SHA256).Hash.ToLower()
Set-Content -Path ($zipPath + ".sha256") -Value "$zipHash  $zipName" -Encoding ASCII

Write-Host "OK: $zipPath" -ForegroundColor Green
Write-Host "OK: $zipPath.sha256" -ForegroundColor Green
Write-Host "Verify: certutil -hashfile `"$zipPath`" SHA256" -ForegroundColor Cyan
exit 0
