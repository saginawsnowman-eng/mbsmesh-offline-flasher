# Update the whole kit on Windows. Does the same job as update.py; keep the two in step.
# Keep this file plain ASCII and compatible with Windows PowerShell 5.1.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$base = $env:MBSMESH_UPDATE_URL
if (-not $base) { $base = 'https://github.com/saginawsnowman-eng/mbsmesh-offline-flasher/releases/latest/download/' }
$new = Join-Path $root '.update'
$sums = Join-Path $root 'SHA256SUMS'

function Get-Listing($path) {
  # {file: checksum} from a SHA256SUMS file. Paths that would leave the folder are refused.
  $found = New-Object 'Collections.Generic.Dictionary[string,string]'
  foreach ($line in [IO.File]::ReadAllLines($path)) {
    if (-not $line.Trim()) { continue }
    $sum, $name = $line -split '  ', 2
    if ($name -match '^/|\\|:|(^|/)\.\.(/|$)') { throw "bad file name $name" }
    $found[$name] = $sum
  }
  return , $found
}
function Get-Digest($path) {
  $sha = [Security.Cryptography.SHA256]::Create(); $stream = [IO.File]::OpenRead($path)
  try { return ([BitConverter]::ToString($sha.ComputeHash($stream)) -replace '-', '').ToLower() }
  finally { $stream.Close(); $sha.Dispose() }
}
function Get-Download($name, $path) {
  Write-Host "  Downloading $name..."
  (New-Object Net.WebClient).DownloadFile($base + $name, $path)
}
function Remove-New { if (Test-Path -LiteralPath $new) { Remove-Item -LiteralPath $new -Recurse -Force } }

$zip = $null
try {
  [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
  Remove-New; [void][IO.Directory]::CreateDirectory($new)
  Get-Download 'SHA256SUMS' (Join-Path $new 'SHA256SUMS')
  $want = Get-Listing (Join-Path $new 'SHA256SUMS')
  $have = New-Object 'Collections.Generic.Dictionary[string,string]'
  if (Test-Path -LiteralPath $sums) { $have = Get-Listing $sums }
  # Compare with the files themselves, so an update also repairs a damaged kit.
  $changed = @($want.Keys | Where-Object { $f = Join-Path $root $_; -not [IO.File]::Exists($f) -or (Get-Digest $f) -ne $want[$_] })
  $gone = @($have.Keys | Where-Object { -not $want.ContainsKey($_) })
  if ($changed.Count -eq 0 -and $gone.Count -eq 0) { Write-Host '  Already up to date.'; exit 0 }
  if ($changed.Count) {
    Write-Host '  The next file is about 400 MB, so this can take a while.'
    Get-Download 'MBSmesh-offline-flasher.zip' (Join-Path $new 'kit.zip')
    Write-Host '  Unpacking and checking...'
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip = [IO.Compression.ZipFile]::OpenRead((Join-Path $new 'kit.zip'))
    $inside = @{}
    foreach ($entry in $zip.Entries) { $inside[($entry.FullName -replace '^[^/]+/', '')] = $entry }
    foreach ($name in $changed) {
      if (-not $inside.ContainsKey($name)) { throw "the download is missing $name" }
      $out = Join-Path $new $name
      [void][IO.Directory]::CreateDirectory((Split-Path -Parent $out))
      [IO.Compression.ZipFileExtensions]::ExtractToFile($inside[$name], $out, $true)
      if ((Get-Digest $out) -ne $want[$name]) { throw "damaged download: $name" }
    }
    $zip.Dispose(); $zip = $null
    # Firmware first and the list that points to it last, so the kit works even if this is interrupted.
    $order = @($changed | Where-Object { $_ -like 'site/fw/*' }) + @($changed | Where-Object { $_ -notlike 'site/fw/*' -and $_ -ne 'site/manifest.json' }) + @($changed | Where-Object { $_ -eq 'site/manifest.json' })
    foreach ($name in $order) {
      $to = Join-Path $root $name
      [void][IO.Directory]::CreateDirectory((Split-Path -Parent $to))
      Move-Item -LiteralPath (Join-Path $new $name) -Destination $to -Force
    }
  }
  Move-Item -LiteralPath (Join-Path $new 'SHA256SUMS') -Destination $sums -Force
  foreach ($name in $gone) { $old = Join-Path $root $name; if ([IO.File]::Exists($old)) { [IO.File]::Delete($old) } }
  Write-Host "  Updated. $($changed.Count) files changed. Close the flasher if it was open, then start it again."
} catch {
  Write-Host "  Couldn't update: $($_.Exception.Message)`n  Check your internet connection and run this again."
  exit 1
} finally {
  if ($zip) { $zip.Dispose() }
  try { Remove-New } catch { }
}
