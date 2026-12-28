# Serve the flasher page to this computer only, using what Windows already has. Never goes online.
# Does the same job as server.py. Keep this file plain ASCII and compatible with Windows PowerShell 5.1.
param([switch]$NoBrowser)
$ErrorActionPreference = 'Stop'
$site = [IO.Path]::GetFullPath((Join-Path (Split-Path -Parent $PSScriptRoot) 'site'))
$inside = $site + [IO.Path]::DirectorySeparatorChar
# The browser itself enforces this: the page may load from this folder and nowhere else.
$policy = "default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
$types = @{ '.html' = 'text/html'; '.js' = 'text/javascript'; '.json' = 'application/json'; '.png' = 'image/png'
            '.svg' = 'image/svg+xml'; '.jpg' = 'image/jpeg'; '.jpeg' = 'image/jpeg'; '.webp' = 'image/webp'; '.txt' = 'text/plain; charset=utf-8' }

function Show-Page($url) {
  Write-Host "`n  The flasher is at  $url`n"
  if ($NoBrowser) { return }
  foreach ($name in 'chrome', 'msedge', 'brave', 'chromium') {
    try { Start-Process $name $url; Write-Host "  Opening it in $name."; return } catch { }
  }
  Write-Host "  No Chrome, Edge or Brave found. Firefox can't talk to USB boards.`n  Install one while you have internet, then open the address above in it."
}

function Test-Running($url) {
  try {
    $ask = [Net.WebRequest]::Create($url); $ask.Proxy = $null; $ask.Timeout = 2000
    $answer = $ask.GetResponse(); $mark = $answer.Headers['X-MBSmesh']; $answer.Close()
    return $mark -eq 'offline'
  } catch { return $false }
}

function Send-File($context) {
  $request = $context.Request; $response = $context.Response
  $response.Headers.Add('X-MBSmesh', 'offline')
  $response.Headers.Add('Content-Security-Policy', $policy)
  $response.Headers.Add('Cache-Control', 'no-store')
  $response.Headers.Add('X-Content-Type-Options', 'nosniff')
  # Only this computer, and only by this name, so no website can reach the kit through the browser.
  if (-not $request.IsLocal -or @('localhost', '127.0.0.1') -notcontains $request.Url.Host) { $response.StatusCode = 403; return }
  if (@('GET', 'HEAD') -notcontains $request.HttpMethod) { $response.StatusCode = 405; return }
  $path = [Uri]::UnescapeDataString($request.Url.AbsolutePath)
  if ($path -eq '/' -or $path.TrimEnd('/') -eq '/thumb') { $path = '/index.html' }
  $full = $null
  try { $full = [IO.Path]::GetFullPath($inside + $path.TrimStart('/')) } catch { }
  if (-not $full -or -not $full.StartsWith($inside) -or -not [IO.File]::Exists($full)) { $response.StatusCode = 404; return }
  $type = $types[[IO.Path]::GetExtension($full).ToLower()]
  if (-not $type) { $type = 'application/octet-stream' }
  $bytes = [IO.File]::ReadAllBytes($full)
  $response.ContentType = $type
  $response.ContentLength64 = $bytes.Length
  if ($request.HttpMethod -eq 'GET') { $response.OutputStream.Write($bytes, 0, $bytes.Length) }
}

foreach ($port in 8096..8105) {
  $url = "http://localhost:$port/"
  $server = New-Object Net.HttpListener
  $server.Prefixes.Add($url)
  try { $server.Start() } catch {
    if (Test-Running $url) { Show-Page $url; exit 0 }
    continue
  }
  Show-Page $url
  Write-Host '  Keep this window open while you work. Close it to stop.'
  try {
    while ($true) {
      $next = $server.BeginGetContext($null, $null)
      # Waiting in short steps lets Ctrl+C work.
      while (-not $next.AsyncWaitHandle.WaitOne(300)) { }
      $context = $null
      try { $context = $server.EndGetContext($next); Send-File $context } catch { }
      if ($context) { try { $context.Response.Close() } catch { } }
    }
  } finally { $server.Close() }
}
Write-Host '  Ports 8096 to 8105 are all in use. Close other programs and try again.'
exit 1
