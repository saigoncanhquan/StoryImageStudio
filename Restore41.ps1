$ErrorActionPreference='Stop'
Set-Location -LiteralPath D:\StoryImageStudio
$items=Get-Content examples/pack41.json -Raw -Encoding UTF8 | ConvertFrom-Json
$dir='runtime-data\closure501\pack41'
if (!(Test-Path $dir)){New-Item -ItemType Directory -Path $dir | Out-Null}
$bad=0
foreach($item in $items){
 try{
  if($item.license -ne 'CC0-1.0' -or $item.url -notmatch '^https://raw\.githubusercontent\.com/[^/]+/[^/]+/[a-f0-9]{40}/' -or $item.file -notmatch '^[A-Za-z0-9_]+\.glb$'){throw 'Invalid source'}
  $file=Join-Path $dir $item.file
  $tmp=$file
  if(!(Test-Path -LiteralPath $file)){
    $tmp="$file.$([guid]::NewGuid()).part"
    Invoke-WebRequest -UseBasicParsing -Uri $item.url -OutFile $tmp -TimeoutSec 90
  }
  if((Get-Item -LiteralPath $tmp).Length -ne $item.size -or (git hash-object --no-filters -- $tmp) -ne $item.git_blob){throw 'Size or git blob mismatch'}
  if($tmp -ne $file){Move-Item -LiteralPath $tmp -Destination $file}
  Get-FileHash -Algorithm SHA256 -LiteralPath $file
 }catch{$bad++;Write-Output "$($item.file) MISSING/INVALID $_"}
}
if($bad){throw "$bad files unavailable"}
$dest='runtime-data\library41'
if(Test-Path $dest){throw 'Existing library41 preserved'}
$stage="$dest-$([guid]::NewGuid())"
python -B pack41.py $dir $stage
if($LASTEXITCODE){throw 'pack41 failed'}
python -B -c "from story_engine.registry import Registry;from pathlib import Path;import sys;Registry(Path(sys.argv[1])/'manifest.json')" $stage
if($LASTEXITCODE){throw 'Registry failed'}
Move-Item -LiteralPath $stage -Destination $dest
