# Fail-closed smoke for dist\ChronoForge.exe
[CmdletBinding()]
param(
    [string]$Exe = ""
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
if (-not $Exe) { $Exe = Join-Path $Root "dist\ChronoForge.exe" }
if (-not (Test-Path $Exe)) { throw "Missing exe: $Exe — run build_exe.ps1 first" }

$env:PYTHONHASHSEED = "0"
Write-Host "Smoke: $Exe" -ForegroundColor Cyan

& $Exe version
if ($LASTEXITCODE -ne 0) { throw "version failed: $LASTEXITCODE" }

& $Exe honesty --json | Out-Null
if ($LASTEXITCODE -ne 0) { throw "honesty failed: $LASTEXITCODE" }

& $Exe doctor --seed 42
if ($LASTEXITCODE -ne 0) { throw "doctor failed: $LASTEXITCODE" }

$out = Join-Path $Root "dist\smoke-run"
& $Exe run --seed 42 --out $out --net local
if ($LASTEXITCODE -ne 0) { throw "run failed: $LASTEXITCODE" }

$bundle = Join-Path $out "bundle.json"
& $Exe verify-bundle $bundle
if ($LASTEXITCODE -ne 0) { throw "verify-bundle failed: $LASTEXITCODE" }

Write-Host "smoke_exe OK (ready=false always)" -ForegroundColor Green
exit 0
