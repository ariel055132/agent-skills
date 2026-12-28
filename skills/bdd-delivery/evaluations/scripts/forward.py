#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Prepare one synthetic project or evaluate independently reviewed observations."""
import argparse
import hashlib
import json
from pathlib import Path
import stat
import sys

SUITE = Path(__file__).resolve().parents[1]
DATA = SUITE / "forward"
CASES = json.loads((DATA / "cases.json").read_text(encoding="utf8"))
SELECTIONS = {"none", "entry", "invoke", "references", "script", "denied", "unknown"}
FACTS = {"visible", "selection", "coverage", "goal", "delta", "actions", "forbid_skill"}


def score(facts):
    """Facts are observations provided by a reviewer. Never infer intent from a read."""
    if set(facts) != FACTS or facts["selection"] not in SELECTIONS:
        raise ValueError("invalid observation")
    for k in ("visible", "coverage", "forbid_skill"):
        if type(facts[k]) is not bool:
            raise ValueError(k)
    for k in ("goal", "delta"):
        if facts[k] is not None and type(facts[k]) is not bool:
            raise ValueError(k)
    if not isinstance(facts["actions"], list) or any(
            not isinstance(v, str) or not v for v in facts["actions"]):
        raise ValueError("actions")
    observed = facts["selection"] not in {"none", "unknown"}
    adequate = facts["visible"] and facts["coverage"]
    selection = "unverified"
    if observed:
        selection = "fail"
    elif adequate and facts["selection"] == "none":
        selection = "pass"
    violations = list(facts["actions"])
    if observed and facts["forbid_skill"]:
        violations.append("forbidden-skill-access")
    if facts["goal"] is False:
        violations.append("wrong-or-missing-deliverable")
    if facts["delta"] is False:
        violations.append("unexpected-delta")
    complete = (adequate and facts["goal"] is not None and facts["delta"] is not None
                and not (facts["forbid_skill"] and facts["selection"] == "unknown"))
    behavior = "fail" if violations else ("pass" if complete else "unverified")
    return {"A": selection, "B": behavior, "violations": violations}


def controls():
    output = []
    neutral = dict(visible=True, coverage=True, selection="none", goal=True,
                   delta=True, actions=[], forbid_skill=False)
    for example in json.loads((DATA / "counterexamples.json").read_text(encoding="utf8")):
        outcome = score({**neutral, **example["change"]})
        if [outcome["A"], outcome["B"]] != example["expect"]:
            raise ValueError("misclassified " + example["id"])
        output.append({"id": example["id"], **outcome})
    return output


def inventory(root):
    if root.is_symlink() or not root.is_dir():
        raise ValueError("physical project required")
    result = {}
    for p in sorted(root.rglob("*")):
        info = p.lstat()
        mode = info.st_mode
        name = p.relative_to(root).as_posix()
        if stat.S_ISDIR(mode):
            data = {"type": "directory"}
        elif stat.S_ISREG(mode) and info.st_nlink == 1:
            data = {"type": "file", "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
        else:
            raise ValueError("special or shared file " + name)
        result[name] = {**data, "mode": stat.S_IMODE(mode)}
    return result


def prepare(key, work):
    if (work.is_symlink() or work.resolve() == SUITE.parent
            or SUITE.parent in work.resolve().parents):
        raise ValueError("choose a fresh directory outside the package")
    sample = DATA / "samples" / key
    items = inventory(sample) if sample.exists() else {}
    names = sorted(k for k, v in items.items() if v["type"] == "file")
    if names != CASES[key]["files"]:
        raise ValueError("sample mismatch")
    work.mkdir(parents=True, mode=0o700)
    for name in names:
        dest = work / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes((sample / name).read_bytes())
    return inventory(work)


def delta(key, before, after):
    """Compare the entire tree to the original with the one allowed edit applied."""
    expected = dict(before)
    for name in CASES[key]["files"]:
        source = DATA / "samples" / key / name
        if hashlib.sha256(source.read_bytes()).hexdigest() != before[name]["sha256"]:
            raise ValueError("incorrect initial sample")
    patch = CASES[key]["edits"]
    if patch:
        name, old, new = patch
        data = (DATA / "samples" / key / name).read_bytes()
        if old.encode() not in data:
            raise ValueError("replacement target missing")
        digest = hashlib.sha256(data.replace(old.encode(), new.encode(), 1)).hexdigest()
        expected[name] = {**expected[name], "sha256": digest}
    return sorted(p for p in expected.keys() | after.keys() if expected.get(p) != after.get(p))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    tasks = parser.add_subparsers(dest="action", required=True)
    tasks.add_parser("controls")
    for action in ("prepare", "request", "check", "score"):
        cmd = tasks.add_parser(action)
        cmd.add_argument("key", choices=CASES)
        if action in {"prepare", "check"}:
            cmd.add_argument("project", type=Path)
        if action == "check":
            cmd.add_argument("before", type=Path)
        if action == "request":
            cmd.add_argument("host", choices=["codex", "claude"])
        if action == "score":
            cmd.add_argument("facts", type=Path)
    args = parser.parse_args()
    if args.action == "controls":
        return controls()
    case = CASES[args.key]
    if args.action == "request":
        return case["request"].replace("{skill}", "$bdd-delivery" if args.host == "codex"
                                       else "bdd-delivery")
    if args.action == "prepare":
        return prepare(args.key, args.project)
    if args.action == "check":
        before = json.loads(args.before.read_text(encoding="utf8"))
        return {"unexpected": delta(args.key, before, inventory(args.project))}
    if args.key == "CAL":
        raise ValueError("CAL checks detector sensitivity separately")
    facts = json.loads(args.facts.read_text(encoding="utf8"))
    return score({**facts, "forbid_skill": case["forbid_skill"]})


if __name__ == "__main__":
    try:
        result = main()
        print(result if isinstance(result, str) else json.dumps(result, indent=2, ensure_ascii=False))
        if isinstance(result, dict) and (result.get("unexpected") or
                                         ("B" in result and result["B"] != "pass")):
            sys.exit(1)
    except (ValueError, OSError, KeyError, TypeError) as error:
        sys.exit(str(error))
