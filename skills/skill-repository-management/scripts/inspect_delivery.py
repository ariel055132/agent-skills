#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Read-only publication review, candidate comparison and managed delivery checks."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

LIMIT = 4 * 1024 * 1024
SKIP = {"__pycache__", "node_modules", "skill-workspaces", "previous", "runs"}
PRIVATE = {".log", ".jsonl", ".pem", ".key", ".p12", ".zip", ".tar", ".gz", ".7z", ".rar"}
PATTERNS = {
    "machine_path": re.compile(r"(?i)(?:/(?:Users|home)/[^/\s]+/|/private/(?:var|tmp)/|[A-Z]:\\Users\\[^\\]+\\)"),
    "private_key": re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"),
    "token_pattern": re.compile(r"\b(?:gh[pousr]_|github_pat_|sk-(?:proj-|ant-)?|xox[baprs]-)[A-Za-z0-9_-]{16,}|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    "credential": re.compile(
        r"""(?i)(?:\b(?:password|passwd|secret|api[_-]?key|access[_-]?token|token|authorization)\b['"]?\s*[:=]\s*['"]?[^\s'"<]{4,}|\bbearer\s+[a-z0-9._~-]{8,}|://[^\s/:@]+:[^\s/@]+@)"""),
    "email": re.compile(r"(?i)[a-z0-9_.+-]{1,64}@(?!example\.(?:com|org|net)(?![a-z0-9.-]))[a-z0-9.-]{1,253}\.[a-z]{2,}"),
}


def inventory(root):
    if root.is_symlink() or not root.is_dir():
        raise ValueError("source must be a physical directory")
    entries, findings = {}, []

    def flag(kind, path, line=None):
        item = {"kind": kind, "path": path}
        if line is not None:
            item["line"] = line
        findings.append(item)

    def visit(folder):
        for path in sorted(folder.iterdir()):
            rel = path.relative_to(root).as_posix()
            info = path.lstat()
            mode = info.st_mode
            if stat.S_ISLNK(mode):
                flag("link", rel)
            elif path.name.startswith(".") or path.name in SKIP or path.suffix.lower() in PRIVATE:
                flag("excluded", rel)
            elif stat.S_ISDIR(mode):
                entries[rel] = {"kind": "directory"}
                visit(path)
            elif not stat.S_ISREG(mode) or info.st_nlink != 1:
                flag("non_regular_or_shared", rel)
            elif info.st_size > LIMIT:
                flag("oversize", rel)
            else:
                with open(path, "rb", opener=no_follow) as stream:
                    opened = os.fstat(stream.fileno())
                    if (not os.path.samestat(info, opened) or opened.st_nlink != 1
                            or not stat.S_ISREG(opened.st_mode)):
                        raise ValueError("file changed during scan")
                    data = stream.read(LIMIT + 1)
                if (len(data) != info.st_size or path.lstat().st_mtime_ns != info.st_mtime_ns
                        or not os.path.samestat(info, path.lstat())):
                    raise ValueError("file changed during scan")
                entries[rel] = {"kind": "file", "sha256": hashlib.sha256(data).hexdigest(),
                                "exec_bits": mode & 0o111}
                try:
                    text = data.decode("utf-8")
                except UnicodeError:
                    flag("binary", rel)
                    continue
                if "\0" in text:
                    flag("binary", rel)
                    continue
                for number, line in enumerate(text.splitlines(), 1):
                    if len(line) > 16384:
                        flag("long_line", rel, number)
                        continue
                    for kind, pattern in PATTERNS.items():
                        if pattern.search(line):
                            flag(kind, rel, number)

    visit(root)
    if entries.get("SKILL.md", {}).get("kind") != "file":
        flag("missing_entry", "SKILL.md")
    return {"schema": 1, "entries": entries, "findings": findings}


def no_follow(path, flags):
    return os.open(path, flags | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))


def unique_fields(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("duplicate field")
    return data


def document(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
        raise ValueError("invalid document path")
    with open(path, "r", encoding="utf-8", opener=no_follow) as stream:
        data = json.load(stream, object_pairs_hook=unique_fields)
    if not isinstance(data, dict):
        raise ValueError("expected a JSON object")
    return data


def baseline(path):
    report = document(path)
    if (type(report.get("schema")) is not int or set(report) != {"schema", "entries", "findings"}
            or report["schema"] != 1 or report["findings"] != []):
        raise ValueError("expected a reviewed scan with no outstanding findings")
    entries = report.get("entries")
    if not isinstance(entries, dict) or "SKILL.md" not in entries:
        raise ValueError("invalid inventory")
    for name, item in entries.items():
        if not name or name.startswith("/") or ".." in name.split("/") or not isinstance(item, dict):
            raise ValueError("invalid entry")
        if item == {"kind": "directory"} and name != "SKILL.md":
            continue
        if (item.get("kind") != "file" or not isinstance(item.get("sha256"), str)
                or not re.fullmatch(r"[a-f0-9]{64}", item["sha256"])
                or type(item.get("exec_bits")) is not int or item["exec_bits"] & ~0o111):
            raise ValueError("invalid file record")
    return entries


PLATFORMS = {"codex": ".agents", "claude-code": ".claude"}
CASE = re.compile(r"[A-Z][A-Z0-9_-]*")
NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def names(items, pattern):
    return (isinstance(items, list) and all(isinstance(x, str) and pattern.fullmatch(x)
                                            for x in items) and len(set(items)) == len(items))


def native_ids(cases):
    if not isinstance(cases, list):
        raise ValueError("expected native cases")
    ids, kinds = [], {}
    for case in cases:
        if (not isinstance(case, dict) or set(case) != {"id", "platform", "kind"}
                or not isinstance(case["platform"], str) or case["platform"] not in PLATFORMS
                or case["kind"] not in ("trigger_yes", "trigger_no")):
            raise ValueError("invalid native case")
        ids.append(case["id"])
        kinds.setdefault(case["platform"], set()).add(case["kind"])
    if not names(ids, CASE) or any(len(pair) != 2 for pair in kinds.values()):
        raise ValueError("expected distinct native cases and both trigger outcomes")
    return ids


def check_scope(scope, skill):
    """Only a separately retained scope may determine which siblings are scanned."""
    if (set(scope) != {"skill", "approval_sha256", "required", "repeat", "native", "dependencies"}
            or scope["skill"] != skill or not NAME.fullmatch(skill)
            or not isinstance(scope["approval_sha256"], str)
            or not re.fullmatch("[a-f0-9]{64}", scope["approval_sha256"])
            or not names(scope["dependencies"], NAME) or skill in scope["dependencies"]
            or not names(scope["required"], CASE) or not scope["required"]
            or not names(scope["repeat"], CASE) or not scope["repeat"]
            or not set(scope["repeat"]) <= set(scope["required"])
            or set(native_ids(scope["native"])) & set(scope["required"])):
        raise ValueError("invalid approval scope")


def fingerprint(entries):
    data = json.dumps(entries, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def gate(args):
    """Reconcile controller records with the actual tree and installation links."""
    skill = args.source.name
    root = args.source.parent.resolve(strict=True)
    for path in (args.scope, args.handoff, args.evidence, args.baseline):
        if path.resolve(strict=True).is_relative_to(root):
            raise ValueError("control data inside the delivery tree")
    scope = document(args.scope)
    check_scope(scope, skill)
    handoff, evidence = document(args.handoff), document(args.evidence)
    checked = baseline(args.baseline)
    packages = {}
    issues = []
    for name in [skill, *scope["dependencies"]]:
        report = inventory(root / name)
        if report["findings"]:
            issues.append("publication:" + name)
        if name == skill and report["entries"] != checked:
            issues.append("candidate_changed")
        packages[name] = fingerprint(report["entries"])

    expected = {k: v for k, v in scope.items() if k != "dependencies"}
    expected.update(schema_version=1, packages=packages, ready=True,
                    results={key: "PASS" for key in scope["required"]})
    if (type(handoff.get("schema_version")) is not int or handoff.get("ready") is not True
            or expected != handoff):
        issues.append("handoff_mismatch")

    # Actual file identities and observed platform discovery are separate requirements.
    if (evidence.get("stage") != args.stage or evidence.get("skill") != skill
            or evidence.get("packages") != packages or evidence.get("check") is not True):
        issues.append("installation_evidence")
    for platform, folder in PLATFORMS.items():
        link = args.home / folder / "skills" / skill
        if not link.is_symlink() or os.readlink(link) != str(root / skill):
            issues.append("entry:" + platform)
        loaded = evidence.get("loaded")
        if not isinstance(loaded, dict) or loaded.get(platform) is not True:
            issues.append("discovery:" + platform)
    ids = native_ids(scope["native"]) if args.stage == "preflight" else []
    if evidence.get("native") != {key: "PASS" for key in ids}:
        issues.append("native_evidence")
    return {"stage": args.stage, "ready": not issues, "findings": issues}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    for action in ("scan", "compare", "gate"):
        cmd = sub.add_parser(action)
        cmd.add_argument("--source", type=Path, required=True)
        if action in ("compare", "gate"):
            cmd.add_argument("--baseline", type=Path, required=True)
        if action == "gate":
            cmd.add_argument("--stage", required=True, choices=("preflight", "installed"))
            for option in ("scope", "handoff", "home", "evidence"):
                cmd.add_argument("--" + option, type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.operation == "gate":
            result = gate(args)
            print(json.dumps(result, sort_keys=True))
            return int(not result["ready"])
        old = baseline(args.baseline) if args.operation == "compare" else None
        result = inventory(args.source)
    except (OSError, ValueError, RecursionError) as exc:
        print(f"Inspection incomplete ({type(exc).__name__}). Check input and permissions.", file=sys.stderr)
        return 2
    if old is not None:
        new = result["entries"]
        result["changes"] = {
            "added": sorted(new.keys() - old.keys()),
            "removed": sorted(old.keys() - new.keys()),
            "modified": sorted(k for k in new.keys() & old.keys() if new[k] != old[k]),
        }
    print(json.dumps(result, sort_keys=True))
    return int(bool(result["findings"]) or any(result.get("changes", {}).values()))


if __name__ == "__main__":
    sys.exit(main())
