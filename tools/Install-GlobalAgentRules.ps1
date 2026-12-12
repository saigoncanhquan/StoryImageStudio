$targetDir = Join-Path $env:USERPROFILE ".codex"
$targetFile = Join-Path $targetDir "AGENTS.md"
$sourceFile = Join-Path $PSScriptRoot "AGENTS.global.md"

if (!(Test-Path -LiteralPath $targetDir)) {
    New-Item -ItemType Directory -Force -Path $targetDir | Out-Null
}
Copy-Item -LiteralPath $sourceFile -Destination $targetFile -Force
Write-Host "Da cai dat global AGENTS.md tai: $targetFile"
