"""Exercise legacy Skill onboarding with independent physical copies and no installation."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
CHECK = SCRIPTS / "check_skill_package.py"
EVAL = SCRIPTS / "check_evaluations.py"
HEADER = '---\nname: sample\ndescription: "Read a label."\n---\n'
BODY = """# Label reader
Use [format](references/format.md#start) with `assets/example.txt`.
Project documentation may contain `../src/main.ts` or [an external link](https://example.com).
```markdown
# SOP
[Sample output](missing.md)
```
"""
SOP = "# SOP\n\n## Phase 1：輸出\n\n1. **WRITE** 回覆結果 → 本流程完成\n"


class CompatibilityTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.old = self.base / "before/sample"
        self.pkg = self.base / "工作 副本/skills/sample"
        self.ev = self.pkg / "evaluations"
        for file, text in {"SKILL.md": HEADER + BODY, "references/format.md": "# Start\n",
                           "assets/example.txt": "field\n"}.items():
            path = self.old / file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        shutil.copytree(self.old, self.pkg)

    def call(self, script, *args, code=0):
        proc = subprocess.run([sys.executable, "-I", "-B", script, *args], cwd=self.base,
                              capture_output=True, encoding="utf-8", timeout=15)
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        return proc.stdout

    def check(self, *args, mode="non-sop", code=0):
        options = ["--format", mode] if mode else []
        return self.call(CHECK, "--package", self.pkg, *options, *args, code=code)

    def test_prose_requires_explicit_mode_and_leaves_files_alone(self):
        self.assertIn("沒有「# SOP」", self.check(mode=None, code=1))
        self.assertIn("非 SOP", self.check())
        self.assertFalse(self.ev.exists())
        for f in self.old.rglob("*"):
            if f.is_file():
                self.assertEqual(f.read_bytes(), (self.pkg / f.relative_to(self.old)).read_bytes())

    def test_strict_never_falls_back(self):
        p = self.pkg / "SKILL.md"
        p.write_text(HEADER + SOP, encoding="utf-8")
        self.check(mode=None)
        self.check(code=1)
        for body in (SOP.replace("# SOP", "# Broken"), SOP.replace("1.", "9."),
                     SOP.replace("WRITE", "UNKNOWN"), "# SOP\n"):
            p.write_text(HEADER + body, encoding="utf-8")
            for mode in ("sop", "non-sop"):
                with self.subTest(mode=mode, text=body):
                    self.check(mode=mode, code=1)

    def test_prose_checks_frontmatter_and_real_resource_links(self):
        for text in (HEADER, HEADER + "# Heading only", HEADER.replace("sample", "other") + BODY,
                     HEADER + BODY.replace("format.md", "missing.md"),
                     HEADER + BODY.replace("example.txt", "lost.txt"),
                     HEADER + BODY + "[escape](../../other.md)",
                     HEADER + BODY + "[missing](../other/SKILL.md)"):
            (self.pkg / "SKILL.md").write_text(text, encoding="utf-8")
            self.check(code=1)
        (self.pkg / "SKILL.md").write_text(HEADER + BODY, encoding="utf-8")
        asset = self.pkg / "assets/example.txt"
        asset.unlink()
        asset.symlink_to(self.old / "assets/example.txt")
        self.check(code=1)

    def test_script_must_be_referenced_declared_and_documented(self):
        script = self.pkg / "scripts/label.py"
        script.parent.mkdir()
        script.write_text("raise AssertionError('do not execute')\n", encoding="utf-8")
        self.assertIn("PEP 723", self.check(code=1))
        script.write_text('# /// script\n# requires-python = ">=3.9"\n# dependencies = []\n# ///\n'
                          "raise AssertionError('do not execute')\n", encoding="utf-8")
        self.assertIn("未引用", self.check(code=1))
        entry = self.pkg / "SKILL.md"
        entry.write_text(HEADER + "Use `scripts/label.py`", encoding="utf-8")
        self.assertIn("指引", self.check(code=1))
        entry.write_text(HEADER + BODY + "Use `scripts/label.py`", encoding="utf-8")
        self.check()

    def test_only_top_level_evaluations_may_change(self):
        opts = ("--evaluations-only-from", self.old)
        self.check(*opts, code=1)
        self.ev.mkdir()
        self.check(*opts)
        self.check("--evaluations-only-from", self.pkg, code=2)
        self.check(*opts, "--package", self.old, code=2)
        for rel in ("SKILL.md", "references/format.md", "assets/example.txt",
                    "assets/evaluations/extra.txt", "new.md"):
            with self.subTest(path=rel):
                path = self.pkg / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                original = path.read_bytes() if path.exists() else None
                path.write_bytes((original or b"") + b"\nedit")
                self.assertIn("超出", self.check(*opts, code=1))
                if original is not None:
                    path.write_bytes(original)
                else:
                    path.unlink()
                    if path.parent.name == "evaluations":
                        path.parent.rmdir()
        asset = self.pkg / "assets/example.txt"
        asset.chmod(0o700)
        self.assertIn("超出", self.check(*opts, code=1))
        asset.unlink()
        self.assertIn("超出", self.check(*opts, code=1))

    def test_sop_can_also_add_only_cases(self):
        for folder in (self.old, self.pkg):
            (folder / "SKILL.md").write_text(HEADER + SOP, encoding="utf-8")
        self.ev.mkdir()
        self.check("--evaluations-only-from", self.old, mode="sop")
        self.call(EVAL, "validate", "--package", self.pkg, "--draft", code=1)

    def test_non_sop_uses_same_blind_copy_and_evidence_gate(self):
        fixtures = self.ev / "fixtures"
        fixtures.mkdir(parents=True)
        (fixtures / "q.txt").write_text("check", encoding="utf-8")
        choices = [{"name": "sample", "description": "Read a label."},
                   {"name": "other", "description": "Compose labels."}]
        (fixtures / "options.json").write_text(json.dumps(choices), encoding="utf-8")
        cases = []
        for i, kind in enumerate(("main", "boundary", "error", "trigger_yes", "trigger_no")):
            case = dict(id=f"C{i}", rubric=f"C{i}", kind=kind, mode="local",
                        required=True, input="fixtures/q.txt")
            if i > 2:
                case.update(mode="selection", candidates="fixtures/options.json")
            cases.append(case)
        (self.ev / "cases.json").write_text(json.dumps(dict(schema_version=1, skill="sample", cases=cases)))
        (self.ev / "README.md").write_text("replay")
        (self.ev / "rubric.md").write_text("".join(f"## {c['id']}\nCompare.\n" for c in cases))
        self.check("--evaluations-only-from", self.old)
        params = ["--package", self.pkg]
        plan = json.loads(self.call(EVAL, "validate", *params, "--draft"))
        plan.update(run_id="check", authority="example", scope="local", repeat=["C1"])
        approved = self.base / "approved.json"
        approved.write_text(json.dumps(plan))
        params += ["--approved", approved]
        self.call(EVAL, "validate", *params)
        task = self.base / "Task01"
        self.call(EVAL, "prepare", *params, "--out", task, "--case", "C0")
        self.assertTrue((task / "skills/sample/assets/example.txt").is_file())
        self.assertFalse(list(task.rglob("evaluations")))
        runs = self.base / "runs"
        runs.mkdir()
        result = json.loads(self.call(EVAL, "verify", *params, "--runs", runs, code=1))
        self.assertEqual(result["total"], 5)
        self.assertFalse(result["ready"])
        self.assertNotIn("handoff", result)
        for rel in ("references/format.md", "assets/example.txt"):
            plan["runtime"]["sample"].remove(rel)
            approved.write_text(json.dumps(plan))
            self.call(EVAL, "validate", *params, code=1)
            plan["runtime"]["sample"].append(rel)


if __name__ == "__main__":
    unittest.main()
