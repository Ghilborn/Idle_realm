"""Hunts for long-range flip-flops: a hero running back and forth between the same two far-apart
spots, cycling the same two tasks. Runs tools/sim_flipflop.gd headless for many seeds, orders and
classes in parallel, and prints ONLY the problems found (plus one summary line), so a check costs
very little to read.

    A:/Tools/blender/5.3/python/bin/python.exe -I tools/flipflop.py [--hours=2] [--seeds=1-8]
        [--orders=free,career:miner] [--classes=fighter,mage] [--min-dist=60] [--jobs=6] [--horse=riding_horse|none] [--verbose]

A flip-flop: the plan destinations go A, B, A, B, A (at least --cycles=2 full round trips) where
A and B are the same spots (within 6 tiles) and at least --min-dist tiles apart. Exit code 1 when
any is found.

It also flags heroes that make no progress (gold, bag, skills and kills all unchanged, from a POS
sample every 30 s of game time):
  STUCK  within --stuck-radius=3 tiles for --stuck-min=15 minutes (stuck on one square, or
         repeating one action that achieves nothing);
  LOOP   within --loop-radius=25 tiles for --loop-min=20 minutes (short-range ping-pong between
         actions, re-planning the same thing over and over);
  IDLE   anywhere for --idle-min=60 minutes (not for scouting orders, whose progress is the map).
Sleep is allowed for up to --sleep-min=120 minutes. `--start=wild` adds runs that begin out in the
country (80-400 tiles from the city) besides the city start (`--start=city,wild`; default city).
"""
import concurrent.futures as cf
import math
import os
import re
import subprocess
import sys

GODOT = r"C:\Godot\Godot_v4.7.2-stable_win64_console.exe"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOISE = re.compile(r"Bested|Slew|slain|defeated|known world|Took \d|saluted|Spotted|Came across|Found ", re.I)
EVENT = re.compile(r"^EVENT ([\d.]+)s (.*)$")
PLAN = re.compile(r"^PLAN ([\d.]+)s (.+?)\|(.*?) cell \((-?\d+), (-?\d+)\) dest (?:\((-?\d+), (-?\d+)\)|<null>|null) act (.*?)(?: why (.*))?$")
POS = re.compile(r"^POS ([\d.]+)s (-?\d+) (-?\d+) (.*?) prog (\S+) act (.*)$")
SLEEP = re.compile(r"sleep|asleep|in bed|lies down|lying", re.I)
DEFAULT_ORDERS = ["free", "career:miner", "career:lumberjack", "combat:kill", "combat:dungeons", "scouting:roam"]


def opts():
    o = {"hours": "2", "seeds": "1-6", "orders": ",".join(DEFAULT_ORDERS), "classes": "fighter,mage,archer",
         "min-dist": "60", "cycles": "2", "stuck-radius": "3", "stuck-min": "15", "loop-radius": "25",
         "loop-min": "20", "idle-min": "60", "sleep-min": "120", "start": "city", "jobs": str(max(2, (os.cpu_count() or 4) - 2)), "verbose": False}
    for a in sys.argv[1:]:
        if a == "--verbose":
            o["verbose"] = True
        elif a.startswith("--") and "=" in a:
            k, v = a[2:].split("=", 1)
            o[k] = v
    lo, _, hi = o["seeds"].partition("-")
    o["seed_list"] = list(range(int(lo), int(hi or lo) + 1))
    return o


def run(seed, order, klass, hours, horse="", start="city"):
    env = dict(os.environ, SIMLOG="1")
    cmd = [GODOT, "--headless", "--path", ROOT, "--script", "res://tools/sim_flipflop.gd", "--",
           f"--order={order}", f"--class={klass}", f"--seed={seed}", f"--hours={hours}"] + ([f"--start={start}"] if start != "city" else []) + ([f"--horse={horse}"] if horse and horse != "none" else [])
    try:
        res = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=1800, errors="replace")
        out = res.stdout
    except subprocess.TimeoutExpired:
        return (seed, order, klass, None, "timeout")
    if "Plan changes:" not in out:  # crashed or quit before the end of the run
        tail = [l for l in (res.stderr + "\n" + out).splitlines() if re.search(r"ERROR|error|crash|signal|SCRIPT", l)][-4:]
        last = [l for l in out.splitlines() if l.startswith(("PLAN", "POS"))][-1:]
        return (seed, order, klass, None, f"ended early (exit {res.returncode}); last: {' / '.join(last)[:160]}; " + " | ".join(t.strip()[:160] for t in tail))
    plans = []
    events = []
    samples = []  # (t, (x, y), plan key, progress, activity)
    for line in out.splitlines():
        ps = POS.match(line)
        if ps:
            samples.append((float(ps.group(1)), (int(ps.group(2)), int(ps.group(3))), ps.group(4), ps.group(5), ps.group(6)))
            continue
        ev = EVENT.match(line)
        if ev:
            events.append((float(ev.group(1)), ev.group(2)))
            continue
        m = PLAN.match(line)
        if not m:
            continue
        t, act, label = float(m.group(1)), m.group(2), m.group(3)
        if m.group(6) is not None:
            dest = (int(m.group(6)), int(m.group(7)))
        else:
            dest = (int(m.group(4)), int(m.group(5)))
        plans.append((t, act, label, dest, m.group(9) or ""))
    return (seed, order, klass, (plans, events, samples), "")


def find(plans, min_dist, cycles):
    """Long-range ping-pong: collapse consecutive plans at the same spot, then look for
    A B A B ... between two spots min_dist apart."""
    spots = []  # (t, dest, act|label, why)
    for t, act, label, dest, why in plans:
        if act in ("Fight", "Flee", "Bandage", "Await boss"):
            continue  # fights come and go wherever the hero is
        if spots and math.dist(spots[-1][1], dest) <= 6:
            continue
        spots.append((t, dest, f"{act}|{label}", why))
    found = []
    need = 2 * cycles + 1
    i = 0
    while i + need <= len(spots):
        a, b = spots[i], spots[i + 1]
        if math.dist(a[1], b[1]) >= min_dist:
            k = 2
            while i + k < len(spots) and math.dist(spots[i + k][1], (a if k % 2 == 0 else b)[1]) <= 6:
                k += 1
            if k >= need:
                found.append({"at": a[0] / 60.0, "n": k, "dist": math.dist(a[1], b[1]), "a": a, "b": b,
                              "span": (spots[i + k - 1][0] - a[0]) / 60.0})
                i += k
                continue
        i += 1
    return found


def no_progress(samples, plans, radius, minutes, sleep_min, label):
    """Stretches with the progress signature unchanged while the hero stays within `radius` tiles of
    where the stretch began (radius None: anywhere). Long sleeps are allowed up to `sleep_min`."""
    found = []
    i = 0
    while i < len(samples):
        t0, c0, _k, p0, _a = samples[i]
        j = i
        while j + 1 < len(samples) and samples[j + 1][3] == p0 and (radius is None or math.dist(samples[j + 1][1], c0) <= radius):
            j += 1
        span = (samples[j][0] - t0) / 60.0
        if span >= minutes:
            win = samples[i:j + 1]
            asleep = sum(1 for w in win if SLEEP.search(w[4])) * 0.5  # minutes asleep
            if span - asleep >= minutes or asleep > sleep_min:
                keys = {}
                for w in win:
                    keys[w[2]] = keys.get(w[2], 0) + 1
                acts = {}
                for w in win:
                    acts[w[4]] = acts.get(w[4], 0) + 1
                replans = sum(1 for p in plans if t0 <= p[0] <= samples[j][0])
                reach = max(math.dist(w[1], c0) for w in win)
                found.append({"kind": label, "at": t0 / 60.0, "span": span, "cell": c0, "reach": reach, "replans": replans,
                              "keys": sorted(keys.items(), key=lambda kv: -kv[1])[:4],
                              "acts": sorted(acts.items(), key=lambda kv: -kv[1])[:3],
                              "whys": [p[4] for p in plans if t0 <= p[0] <= samples[j][0]][-2:]})
            i = j + 1
        else:
            i += 1
    return found


def repeats(events, window=900.0, times=3):
    """The same chore line (fetched a horse, left it...) N times within `window` seconds: a loop
    that never changes the plan, so the plan check can't see it."""
    out = {}
    import re as _re
    for i, (t, text) in enumerate(events):
        if NOISE.search(text):
            continue  # fights and exploring repeat naturally
        key = _re.sub(r"\d+", "#", text)
        same = [tt for tt, x in events[i:] if _re.sub(r"\d+", "#", x) == key and tt - t <= window]
        if len(same) >= times and key not in out:
            out[key] = (t / 60.0, len(same))
    return out


def main():
    o = opts()
    jobs = [(s, order, k, st) for s in o["seed_list"] for order in o["orders"].split(",") for k in o["classes"].split(",") for st in o["start"].split(",")]
    bad = 0
    errors = 0
    with cf.ThreadPoolExecutor(max_workers=int(o["jobs"])) as ex:
        futs = {ex.submit(run, s, order, k, o["hours"], o.get("horse", "riding_horse"), st): st for s, order, k, st in jobs}
        for f in cf.as_completed(futs):
            seed, order, klass, plans, err = f.result()
            if futs[f] != "city":
                klass = f"{klass} start={futs[f]}"
            if plans is not None:
                plans, events, samples = plans
                hits = []
                stuck = no_progress(samples, plans, float(o["stuck-radius"]), float(o["stuck-min"]), float(o["sleep-min"]), "STUCK")
                hits += stuck
                if not stuck:
                    hits += no_progress(samples, plans, float(o["loop-radius"]), float(o["loop-min"]), float(o["sleep-min"]), "LOOP")
                if not hits and not order.startswith("scouting"):
                    hits += no_progress(samples, plans, None, float(o["idle-min"]), float(o["sleep-min"]), "IDLE")
                for h in hits:
                    bad += 1
                    print(f"{h['kind']} seed {seed} {order} {klass}: {h['span']:.0f} min with no progress from {h['at']:.0f} min at {h['cell']}, within {h['reach']:.0f} tiles, {h['replans']} plans")
                    print("    plans: " + ", ".join(f"{k} x{n}" for k, n in h["keys"]))
                    print("    doing: " + ", ".join(f"{a[:60]} x{n}" for a, n in h["acts"]))
                    for w in h["whys"]:
                        print(f"    why: {w[:160]}")
                for key, (at, n) in repeats(events).items():
                    bad += 1
                    print(f"REPEAT seed {seed} {order} {klass}: x{n} in 15 min from {at:.0f} min: {key[:140]}")
            if plans is None or not plans:
                errors += 1
                print(f"ERROR seed {seed} {order} {klass}: {err or 'no plans logged'}")
                continue
            hits = find(plans, float(o["min-dist"]), int(o["cycles"]))
            if o["verbose"]:
                print(f"ok seed {seed} {order} {klass}: {len(plans)} plans, {len(hits)} flip-flops")
            for h in hits:
                bad += 1
                print(f"FLIPFLOP seed {seed} {order} {klass}: {h['n']} legs over {h['span']:.0f} min, {h['dist']:.0f} tiles, from {h['at']:.0f} min")
                print(f"    A {h['a'][2]} at {h['a'][1]}  why: {h['a'][3][:160]}")
                print(f"    B {h['b'][2]} at {h['b'][1]}  why: {h['b'][3][:160]}")
    print(f"SUMMARY {len(jobs)} runs, {bad} flip-flops, {errors} errors")
    sys.exit(1 if bad or errors else 0)


if __name__ == "__main__":
    main()
