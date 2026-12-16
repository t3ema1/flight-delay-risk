<#
Runs the monthly job every Monday at 09:00 with Windows Task Scheduler.

  Turn on:         powershell -ExecutionPolicy Bypass -File scripts\schedule_monthly.ps1
  Turn off:        powershell -ExecutionPolicy Bypass -File scripts\schedule_monthly.ps1 -Remove
  Only show it:    add -WhatIf

It runs as you, only while you are signed in, and without a window. If the PC was off on Monday, it runs at the next chance.
SQL Server must be running. The result of each run is in logs\run_monthly.log.
#>
[CmdletBinding(SupportsShouldProcess)]
param([switch]$Remove)

$ErrorActionPreference = 'Stop'
$name = 'FlightRisk monthly run'
$root = Split-Path $PSScriptRoot -Parent
$python = Join-Path $root '.venv\Scripts\pythonw.exe'

if ($Remove) {
    if ($PSCmdlet.ShouldProcess($name, 'Remove the scheduled task')) {
        Unregister-ScheduledTask -TaskName $name -Confirm:$false
        Write-Output "Removed: $name"
    }
    return
}
if (-not (Test-Path $python)) { throw "Python was not found: $python" }

$action = New-ScheduledTaskAction -Execute $python -Argument '-m src.pipeline.run_monthly' -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday -At 9am
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RunOnlyIfNetworkAvailable -MultipleInstances IgnoreNew `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 2)
if ($PSCmdlet.ShouldProcess($name, "Run every Monday at 09:00: $python -m src.pipeline.run_monthly")) {
    Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -Force `
        -Description 'Looks for a new BTS month, loads and checks it, and writes the risk report.' | Out-Null
    Write-Output "Scheduled: $name, every Monday at 09:00"
}
