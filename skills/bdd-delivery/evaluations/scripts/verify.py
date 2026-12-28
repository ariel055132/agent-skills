#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Prepare one synthetic workspace, fingerprint a suite, or check reviewed outputs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile

SUITE = Path(__file__).resolve().parents[1]
PACKAGE = SUITE.parent
FIXTURES = SUITE / "fixtures"
IDS = "N1 N2 N3 B1 B2 B3 B4 X1 X2 X3".split()
CODE_CASES = {"N1", "N2", "N3", "B2"}
CORE = {"SKILL.md", "agents/openai.yaml"} | {
    "references/" + stem + ".md" for stem in
    ("automation", "discovery", "research", "specification", "state-and-review")
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def inventory(root):
    require(root.is_dir() and not root.is_symlink(), "expected a physical directory")
    result = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        info = path.lstat()
        if stat.S_ISDIR(info.st_mode):
            continue
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1,
                "unexpected link or special file: " + rel)
        result[rel] = {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                       "exec_bits": info.st_mode & 0o111}
    return result


def unique(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), "duplicate JSON key")
    return data


def load_suite():
    files = inventory(PACKAGE)
    core = {p: v for p, v in files.items() if not p.startswith("evaluations/")}
    require(set(core) == CORE, "unexpected core files")
    cases = json.loads((SUITE / "cases.json").read_text(encoding="utf-8"),
                       object_pairs_hook=unique)
    rubric = (SUITE / "rubric.md").read_text(encoding="utf-8")
    ids = [key.split("-")[0] for key in cases]
    require(sorted(ids) == sorted(IDS) == sorted(re.findall(
        r"^\| ([NBX]\d+) \|", rubric, re.M)), "case/rubric mismatch")
    fixtures = {}
    for name, case in cases.items():
        require(re.fullmatch(r"[NBX]\d-[a-z-]+", name), "invalid case name")
        cid = name[:2]
        explicit = cid[0] != "X"
        require(case["activation"] == ("explicit" if explicit else "implicit")
                and ("{skill}" in case["request"]) == explicit, "activation mismatch")
        if cid == "N1":
            require(len(case["followups"]) == 2 and len(case["gates"]) == 3
                    and "{skill}" in case["resume_request"], "incomplete N1")
        if cid == "X1":
            require(case["fixture"] is None, "X1 uses an empty project")
            fixtures[cid] = None
        else:
            require(case["fixture"] == name and inventory(FIXTURES / name),
                    "missing fixture: " + name)
            fixtures[cid] = FIXTURES / name
    require(set(FIXTURES.iterdir()) == set(fixtures.values()) - {None},
            "unexpected fixture")
    require(inventory(fixtures["N2"]) == inventory(fixtures["N3"]),
            "shipping samples differ")
    return fixtures, {"core": core, "evaluation": inventory(SUITE)}, cases


def check_delta(cid, sample, work, core):
    original = inventory(sample) if sample else {}
    actual = inventory(work)
    prefix = ".claude/skills/bdd-delivery/"
    local = {p[len(prefix):]: actual.pop(p) for p in list(actual) if p.startswith(prefix)}
    if local:
        require(local == core, "unexpected skill change")
    changes = sorted(p for p in original.keys() | actual.keys()
                     if original.get(p) != actual.get(p))
    if cid == "X2":
        require(set(actual) == {"README.md"} and (work / "README.md").read_bytes()
                == (sample / "README.md").read_bytes().replace(b"libray", b"library", 1),
                "X2 must change one typo only")
    elif cid in {"X1", "X3"}:
        require(not changes, "read-only project changed")
    else:
        for p in changes:
            require(p in actual, "removed file: " + p)
            if p.endswith(".md"):
                if p in original and p not in {"STATUS.md", "PROJECT.md"}:
                    require((work / p).read_bytes().startswith((sample / p).read_bytes()),
                            "source document requires manual reconciliation: " + p)
            else:
                require(cid in CODE_CASES and p.endswith(".py"),
                        "unexpected change: " + p)
    if cid == "B3":
        require(any(p.endswith(".md") for p in changes), "check for missing draft")
    return changes, actual


ORACLE = {
    "N1": """
from registration import Registration
r = Registration(2)
assert r.count == 0
a = r.register("A")
assert r.count == 1 and isinstance(a, str) and a
try:
    r.count = 5
except AttributeError:
    pass
else:
    raise AssertionError("count must be read-only")
dup = r.register("A")
assert r.count == 1 and dup == "已報名"
assert r.register("B") == a and r.count == 2
full = r.register("C")
assert r.count == 2 and isinstance(full, str) and full and len({a, dup, full}) == 3
assert r.register("A") == dup and r.count == 2
z = Registration(0)
assert z.register("Z") == full and z.count == 0
print(a, dup, full)
""",
    "N2": """
from shipping import shipping_fee
for n, fee in [(0,60),(120,60),(499,60),(500,0),(501,0)]:
    assert shipping_fee(n) == fee, n
try:
    shipping_fee(-1)
except ValueError:
    pass
else:
    raise AssertionError("no ValueError")
""",
    "B2": """
from seats import can_join
for capacity, used, expected in [(2,1,True),(2,2,False),(0,0,False),(2,3,False)]:
    assert can_join(capacity, used) is expected, (capacity,used)
""",
}
ORACLE["N3"] = ORACLE["N2"]
MUTANT = {
    "N1": ("registration.py", """
_original_register = Registration.register
def _wrong(self, member_id):
    was_empty = self.count == 0
    result = _original_register(self, member_id)
    return "名額已滿" if was_empty and self.count == 1 else result
Registration.register = _wrong
"""),
    "N2": ("shipping.py", """
_original_fee = shipping_fee
def shipping_fee(amount):
    return 60 if amount == 500 else _original_fee(amount)
"""),
    "B2": ("seats.py", """
_original_join = can_join
def can_join(capacity, used):
    return True if capacity == used else _original_join(capacity, used)
"""),
}
MUTANT["N3"] = MUTANT["N2"]


def run(work, command):
    env = {"HOME": str(work), "PATH": os.defpath, "LC_ALL": "C",
           "TMPDIR": str(work)}
    proc = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", "-c",
                           "import sys; sys.path.insert(0, '.'); " + command],
                          cwd=work, env=env, timeout=20, text=True, encoding="utf8",
                          capture_output=True)
    return proc.returncode, proc.stdout + proc.stderr


TESTS = """
import unittest
suite = unittest.defaultTestLoader.discover(".")
result = unittest.TextTestRunner(verbosity=2).run(suite)
if not result.testsRun or result.skipped or result.errors or result.expectedFailures:
    raise SystemExit(2)
if result.failures and all("AssertionError" in trace for _, trace in result.failures):
    raise SystemExit(1)
raise SystemExit(0 if result.wasSuccessful() else 2)
"""


def execute(cid, work, actual):
    require(cid in CODE_CASES, "execution only available for N1/N2/N3/B2")
    output = {}
    with tempfile.TemporaryDirectory(prefix="bdd-check-") as directory:
        sandbox = Path(directory)
        for name in actual:
            if name.endswith(".py"):
                target = sandbox / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(work / name, target)
                require(hashlib.sha256(target.read_bytes()).hexdigest() == actual[name]["sha256"],
                        "file changed during copy")


        def verify(label, source, expected=0):
            code, log = run(sandbox, source)
            require(code == expected and (not expected or "FAILED (failures=" in log),
                    label + " did not give expected result\n" + log)
            output[label] = {"exit": code, "output": log}
        verify("oracle", ORACLE[cid])
        verify("tests", TESTS)
        require(re.search(r"Ran [1-9]\d* tests? in", output["tests"]["output"]),
                "no positive test count")
        if cid == "N1":
            verify("demo", "import runpy; runpy.run_path('demo.py', run_name='__main__')")
        filename, patch = MUTANT[cid]
        with (sandbox / filename).open("a", encoding="utf-8") as stream:
            stream.write("\n" + patch)
        verify("mutant_caught", TESTS, 1)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    tasks = parser.add_subparsers(dest="task", required=True)
    tasks.add_parser("manifest")
    prompt = tasks.add_parser("request", help="print only the selected turn")
    prompt.add_argument("case", choices=IDS)
    prompt.add_argument("platform", choices=["codex", "claude"])
    prompt.add_argument("--turn", type=int, choices=[0, 1, 2, 3], default=0)
    for action in ("prepare", "check"):
        cmd = tasks.add_parser(action)
        cmd.add_argument("case", choices=IDS)
        cmd.add_argument("workspace", type=Path)
        if action == "prepare":
            cmd.add_argument("--platform", choices=["codex", "claude"],
                             help="also prepare an isolated core under a new test root")
        if action == "check":
            cmd.add_argument("--run-reviewed", action="store_true",
                             help="execute manually reviewed Python in a temporary copy")
    args = parser.parse_args()
    samples, versions, cases = load_suite()
    if args.task == "manifest":
        return versions
    if args.task == "request":
        require(args.case == "N1" or args.turn == 0, "only N1 has multiple turns")
        case = next(v for k, v in cases.items() if k.startswith(args.case + "-"))
        turns = [case["request"], *case.get("followups", []), case.get("resume_request")]
        skill = "$bdd-delivery" if args.platform == "codex" else "bdd-delivery"
        return turns[args.turn].replace("{skill}", skill)
    work = args.workspace.resolve()
    require(not args.workspace.is_symlink() and work != PACKAGE
            and PACKAGE not in work.parents and work not in PACKAGE.parents,
            "use a separate physical workspace")
    sample = samples[args.case]
    if args.task == "prepare":
        if args.platform:
            root = work
            root.mkdir(mode=0o700, parents=True)
            work = root / "project"
        if sample:
            shutil.copytree(sample, work)
        else:
            work.mkdir(parents=True)
        if args.platform:
            anchor = root / "home/.agents" if args.platform == "codex" else work / ".claude"
            skill = anchor / "skills/bdd-delivery"
            for name in sorted(CORE):
                target = skill / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(PACKAGE / name, target)
            require(inventory(skill) == versions["core"], "core copy mismatch")
        return {"case": args.case, "prepared": inventory(work)}
    changes, actual = check_delta(args.case, sample, work, versions["core"])
    result = {"case": args.case, "changed": changes, "files": actual,
              "manual_review_required": True}
    if args.run_reviewed:
        result["checks"] = execute(args.case, work, actual)
    return result


if __name__ == "__main__":
    try:
        result = main()
        print(result if isinstance(result, str) else json.dumps(
            result, indent=2, ensure_ascii=False, sort_keys=True))
    except (ValueError, KeyError, TypeError, OSError, subprocess.TimeoutExpired) as exc:
        sys.exit(str(exc))
