# Runs all automated checks for Idle Realm. Exit code 0 = everything passed.
#   powershell -ExecutionPolicy Bypass -File tools\check.ps1                # fast check: the quick tests, plus the slow ones
#                                                                           # that mention a file changed since main, plus the boots
#   powershell -ExecutionPolicy Bypass -File tools\check.ps1 -Full          # everything: every test plus the boots
#   powershell -ExecutionPolicy Bypass -File tools\check.ps1 -Quick         # every test, no boots
#   powershell -ExecutionPolicy Bypass -File tools\check.ps1 -Only "quest,tavern"   # some tests
# Options: -Jobs N (parallel test processes), -Import (re-import first; needed after
# adding a class_name script; on by default for a full check), -TimeoutMin N (kill a test process after N minutes).
#
# Making a world takes 30-50 s, so the tests share them: a test-run world cache (env IDLEREALM_TEST_CACHE, a folder
# made fresh for each run, see WorldCache.shared) is filled by a warm-up of the usual seeds first (tools/warm_test_cache.gd)
# and by every long test as it ends. The tests that must see a world made from nothing never use it.
#
# The tests are split across several Godot processes at once, balanced by how long each took
# last time (tests/test_times.txt, rewritten after every run), while the boot checks run beside
# them.
param(
    [switch]$Quick,
    [switch]$Full,
    [double]$SlowSec = 60,  # a test that took longer than this last time is "slow" (the fast check runs it only when related to a change)
    [string]$Only = '',
    [int]$Jobs = 8,
    [int]$TimeoutMin = 40,
    [string]$WarmSeeds = '4242,7,1618,555,77,42,808,12,31',
    [switch]$Import
)
$ErrorActionPreference = 'Continue'
$godot = 'C:\Godot\Godot_v4.7.2-stable_win64_console.exe'
$project = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$timesFile = Join-Path $project 'tests\test_times.txt'
$tmp = Join-Path ([System.IO.Path]::GetTempPath()) ('idlerealm_check_' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force $tmp | Out-Null
$failed = $false
$env:IDLEREALM_TEST_CACHE = Join-Path $tmp 'worldcache'
$errPattern = 'SCRIPT ERROR|Parse Error|^ERROR:|Failed to load script'
$started = Get-Date

function Test-Output([string]$label, [string[]]$lines) {
    # Godot prints script problems as "SCRIPT ERROR", "Parse Error" or "ERROR:" lines.
    $errors = $lines | Where-Object { $_ -match $errPattern }
    if ($errors) {
        Write-Host "[$label] errors found:" -ForegroundColor Red
        $errors | Select-Object -First 30 | ForEach-Object { Write-Host "  $_" -ForegroundColor Red }
        return $false
    }
    return $true
}

function Show-ExitFailure([string]$name, [int]$code, [string[]]$lines) {
    # A test process that exits with a non-zero code failed, even when every test passed (e.g. -1073741819 =
    # 0xC0000005, an access violation at exit). Show where it ended, and which tests it had run.
    Write-Host ("  [{0}] exited with code {1}; last output:" -f $name, $code) -ForegroundColor Red
    $lines | Select-Object -Last 12 | ForEach-Object { Write-Host "    | $_" -ForegroundColor Red }
    $lines | Where-Object { $_ -match 'Crash|signal|BACKTRACE|\[\d+\] [0-9a-f]+ \(' } | Select-Object -First 30 | ForEach-Object { Write-Host "    ! $_" -ForegroundColor Red }
    $ids = $lines | ForEach-Object { if ($_ -match '^\s+(PASS|FAIL)\s+#(\d+)') { $Matches[2] } }
    Write-Host ("    tests run (numbers, for --pick=): {0}" -f ($ids -join ',')) -ForegroundColor Red
}

function Start-Godot([string]$name, [string[]]$argList) {
    $quoted = $argList | ForEach-Object { if ($_ -match '[\s,]') { '"' + $_ + '"' } else { $_ } }
    $p = Start-Process -FilePath $godot -ArgumentList $quoted -NoNewWindow -PassThru `
        -RedirectStandardOutput (Join-Path $tmp "$name.out") -RedirectStandardError (Join-Path $tmp "$name.err")
    $null = $p.Handle  # (without this PowerShell forgets the exit code)
    return $p
}

# Waits for the processes; one still going after `minutes` is killed (and its exit code says so).
function Wait-Godot($list, [int]$minutes) {
    $deadline = (Get-Date).AddMinutes($minutes)
    foreach ($pr in $list) {
        $left = [int][Math]::Max(1, ($deadline - (Get-Date)).TotalMilliseconds)
        if (-not $pr.p.WaitForExit($left)) {
            Write-Host "  [$($pr.name)] timed out after $minutes min: killed" -ForegroundColor Red
            taskkill /PID $pr.p.Id /T /F | Out-Null
            $pr.p.WaitForExit()
            $script:failed = $true
        }
    }
}

function Read-Godot([string]$name) {
    $lines = @()
    foreach ($ext in 'out', 'err') {
        $f = Join-Path $tmp "$name.$ext"
        if (Test-Path $f) { $lines += Get-Content -Encoding UTF8 $f }
    }
    return $lines
}

if ($Import -or (-not $Quick -and $Only -eq '')) {
    Write-Host '== Importing project ==' -ForegroundColor Cyan
    $out = & $godot --headless --path $project --import 2>&1 | ForEach-Object { "$_" }
    if (-not (Test-Output 'import' $out)) { $failed = $true }
}

# --- Warm the test-run world cache: the usual seeds, a few worlds per process, all at once -------------
if ($WarmSeeds -ne '') {
    $seedList = @($WarmSeeds -split ',')
    $warmProcs = @()
    $n = [Math]::Min($Jobs, $seedList.Count)
    for ($i = 0; $i -lt $n; $i++) {
        $mine = @(); for ($j = $i; $j -lt $seedList.Count; $j += $n) { $mine += $seedList[$j] }
        $warmProcs += @{ name = "warm$i"; p = (Start-Godot "warm$i" @('--headless', '--path', $project, '--script', 'res://tools/warm_test_cache.gd', '--', ('--seeds=' + ($mine -join ',')))) }
    }
    Write-Host ("== Warming the world cache ({0} seeds) ==" -f $seedList.Count) -ForegroundColor Cyan
    Wait-Godot $warmProcs 10
    foreach ($pr in $warmProcs) {
        $lines = Read-Godot $pr.name
        if (($pr.p.ExitCode -ne 0) -or -not (Test-Output $pr.name $lines)) { $failed = $true; Show-ExitFailure $pr.name $pr.p.ExitCode $lines }
    }
}

# --- Share the tests out --------------------------------------------------------------------
# The tests, in the order run_tests.gd runs them (their numbers are positions in this list).
$names = @(Select-String -Path (Join-Path $project 'tests\run_tests.gd') -Pattern '^\s*_run\("([^"]+)"' | ForEach-Object { $_.Matches[0].Groups[1].Value })
$count = $names.Count
# Known times (name -> seconds) from earlier runs; a test with no time yet counts as 5 s.
$known = @{}
if (Test-Path $timesFile) {
    foreach ($line in Get-Content $timesFile) {
        if ($line -match '^([\d.]+)\t(.+)$') { $known[$Matches[2]] = [double]::Parse($Matches[1], [Globalization.CultureInfo]::InvariantCulture) }
    }
}
function Get-Cost([int]$i) { if ($known.ContainsKey($names[$i])) { $known[$names[$i]] } else { 5.0 } }
# The fast check leaves out the slow tests (over $SlowSec s last time) unless they are related to what changed since main:
# a changed script's class name (or file name), or a data file's name, appears in the test's own code (its run_tests.gd
# function or tests/test_*.gd file). Related is a good guess, not a proof: -Full runs everything. Every skipped test is listed.
$selected = @(0..($count - 1))
$fast = (-not $Full) -and (-not $Quick) -and ($Only -eq '')
if ($fast) {
    Push-Location $project
    $changed = @(& git diff --name-only main 2>$null) + @(& git ls-files -o --exclude-standard 2>$null)
    Pop-Location
    $tokens = @()
    foreach ($f in $changed) {
        if ($f -match '\.(gd|json|tscn)$' -and $f -notmatch '^(docs|tests/test_times)') {
            $tokens += [IO.Path]::GetFileNameWithoutExtension($f)
            if ($f -like '*.gd' -and (Test-Path (Join-Path $project $f))) {
                $cn = Select-String -Path (Join-Path $project $f) -Pattern '^class_name\s+(\w+)' | Select-Object -First 1
                if ($cn) { $tokens += $cn.Matches[0].Groups[1].Value }
            }
        }
    }
    $tokens = @($tokens | Where-Object { $_.Length -ge 4 -and $_ -ne 'run_tests' } | Sort-Object -Unique)
    $runnerText = Get-Content -Raw (Join-Path $project 'tests\run_tests.gd')
    $bodies = @{}
    foreach ($m in [regex]::Matches($runnerText, '(?ms)^func (\w+)\(.*?(?=^func |\z)')) { $bodies[$m.Groups[1].Value] = $m.Value }
    $fileText = @{}
    $related = @{}
    $runLines = @(Select-String -Path (Join-Path $project 'tests\run_tests.gd') -Pattern '^\s*_run\("([^"]+)",\s*(.*)\)\s*$')
    foreach ($l in $runLines) {
        $nm = $l.Matches[0].Groups[1].Value; $fn = $l.Matches[0].Groups[2].Value
        $text = $fn
        if ($fn -match '^_\w+$' -and $bodies.ContainsKey($fn)) { $text = $bodies[$fn] }
        elseif ($fn -match 'res://tests/(test_\w+\.gd)') {
            $tf = $Matches[1]
            if (-not $fileText.ContainsKey($tf)) { $fileText[$tf] = Get-Content -Raw (Join-Path $project "tests\$tf") }
            $text = $fileText[$tf]
        }
        $text = $text -replace 'WorldCache.shared', 'WorldGenerator.new'  # (the tests' own way of making a world)
        foreach ($tk in $tokens) { if ($text -match ('\b' + [regex]::Escape($tk) + '\b')) { $related[$nm] = $tk; break } }
    }
    $selected = @(0..($count - 1) | Where-Object { (Get-Cost $_) -le $SlowSec -or $related.ContainsKey($names[$_]) })
    $skipped = @(0..($count - 1) | Where-Object { $selected -notcontains $_ })
    Write-Host ("== Fast check: {0} of {1} tests ({2} slow ones skipped; -Full runs them) ==" -f $selected.Count, $count, $skipped.Count) -ForegroundColor Cyan
    Write-Host ("  {0} names from changed files; slow tests kept as related: {1}" -f $tokens.Count, (($selected | Where-Object { (Get-Cost $_) -gt $SlowSec } | ForEach-Object { $names[$_] + ' [' + $related[$names[$_]] + ']' }) -join '; '))
    Write-Host ("  skipped: " + (($skipped | ForEach-Object { $names[$_] }) -join '; ')) -ForegroundColor DarkGray
}
# Longest first, each to the least-loaded process.
$shards = @()
for ($i = 0; $i -lt $Jobs; $i++) { $shards += , @{ load = 0.0; tests = New-Object System.Collections.ArrayList } }
foreach ($t in ($selected | Sort-Object { -(Get-Cost $_) })) {
    $s = $shards | Sort-Object { $_.load } | Select-Object -First 1
    $s.tests.Add($t) | Out-Null
    $s.load += (Get-Cost $t)
}

Write-Host ("== Running tests ({0} at once) ==" -f $Jobs) -ForegroundColor Cyan
$procs = @()
for ($i = 0; $i -lt $Jobs; $i++) {
    if ($shards[$i].tests.Count -eq 0) { continue }
    $userArgs = @('--', ('--pick=' + ($shards[$i].tests -join ',')))
    if ($Only -ne '') { $userArgs += ('--only=' + $Only) }
    $procs += @{ name = "tests$i"; p = (Start-Godot "tests$i" (@('--headless', '--path', $project, '--script', 'res://tests/run_tests.gd') + $userArgs)) }
}

# --- Boot checks, alongside -----------------------------------------------------------------
# Boot a fresh game into a scratch save, then boot again to load it and catch up on two
# pretend hours away. The player's own save is never touched. (One after the other.)
$boot = $null
if (-not $Quick -and $Only -eq '') {
    $bootScript = Join-Path $tmp 'boot.ps1'
    @"
& '$godot' --headless --path '$project' --quit-after 300 -- --save-file=check.dat --new *>&1 | ForEach-Object { "`$_" }
& '$godot' --headless --path '$project' --quit-after 300 -- --save-file=check.dat --away=7200 *>&1 | ForEach-Object { "`$_" }
"@ | Set-Content -Encoding utf8 $bootScript
    $boot = Start-Process -FilePath 'powershell' -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$bootScript`"") `
        -NoNewWindow -PassThru -RedirectStandardOutput (Join-Path $tmp 'boot.out') -RedirectStandardError (Join-Path $tmp 'boot.err')
    $null = $boot.Handle
}

Wait-Godot $procs $TimeoutMin

# --- Results --------------------------------------------------------------------------------
$passed = 0
$failedTests = @()
$checks = 0
$timing = @()
foreach ($pr in $procs) {
    $lines = Read-Godot $pr.name
    foreach ($l in $lines) {
        if ($l -match '^\s+(PASS|FAIL)\s+#(\d+)\s+([\d.]+)s\s+(.*)$') {
            $timing += [pscustomobject]@{ i = [int]$Matches[2]; s = [double]$Matches[3]; name = $Matches[4] }
            if ($Matches[1] -eq 'PASS') { $passed++ } else { $failedTests += $Matches[4] }
        } elseif ($l -match '^\s+\[') {
            Write-Host $l -ForegroundColor Red
        } elseif ($l -match 'ALL TESTS PASSED \((\d+) checks\)|out of (\d+)$') {
            $checks += [int]("$($Matches[1])$($Matches[2])")
        }
    }
    if ($pr.p.ExitCode -ne 0) { $failed = $true; Show-ExitFailure $pr.name $pr.p.ExitCode $lines }
    $lines | Where-Object { $_ -match 'worker jobs still going' } | ForEach-Object { Write-Host "  [$($pr.name)] $_" -ForegroundColor Yellow }
    if (-not (Test-Output $pr.name $lines)) { $failed = $true }
}
$ran = $passed + $failedTests.Count
if ($Only -eq '' -and $ran -lt $selected.Count) {
    Write-Host ("Only {0} of {1} tests reported back (a test process crashed?)" -f $ran, $selected.Count) -ForegroundColor Red
    $failed = $true
}
if ($failedTests.Count -gt 0) {
    $failed = $true
    $failedTests | ForEach-Object { Write-Host "  FAIL  $_" -ForegroundColor Red }
}
Write-Host ("  {0} tests passed, {1} failed, {2} checks" -f $passed, $failedTests.Count, $checks)
$timing | Sort-Object s -Descending | Select-Object -First 5 | ForEach-Object { Write-Host ("  slowest: {0,6:N1}s  {1}" -f $_.s, $_.name) }
# Remember the times for balancing next run (keep old ones for tests that didn't run).
foreach ($t in $timing) { $known[$t.name] = $t.s }
if ($known.Count -gt 0) {
    $names | Where-Object { $known.ContainsKey($_) } | ForEach-Object {
        $known[$_].ToString('0.0', [Globalization.CultureInfo]::InvariantCulture) + "`t" + $_
    } | Set-Content -Encoding utf8 $timesFile
}

if ($boot -ne $null) {
    Write-Host '== Booting main scene (300 frames), then reloading the save ==' -ForegroundColor Cyan
    if (-not $boot.WaitForExit($TimeoutMin * 60000)) { Write-Host '  boot timed out: killed' -ForegroundColor Red; Get-CimInstance Win32_Process -Filter "ParentProcessId=$($boot.Id)" | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }; taskkill /PID $boot.Id /T /F | Out-Null; $failed = $true }
    $out = Read-Godot 'boot'
    $out | Where-Object { $_ -match 'Idle Realm' } | ForEach-Object { Write-Host "  $_" }
    if (-not (Test-Output 'boot' $out)) { $failed = $true } else { Write-Host '  booted cleanly' }
}

Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
Write-Host ("Took {0:N0} s" -f ((Get-Date) - $started).TotalSeconds)
if ($failed) { Write-Host 'CHECK FAILED' -ForegroundColor Red; exit 1 }
Write-Host 'CHECK PASSED' -ForegroundColor Green
