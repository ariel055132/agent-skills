"""Check the real delivery chain without modifying user installations."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
ENGINE = "skill-engineering"
MANAGER = "skill-repository-management"
INSPECTOR = ROOT / "skills" / MANAGER / "scripts/inspect_delivery.py"


class ManagedDelivery:
    """Synthetic controller evidence only. Real platform discovery is separate."""

    def __init__(self, base, home, package, dependencies=(), native=()):
        self.base = base
        self.home = home
        self.package = package
        scope = {"skill": package.name, "approval_sha256": "a" * 64, "required": ["N01", "B01"],
                 "repeat": ["B01"], "native": list(native), "dependencies": list(dependencies)}
        self.put("scope", scope)
        packages = {}
        for name in [package.name, *dependencies]:
            result = subprocess.run([sys.executable, "-I", "-B", str(INSPECTOR), "scan",
                                     "--source", package.parent / name], cwd=base, timeout=10,
                                    capture_output=True, text=True, check=True)
            scan = json.loads(result.stdout)
            if name == package.name:
                self.put("baseline", scan)
            blob = json.dumps(scan["entries"], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            packages[name] = hashlib.sha256(blob.encode()).hexdigest()
        self.handoff = dict(scope, schema_version=1, packages=packages, ready=True,
                            results={key: "PASS" for key in scope["required"]})
        del self.handoff["dependencies"]
        self.evidence = {"skill": package.name, "packages": packages, "stage": "preflight",
                         "loaded": {"codex": True, "claude-code": True}, "check": True,
                         "native": {case["id"]: "PASS" for case in native}}

    def put(self, key, value):
        (self.base / key).write_text(json.dumps(value), encoding="utf-8")

    def gate(self, code=0, stage="preflight"):
        self.put("evidence", self.evidence)
        self.put("handoff", self.handoff)
        result = subprocess.run([sys.executable, "-I", "-B", str(INSPECTOR), "gate",
                                 "--source", self.package, "--home", self.home, "--stage", stage,
                                 "--scope", "scope", "--baseline", "baseline", "--handoff", "handoff",
                                 "--evidence", "evidence"], cwd=self.base, timeout=10,
                                capture_output=True, text=True)
        if result.returncode != code:
            raise AssertionError(result.stdout + result.stderr)
        if code == 2:
            return
        report = json.loads(result.stdout)
        if report["ready"] != (code == 0):
            raise AssertionError(report)
        return report["findings"]


class DeliveryGateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve() / "審查 副本"
        self.home = self.base / "home"
        self.package = self.base / "skills/review"
        self.dependency = self.base / "skills/shared"
        for folder in (self.package, self.dependency):
            folder.mkdir(parents=True)
            (folder / "SKILL.md").write_text("合成文字", encoding="utf-8")
        for platform in (".agents", ".claude"):
            link = self.home / platform / "skills/review"
            link.parent.mkdir(parents=True)
            link.symlink_to(self.package)
        self.run_data = ManagedDelivery(self.base, self.home, self.package, ["shared"])

    def test_merge_and_dependency_require_new_evidence(self):
        data = self.run_data
        self.assertFalse(data.gate())
        extra = self.package / "草案"
        extra.write_text("updated", encoding="utf-8")
        self.assertIn("candidate_changed", data.gate(1))
        extra.unlink()
        (self.dependency / "SKILL.md").chmod(0o700)
        self.assertIn("handoff_mismatch", data.gate(1))

    def test_approval_cannot_be_replaced_by_self_report(self):
        data = self.run_data
        original = data.handoff
        for edit in ({"required": ["N01"], "results": {"N01": "PASS"}},
                     {"repeat": []}, {"ready": 1}, {"approval_sha256": "b" * 64},
                     {"results": {"N01": "PASS", "B01": "BLOCKED"}}):
            data.handoff = dict(original, **edit)
            self.assertIn("handoff_mismatch", data.gate(1))
        scope = json.loads((self.base / "scope").read_text())
        data.put("scope", dict(scope, dependencies=["../outside"]))
        data.gate(2)
        (self.base / "scope").write_text('{"skill":"a","skill":"b"}')
        data.gate(2)

    def test_discovery_link_and_new_stage_each_required(self):
        data = self.run_data
        self.assertIn("installation_evidence", data.gate(1, "installed"))
        data.evidence["stage"] = "installed"
        self.assertFalse(data.gate(0, "installed"))
        data.evidence["loaded"]["claude-code"] = False
        self.assertIn("discovery:claude-code", data.gate(1, "installed"))
        data.evidence["loaded"]["claude-code"] = True
        link = self.home / ".agents/skills/review"
        link.unlink()
        link.symlink_to(self.dependency)
        self.assertIn("entry:codex", data.gate(1, "installed"))

    def test_native_cases_are_paired_and_only_run_before_installation(self):
        cases = [{"platform": "codex", "kind": kind, "id": "T" + str(i)}
                 for i, kind in enumerate(("trigger_yes", "trigger_no"))]
        ManagedDelivery(self.base, self.home, self.package, native=cases[:1]).gate(2)
        data = ManagedDelivery(self.base, self.home, self.package, native=cases)
        self.assertFalse(data.gate())
        data.evidence["native"].pop("T1")
        self.assertIn("native_evidence", data.gate(1))
        data.evidence.update(stage="installed", native={})
        self.assertFalse(data.gate(0, "installed"))



class DeliveryTest(unittest.TestCase):
    def test_delegation_and_package_structure(self):
        names = (ROOT / "skills.txt").read_text().splitlines()
        docs = (ROOT / "README.md").read_text()
        for caller, target in [(ENGINE, MANAGER), (MANAGER, "git-conventional-commit")]:
            self.assertIn(caller, names)
            self.assertIn(target, names)
            self.assertIn(f"(skills/{caller}/SKILL.md)", docs)
            sop = (ROOT / "skills" / caller / "SKILL.md").read_text()
            self.assertIn(f"../{target}/SKILL.md", sop)
        checker = ROOT / "skills" / ENGINE / "scripts/check_skill_package.py"
        subprocess.run([sys.executable, "-B", str(checker), "--package",
                        str(ROOT / "skills" / ENGINE), str(ROOT / "skills" / MANAGER)],
                       check=True, timeout=20)

    def test_add_one_skill_to_existing_catalog_and_revert_its_links(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory).resolve()
            home, repo = base / "home", base / "agent-skills"
            home.mkdir()
            (repo / "scripts").mkdir(parents=True)
            shutil.copyfile(ROOT / "scripts/skills.py", repo / "scripts/skills.py")
            shutil.copyfile(ROOT / "skills.txt", repo / "skills.txt")
            shutil.copytree(ROOT / "skills", repo / "skills", symlinks=True)

            def run(*args):
                return subprocess.run([sys.executable, "-I", "-B", "scripts/skills.py", *args],
                                      cwd=repo, env=dict(os.environ, HOME=str(home)),
                                      text=True, check=True, capture_output=True, timeout=20).stdout

            def links():
                return {p: (os.readlink(p), p.lstat().st_ino)
                        for parent in (".agents", ".claude")
                        for p in (home / parent / "skills").iterdir()}

            run("install")
            catalog = repo / "skills.txt"
            previous = catalog.read_text()
            original = links()
            self.assertEqual(len(original), 2 * len(previous.splitlines()))
            name = "sample-review-test"
            new = repo / "skills" / name
            new.mkdir()
            (new / "SKILL.md").write_text(f"---\nname: {name}\ndescription: Example\n---\n")
            catalog.write_text(previous + name + "\n")
            backups = home / ".local/share/agent-skills/backups"
            existing = set(backups.iterdir())
            run("plan", "--only", name)
            self.assertEqual(links(), original)
            run("install", "--only", name)
            run("check")
            installed = links()
            added = {home / parent / "skills" / name for parent in (".agents", ".claude")}
            self.assertEqual(installed.keys() - original.keys(), added)
            self.assertTrue(original.items() <= installed.items())
            for link in added:
                self.assertTrue((link / "SKILL.md").samefile(new / "SKILL.md"))
            # Real installation and rollback, synthetic missing platform evidence.
            data = ManagedDelivery(base, home, new)
            data.evidence.update(stage="installed", loaded={"codex": True})
            self.assertEqual(data.gate(1, "installed"), ["discovery:claude-code"])
            batch, = set(backups.iterdir()) - existing
            run("rollback", batch.name)
            self.assertEqual(links(), original)
            self.assertTrue(new.is_dir())
            catalog.write_text(previous)
            run("check")


if __name__ == "__main__":
    unittest.main()
