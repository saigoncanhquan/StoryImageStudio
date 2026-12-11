# Chạy một lần trên máy nhận, trong bản clone có nhánh upstream.
[CmdletBinding(SupportsShouldProcess)]
param()

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$git = (Get-Command git.exe -ErrorAction Stop).Source
& $git -C $repo rev-parse --verify '@{upstream}' | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Cần checkout nhánh có upstream trước khi bật lịch.' }
$taskName = 'StoryImageStudio - Git pull'
$action = New-ScheduledTaskAction -Execute $git -Argument ('-C "{0}" -c credential.interactive=false pull --ff-only' -f $repo) -WorkingDirectory $repo
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 5)
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 4) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
if ($PSCmdlet.ShouldProcess($taskName, 'Đăng ký lịch cập nhật Git mỗi 5 phút')) {
    Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Settings $settings -User ([Security.Principal.WindowsIdentity]::GetCurrent().Name) -Force
}
