#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Validate a skill evaluation contract, prepare one blind task or audit a private run."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

SKILL = r"[a-z0-9]+(?:-[a-z0-9]+)*"
CASE = r"[A-Z][A-Z0-9_-]*"
KEY = r"[A-Za-z][A-Za-z0-9_-]*"
FIXTURE = r"fixtures/(?:[a-zA-Z0-9_-][a-zA-Z0-9._-]*/)*[a-zA-Z0-9_-][a-zA-Z0-9._-]*"
TRIGGERS = {"trigger_yes", "trigger_no"}
COMMON = {"main", "boundary", "error"} | TRIGGERS
KINDS = COMMON | {"risk", "regression"}
MODES = {"local", "mock", "service", "selection", "native"}
REQUIRED = {"id", "kind", "mode", "required", "input", "rubric"}
CONDITIONS = {"service": "environment", "native": "platform", "selection": "candidates"}


class Invalid(ValueError):
    """Invalid contract or incomplete evidence."""


def check(valid, message):
    if not valid:
        raise Invalid(message)


def matches(pattern, value):
    return isinstance(value, str) and re.fullmatch(pattern, value)


def string(value):
    return isinstance(value, str) and bool(value.strip())


def fields(obj, keys, label):
    check(isinstance(obj, dict) and set(obj) == set(keys), f"{label}: expected {sorted(keys)}")


def unique_pairs(pairs):
    obj = {}
    for key, value in pairs:
        check(key not in obj, f"duplicate JSON key {key}")
        obj[key] = value
    return obj


def parse(data):
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique_pairs)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(obj):
    return digest(json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode())


def physical(path):
    path = path.absolute()
    check(".." not in path.parts, "parent traversal is not allowed")
    for part in (*reversed(path.parents), path):
        check(not part.is_symlink(), f"symlink: {part.name}")
    return path


def read(path):
    info = path.lstat()
    check(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"not a plain file: {path.name}")
    with open(path, "rb", opener=lambda p, f: os.open(p, f | getattr(os, "O_NOFOLLOW", 0))) as stream:
        check(os.path.samestat(info, os.fstat(stream.fileno())), "changed file")
        return stream.read()


def inventory(folder):
    """Keep entries compatible with inspect_delivery.py. Copy only inspected bytes."""
    entries, files = {}, {}

    def walk(parent):
        for path in sorted(parent.iterdir()):
            rel = path.relative_to(folder).as_posix()
            check(not path.is_symlink() and not path.name.startswith("."), f"unsafe path {rel}")
            if path.is_dir():
                entries[rel] = {"kind": "directory"}
                walk(path)
            else:
                files[rel] = data = read(path)
                entries[rel] = {"kind": "file", "sha256": digest(data),
                                "exec_bits": path.stat().st_mode & 0o111}
    walk(physical(folder))
    check("SKILL.md" in files, f"{folder.name}: missing SKILL.md")
    return entries, files


def header(data):
    lines = data.decode("utf-8").splitlines()
    check(lines and lines[0] == "---" and "---" in lines[1:], "invalid frontmatter")
    values = {}
    fields = lines[1:lines.index("---", 1)]
    for index, line in enumerate(fields):
        key, _, value = line.partition(":")
        if key not in ("name", "description"):
            continue
        check(key not in values, "duplicate metadata")
        value = value.strip()
        if re.fullmatch(r"[|>][+-]?\d?", value):
            parts = []
            for continuation in fields[index + 1:]:
                if continuation and not continuation[0].isspace():
                    break
                if continuation.strip():
                    parts.append(continuation.strip())
            value = " ".join(parts)
        elif len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        values[key] = value
    check(all(string(values.get(k)) for k in ("name", "description")), "missing metadata")
    return values


def validate_cases(name, files):
    ev = {k[12:]: v for k, v in files.items() if k.startswith("evaluations/")}
    check(all(ev.get(k, b"").strip() for k in ("README.md", "cases.json", "rubric.md")),
          "missing evaluation resources")
    data = parse(ev["cases.json"])
    fields(data, ["schema_version", "skill", "cases"], "cases.json")
    version = data["schema_version"]
    check(type(version) is int and version == 1 and data["skill"] == name, "version or skill mismatch")
    cases = data["cases"]
    check(isinstance(cases, list) and cases, "empty cases")
    parts = re.split(r"(?m)^## ([A-Z][A-Z0-9_-]*)[ \t]*\r?$", ev["rubric.md"].decode("utf-8"))
    headings = parts[1::2]
    check(len(set(headings)) == len(headings) and all(s.strip() for s in parts[2::2]),
          "duplicate or empty rubric")
    refs, indexed, covered, native = set(), {}, set(), {}
    for case in cases:
        check(isinstance(case, dict) and REQUIRED <= case.keys(), "incomplete case")
        cid, kind, mode = (case[k] for k in ("id", "kind", "mode"))
        check(matches(CASE, cid) and cid not in indexed, "invalid or duplicate ID")
        check(string(kind) and kind in KINDS and string(mode) and mode in MODES, f"{cid}: kind/mode")
        check(type(case["required"]) is bool and case["rubric"] == cid and cid in headings,
              f"{cid}: required/rubric")
        extra = {CONDITIONS[mode]} if mode in CONDITIONS else set()
        if kind == "risk":
            extra.add("risk_id")
        fields(case, REQUIRED | extra, cid)
        check((kind in TRIGGERS) == (mode in ("selection", "native")), f"{cid}: trigger mode")
        for key in extra & {"risk_id", "environment"}:
            check(matches(KEY, case[key]), f"{cid}: invalid {key}")
        for key in ("input", "candidates"):
            if key in case:
                path = case[key]
                check(matches(FIXTURE, path) and ev.get(path, b"").strip(), f"{cid}: invalid {key}")
                refs.add(path)
        if mode == "selection":
            choices = parse(ev[case["candidates"]])
            check(isinstance(choices, list) and len(choices) >= 2, "need competing choices")
            for choice in choices:
                fields(choice, ["name", "description"], "choice")
                check(matches(SKILL, choice["name"]) and string(choice["description"]), "bad choice")
            check(len({v["name"] for v in choices}) == len(choices)
                  and header(files["SKILL.md"]) in choices, "stale or duplicate choices")
        if mode == "native":
            platform = case["platform"]
            check(platform in ("codex", "claude-code") and case["required"], "native platform/required")
            native.setdefault(platform, set()).add(kind)
        elif case["required"]:
            covered.add(kind)
        indexed[cid] = case
    check(COMMON <= covered, f"missing required kinds: {sorted(COMMON - covered)}")
    check(all(group == TRIGGERS for group in native.values()), "missing native counterpart")
    check(set(headings) == set(indexed), "orphan rubric")
    check(set(ev) == refs | {"rubric.md", "cases.json", "README.md"}, "unreferenced evaluation file")
    return indexed, {k: digest(ev[k]) for k in sorted(refs | {"rubric.md"})}


def runtime_file(rel):
    parts = Path(rel).parts
    return (rel == "SKILL.md" or parts[0] in {"rules", "references", "templates", "scripts", "assets"}) and not (
        {"evaluations", "tests", "runs", "previous", "__pycache__"} & set(parts)
        or (parts[-1] == "proposal.md" and rel != "templates/proposal.md")
        or parts[-1] in {"approved.json", "rubric.md", "cases.json", "handoff.json"})


def outside(path, package):
    path = physical(path)
    check(not path.is_relative_to(package.parent), "private data must be outside skills/")
    check(not any((p / ".git").exists() or ((p / "skills.txt").exists() and (p / "skills").is_dir())
                  for p in (path, *path.parents)), "private data in repository")
    return path


def runtime_references(text):
    """Only actual package references belong in a blind copy, not fenced examples."""
    fence = ""
    for line in text.splitlines():
        marker = re.match(r"^\s*(`{3,}|~{3,})", line)
        if marker:
            if not fence:
                fence = marker[1]
            elif marker[1].startswith(fence):
                fence = ""
            continue
        if fence:
            continue
        refs = re.findall(r"`([^`]+)`", line) + re.findall(r"\]\(([^)\s#]+)", line)
        for ref in refs:
            path = ref.split("#", 1)[0].removeprefix("./")
            if re.fullmatch(r"(?:\.\./[a-z0-9-]+/)?(?:rules|references|templates|scripts|assets)/[^<>*{}\s]+\.[a-zA-Z0-9]+", path):
                yield path
        yield from re.findall(r"\.\./[a-z0-9-]+/SKILL\.md", line)


def contract(args):
    package = physical(args.package)
    name = package.name
    check(matches(SKILL, name), "invalid package")
    draft = getattr(args, "draft", False)
    if draft:
        names = [name, *args.dependency]
    else:
        approved = parse(read(outside(args.approved, package)))
        fields(approved, ["schema_version", "skill", "run_id", "authority", "scope", "risks",
                          "repeat", "cases", "materials", "runtime"], "approved")
        check(isinstance(approved["runtime"], dict) and name in approved["runtime"], "runtime allowlist")
        names = list(approved["runtime"])
    packages, runtime, menu = {}, {}, {}
    for dep in names:
        check(matches(SKILL, dep) and dep not in packages, "bad dependency")
        entries, files = inventory(package.parent / dep)
        check(header(files["SKILL.md"])["name"] == dep, "wrong package")
        packages[dep] = fingerprint(entries)
        if dep == name:
            cases, materials = validate_cases(name, files)
            source = files
        menu[dep] = sorted(rel for rel in files if runtime_file(rel))
        if draft:
            continue
        selected = approved["runtime"][dep]
        check(isinstance(selected, list) and all(string(v) for v in selected)
              and "SKILL.md" in selected and len(set(selected)) == len(selected)
              and set(selected) <= set(menu[dep]), f"{dep}: invalid or missing runtime paths")
        for rel in selected:
            runtime[f"skills/{dep}/{rel}"] = (files[rel], entries[rel]["exec_bits"])
    for path, (body, _) in runtime.items():
        if path.endswith("/SKILL.md"):
            text = body.decode("utf-8")
            for rel in runtime_references(text):
                if rel.startswith("../"):
                    check("skills/" + rel[3:] in runtime, f"missing dependency {rel}")
                else:
                    check(path[:-8] + rel in runtime, f"missing runtime resource {rel}")
    risks = {c["risk_id"] for c in cases.values() if c["kind"] == "risk" and c["required"]}
    baseline = dict(schema_version=1, skill=name, cases=list(cases.values()), materials=materials)
    if draft:
        return dict(**baseline, runtime=menu, run_id="", authority="", scope="", repeat=[],
                    risks={k: "" for k in sorted(risks)})
    check(all(fingerprint(approved[k]) == fingerprint(v) for k, v in baseline.items()),
          "scope, case or material differs from approval")
    check(matches(KEY, approved["run_id"]) and all(string(approved[k]) for k in ("authority", "scope")),
          "missing authorization or run identity")
    check(isinstance(approved["risks"], dict) and set(approved["risks"]) == risks
          and all(string(v) for v in approved["risks"].values()), "check required risks")
    repeat = approved["repeat"]
    check(isinstance(repeat, list) and repeat and all(string(v) and v in cases and cases[v]["required"]
          and cases[v]["mode"] == "local" for v in repeat) and len(repeat) == len(set(repeat)),
          "need a unique required local replay")
    scope = dict(skill=name, approval_sha256=fingerprint(approved), repeat=repeat,
                 dependencies=sorted(set(packages) - {name}),
                 required=[i for i, c in cases.items() if c["required"] and c["mode"] != "native"],
                 native=[{k: c[k] for k in ("id", "platform", "kind")}
                         for c in cases.values() if c["mode"] == "native"])
    return scope, packages, cases, source, runtime


def task(ctx, cid, attempt):
    scope, packages, cases, source, runtime = ctx
    check(matches(KEY, attempt) and cid in cases, "unknown attempt or case")
    case = cases[cid]
    check(case["mode"] != "native", "native cases run during preflight")
    items = {} if case["mode"] == "selection" else runtime.copy()
    items["input.txt"] = (source["evaluations/" + case["input"]], 0)
    if "candidates" in case:
        items["choices.json"] = (source["evaluations/" + case["candidates"]], 0)
    manifest = {path: [digest(data), bits] for path, (data, bits) in items.items()}
    receipt = dict(attempt_id=attempt, case_id=cid, mode=case["mode"], packages=packages,
                   approval_sha256=scope["approval_sha256"], manifest=manifest)
    return items, receipt


def prepare(args, ctx):
    path = outside(args.out, args.package.absolute())
    items, receipt = task(ctx, args.case, path.name)
    check(not path.exists(), "choose a new output path")
    check(path.parent.is_dir(), "missing private output parent")
    path.mkdir(mode=0o700)
    for rel, (data, bits) in items.items():
        dst = path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        with dst.open("xb") as stream:
            stream.write(data)
        dst.chmod(0o600 | bits)
    return receipt


def outcome(folder, receipt, reviewed, case):
    """Check the controller's records. Only a human/independent assessor grades semantics."""
    needed = {"review.json", "trace.txt", "output.txt"}
    if not needed <= {p.name for p in folder.iterdir()}:
        return "BLOCKED", "missing evidence"
    review = parse(read(folder / "review.json"))
    keys = {"attempt_id", "case_id", "executor", "reviewer", "execution", "blind", "verdict",
            "reason", "trace_sha256", "output_sha256", "previous", "receipt_sha256"}
    if case["mode"] == "service":
        keys |= {"environment", "readback_sha256"}
    fields(review, keys, "review")
    check(review["attempt_id"] == folder.name and review["case_id"] == receipt["case_id"]
          and review["receipt_sha256"] == fingerprint(receipt), "unbound review")
    check(all(string(review[k]) for k in ("executor", "reviewer", "reason"))
          and review["executor"] != review["reviewer"], "independent review required")
    check(review["executor"] not in reviewed, "reuse of blind executor")
    reviewed.add(review["executor"])
    if review["blind"] == "leaked" or review["execution"] == "inference":
        return "NOT_RUN", "invalid blind run or inference"
    if review["blind"] != "audited" or review["execution"] != "actual":
        return "BLOCKED", "incomplete audit or execution"
    for key in ("trace", "output", "readback"):
        if key == "readback" and case["mode"] != "service":
            continue
        path = folder / (key + ".txt")
        if not path.exists():
            return "BLOCKED", f"missing {key}"
        data = read(path)
        if not data.strip() or digest(data) != review[key + "_sha256"]:
            return "BLOCKED", f"missing or changed {key}"
    if case["mode"] == "service" and review["environment"] != case["environment"]:
        return "BLOCKED", "wrong service environment"
    check(review["verdict"] in ("PASS", "FAIL", "BLOCKED"), "invalid verdict")
    return review["verdict"], review["reason"]


def verify(args, ctx):
    scope, packages, cases, _, _ = ctx
    root = outside(args.runs, args.package.absolute())
    histories = {i: [] for i, case in cases.items() if case["mode"] != "native"}
    reviewed = set()
    for folder in sorted(root.iterdir()):
        check(not folder.is_symlink() and folder.is_dir(), "unexpected run entry")
        receipt = parse(read(folder / "receipt.json"))
        check(isinstance(receipt, dict) and string(receipt.get("case_id")), "bad receipt")
        cid = receipt["case_id"]
        _, expected = task(ctx, cid, folder.name)
        history = histories[cid]
        if fingerprint(receipt) != fingerprint(expected):
            status, reason = "NOT_RUN", "stale or changed receipt"
        else:
            review_path = folder / "review.json"
            if review_path.exists():
                review = parse(read(review_path))
                check(isinstance(review, dict) and review.get("previous") ==
                      (history[-1]["attempt"] if history else None), "broken attempt chain")
            status, reason = outcome(folder, receipt, reviewed, cases[cid])
        history.append(dict(attempt=folder.name, status=status, reason=reason))
    results = {}
    for cid, history in histories.items():
        status = history[-1]["status"] if history else "NOT_RUN"
        if cid in scope["repeat"] and status == "PASS":
            if len(history) < 2 or history[-2]["status"] != "PASS":
                status = "NOT_RUN"
        results[cid] = status
    required = {i: results[i] for i in scope["required"]}
    ready = bool(required) and all(v == "PASS" for v in required.values())
    report = dict(ready=ready, results=results, attempts=histories,
                  pending_native=scope["native"], passed=list(required.values()).count("PASS"),
                  total=len(required))
    if ready:
        report["handoff"] = {k: v for k, v in scope.items() if k != "dependencies"}
        report["handoff"].update(schema_version=1, packages=packages, results=required, ready=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("validate", "prepare", "verify"):
        sub = commands.add_parser(name)
        sub.add_argument("--package", required=True, type=Path, help="physical skill directory")
        group = sub.add_mutually_exclusive_group(required=True)
        group.add_argument("--approved", type=Path, help="private frozen contract")
        if name == "validate":
            group.add_argument("--draft", action="store_true", help="print unapproved template only")
            sub.add_argument("--dependency", action="append", default=[], help="draft: sibling name")
        if name == "prepare":
            sub.add_argument("--case", required=True)
            sub.add_argument("--out", type=Path, required=True, help="new private task directory")
        if name == "verify":
            sub.add_argument("--runs", type=Path, required=True, help="private attempt ledger")
    args = parser.parse_args()
    try:
        check(not getattr(args, "dependency", []) or args.draft, "dependencies come from approval")
        ctx = contract(args)
        if args.command == "prepare":
            result = prepare(args, ctx)
        elif args.command == "verify":
            result = verify(args, ctx)
        else:
            result = ctx if args.draft else ctx[0]
    except (ValueError, OSError) as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
        return 1 if isinstance(error, Invalid) else 2
    print(json.dumps(result, indent=2))
    return int(args.command == "verify" and not result["ready"])


if __name__ == "__main__":
    sys.exit(main())
