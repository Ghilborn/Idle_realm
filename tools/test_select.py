"""Picks the tests to run for a change (tools/check.ps1 runs it for its default "affected" check).

    python tools/test_select.py --list <tests.txt> [--base main] [--jobs 8]
        -> JSON on stdout: {"changed": [...], "selected": {"<n>": "<why>"}, "deferred": {"<n>": "<why>"}, "all": bool}
    python tools/test_select.py --list <tests.txt> --explain scripts/world/roads.gd [more files]
        -> what a change to these files would run, and why (no git)
    python tools/test_select.py --list <tests.txt> --eval 40
        -> what each of the last 40 commits would have run

<tests.txt> is what `run_tests.gd -- --list` prints: "TEST<tab>number<tab>script<tab>method<tab>name" per test.
Settings are in tests/test_tiers.json. Test times come from tests/test_times.txt, failures from build/test_history.tsv.

Which tests a change picks (a static guess: `check.ps1 -Full`, before every push, runs them all):
  smoke     every test that took at most `smoke_max_sec` last time (or has no time yet): always.
  direct    the test's own code names the changed file: its test function and the functions it calls in its own file
            (in run_tests.gd only the helpers few tests share), by class name, autoload, res:// path or file name.
            A changed data file, image or shader counts as a change to each script that names it.
            A changed test file picks the tests whose own code it changed (all of that file's tests when the change is
            outside a function). Always run.
  shared    the change is named only by the runner's shared helpers (_spawn_hero, _simulate, ...) that the test calls.
            Run cheapest first, within `budget_min` minutes on `--jobs` processes; the rest are listed as deferred.
  failed    failed in the last `recent_fail_days` days: always.
project.godot and the files in "everything" pick every test.
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNNER = "tests/run_tests.gd"
CODE_EXT = (".gd", ".tscn", ".tres", ".gdshader")
WORD = re.compile(r"\b[A-Za-z_]\w*\b")
RES_PATH = re.compile(r"res://[^\"'\s)\]}%{,+]*")
FUNC = re.compile(r"^(?:static\s+)?func\s+(\w+)\s*\(")
MEMBER = re.compile(r"^(?:@\w+(?:\([^)]*\))?\s+)*(?:static\s+)?var\s+(\w+)\s*:\s*([A-Z]\w*)", re.M)
DOT_NAME = re.compile(r"\.(\w+)\b")
FILE_NAME = re.compile(r"([\w./-]+\.(?:json|png|webp|gdshader|tscn|tres|txt|csv|wav|ogg))")
DEFAULT_TIERS = {"smoke_max_sec": 10, "budget_min": 5, "recent_fail_days": 14, "shared_helper_tests": 6,
                 "everything": ["project.godot"], "ignore": ["docs/", "reference_art/", "tests/test_times.txt", "tools/"]}


def rel(p):
    p = p.replace("\\", "/")
    return p[2:] if p.startswith("./") else p


def git(*args):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout


def strip_comment(line):
    """The line without its # comment (a # inside a string stays)."""
    q = None
    for i, ch in enumerate(line):
        if q:
            if ch == q and line[i - 1] != "\\":
                q = None
        elif ch in "\"'":
            q = ch
        elif ch == "#":
            return line[:i]
    return line


class Project:
    """Every file of the project, and what each script or scene names."""

    def __init__(self):
        self.files = set(rel(l) for l in git("ls-files", "-co", "--exclude-standard").splitlines() if l.strip())
        self.text = {}
        self.classes = {}
        for f in sorted(self.files):
            if f.endswith(CODE_EXT) and os.path.exists(os.path.join(ROOT, f)):
                with open(os.path.join(ROOT, f), encoding="utf-8", errors="replace") as fh:
                    raw = fh.read().lstrip("﻿")
                lines = raw.splitlines()
                if f.endswith(".gd"):
                    lines = [strip_comment(l) for l in lines]
                self.text[f] = "\n".join(lines)
                m = re.search(r"^class_name\s+(\w+)", raw, re.M)
                if m:
                    self.classes[m.group(1)] = f
        pg = os.path.join(ROOT, "project.godot")
        if os.path.exists(pg):
            with open(pg, encoding="utf-8") as fh:
                for m in re.finditer(r'^(\w+)="\*?res://([^"]+)"', fh.read(), re.M):
                    self.classes.setdefault(m.group(1), m.group(2))  # autoloads
        self.by_base = defaultdict(set)
        for f in self.files:
            self.by_base[os.path.basename(f)].add(f)
        # typed members of the game's scripts ("var roads: Roads"): test code reaches classes through them (g.roads)
        self.members = defaultdict(set)
        for f, txt in self.text.items():
            if f.startswith("scripts/") and f.endswith(".gd"):
                for m in MEMBER.finditer(txt):
                    if m.group(2) in self.classes:
                        self.members[m.group(1)].add(self.classes[m.group(2)])
        self._named = {}
        self._namers = None

    def test_refs(self, text):
        """refs() plus the classes test code reaches through typed members (g.roads -> Roads; a member name typed
        as more than three classes is too common to count)."""
        out = self.refs(text)
        for w in set(DOT_NAME.findall(text)):
            got = self.members.get(w)
            if got and len(got) <= 3:
                out |= got
        return out

    def refs(self, text):
        """The files a piece of code names: class names and autoloads, res:// paths (one cut short, as in
        "res://assets/rendered/layers/%s.png", names every file it starts) and quoted file names ("monsters.json")."""
        out = set()
        for w in set(WORD.findall(text)):
            if w in self.classes:
                out.add(self.classes[w])
        for p in RES_PATH.findall(text):
            p = p[6:]
            if p in self.files:
                out.add(p)
            elif len(p) >= 12 and p.count("/") >= 2:
                out.update(f for f in self.files if f.startswith(p) and not f.endswith(".import"))
        for name in FILE_NAME.findall(text):
            for f in self.by_base.get(os.path.basename(name), ()):
                if f.endswith(name) or "/" not in name:
                    out.add(f)
        return out

    def named_by(self, f):
        """The scripts and scenes that name `f`."""
        if self._namers is None:
            self._namers = defaultdict(set)
            for g, txt in self.text.items():
                for h in self.refs(txt):
                    if h != g:
                        self._namers[h].add(g)
        return self._namers.get(f, set())


class TestFile:
    """A test script cut into its functions: name -> (first line, last line, body)."""

    def __init__(self, path, text):
        self.path = path
        self.lines = text.splitlines()
        self.funcs = {}
        starts = [(i, FUNC.match(l).group(1)) for i, l in enumerate(self.lines) if FUNC.match(l)]
        for k, (i, name) in enumerate(starts):
            end = starts[k + 1][0] if k + 1 < len(starts) else len(self.lines)
            self.funcs[name] = (i + 1, end, "\n".join(self.lines[i:end]))
        inside = set()
        for a, b, _ in self.funcs.values():
            inside.update(range(a, b + 1))
        self.top = "\n".join(l for i, l in enumerate(self.lines) if i + 1 not in inside)

    def func_at(self, n):
        for name, (a, b, _) in self.funcs.items():
            if a <= n <= b:
                return name
        return None

    def calls(self, name, stop=frozenset()):
        """The functions of this file that `name` calls, directly or through others (itself included); the closure
        does not go through the functions in `stop`, which are listed but not followed."""
        seen = {name}
        todo = [name]
        while todo:
            n = todo.pop()
            if n in stop and n != name:
                continue
            for w in set(WORD.findall(self.funcs.get(n, (0, 0, ""))[2])):
                if w in self.funcs and w not in seen:
                    seen.add(w)
                    todo.append(w)
        return seen


class Selector:
    def __init__(self, list_file, tiers):
        self.tiers = tiers
        self.p = Project()
        self.tests = []
        with open(list_file, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                parts = line.rstrip("\r\n").split("\t")
                if len(parts) >= 5 and parts[0].strip() == "TEST":
                    self.tests.append({"i": int(parts[1]), "file": rel(parts[2].replace("res://", "")) or RUNNER,
                                       "method": parts[3], "name": parts[4]})
        self.tfiles = {}
        runner = self.tfile(RUNNER)
        # the runner's helpers that many tests call are "shared": what only they name is a "shared" reason
        entry = {}
        for t in self.tests:
            tf = self.tfile(t["file"])
            if t["method"] in tf.funcs:
                entry[t["i"]] = (tf, t["method"], "")
            else:  # a lambda written in the _run line
                t["file"] = RUNNER
                entry[t["i"]] = (runner, None, self.run_line(t["name"]))
        use = defaultdict(int)
        for tf, m, line in entry.values():
            if tf is runner:
                for f in (runner.calls(m) if m else self.line_calls(line)):
                    use[f] += 1
        self.shared = {f for f, n in use.items() if n >= int(tiers["shared_helper_tests"]) and f != "_initialize"}
        self.shared -= {t["method"] for t in self.tests}
        for t in self.tests:
            tf, m, line = entry[t["i"]]
            stop = self.shared if tf is runner else frozenset()
            funcs = (tf.calls(m, stop) if m else self.line_calls(line, stop)) - {"_initialize"}
            own = [f for f in funcs if f not in stop]
            via = [f for f in funcs if f in stop] if tf is runner else []
            for h in list(via):  # what the shared helpers call in turn
                via.extend(x for x in runner.calls(h) if x not in via and x != "_initialize")
            t["funcs"] = set(own) | set(via)
            own_code = (line + "\n" if line else "") + "\n".join(tf.funcs[f][2] for f in own)
            if tf is not runner:
                own_code += "\n" + tf.top
            t["own"] = self.p.test_refs(own_code) | {tf.path}
            m = re.match(r"tests/test_(\w+)\.gd$", tf.path)
            if m:  # tests/test_roads.gd is about roads.gd
                t["own"] |= {f for f in self.p.by_base.get(m.group(1) + ".gd", ()) if f.startswith("scripts/")}
            t["via"] = self.p.test_refs("\n".join(runner.funcs[f][2] for f in via)) - t["own"]

    def tfile(self, path):
        if path not in self.tfiles:
            self.tfiles[path] = TestFile(path, self.p.text.get(path, ""))
        return self.tfiles[path]

    def run_line(self, name):
        key = re.split(r"%[ds]", name)[0][:60]
        for l in self.tfile(RUNNER).lines:
            if "_run(" in l and key in l:
                return l
        return ""

    def line_calls(self, line, stop=frozenset()):
        runner = self.tfile(RUNNER)
        out = set()
        for w in set(WORD.findall(line)):
            if w in runner.funcs and w not in ("_initialize", "_run"):
                out |= runner.calls(w, stop)
        return out

    def pick(self, changed, changed_lines):
        """-> ({n: why} direct, {n: why} shared, everything?) for changed files ({file: changed line numbers or None})."""
        direct, shared = {}, {}
        for f in changed:
            if f in self.tiers["everything"]:
                return {t["i"]: "%s changed" % f for t in self.tests}, {}, True
        for f in changed:
            if any(f.startswith(x) for x in self.tiers["ignore"]) and not f.endswith(".gd"):
                continue
            base = f[:-7] if f.endswith(".import") else f
            if base.startswith("tests/") and base.endswith(".gd") and base in self.p.text:
                self._pick_test_file(base, changed_lines.get(f), direct)
                continue
            # what stands for this file: itself, and for data, art and shaders the scripts that name them
            names = {base}
            if not base.endswith(".gd"):
                names |= {g for g in self.p.named_by(base) if g.endswith(".gd") and not g.startswith("tests/")}
            for t in self.tests:
                hit = names & t["own"]
                if hit:
                    direct.setdefault(t["i"], "names " + self._short(base, hit))
                    continue
                hit = names & t["via"]
                if hit:
                    shared.setdefault(t["i"], "helpers name " + self._short(base, hit))
        for i in direct:
            shared.pop(i, None)
        return direct, shared, False

    def _pick_test_file(self, base, lines, direct):
        tf = self.tfile(base)
        whole = lines is None
        funcs = set()
        for n in (lines or ()):
            fn = tf.func_at(n)
            if fn is None:
                whole = whole or base != RUNNER
            elif fn == "_initialize" and base == RUNNER:
                txt = tf.lines[n - 1] if 0 < n <= len(tf.lines) else ""
                for t in self.tests:
                    key = re.split(r"%[ds]", t["name"])[0][:60]
                    if key and key in txt:
                        direct.setdefault(t["i"], "its _run line changed")
            else:
                funcs.add(fn)
        for t in self.tests:
            if t["file"] == base and whole:
                direct.setdefault(t["i"], "%s changed" % base)
            elif t["file"] == base and funcs & t["funcs"]:
                direct.setdefault(t["i"], "changed %s" % ", ".join(sorted(funcs & t["funcs"])[:3]))
            elif base != RUNNER and base in t["own"] and t["file"] != base:
                direct.setdefault(t["i"], "uses %s" % base)

    @staticmethod
    def _short(base, hit):
        h = sorted(hit)[0]
        return os.path.basename(base) if h == base else "%s (%s)" % (os.path.basename(h), os.path.basename(base))


def changed_files(base):
    mb = git("merge-base", "HEAD", base).strip() or base
    files = set(rel(l) for l in git("diff", "--name-only", mb).splitlines() if l.strip())
    files |= set(rel(l) for l in git("ls-files", "-o", "--exclude-standard").splitlines() if l.strip())
    lines = {}
    for f in files:
        if f.startswith("tests/") and f.endswith(".gd"):
            lines[f] = diff_lines(git("diff", "-U0", mb, "--", f))
    return sorted(files), lines


def diff_lines(diff):
    """The new-side line numbers a -U0 diff touches; None for a new file (or no diff: untracked)."""
    if not diff or "\nnew file mode" in diff or diff.startswith("new file mode"):
        return None
    got = set()
    for m in re.finditer(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", diff, re.M):
        start, n = int(m.group(1)), int(m.group(2) if m.group(2) is not None else 1)
        got |= set(range(start, start + max(n, 1)))  # (a pure deletion marks the line after it)
    return got


def read_times(path):
    times = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8-sig") as fh:
            for line in fh:
                m = re.match(r"^([\d.]+)\t(.+)$", line.rstrip("\r\n"))
                if m:
                    times[m.group(2)] = float(m.group(1))
    return times


def recent_failures(path, days):
    out = set()
    if os.path.exists(path):
        since = datetime.datetime.now() - datetime.timedelta(days=days)
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                parts = line.rstrip("\r\n").split("\t")
                if len(parts) >= 5 and parts[3] == "FAIL":
                    try:
                        if datetime.datetime.fromisoformat(parts[0]) >= since:
                            out.add(parts[4])
                    except ValueError:
                        pass
    return out


def plan(s, files, lines, times, fails, jobs):
    """{n: why} to run and {n: why} deferred."""
    tiers = s.tiers
    cost = lambda t: times.get(t["name"], 5.0)
    direct, shared, everything = s.pick(files, lines)
    run, deferred = {}, {}
    for t in s.tests:
        if everything:
            run[t["i"]] = direct[t["i"]]
        elif t["i"] in direct:
            run[t["i"]] = direct[t["i"]]
        elif t["name"] in fails:
            run[t["i"]] = "failed in the last %d days" % int(tiers["recent_fail_days"])
        elif t["name"] not in times or cost(t) <= float(tiers["smoke_max_sec"]):
            run[t["i"]] = "smoke"
    left = float(tiers["budget_min"]) * 60 * jobs - sum(cost(t) for t in s.tests if t["i"] in run)
    for t in sorted((t for t in s.tests if t["i"] in shared and t["i"] not in run), key=cost):
        if cost(t) <= left:
            run[t["i"]] = shared[t["i"]]
            left -= cost(t)
        else:
            deferred[t["i"]] = shared[t["i"]]
    return run, deferred


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", required=True)
    ap.add_argument("--base", default="main")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--budget", type=float, default=None, help="minutes for the shared-helper tests (default: test_tiers.json)")
    ap.add_argument("--times", default=os.path.join(ROOT, "tests", "test_times.txt"))
    ap.add_argument("--history", default=os.path.join(ROOT, "build", "test_history.tsv"))
    ap.add_argument("--explain", nargs="*")
    ap.add_argument("--eval", type=int, default=0)
    a = ap.parse_args()
    tiers = dict(DEFAULT_TIERS)
    tp = os.path.join(ROOT, "tests", "test_tiers.json")
    if os.path.exists(tp):
        with open(tp, encoding="utf-8") as fh:
            tiers.update({k: v for k, v in json.load(fh).items() if not k.startswith("_")})
    if a.budget is not None:
        tiers["budget_min"] = a.budget
    s = Selector(a.list, tiers)
    times = read_times(a.times)
    fails = recent_failures(a.history, int(tiers["recent_fail_days"]))
    cost = lambda i: times.get(s.tests[i]["name"], 5.0) if i < len(s.tests) else 5.0
    total = sum(times.get(t["name"], 5.0) for t in s.tests)
    if a.explain is not None:
        files = [rel(f) for f in a.explain]
        run, deferred = plan(s, files, {f: None for f in files}, times, set(), a.jobs)
        for label, part in (("run", run), ("deferred", deferred)):
            for i in sorted(part, key=lambda i: -cost(i)):
                if part[i] != "smoke":
                    print("%-8s #%-3d %6.1fs  %s  [%s]" % (label, i, cost(i), s.tests[i]["name"][:80], part[i]))
        secs = sum(cost(i) for i in run)
        print("run %d tests (%d smoke), %.0f s = about %.1f min on %d processes; %d deferred (%.0f s); all: %.0f s" % (
            len(run), sum(1 for v in run.values() if v == "smoke"), secs, secs / 60 / a.jobs, a.jobs, len(deferred),
            sum(cost(i) for i in deferred), total))
        return
    if a.eval:
        rows = []
        for c in git("log", "--no-merges", "--format=%h", "-n", str(a.eval)).split():
            files = [rel(f) for f in git("show", "--name-only", "--format=", c).splitlines() if f.strip()]
            lines = {}
            for f in files:
                if f.startswith("tests/") and f.endswith(".gd"):
                    lines[f] = diff_lines(git("show", "-U0", "--format=", c, "--", f))
            run, deferred = plan(s, files, lines, times, set(), a.jobs)
            secs = sum(cost(i) for i in run)
            rows.append(secs)
            print("%s %5.1f min %4d run %4d deferred  %s" % (c, secs / 60 / a.jobs, len(run), len(deferred),
                                                             git("log", "-1", "--format=%s", c).strip()[:60]))
        rows.sort()
        print("median %.1f min, mean %.1f min, max %.1f min on %d processes (full: %.1f min)" % (
            rows[len(rows) // 2] / 60 / a.jobs, sum(rows) / len(rows) / 60 / a.jobs, rows[-1] / 60 / a.jobs, a.jobs,
            total / 60 / a.jobs))
        return
    files, lines = changed_files(a.base)
    run, deferred = plan(s, files, lines, times, fails, a.jobs)
    json.dump({"changed": files, "selected": {str(k): v for k, v in sorted(run.items())},
               "deferred": {str(k): v for k, v in sorted(deferred.items())},
               "all": len(run) == len(s.tests)}, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
