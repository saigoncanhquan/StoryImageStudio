$ErrorActionPreference = 'Stop'
Set-Location 'D:\StoryImageStudio'
$root = (Get-Location).Path
$runtime = 'D:\StoryImageStudioData'
$review = 'D:\StoryImageStudio_Review41_' + (Get-Date -Format 'yyyyMMdd_HHmmss')
New-Item -ItemType Directory -Force -Path $review | Out-Null
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
Write-Host 'Packaging source...' -ForegroundColor Cyan
git archive --format=zip --output="$review\01_Source.zip" HEAD
if ($LASTEXITCODE -ne 0) { throw 'Git archive failed' }
git status | Out-File "$review\Git_Status.txt" -Encoding utf8
git log -20 --oneline | Out-File "$review\Git_Log.txt" -Encoding utf8
git diff HEAD | Out-File "$review\Git_Diff.txt" -Encoding utf8
git ls-files --others --exclude-standard | Out-File "$review\Git_Untracked.txt" -Encoding utf8
function Copy-ReviewFiles($base, $destRoot, $filter) {
    if (!(Test-Path -LiteralPath $base)) { Write-Warning "Missing: $base"; return }
    Get-ChildItem -LiteralPath $base -Recurse -File | Where-Object $filter | ForEach-Object {
        $relative = $_.FullName.Substring($base.Length + 1)
        $dest = Join-Path $destRoot $relative
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dest) | Out-Null
        Copy-Item -LiteralPath $_.FullName -Destination $dest -Force
    }
}
Write-Host 'Collecting visual evidence...' -ForegroundColor Cyan
$evidence = Join-Path $review 'Evidence'
foreach ($folder in @('dell-lite41','turn41','dell-sheets41','sockets41b','final-hybrid41')) {
    Copy-ReviewFiles (Join-Path $root "runtime-data\$folder") (Join-Path $evidence $folder) { $_.Name -match '^(contact|compare|comparison|preview|turnaround|poses|expressions|interactions|lighting).*' -or $_.Extension -in @('.json','.md','.txt') }
}
if (Test-Path $evidence) { Compress-Archive -Path "$evidence\*" -DestinationPath "$review\02_Visual_Evidence.zip" -Force }
Write-Host 'Collecting assets...' -ForegroundColor Cyan
$assets = Join-Path $review 'Assets'
foreach ($entry in @(@{base="$runtime\assets"; name='runtime'},@{base="$root\assets"; name='source'})) {
    Copy-ReviewFiles $entry.base (Join-Path $assets $entry.name) { $_.Extension -in @('.glb','.gltf','.bin','.json','.txt','.md','.png','.jpg','.jpeg','.webp','.ktx2') }
}
if (Test-Path $assets) { Compress-Archive -Path "$assets\*" -DestinationPath "$review\03_Assets.zip" -Force }
Write-Host 'Running tests...' -ForegroundColor Cyan
cmd.exe /d /c "python -B -X utf8 -m unittest discover -s tests -v > `"$review\Unit_Tests.txt`" 2>&1"
"Exit code: $LASTEXITCODE" | Out-File "$review\Test_Exit_Code.txt" -Encoding utf8
Write-Host 'Collecting doctor report...' -ForegroundColor Cyan
cmd.exe /d /c "python -B -X utf8 studio.py doctor > `"$review\Doctor.txt`" 2>&1"
"Exit code: $LASTEXITCODE" | Out-File "$review\Doctor_Exit_Code.txt" -Encoding utf8
Write-Host 'REVIEW PACKAGE READY' -ForegroundColor Green
Get-ChildItem -LiteralPath $review -File | Select-Object Name,@{Name='Size_MB';Expression={[math]::Round($_.Length / 1MB,2)}} | Format-Table -AutoSize
explorer.exe $review
