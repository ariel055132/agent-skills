"""以真實瀏覽器驗證 render_class_diagram.py；找不到瀏覽器時略過需要產圖的測試。"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
SCRIPT = SKILL / "scripts" / "render_class_diagram.py"
STYLES = """
    classDef added fill:#d4edda
    classDef changed fill:#fff3cd
    classDef removed fill:#f8d7da
"""


def run(*args, cwd=None, env=None):
    done = subprocess.run([sys.executable, "-B", str(SCRIPT), *map(str, args)], cwd=cwd, env={**os.environ, **(env or {})},
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")
    return done.returncode, done.stdout, done.stderr


class RenderTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve() / "類別圖 測試"
        self.folder.mkdir()
        self.source = self.folder / "訂單 圖稿.mmd"
        self.image = self.source.with_suffix(".png")

    def draw(self, body, styles=STYLES):
        self.source.write_text("classDiagram\n" + body + styles, encoding="utf-8")
        code, out, err = run("--input", self.source.name, cwd=self.folder)
        if code == 3:
            self.skipTest(err.strip())
        return code, json.loads(out)

    def assert_problem(self, body, expected, styles=STYLES):
        code, result = self.draw(body, styles)
        self.assertEqual((code, result["image"]), (1, None), result)
        self.assertIn(expected, "\n".join(result["problems"]))
        self.assertFalse(self.image.exists())

    def test_template_example_is_rendered(self):
        self.source.write_text((SKILL / "templates/class-diagram.example.mmd").read_text(encoding="utf-8"), encoding="utf-8")
        code, out, err = run("--input", self.source)
        if code == 3:
            self.skipTest(err.strip())
        result = json.loads(out)
        self.assertEqual((code, result["image"]), (0, str(self.image)))
        self.assertEqual(result["classes"], {
            "added": ["ReportExporter", "CsvReportExporter", "ReportService"], "changed": ["Order"],
            "removed": ["LegacyReportPrinter"], "unchanged": ["OrderItem", "OrderRepository"]})
        self.assertEqual(self.image.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

    def test_style_after_class_def_is_reported(self):
        self.assert_problem(STYLES + '    class A["🆕 A"]:::added\n', "A：樣式 added 沒有生效", styles="")
        self.assert_problem('    class A["🆕 A"]\n' + STYLES + "    class A:::added\n", "A：樣式 added 沒有生效", styles="")

    def test_missing_class_def_is_reported(self):
        self.assert_problem('    class A["🆕 A"]:::added\n', "A：樣式 added 沒有生效", styles="")

    def test_symbol_and_style_must_match(self):
        self.assert_problem('    class A["🆕 A"]:::changed\n', "A：標題符號是 🆕，樣式是 changed")
        self.assert_problem('    class A["❌ A"]\n', "A：標題符號是 ❌，樣式是 無")
        self.assert_problem("    class A:::added\n", "A：標題符號是 無，樣式是 added")

    def test_changed_class_must_show_what_changed(self):
        body = '    class A["✏️ A"]:::changed {\n        +x() void\n    }\n'
        self.assert_problem(body, "A：標為修改，但沒有成員符號也沒有說明")
        self.assertEqual(self.draw(body + '    note for A "移到另一個檔案"\n')[0], 0)

    def test_marked_member_needs_marked_class(self):
        self.assert_problem("    class A {\n        +x() void 🆕\n    }\n", "A：成員有變動符號，但類別沒有標為修改")

    def test_syntax_error_and_other_diagrams_are_reported(self):
        self.assert_problem("    class A {\n        +x() void\n", "語法錯誤")
        self.source.write_text("flowchart LR\n    A --> B\n", encoding="utf-8")
        code, out, _ = run("--input", self.source)
        self.assertEqual(code, 1)
        self.assertIn("不是類別圖", out)

    def test_rerun_replaces_image_and_failure_keeps_it(self):
        self.assertEqual(self.draw("    class A\n")[0], 0)
        first = self.image.read_bytes()
        self.assertEqual(self.draw("    class A\n    class LongerName\n")[0], 0)
        second = self.image.read_bytes()
        self.assertNotEqual(first, second)
        self.assertEqual(self.draw("    class A {\n")[0], 1)
        self.assertEqual(self.image.read_bytes(), second)

    def test_markup_in_source_is_not_executed(self):
        code, result = self.draw('    class A {\n        +x() void\n    }\n    note "</script><script>document.title=1</script>"\n')
        self.assertEqual(code, 0, result)

    def test_input_errors(self):
        for args in ([], ["--input", self.folder / "不存在.mmd"], ["--input", self.source, "--output", self.folder / "沒有" / "a.png"]):
            code, out, err = run(*args)
            self.assertEqual((code, out), (2, ""), err)

    def test_environment_problems(self):
        self.source.write_text("classDiagram\n    class A\n", encoding="utf-8")
        code, out, err = run("--input", self.source, "--browser", self.folder / "沒有瀏覽器")
        self.assertEqual((code, out), (3, ""))
        self.assertIn("找不到指定的瀏覽器", err)
        offline = {"https_proxy": "http://127.0.0.1:9", "HTTPS_PROXY": "http://127.0.0.1:9", "no_proxy": "", "NO_PROXY": ""}
        code, out, err = run("--input", self.source, "--browser", sys.executable, "--cache-dir", self.folder / "空快取", env=offline)
        self.assertEqual((code, out), (3, ""))
        self.assertIn("無法取得 Mermaid", err)
        self.assertFalse(self.image.exists())


if __name__ == "__main__":
    unittest.main()
