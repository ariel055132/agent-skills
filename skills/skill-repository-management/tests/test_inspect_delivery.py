"""Exercise the CLI with synthetic, disposable candidates."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/inspect_delivery.py"


class InspectionTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.source = self.base / "測試 套件"
        self.source.mkdir()
        self.entry = self.source / "SKILL.md"
        self.entry.write_text("---\nname: sample\ndescription: 範例\n---\n", encoding="utf-8")
        self.report = self.base / "baseline.json"

    def call(self, *args, code=0):
        result = subprocess.run([sys.executable, "-I", "-B", str(SCRIPT), *args],
                                cwd=self.base, timeout=10, capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr)
        return result

    def scan(self, code=0):
        return self.call("scan", "--source", self.source, code=code)

    def compare(self, code=0):
        return self.call("compare", "--source", self.source, "--baseline", self.report, code=code)

    def test_help_and_stable_read_only_scan(self):
        self.assertIn("compare", self.call("--help").stdout)
        self.report.write_text(self.scan().stdout)
        self.assertEqual(self.scan().stdout, self.report.read_text())
        self.assertEqual(list(self.source.iterdir()), [self.entry])
        self.assertFalse(any(json.loads(self.compare().stdout)["changes"].values()))

    def test_add_remove_modify_and_exec_bit(self):
        before = self.source / "old"
        before.mkdir()
        self.report.write_text(self.scan().stdout)
        before.rmdir()
        (self.source / "新檔").write_text("demo")
        self.entry.chmod(0o700)
        changes = json.loads(self.compare(1).stdout)["changes"]
        self.assertEqual(changes, {"added": ["新檔"], "removed": ["old"], "modified": ["SKILL.md"]})
        self.report.write_text(self.scan().stdout)
        self.entry.write_text("changed")
        self.assertEqual(json.loads(self.compare(1).stdout)["changes"]["modified"], ["SKILL.md"])

    def test_findings_do_not_repeat_content(self):
        marker = "synthetic-value-only"
        lines = ["gh" + "p_" + marker, "pass" + "word=" + marker, marker + "@invalid.test",
                 "/" + "Users/" + marker + "/file", "-----BEGIN " + "PRIVATE KEY-----"]
        self.entry.write_text("\n".join(lines))
        found = self.scan(1)
        self.assertNotIn(marker, found.stdout + found.stderr)
        kinds = {item["kind"] for item in json.loads(found.stdout)["findings"]}
        self.assertTrue({"token_pattern", "credential", "email", "machine_path", "private_key"} <= kinds)
        self.report.write_text(found.stdout)
        self.compare(2)

    def test_reject_links_archives_and_hidden_content(self):
        (self.source / "nested").symlink_to(self.base)
        (self.source / "bad.zip").write_bytes(b"ignored")
        (self.source / ".env").write_text("ignored")
        (self.source / ".hidden").mkdir()
        (self.source / ".hidden/secret").write_text("ignored")
        os.link(self.entry, self.source / "shared")
        os.mkfifo(self.source / "pipe")
        report = json.loads(self.scan(1).stdout)
        self.assertFalse(report["entries"])
        kinds = {item["kind"] for item in report["findings"]}
        self.assertEqual(kinds, {"link", "excluded", "non_regular_or_shared", "missing_entry"})

    def test_unknown_content_blocks_publication(self):
        (self.source / "binary").write_bytes(b"\xff")
        (self.source / "zero").write_bytes(b"a\x00b")
        (self.source / "long").write_text("x" * 16385)
        with (self.source / "large").open("wb") as file:
            file.truncate(4 * 1024 * 1024 + 1)
        found = json.loads(self.scan(1).stdout)["findings"]
        self.assertCountEqual([i["kind"] for i in found], ["binary", "binary", "long_line", "oversize"])

    def test_missing_or_unsafe_input(self):
        self.entry.unlink()
        self.assertEqual(json.loads(self.scan(1).stdout)["findings"][0]["kind"], "missing_entry")
        alias = self.base / "alias"
        alias.symlink_to(self.source)
        self.call("scan", "--source", alias, code=2)
        self.call("scan", "--source", self.base / "missing", code=2)

    def test_invalid_or_reused_baseline(self):
        original = self.scan().stdout
        self.report.write_text(original)
        comparison = self.compare().stdout
        record = json.loads(original)
        record["entries"]["SKILL.md"]["sha256"] = "invalid"
        for value in ["", "{}", json.dumps(record), comparison]:
            self.report.write_text(value)
            self.assertFalse(self.compare(2).stdout)
        self.report.unlink()
        self.report.symlink_to(self.entry)
        self.compare(2)


if __name__ == "__main__":
    unittest.main()
