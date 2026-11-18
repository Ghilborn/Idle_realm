"""Hunts for long-range flip-flops: a hero running back and forth between the same two far-apart
spots, cycling the same two tasks. Runs tools/sim_flipflop.gd headless for many seeds, orders and
classes in parallel, and prints ONLY the problems found (plus one summary line), so a check costs
very little to read.

    A:/Tools/blender/5.3/python/bin/python.exe -I tools/flipflop.py [--hours=2] [--seeds=1-8]
        [--orders=free,career:miner] [--classes=fighter,mage] [--min-dist=60] [--jobs=6] [--horse=riding_horse|none] [--verbose]

A flip-flop: the plan destinations go A, B, A, B, A (at least --cycles=2 full round trips) where
A and B are the same spots (within 6 tiles) and at least --min-dist tiles apart. Exit code 1 when
any is found.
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
DEFAULT_ORDERS = ["free", "career:miner", "career:lumberjack", "combat:kill", "combat:dungeons", "scouting:roam"]


def opts():
    o = {"hours": "2", "seeds": "1-6", "orders": ",".join(DEFAULT_ORDERS), "classes": "fighter,mage,archer",
         "min-dist": "60", "cycles": "2", "jobs": str(max(2, (os.cpu_count() or 4) - 2)), "verbose": False}
    for a in sys.argv[1:]:
        if a == "--verbose":
            o["verbose"] = True
        elif a.startswith("--") and "=" in a:
            k, v = a[2:].split("=", 1)
            o[k] = v
    lo, _, hi = o["seeds"].partition("-")
    o["seed_list"] = list(range(int(lo), int(hi or lo) + 1))
    return o


def run(seed, order, klass, hours, horse=""):
    env = dict(os.environ, SIMLOG="1")
    cmd = [GODOT, "--headless", "--path", ROOT, "--script", "res://tools/sim_flipflop.gd", "--",
           f"--order={order}", f"--class={klass}", f"--seed={seed}", f"--hours={hours}"] + ([f"--horse={horse}"] if horse and horse != "none" else [])
    try:
        out = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=1800, errors="replace").stdout
    except subprocess.TimeoutExpired:
        return (seed, order, klass, None, "timeout")
    plans = []
    events = []
    for line in out.splitlines():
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
    return (seed, order, klass, (plans, events), "")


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
    jobs = [(s, order, k) for s in o["seed_list"] for order in o["orders"].split(",") for k in o["classes"].split(",")]
    bad = 0
    errors = 0
    with cf.ThreadPoolExecutor(max_workers=int(o["jobs"])) as ex:
        futs = [ex.submit(run, s, order, k, o["hours"], o.get("horse", "riding_horse")) for s, order, k in jobs]
        for f in cf.as_completed(futs):
            seed, order, klass, plans, err = f.result()
            if plans is not None:
                plans, events = plans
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
