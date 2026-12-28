"""Controller-side regression cases. Synthetic records test the CLI, never grade a live skill."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/skill-engineering"
SCRIPT = SKILL / "scripts/check_evaluations.py"
SPEC = importlib.util.spec_from_file_location("evaluations", SCRIPT)
cli = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cli)


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(data):
    return sha(json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())


class EvaluationTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.target = self.base / "project/skills/demo"
        self.dep = self.target.parent / "helper"
        self.ev = self.target / "evaluations"
        self.inputs = self.ev / "fixtures"
        self.inputs.mkdir(parents=True)
        (self.dep / "evaluations").mkdir(parents=True)
        (self.dep / "evaluations/key.txt").write_text("withheld")
        (self.dep / "SKILL.md").write_text("---\nname: helper\ndescription: helper\n---\n")
        (self.target / "SKILL.md").write_text(
            "---\nname: demo\ndescription: sample\n---\n`../helper/SKILL.md`\n")
        (self.ev / "README.md").write_text("Use synthetic inputs.")
        (self.inputs / "text.txt").write_text("sample")
        write(self.inputs / "menu.json", [dict(name="helper", description="helper"),
                                         dict(name="demo", description="sample")])
        self.cases = []
        for index, kind in enumerate(("main", "boundary", "error", "trigger_yes", "trigger_no", "risk")):
            cid = f"C{index}"
            case = dict(id=cid, rubric=cid, kind=kind, required=True, mode="local",
                        input="fixtures/text.txt")
            if index in (3, 4):
                case.update(mode="selection", candidates="fixtures/menu.json")
            if index == 5:
                case.update(risk_id="write")
            self.cases.append(case)
        self.approved = self.base / "approved.json"
        self.runs = self.base / "runs"
        self.runs.mkdir()
        self.pin()

    def call(self, action, *args, code=0, draft=False):
        cmd = [sys.executable, "-I", "-B", str(SCRIPT), action, "--package", str(self.target)]
        cmd += ["--draft", "--dependency", "helper"] if draft else ["--approved", str(self.approved)]
        res = subprocess.run(cmd + list(map(str, args)), capture_output=True, timeout=15)
        self.assertEqual(res.returncode, code, (res.stderr, res.stdout[:300]))
        self.assertNotIn(b"Traceback", res.stderr)
        return json.loads(res.stdout or res.stderr)

    def save(self):
        write(self.ev / "cases.json", dict(schema_version=1, skill="demo", cases=self.cases))

    def pin(self):
        self.save()
        (self.ev / "rubric.md").write_text("".join(
            f"## {c['id']}\nCheck output.\n" for c in self.cases))
        self.plan = self.call("validate", draft=True)
        self.plan.update(run_id="batch-one", authority="fixture", scope="example", repeat=["C1"],
                         risks={"write": "check no side effects"})
        write(self.approved, self.plan)

    def attempt(self, i, number, previous=None, **changes):
        aid = f"A{number:03}"
        cid = f"C{i}"
        r = self.runs / aid
        r.mkdir()
        receipt = self.call("prepare", "--case", cid, "--out", self.base / aid)
        write(r / "receipt.json", receipt)
        review = dict(attempt_id=aid, case_id=cid, reviewer="grader", executor=aid,
                      reason="fixture", previous=previous, blind="audited", execution="actual",
                      verdict="PASS", receipt_sha256=canonical(receipt))
        for key in ("output", "trace"):
            data = f"{key} for {aid}".encode()
            (r / (key + ".txt")).write_bytes(data)
            review[key + "_sha256"] = sha(data)
        review.update(changes)
        write(r / "review.json", review)
        return r

    def verify(self, code=1):
        return self.call("verify", "--runs", self.runs, code=code)

    def test_contract_and_schema_agree(self):
        doc = json.loads((SKILL / "references/cases.schema.json").read_bytes())
        case = doc["$defs"]["case"]
        self.assertEqual(set(case["required"]), cli.REQUIRED)
        self.assertEqual(set(case["properties"]["kind"]["enum"]), cli.KINDS)
        self.assertEqual(set(case["properties"]["mode"]["enum"]), cli.MODES)
        fixture_pattern = doc["$defs"]["fixture"]["pattern"]
        # JSON Schema and Python may use different grouping syntax.
        for value, valid in (("fixtures/02.txt", True), ("fixtures/set/03.txt", True),
                             ("fixtures/.git", False), ("fixtures/../x", False),
                             ("fixtures/", False), ("other/01.txt", False)):
            self.assertEqual(bool(re.fullmatch(fixture_pattern, value)), valid)
            self.assertEqual(bool(re.fullmatch(cli.FIXTURE, value)), valid)
        for clause in case["allOf"][:4]:
            key, spec = next(iter(clause["if"]["properties"].items()))
            extra = "risk_id" if key == "kind" else cli.CONDITIONS[spec["const"]]
            self.assertEqual(clause["then"]["required"], [extra])
        self.assertFalse(case["additionalProperties"])
        self.assertEqual(self.call("validate")["approval_sha256"], canonical(self.plan))

    def test_contract_rejects_bad_data(self):
        path = self.ev / "cases.json"
        original = json.loads(path.read_bytes())
        for patch in ({"schema_version": True}, {"schema_version": 2}, {"skill": "other"},
                      {"extra": 1}, {"cases": []}, {"cases": self.cases + self.cases[:1]},
                      {"cases": self.cases[:-2]}, {"cases": self.cases[1:]}):
            write(path, dict(original, **patch))
            self.call("validate", draft=True, code=1)
        for patch in ({"required": 1}, {"id": "bad"}, {"rubric": "C2"}, {"extra": 0},
                      {"input": "/etc/example"}, {"input": "fixtures/../text.txt"},
                      {"input": "fixtures/missing"}, {"mode": "service"}, {"mode": "native"},
                      {"input": "fixtures\\text.txt"}, {"environment": "dev"}):
            write(path, dict(original, cases=[dict(self.cases[0], **patch)] + self.cases[1:]))
            self.call("validate", draft=True, code=1)
        path.write_text('{"cases":1,"cases":2}')
        self.call("validate", draft=True, code=1)

    def test_required_risk_cannot_be_removed_or_downgraded(self):
        self.cases[-1]["required"] = False
        self.save()
        self.call("validate", code=1)
        self.cases.pop()
        self.save()
        self.call("validate", code=1)

    def test_rubric_and_inputs_pinned(self):
        for file in (self.ev / "rubric.md", self.inputs / "text.txt"):
            original = file.read_bytes()
            file.write_bytes(original + b"\nchanged")
            self.call("validate", code=1)
            file.write_bytes(original)
        (self.ev / "rubric.md").write_text("## C0\n## C0\n")
        self.call("validate", draft=True, code=1)

    def test_materials_are_separate(self):
        self.attempt(0, 1)
        self.attempt(3, 2)
        task = self.base / "A001"
        self.assertTrue((task / "skills/helper/SKILL.md").is_file())
        self.assertFalse(list(task.rglob("evaluations")))
        self.assertEqual({p.name for p in (self.base / "A002").iterdir()}, {"input.txt", "choices.json"})
        self.call("prepare", "--case", "C0", "--out", task, code=1)
        self.call("prepare", "--case", "C0", "--out", self.target / "extra", code=1)
        self.plan["runtime"]["helper"].append("evaluations/key.txt")
        write(self.approved, self.plan)
        self.call("validate", code=1)

    def test_symlinks_and_missing_dependencies(self):
        other = self.base / "passage"
        other.symlink_to(self.runs, target_is_directory=True)
        self.call("prepare", "--case", "C0", "--out", other / "A001", code=1)
        self.assertFalse(list(self.runs.iterdir()))
        (self.inputs / "shortcut").symlink_to(self.approved)
        self.call("validate", code=1)
        (self.inputs / "shortcut").unlink()
        del self.plan["runtime"]["helper"]
        write(self.approved, self.plan)
        self.call("validate", code=1)

    def test_no_handoff_for_omission_leak_partial_or_missing_log(self):
        self.attempt(0, 1, verdict="FAIL")
        self.attempt(1, 2, blind="leaked")
        self.attempt(2, 3, execution="partial")
        self.attempt(3, 4, execution="inference")
        (self.attempt(4, 5) / "trace.txt").unlink()
        result = self.verify()
        self.assertEqual(result["results"], dict(C0="FAIL", C1="NOT_RUN", C2="BLOCKED",
                                                C3="NOT_RUN", C4="BLOCKED", C5="NOT_RUN"))
        self.assertNotIn("handoff", result)

    def test_success_replay_then_stale_version_and_missing_evidence(self):
        for i in range(6):
            self.attempt(i, i)
        self.assertEqual(self.verify()["passed"], 5)
        self.attempt(1, 6, "A001")
        report = self.verify(0)
        self.assertEqual(report["total"], 6)
        self.assertEqual(report["passed"], 6)
        self.assertNotIn("attempts", report["handoff"])
        (self.runs / "A000/output.txt").write_text("changed")
        self.assertEqual(self.verify()["results"]["C0"], "BLOCKED")
        (self.dep / "added.txt").write_text("new dependency content")
        self.assertEqual(set(self.verify()["results"].values()), {"NOT_RUN"})

    def test_no_duplicate_blind_worker(self):
        self.attempt(0, 1)
        self.attempt(1, 2, executor="A001")
        self.assertIn("error", self.verify())

    def test_service_requires_live_readback(self):
        self.cases[-1].update(mode="service", environment="test")
        self.pin()
        folder = self.attempt(5, 1, environment="test", readback_sha256=sha(b"seen"))
        self.assertEqual(self.verify()["results"]["C5"], "BLOCKED")
        (folder / "readback.txt").write_bytes(b"seen")
        self.assertEqual(self.verify()["results"]["C5"], "PASS")

    def test_native_checks_deferred_but_do_not_replace_selection(self):
        for i in (3, 4):
            extra = dict(self.cases[i], id=f"N{i}", rubric=f"N{i}", platform="codex", mode="native")
            del extra["candidates"]
            self.cases.append(extra)
        self.pin()
        scope = self.call("validate")
        self.assertEqual(len(scope["native"]), 2)
        self.assertIn("C3", scope["required"])
        self.call("prepare", "--case", "N3", "--out", self.base / "A003", code=1)
        self.cases.pop()
        self.save()
        self.call("validate", draft=True, code=1)


if __name__ == "__main__":
    unittest.main()
