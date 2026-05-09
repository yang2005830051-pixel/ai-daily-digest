# Register a daily scheduled task (current user). Edit time in Task Scheduler if needed.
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

$python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python)) {
    Write-Host "Missing .venv\Scripts\python.exe - run setup.ps1 first."
    exit 1
}

$taskName = "AI Daily Digest"
$script = Join-Path $ProjectRoot "run_digest.py"

try {
    Unregister-ScheduledTask -TaskName $taskName -Confirm:$false -ErrorAction SilentlyContinue
} catch {}

$action = New-ScheduledTaskAction -Execute $python -Argument $script -WorkingDirectory $ProjectRoot
$trigger = New-ScheduledTaskTrigger -Daily -At "08:00"
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $settings -Description "AI RSS daily digest email" | Out-Null

Write-Host "Scheduled task created: $taskName (daily 08:00)."
Write-Host "Change time in Task Scheduler (taskschd.msc), or run run_digest.bat manually."
