<#
.SYNOPSIS
    Installs pybuild on Windows and creates a pybuild.cmd wrapper on the user's PATH.
#>

[CmdletBinding()]
param(
    [string]$Prefix = "$env:LOCALAPPDATA\Programs\pybuild"
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "=== pybuild Windows Installer ===" -ForegroundColor Cyan

# 1. Verify Python 3.10+
$PythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $PythonCmd) {
    $PythonCmd = Get-Command python3 -ErrorAction SilentlyContinue
}
if (-not $PythonCmd) {
    Write-Error "Python 3.10 or newer is required but was not found on PATH."
    exit 1
}

& $PythonCmd.Source -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"
if ($LASTEXITCODE -ne 0) {
    Write-Error "Python 3.10 or newer is required."
    exit 1
}

# 2. Verify C compiler (zig or gcc)
$ZigCmd = Get-Command zig -ErrorAction SilentlyContinue
$GccCmd = Get-Command gcc -ErrorAction SilentlyContinue

if (-not $ZigCmd -and -not $GccCmd) {
    Write-Error "Neither zig nor gcc was found on PATH. Install Zig (recommended) or MinGW GCC first."
    exit 1
}

if (-not $ZigCmd) {
    Write-Warning "zig not found on PATH. Cross-compilation (-t arm64/windows/macos/all) requires zig."
}

# 3. Verify source files exist
$PybuildSrc = Join-Path $ScriptDir "pybuild"
if (-not (Test-Path $PybuildSrc)) {
    Write-Error "pybuild was not found in $ScriptDir"
    exit 1
}

# 4. Run verification suite if present
$TestSrc = Join-Path $ScriptDir "test_pybuild.py"
if (Test-Path $TestSrc) {
    Write-Host "Running verification suite..."
    & $PythonCmd.Source $TestSrc
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Verification suite failed. Aborting installation."
        exit 1
    }
} else {
    Write-Warning "test_pybuild.py not found; skipping pre-install tests."
}

# 5. Install pybuild and generate pybuild.cmd shim
New-Item -ItemType Directory -Force -Path $Prefix | Out-Null
$DestScript = Join-Path $Prefix "pybuild"
$DestCmd = Join-Path $Prefix "pybuild.cmd"

Copy-Item -Force $PybuildSrc $DestScript

$CmdShim = "@echo off`r`npython `"%~dp0pybuild`" %*`r`n"
Set-Content -Path $DestCmd -Value $CmdShim -Encoding ASCII -NoNewline

Write-Host "Installed pybuild -> $DestScript" -ForegroundColor Green
Write-Host "Created CLI shim  -> $DestCmd" -ForegroundColor Green

# 6. Ensure $Prefix is in the User PATH
$UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
$PathEntries = @()
if ($UserPath) {
    $PathEntries = $UserPath.Split(";", [System.StringSplitOptions]::RemoveEmptyEntries)
}

if ($PathEntries -notcontains $Prefix) {
    $NewUserPath = ($PathEntries + $Prefix) -join ";"
    [Environment]::SetEnvironmentVariable("Path", $NewUserPath, "User")
    $env:Path = "$Prefix;$env:Path"
    Write-Host "Added $Prefix to your User PATH (restart open terminals to pick up changes)." -ForegroundColor Yellow
} else {
    Write-Host "Ready: 'pybuild' is already on your User PATH." -ForegroundColor Green
}
