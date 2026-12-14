# DUP ChronoForge — one-click Windows install (pip path; Roomba-style)
# Usage: right-click → Run with PowerShell  OR  double-click install.bat
[CmdletBinding()]
param(
    [switch]$SkipPip
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
if (-not (Test-Path (Join-Path $Root "pyproject.toml"))) {
    throw "Cannot find project root (pyproject.toml)."
}

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host " ChronoForge — Windows install" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Folder: $Root"
Write-Host "ready=false · not PASS · not soak" -ForegroundColor Yellow

function Find-Python {
    $prefer = @(
        "$env:LocalAppData\Programs\Python\Python313\python.exe",
        "$env:LocalAppData\Programs\Python\Python312\python.exe",
        "$env:LocalAppData\Programs\Python\Python311\python.exe",
        "$env:ProgramFiles\Python313\python.exe",
        "$env:ProgramFiles\Python312\python.exe"
    )
    $candidates = @()
    foreach ($p in $prefer) { if (Test-Path $p) { $candidates += $p } }
    foreach ($name in @("python", "python3", "py")) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if ($cmd -and $cmd.Source -notmatch "WindowsApps") { $candidates += $cmd.Source }
        elseif ($cmd) { $candidates += $cmd.Source }
    }
    foreach ($c in $candidates) {
        try {
            if ((Split-Path -Leaf $c) -eq "py.exe") {
                $ver = & $c -3 -c "import sys; print('%d.%d'%sys.version_info[:2]); print(sys.executable)" 2>$null
            } else {
                $ver = & $c -c "import sys; print('%d.%d'%sys.version_info[:2]); print(sys.executable)" 2>$null
            }
            if ($LASTEXITCODE -eq 0 -and $ver) {
                $lines = @($ver | ForEach-Object { "$_".Trim() } | Where-Object { $_ })
                $real = if ($lines.Count -ge 2) { $lines[1] } else { $c }
                return @{ Exe = $real; Ver = $lines[0] }
            }
        } catch { }
    }
    return $null
}

$py = Find-Python
if (-not $py) {
    Write-Host "Python 3.11+ not found." -ForegroundColor Red
    Write-Host "Install from https://www.python.org/downloads/ (tick Add python.exe to PATH)" -ForegroundColor Yellow
    Write-Host "Or use portable zip / ChronoForge.exe from scripts\build_exe.ps1 + build_zip.ps1" -ForegroundColor Yellow
    exit 60
}

$major, $minor = $py.Ver.Split(".") | ForEach-Object { [int]$_ }
if ($major -lt 3 -or ($major -eq 3 -and $minor -lt 11)) {
    Write-Host "Need Python >= 3.11 (found $($py.Ver))" -ForegroundColor Red
    exit 60
}

Write-Host "Python: $($py.Exe) $($py.Ver)"
$env:PYTHONHASHSEED = "0"

if (-not $SkipPip) {
    Write-Host "Installing package (editable)…"
    & $py.Exe -m pip install --upgrade pip
    & $py.Exe -m pip install -e "$Root"
    if ($LASTEXITCODE -ne 0) { throw "pip install failed" }
}

$scripts = (& $py.Exe -c "import sysconfig; print(sysconfig.get_path('scripts'))").Trim()
$cfExe = Join-Path $scripts "chronoforge.exe"
if (-not (Test-Path $cfExe)) {
    $cfExe = Join-Path $scripts "dup-chronoforge.exe"
}

$bat = Join-Path $Root "Start-ChronoForge.bat"
if (Test-Path $cfExe) {
    @"
@echo off
set PYTHONHASHSEED=0
"$cfExe" %*
"@ | Set-Content -Path $bat -Encoding ASCII
} else {
    @"
@echo off
set PYTHONHASHSEED=0
"$($py.Exe)" -m chronoforge %*
"@ | Set-Content -Path $bat -Encoding ASCII
}

Write-Host ""
Write-Host "OK. Try:" -ForegroundColor Green
Write-Host "  .\Start-ChronoForge.bat doctor --seed 42"
Write-Host "  .\Start-ChronoForge.bat honesty --lang ru"
Write-Host "Or portable: .\scripts\build_exe.ps1 && .\scripts\build_zip.ps1"
Write-Host "Docs: docs\INSTALL.md · docs\BEGINNER.ru.md"
exit 0
