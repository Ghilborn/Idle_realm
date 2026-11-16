# Serves the test APKs in build\ to your phone, with no size limit.
#   powershell -ExecutionPolicy Bypass -File tools\serve_apk.ps1 [-Port 8080]
# Open the printed address on your phone (same Wi-Fi). With Tailscale on the PC and the
# phone, the Tailscale address works over mobile data too. Ctrl+C to stop.
# Only the build\IdleRealm-test-v*.apk files are offered; nothing else on the PC is reachable.
param([int]$Port = 8080)
$ErrorActionPreference = 'Stop'
$build = (Resolve-Path (Join-Path $PSScriptRoot '..\build')).Path

function Get-Apks {
    Get-ChildItem -Path $build -Filter 'IdleRealm-test-v*.apk' | Sort-Object LastWriteTime -Descending
}

$listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Any, $Port)
$listener.Start()
$ips = [System.Net.Dns]::GetHostAddresses([System.Net.Dns]::GetHostName()) | Where-Object { $_.AddressFamily -eq 'InterNetwork' -and -not $_.ToString().StartsWith('169.254') }
Write-Host "Serving Idle Realm builds from $build"
foreach ($ip in $ips) {
    $label = if ($ip.ToString().StartsWith('100.')) { '(Tailscale: works on mobile data)' } else { '(same Wi-Fi)' }
    Write-Host ("  http://{0}:{1}/  {2}" -f $ip, $Port, $label)
}
Write-Host "Ctrl+C to stop."

function Send-Text($stream, [string]$status, [string]$type, [string]$body) {
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($body)
    $head = "HTTP/1.1 $status`r`nContent-Type: $type`r`nContent-Length: $($bytes.Length)`r`nConnection: close`r`n`r`n"
    $hb = [System.Text.Encoding]::ASCII.GetBytes($head)
    $stream.Write($hb, 0, $hb.Length)
    $stream.Write($bytes, 0, $bytes.Length)
}

while ($true) {
    $client = $listener.AcceptTcpClient()
    try {
        $client.ReceiveTimeout = 10000
        $stream = $client.GetStream()
        $reader = [System.IO.StreamReader]::new($stream, [System.Text.Encoding]::ASCII, $false, 4096, $true)
        $line = $reader.ReadLine()
        while ($true) { $h = $reader.ReadLine(); if ($null -eq $h -or $h -eq '') { break } }
        if ($null -eq $line) { continue }
        $parts = $line.Split(' ')
        $path = [System.Uri]::UnescapeDataString($parts[1].Split('?')[0])
        $apks = Get-Apks
        if ($path -eq '/') {
            $rows = ($apks | ForEach-Object {
                "<li><a href=""/$($_.Name)"">$($_.Name)</a> <small>$([math]::Round($_.Length / 1MB, 1)) MB, $($_.LastWriteTime.ToString('MMM d HH:mm'))</small></li>"
            }) -join "`n"
            $html = "<!doctype html><html><head><meta charset=utf-8><meta name=viewport content=""width=device-width,initial-scale=1""><title>Idle Realm builds</title>" +
                "<style>body{font-family:sans-serif;background:#1c1a16;color:#eee;margin:16px}a{color:#f0d68a;font-size:20px}li{margin:14px 0}small{color:#aaa;display:block}</style></head>" +
                "<body><h2>Idle Realm test builds</h2><p>Newest first. Tap to download, then open it to install.</p><ul>$rows</ul></body></html>"
            Send-Text $stream '200 OK' 'text/html; charset=utf-8' $html
            Write-Host "$(Get-Date -Format HH:mm:ss) page -> $($client.Client.RemoteEndPoint)"
            continue
        }
        $file = $apks | Where-Object { '/' + $_.Name -eq $path } | Select-Object -First 1
        if ($null -eq $file) {
            Send-Text $stream '404 Not Found' 'text/plain' 'Not found'
            continue
        }
        $head = "HTTP/1.1 200 OK`r`nContent-Type: application/vnd.android.package-archive`r`nContent-Length: $($file.Length)`r`nContent-Disposition: attachment; filename=""$($file.Name)""`r`nConnection: close`r`n`r`n"
        $hb = [System.Text.Encoding]::ASCII.GetBytes($head)
        $stream.Write($hb, 0, $hb.Length)
        $fs = [System.IO.File]::OpenRead($file.FullName)
        try { $fs.CopyTo($stream) } finally { $fs.Dispose() }
        Write-Host "$(Get-Date -Format HH:mm:ss) sent $($file.Name) -> $($client.Client.RemoteEndPoint)"
    } catch {
        Write-Host "  (connection dropped: $($_.Exception.Message))"
    } finally {
        $client.Close()
    }
}
