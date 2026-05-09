# Setup: create .venv, pip install, copy .env from template.
$ErrorActionPreference = "Stop"

$ProjectRoot = $PSScriptRoot
if (-not $ProjectRoot -and $PSCommandPath) {
    $ProjectRoot = Split-Path -Parent $PSCommandPath
}
if (-not $ProjectRoot) {
    $ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
}
if (-not $ProjectRoot) {
    Write-Host "Cannot resolve script directory."
    exit 1
}
Set-Location $ProjectRoot

function Find-PythonExecutable {
    $preferred = @(
        "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe",
        "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe"
    )
    foreach ($p in $preferred) {
        if (Test-Path -LiteralPath $p) {
            return $p
        }
    }

    foreach ($name in @("python", "python3")) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if (-not ($cmd -and $cmd.Source -and (Test-Path -LiteralPath $cmd.Source))) {
            continue
        }
        if ($cmd.Source -like "*WindowsApps*") {
            continue
        }
        return $cmd.Source
    }

    foreach ($name in @("python", "python3")) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if ($cmd -and $cmd.Source -and (Test-Path -LiteralPath $cmd.Source)) {
            return $cmd.Source
        }
    }
    return $null
}

function Invoke-VenvPython {
    param(
        [Parameter(Mandatory)] [string] $PythonExe,
        [Parameter(Mandatory)] [string[]] $ArgumentList
    )
    $p = Start-Process -FilePath $PythonExe -ArgumentList $ArgumentList -Wait -NoNewWindow -PassThru
    if ($p.ExitCode -ne 0) {
        exit $p.ExitCode
    }
}

$py = Find-PythonExecutable
if (-not $py) {
    Write-Host "Python not found. Install 3.10+ from python.org or: winget install Python.Python.3.12"
    exit 1
}

if ($py -like "*WindowsApps*") {
    Write-Host "Store stub python.exe cannot build venv. Install Python.Python.3.12 with winget."
    exit 1
}

Write-Host "Using Python: $py"
Invoke-VenvPython $py @("-m", "venv", ".venv")

$venvPy = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $venvPy)) {
    Write-Host "venv failed: missing .venv\Scripts\python.exe"
    exit 1
}

Invoke-VenvPython $venvPy @("-m", "pip", "install", "--upgrade", "pip")
Invoke-VenvPython $venvPy @("-m", "pip", "install", "-r", "requirements.txt")

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host ""
    Write-Host "Created .env - add 163 SMTP auth code and MAIL_*."
} else {
    Write-Host ".env exists, not overwritten."
}

Write-Host ""
Write-Host "Dry-run: .\.venv\Scripts\python.exe run_digest.py --dry-run --days 7"
Write-Host "Send mail: .\.venv\Scripts\python.exe run_digest.py"
