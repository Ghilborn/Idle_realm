#!/bin/bash
# The full check for Linux machines without PowerShell (cloud sessions): the same as `tools/check.ps1 -Full`, more
# simply. It (1) imports the project, (2) runs every test in JOBS processes, shared out by last time's test times
# (tests/test_times.txt), the "together" prefixes of tests/test_tiers.json in one process, and (3) boots a fresh game
# into a scratch save, then boots again to load it after two hours away. It fails on any failed test, a test that
# did not report back, a process that exited badly, or a script error in any output.
#
#   GODOT=/path/to/godot JOBS=4 bash tools/check.sh [--only=text] [--noimport] [--noboot]
set -u
cd "$(dirname "$0")/.."
GODOT=${GODOT:-godot}
JOBS=${JOBS:-4}
TIMEOUT=${TIMEOUT:-2400}
TMP=build/check_linux
rm -rf "$TMP" && mkdir -p "$TMP"
ONLY=""
IMPORT=1
BOOT=1
for a in "$@"; do
  case "$a" in
    --only=*) ONLY="${a#--only=}" ;;
    --noimport) IMPORT=0 ;;
    --noboot) BOOT=0 ;;
  esac
done
ERR='SCRIPT ERROR|Parse Error|^ERROR:|Failed to load script'
# The errors in a log without Godot's own noise, as in check.ps1: the renderer without a screen, and what is in memory when a run closes.
real_errors() {
  awk -v err="$ERR" '
    held != "" { if ($0 !~ /^[ \t]+at: .*(servers\/rendering\/dummy\/|core\/templates\/(rid_owner|paged_allocator)\.h)/) print held; held = "" }
    $0 ~ err { if ($0 ~ /^ERROR: .*(leaked at exit|still in use at exit|in use exist at exit)|^ERROR: BUG: Unreferenced static string/) next
      if ($0 ~ /^ERROR:/) held = $0; else print }
    END { if (held != "") print held }' "$1"
}
failed=0

if [ $IMPORT = 1 ]; then
  echo "== Import =="
  timeout "$TIMEOUT" "$GODOT" --headless --path . --import > "$TMP/import.out" 2>&1
  if grep -E "$ERR" "$TMP/import.out" | grep -qv "NUL character"; then grep -E "$ERR" "$TMP/import.out" | head -20; failed=1; fi
fi

timeout "$TIMEOUT" "$GODOT" --headless --path . --script res://tests/run_tests.gd -- --list > "$TMP/list.txt" 2>&1
python3 -I - "$TMP/list.txt" "$JOBS" "$ONLY" > "$TMP/shards.txt" <<'EOF'
import json, re, sys
lst, jobs, only = sys.argv[1], int(sys.argv[2]), sys.argv[3]
names = {}
for l in open(lst, encoding="utf-8", errors="replace"):
    p = l.rstrip("\n").split("\t")
    if len(p) >= 5 and p[0] == "TEST":
        names[int(p[1])] = p[4]
times = {}
for l in open("tests/test_times.txt", encoding="utf-8-sig"):
    p = l.rstrip("\n").split("\t", 1)
    if len(p) == 2:
        try:
            times[p[1]] = float(p[0])
        except ValueError:
            pass
tiers = json.load(open("tests/test_tiers.json", encoding="utf-8-sig"))
sel = [i for i in sorted(names) if not only or only in names[i]]
units, grouped = [], {}
for i in sel:
    pre = next((p for p in tiers.get("together", []) if names[i].startswith(p)), None)
    c = times.get(names[i], 10.0)
    if pre:
        if pre not in grouped:
            grouped[pre] = [[], 0.0]
            units.append(grouped[pre])
        grouped[pre][0].append(i)
        grouped[pre][1] += c
    else:
        units.append([[i], c])
shards = [[[], 0.0] for _ in range(jobs)]
for u in sorted(units, key=lambda u: -u[1]):
    s = min(shards, key=lambda s: s[1])
    s[0] += u[0]
    s[1] += u[1]
for s in shards:
    print(",".join(map(str, s[0])) + "\t%.0f" % s[1])
print("TOTAL\t%d" % len(sel), file=sys.stderr)
EOF
n=$(awk -F'\t' '$1!=""' "$TMP/shards.txt" | wc -l)
total=$(python3 -c "import sys;print(sum(len(l.split('\t')[0].split(',')) for l in open('$TMP/shards.txt') if l.split('\t')[0]))")
echo "== Running $total tests in $n processes =="
pids=()
i=0
while IFS=$'\t' read -r pick secs; do
  [ -z "$pick" ] && continue
  echo "  shard $i: about $((secs / 60)) min"
  timeout "$TIMEOUT" "$GODOT" --headless --path . --script res://tests/run_tests.gd -- --pick="$pick" > "$TMP/tests$i.out" 2>&1 &
  pids+=($!)
  i=$((i + 1))
done < "$TMP/shards.txt"

if [ $BOOT = 1 ] && [ -z "$ONLY" ]; then
  ( timeout "$TIMEOUT" "$GODOT" --headless --path . --quit-after 300 -- --save-file=check.dat --new > "$TMP/boot.out" 2>&1
    timeout "$TIMEOUT" "$GODOT" --headless --path . --quit-after 300 -- --save-file=check.dat --away=7200 >> "$TMP/boot.out" 2>&1 ) &
  bootpid=$!
fi

k=0
for p in "${pids[@]}"; do
  wait "$p"
  code=$?
  if [ $code != 0 ]; then echo "  [tests$k] exited with code $code"; tail -n 12 "$TMP/tests$k.out"; failed=1; fi
  k=$((k + 1))
done
cat "$TMP"/tests*.out > "$TMP/all.out"
pass=$(grep -cE '^\s+PASS\s+#' "$TMP/all.out")
fail=$(grep -cE '^\s+FAIL\s+#' "$TMP/all.out")
echo "== $pass passed, $fail failed (of $total) =="
grep -E '^\s+FAIL\s+#' "$TMP/all.out"
grep -E '^\s+\[' "$TMP/all.out" | head -40
if [ "$fail" != 0 ] || [ $((pass + fail)) -lt "$total" ]; then failed=1; fi
if [ -n "$(real_errors "$TMP/all.out")" ]; then real_errors "$TMP/all.out" | head -30; failed=1; fi

if [ $BOOT = 1 ] && [ -z "$ONLY" ]; then
  wait "$bootpid" || { echo "  boot exited badly"; failed=1; }
  if [ -n "$(real_errors "$TMP/boot.out")" ]; then real_errors "$TMP/boot.out" | head -30; failed=1; else echo "  booted cleanly"; fi
fi
if [ $failed = 0 ]; then echo "CHECK PASSED"; else echo "CHECK FAILED"; exit 1; fi
