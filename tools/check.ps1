# Runs all automated checks for Idle Realm. Exit code 0 = everything passed.
#   powershell -ExecutionPolicy Bypass -File tools\check.ps1
$ErrorActionPreference = 'Continue'
$godot = 'C:\Godot\Godot_v4.7.2-stable_win64_console.exe'
$project = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$failed = $false

function Test-Output([string]$label, [string[]]$lines) {
    # Godot prints script problems as "SCRIPT ERROR", "Parse Error" or "ERROR:" lines.
    $errors = $lines | Where-Object { $_ -match 'SCRIPT ERROR|Parse Error|^ERROR:|Failed to load script' }
    if ($errors) {
        Write-Host "[$label] errors found:" -ForegroundColor Red
        $errors | ForEach-Object { Write-Host "  $_" -ForegroundColor Red }
        return $false
    }
    return $true
}

Write-Host '== 1/3 Importing project ==' -ForegroundColor Cyan
$out = & $godot --headless --path $project --import 2>&1 | ForEach-Object { "$_" }
if (-not (Test-Output 'import' $out)) { $failed = $true }

Write-Host '== 2/3 Running tests ==' -ForegroundColor Cyan
$out = & $godot --headless --path $project --script res://tests/run_tests.gd 2>&1 | ForEach-Object { "$_" }
$code = $LASTEXITCODE
$out | Where-Object { $_ -notmatch '^Godot Engine v' } | ForEach-Object { Write-Host $_ }
if ($code -ne 0) { $failed = $true }
if (-not (Test-Output 'tests' $out)) { $failed = $true }

Write-Host '== 3/3 Booting main scene (300 frames), then reloading the save ==' -ForegroundColor Cyan
# Boot a fresh game into a scratch save, then boot again to load it and catch up on two
# pretend hours away. The player's own save is never touched.
foreach ($run in @(@('--save-file=check.dat', '--new'), @('--save-file=check.dat', '--away=7200'))) {
    $out = & $godot --headless --path $project --quit-after 300 -- $run 2>&1 | ForEach-Object { "$_" }
    $out | Where-Object { $_ -match 'Idle Realm' } | ForEach-Object { Write-Host "  $_" }
    if (-not (Test-Output 'boot' $out)) { $failed = $true } else { Write-Host '  booted cleanly' }
}

if ($failed) { Write-Host 'CHECK FAILED' -ForegroundColor Red; exit 1 }
Write-Host 'CHECK PASSED' -ForegroundColor Green
exit 0
