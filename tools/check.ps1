# Runs the automated checks for Idle Realm. Exit code 0 = everything that ran passed.
#   powershell -ExecutionPolicy Bypass -File tools\check.ps1            # affected (default): the tests a change can touch
#   powershell -ExecutionPolicy Bypass -File tools\check.ps1 -Smoke     # smoke: only the quick tests, plus the boots
#   powershell -ExecutionPolicy Bypass -File tools\check.ps1 -Full      # full: every test plus the boots (before a push)
#   powershell -ExecutionPolicy Bypass -File tools\check.ps1 -Quick     # every test, no boots
#   powershell -ExecutionPolicy Bypass -File tools\check.ps1 -Only "quest,tavern"   # the tests whose name holds a text
#   python tools\test_select.py --list <list> --explain <file ...>      # what a change to these files would run
# Options: -Jobs N (parallel test processes), -Import (re-import first; needed after adding a class_name script; on for
# the affected and full checks), -TimeoutMin N (kill a test process after N minutes), -Base <ref> (what "changed" is
# measured against, default main), -Budget N (minutes for the tests that reach a change only through shared helpers),
# -ColdCache (a fresh world cache for this run, as before December 2026).
#
# Tiers (settings in tests/test_tiers.json, the picking in tools/test_select.py):
#   smoke     every test that took at most smoke_max_sec last time (and any new test).
#   affected  smoke + the tests whose own code names a changed file (a changed data file, image or shader counts as a
#             change to the scripts that name it; a changed test function picks its tests) + recent failures + the
#             tests that reach a change only through the runner's shared helpers, cheapest first within -Budget.
#             It lists what it picked and why, and what it left for the full check.
#   full      everything. Run it before every push to origin/main.
#
# Making a world takes 30-50 s, so the tests share them through a world cache (env IDLEREALM_TEST_CACHE, see
# WorldCache.shared), kept between runs in .godot/test_worlds: a cache file's name holds its key (data files and world
# scripts hashed), so a change to them starts new files; files unused for 14 days are removed. The usual seeds are
# warmed first (tools/warm_test_cache.gd; a warm seed is skipped). The tests that must see a world made from nothing
# never use it.
#
# The tests are split across several Godot processes, balanced by how long each took last time (tests/test_times.txt),
# while the boot checks run beside them. Each run adds its results to build/test_history.tsv (recent failures are
# always re-run by the affected check) and where each test's time went to build/test_profile.txt.
param(
    [switch]$Quick,
    [switch]$Full,
    [switch]$Smoke,
    [string]$Only = '',
    [int]$Jobs = 8,
    [int]$TimeoutMin = 40,
    [string]$WarmSeeds = '4242,7,1618,555,77,42,808,12,31',
    [string]$Base = 'main',
    [double]$Budget = -1,
    [switch]$ColdCache,
    [switch]$Import
)
$ErrorActionPreference = 'Continue'
$godot = 'C:\Godot\Godot_v4.7.2-stable_win64_console.exe'
$project = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$timesFile = Join-Path $project 'tests\test_times.txt'
$tiersFile = Join-Path $project 'tests\test_tiers.json'
$buildDir = Join-Path $project 'build'
$tmp = Join-Path ([System.IO.Path]::GetTempPath()) ('idlerealm_check_' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force $tmp, $buildDir | Out-Null
$failed = $false
$errPattern = 'SCRIPT ERROR|Parse Error|^ERROR:|Failed to load script'
# Godot's own noise, which says nothing about the game and does not fail a check (owner, 28 December): what the renderer without a
# screen prints (servers/rendering/dummy and its handles), and what is still in memory when a run closes.
$noiseText = '^ERROR: .*(leaked at exit|still in use at exit|in use exist at exit)|^ERROR: BUG: Unreferenced static string|^ERROR: unimplemented base type encountered in renderer scene cull|^ERROR: Condition "vertices\.is_empty\(\)" is true\. Returning: Ref<TriangleMesh>'
$noiseFrom = '^\s+at: .*(servers/rendering/dummy/|core/templates/rid_owner\.h|core/templates/paged_allocator\.h)'
$started = Get-Date
$mode = if ($Only -ne '') { 'only' } elseif ($Full) { 'full' } elseif ($Quick) { 'quick' } elseif ($Smoke) { 'smoke' } else { 'affected' }
$tiers = @{ smoke_max_sec = 10; budget_min = 5; warn_sec = 120 }
if (Test-Path $tiersFile) {
    $j = Get-Content -Raw $tiersFile | ConvertFrom-Json
    foreach ($p in $j.PSObject.Properties) { $tiers[$p.Name] = $p.Value }
}
if ($Budget -ge 0) { $tiers['budget_min'] = $Budget }

# The world cache: kept between runs, or fresh for this run (-ColdCache).
if ($ColdCache) {
    $env:IDLEREALM_TEST_CACHE = Join-Path $tmp 'worldcache'
} else {
    $env:IDLEREALM_TEST_CACHE = Join-Path $project '.godot\test_worlds'
    New-Item -ItemType Directory -Force $env:IDLEREALM_TEST_CACHE | Out-Null
    Get-ChildItem $env:IDLEREALM_TEST_CACHE -File | Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-14) -or $_.Name -like '*.tmp' } |
        Remove-Item -Force -ErrorAction SilentlyContinue
}

function Test-Output([string]$label, [string[]]$lines) {
    # Godot prints script problems as "SCRIPT ERROR", "Parse Error" or "ERROR:" lines.
    $errors = @()
    $noise = 0
    for ($i = 0; $i -lt $lines.Count; $i++) {
        if ($lines[$i] -notmatch $errPattern) { continue }
        if ($lines[$i] -match $noiseText -or ($lines[$i] -match '^ERROR:' -and $i + 1 -lt $lines.Count -and $lines[$i + 1] -match $noiseFrom)) { $noise++ } else { $errors += $lines[$i] }
    }
    if ($noise -gt 0) { Write-Host "  [$label] $noise messages of Godot's own left out (renderer without a screen, closing)" -ForegroundColor DarkGray }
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

if ($Import -or $mode -eq 'affected' -or $mode -eq 'full') {
    Write-Host '== Importing project ==' -ForegroundColor Cyan
    $out = & $godot --headless --path $project --import 2>&1 | ForEach-Object { "$_" }
    if (-not (Test-Output 'import' $out)) { $failed = $true }
}

# --- Warm the world cache: the usual seeds (a warm one is skipped), a few per process, all at once -------------
if ($WarmSeeds -ne '') {
    $seedList = @($WarmSeeds -split ',')
    $warmProcs = @()
    $n = [Math]::Min($Jobs, $seedList.Count)
    for ($i = 0; $i -lt $n; $i++) {
        $mine = @(); for ($j = $i; $j -lt $seedList.Count; $j += $n) { $mine += $seedList[$j] }
        $warmProcs += @{ name = "warm$i"; p = (Start-Godot "warm$i" @('--headless', '--path', $project, '--script', 'res://tools/warm_test_cache.gd', '--', ('--seeds=' + ($mine -join ',')))) }
    }
    # The runner lists its tests meanwhile (their numbers are what --pick= takes).
    $lister = Start-Godot 'list' @('--headless', '--path', $project, '--script', 'res://tests/run_tests.gd', '--', '--list')
    Write-Host ("== Warming the world cache ({0} seeds) ==" -f $seedList.Count) -ForegroundColor Cyan
    Wait-Godot $warmProcs 10
    $warmed = 0
    foreach ($pr in $warmProcs) {
        $lines = Read-Godot $pr.name
        $warmed += @($lines | Where-Object { $_ -match '^warmed seed' }).Count
        if (($pr.p.ExitCode -ne 0) -or -not (Test-Output $pr.name $lines)) { $failed = $true; Show-ExitFailure $pr.name $pr.p.ExitCode $lines }
    }
    Write-Host ("  {0} made, {1} warm already" -f $warmed, ($seedList.Count - $warmed))
} else {
    $lister = Start-Godot 'list' @('--headless', '--path', $project, '--script', 'res://tests/run_tests.gd', '--', '--list')
}
Wait-Godot @(@{ name = 'list'; p = $lister }) 5
$listLines = Read-Godot 'list'
$listFile = Join-Path $tmp 'tests.txt'
$listLines | Set-Content -Encoding utf8 $listFile
$names = @{}
foreach ($l in $listLines) { if ($l -match '^TEST\t(\d+)\t[^\t]*\t[^\t]*\t(.+)$') { $names[[int]$Matches[1]] = $Matches[2] } }
$count = $names.Count
if ($count -eq 0 -or -not (Test-Output 'list' $listLines)) {
    Write-Host 'The test runner could not list its tests:' -ForegroundColor Red
    $listLines | Select-Object -Last 20 | ForEach-Object { Write-Host "  $_" -ForegroundColor Red }
    Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
    Write-Host 'CHECK FAILED' -ForegroundColor Red; exit 1
}

# --- Pick the tests --------------------------------------------------------------------------------------------
# Known times (name -> seconds) from earlier runs; a test with no time yet counts as 5 s.
$known = @{}
if (Test-Path $timesFile) {
    foreach ($line in Get-Content $timesFile) {
        if ($line -match '^([\d.]+)\t(.+)$') { $known[$Matches[2]] = [double]::Parse($Matches[1], [Globalization.CultureInfo]::InvariantCulture) }
    }
}
function Get-Cost([int]$i) { if ($known.ContainsKey($names[$i])) { $known[$names[$i]] } else { 5.0 } }
$all = @(0..($count - 1))
$selected = $all
$deferred = @()
switch ($mode) {
    'only' {
        $words = @($Only.ToLower() -split ',' | ForEach-Object { $_.Trim() } | Where-Object { $_ })
        $selected = @($all | Where-Object { $nm = $names[$_].ToLower(); @($words | Where-Object { $nm.Contains($_) }).Count -gt 0 })
        Write-Host ("== {0} of {1} tests match -Only ==" -f $selected.Count, $count) -ForegroundColor Cyan
    }
    'smoke' {
        $selected = @($all | Where-Object { -not $known.ContainsKey($names[$_]) -or $known[$names[$_]] -le [double]$tiers['smoke_max_sec'] })
        Write-Host ("== Smoke check: {0} of {1} tests (those under {2} s) ==" -f $selected.Count, $count, $tiers['smoke_max_sec']) -ForegroundColor Cyan
    }
    'affected' {
        $py = Get-Command python -ErrorAction SilentlyContinue
        $pick = $null
        if ($py) {
            $json = & python -I (Join-Path $project 'tools\test_select.py') --list $listFile --base $Base --jobs $Jobs `
                --budget $tiers['budget_min'] 2>&1 | Out-String
            try { $pick = $json | ConvertFrom-Json } catch { Write-Host "test_select.py failed:`n$json" -ForegroundColor Red }
        } else {
            Write-Host 'python not found: running every test' -ForegroundColor Yellow
        }
        if ($pick -ne $null) {
            $why = @{}
            foreach ($p in $pick.selected.PSObject.Properties) { $why[[int]$p.Name] = $p.Value }
            $selected = @($all | Where-Object { $why.ContainsKey($_) })
            $deferred = @($pick.deferred.PSObject.Properties | ForEach-Object { [int]$_.Name })
            $secs = ($selected | ForEach-Object { Get-Cost $_ } | Measure-Object -Sum).Sum
            Write-Host ("== Affected check: {0} of {1} tests, about {2:N0} min on {3} processes ({4} changed files since {5}) ==" -f `
                $selected.Count, $count, ($secs / 60 / $Jobs), $Jobs, @($pick.changed).Count, $Base) -ForegroundColor Cyan
            $smokeN = @($selected | Where-Object { $why[$_] -eq 'smoke' }).Count
            Write-Host ("  {0} smoke tests; picked for the change:" -f $smokeN)
            $selected | Where-Object { $why[$_] -ne 'smoke' } | Sort-Object { -(Get-Cost $_) } | ForEach-Object {
                Write-Host ("    #{0,-3} {1,6:N1}s  {2}  [{3}]" -f $_, (Get-Cost $_), $names[$_], $why[$_])
            }
            if ($deferred.Count -gt 0) {
                $dsecs = ($deferred | ForEach-Object { Get-Cost $_ } | Measure-Object -Sum).Sum
                Write-Host ("  left for the full check (over the {0}-min budget, {1:N0} s): {2}" -f $tiers['budget_min'], $dsecs, `
                    (($deferred | ForEach-Object { $names[$_] }) -join '; ')) -ForegroundColor DarkGray
            }
        }
    }
    default { Write-Host ("== {0} check: all {1} tests ==" -f (Get-Culture).TextInfo.ToTitleCase($mode), $count) -ForegroundColor Cyan }
}

# Longest first, each to the least-loaded process.
$shards = @()
for ($i = 0; $i -lt $Jobs; $i++) { $shards += , @{ load = 0.0; tests = New-Object System.Collections.ArrayList } }
# Tests that share an expensive static cache (tests/test_tiers.json "together": name prefixes) go to one process as a unit,
# so that the cache is made once, not once per process.
$units = @()
$grouped = @{}
foreach ($t in $selected) {
    $prefix = @($tiers['together']) | Where-Object { $_ -and $names[$t].StartsWith($_) } | Select-Object -First 1
    if ($prefix) {
        if (-not $grouped.ContainsKey($prefix)) { $grouped[$prefix] = @{ tests = @(); cost = 0.0 }; $units += , $grouped[$prefix] }
        $grouped[$prefix].tests += $t
        $grouped[$prefix].cost += (Get-Cost $t)
    } else {
        $units += , @{ tests = @($t); cost = (Get-Cost $t) }
    }
}
foreach ($u in ($units | Sort-Object { -$_.cost })) {
    $s = $shards | Sort-Object { $_.load } | Select-Object -First 1
    foreach ($t in $u.tests) { $s.tests.Add($t) | Out-Null }
    $s.load += $u.cost
}

Write-Host ("== Running tests ({0} at once) ==" -f $Jobs) -ForegroundColor Cyan
$procs = @()
for ($i = 0; $i -lt $Jobs; $i++) {
    if ($shards[$i].tests.Count -eq 0) { continue }
    $userArgs = @('--', ('--pick=' + ($shards[$i].tests -join ',')))
    $procs += @{ name = "tests$i"; p = (Start-Godot "tests$i" (@('--headless', '--path', $project, '--script', 'res://tests/run_tests.gd') + $userArgs)) }
}

# --- Boot checks, alongside -----------------------------------------------------------------
# Boot a fresh game into a scratch save, then boot again to load it and catch up on two
# pretend hours away. The player's own save is never touched. (One after the other.)
$boot = $null
if ($mode -ne 'quick' -and $mode -ne 'only') {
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
$prof = @()
foreach ($pr in $procs) {
    $lines = Read-Godot $pr.name
    foreach ($l in $lines) {
        if ($l -match '^\s+(PASS|FAIL)\s+#(\d+)\s+([\d.]+)s\s+(.*)$') {
            $timing += [pscustomobject]@{ i = [int]$Matches[2]; s = [double]$Matches[3]; name = $Matches[4]; ok = ($Matches[1] -eq 'PASS') }
            if ($Matches[1] -eq 'PASS') { $passed++ } else { $failedTests += $Matches[4] }
        } elseif ($l -match '^\s+PROF\s+#(\d+)\s+(.*)$') {
            $prof += [pscustomobject]@{ i = [int]$Matches[1]; text = $Matches[2] }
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
if ($ran -lt $selected.Count) {
    $got = @{}; foreach ($t in $timing) { $got[$t.i] = $true }
    Write-Host ("Only {0} of {1} tests reported back (a test process crashed?); missing: {2}" -f $ran, $selected.Count, `
        (($selected | Where-Object { -not $got.ContainsKey($_) } | ForEach-Object { $names[$_] }) -join '; ')) -ForegroundColor Red
    $failed = $true
}
if ($failedTests.Count -gt 0) {
    $failed = $true
    $failedTests | ForEach-Object { Write-Host "  FAIL  $_" -ForegroundColor Red }
}
Write-Host ("  {0} tests passed, {1} failed, {2} checks" -f $passed, $failedTests.Count, $checks)
$timing | Sort-Object s -Descending | Select-Object -First 5 | ForEach-Object { Write-Host ("  slowest: {0,6:N1}s  {1}" -f $_.s, $_.name) }
# Time budget: a test with no time before that took over smoke_max_sec, and any test over warn_sec.
foreach ($t in $timing) {
    if (-not $known.ContainsKey($t.name) -and $t.s -gt [double]$tiers['smoke_max_sec']) {
        Write-Host ("  new test over the {0} s budget ({1:N0} s): {2} - make it cheaper, or say why in tests/test_tiers.json 'slow_ok'" -f `
            $tiers['smoke_max_sec'], $t.s, $t.name) -ForegroundColor Yellow
    } elseif ($t.s -gt [double]$tiers['warn_sec'] -and @($tiers['slow_ok']) -notcontains $t.name) {
        Write-Host ("  over {0} s ({1:N0} s): {2}" -f $tiers['warn_sec'], $t.s, $t.name) -ForegroundColor DarkYellow
    }
}
# Where each test's time went (worlds from scratch / from the cache, hero simulation, the rest): build/test_profile.txt.
if ($prof.Count -gt 0) {
    $secsOf = @{}; foreach ($t in $timing) { $secsOf[$t.i] = $t.s }
    $prof | Sort-Object { -$secsOf[$_.i] } | ForEach-Object {
        ('{0,7:N1}s  {1,-66}  {2}' -f $secsOf[$_.i], $_.text, $names[$_.i])
    } | Set-Content -Encoding utf8 (Join-Path $buildDir 'test_profile.txt')
}
# History (build/test_history.tsv): date, commit, mode, PASS/FAIL, test, seconds.
$commit = (& git -C $project rev-parse --short HEAD 2>$null)
$stamp = (Get-Date).ToString('s')
$timing | ForEach-Object {
    "{0}`t{1}`t{2}`t{3}`t{4}`t{5}" -f $stamp, $commit, $mode, $(if ($_.ok) { 'PASS' } else { 'FAIL' }), $_.name,
        $_.s.ToString('0.0', [Globalization.CultureInfo]::InvariantCulture)
} | Add-Content -Encoding utf8 (Join-Path $buildDir 'test_history.tsv')
# Remember the times for balancing next run (keep old ones for tests that didn't run), in test order.
foreach ($t in $timing) { $known[$t.name] = $t.s }
if ($known.Count -gt 0) {
    $all | ForEach-Object { $names[$_] } | Where-Object { $known.ContainsKey($_) } | ForEach-Object {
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
Write-Host ("{0} check took {1:N0} s" -f $mode, ((Get-Date) - $started).TotalSeconds)
if ($mode -eq 'affected' -and $deferred.Count -gt 0 -and -not $failed) {
    Write-Host ("  ({0} related tests were left for the full check: run -Full before pushing)" -f $deferred.Count) -ForegroundColor DarkGray
}
if ($failed) { Write-Host 'CHECK FAILED' -ForegroundColor Red; exit 1 }
Write-Host 'CHECK PASSED' -ForegroundColor Green
