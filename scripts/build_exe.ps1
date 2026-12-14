# Build standalone ChronoForge.exe (PyInstaller) — Python not needed on target PC
# Pattern: dup-agent-roomba scripts/build_exe.ps1
[CmdletBinding()]
param(
    [switch]$Clean
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

Write-Host "Building ChronoForge.exe …" -ForegroundColor Cyan

python -m pip install -e .
if ($LASTEXITCODE -ne 0) { throw "pip install -e . failed" }
python -m pip install "pyinstaller>=6.0"
if ($LASTEXITCODE -ne 0) { throw "pip install pyinstaller failed" }

$dist = Join-Path $Root "dist"
$work = Join-Path $Root "build\pyi"
if ($Clean) {
    Remove-Item -Recurse -Force $dist, $work -ErrorAction SilentlyContinue
}

$entry = Join-Path $Root "scripts\entrypoint.py"
$srcPath = Join-Path $Root "src"

$pyiArgs = @(
    "--noconfirm",
    "--clean",
    "--onefile",
    "--name", "ChronoForge",
    "--console",
    "--paths", $srcPath,
    "--collect-submodules", "chronoforge",
    "--hidden-import", "chronoforge.cli",
    "--hidden-import", "chronoforge.harness",
    "--distpath", $dist,
    "--workpath", $work,
    "--specpath", (Join-Path $Root "build"),
    $entry
)

python -m PyInstaller @pyiArgs
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

$exe = Join-Path $dist "ChronoForge.exe"
if (-not (Test-Path $exe)) { throw "Missing $exe" }

$size = (Get-Item $exe).Length
Write-Host ""
Write-Host "OK: $exe ($([math]::Round($size/1MB,1)) MB)" -ForegroundColor Green
Write-Host "Unsigned PyInstaller binary — verify SHA256 after zip. Not PASS." -ForegroundColor Yellow
Write-Host "Next: .\scripts\smoke_exe.ps1 then .\scripts\build_zip.ps1" -ForegroundColor Cyan
exit 0
