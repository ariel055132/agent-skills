#!/usr/bin/env python3
"""以暫存套件實跑兩支腳本的命令列介面。執行：python3 tests/test_scripts.py -v"""

from __future__ import annotations

import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"

VALID = """---
name: demo-skill
description: 整理會議紀錄時使用。
---

# SOP

## Phase 1：取得紀錄

1. **READ** `rules/demo-要求.md`、使用者的紀錄 → 要求與紀錄
2. **CHECK** 紀錄是否足夠
   - 足夠 → Phase 2 步驟 1
   - 不足 → Phase 1 步驟 3
3. **ASK** 使用者缺少的紀錄 → 取得答案後回到 Phase 1 步驟 1

## Phase 2：交付整理結果

1. **READ** `references/python-runtime.md`、`templates/note.md`、`templates/note.example.md` → 執行方式與骨架
2. **DELEGATE** 依執行方式執行 `scripts/count.py` → 結束碼
3. **WRITE** 回覆整理結果 → 本流程完成

```markdown
## Phase 9 - 圍欄內的示範不算流程
1. **亂寫** `rules/不存在.md`
```
"""
SCRIPT = '# /// script\n# requires-python = ">=3.9"\n# dependencies = []\n# ///\nprint(1)\n'


def run(script: str, *args: object, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)],
                          cwd=cwd, capture_output=True, encoding="utf-8")


class CheckPackage(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.package = Path(self.temp.name) / "測試 資料" / "demo-skill"
        for name, text in {"SKILL.md": VALID, "rules/demo-要求.md": "# 要求\n", "templates/note.md": "{{note}}\n",
                           "templates/note.example.md": "已決議\n", "references/python-runtime.md": "# 指引\n",
                           "scripts/count.py": SCRIPT, "rules/.DS_Store": ""}.items():
            path = self.package / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

    def check(self) -> subprocess.CompletedProcess:
        return run("check_skill_package.py", "--package", self.package)

    def assert_issue(self, old: str, new: str, expected: str) -> None:
        self.assertEqual(VALID.count(old), 1, old)
        (self.package / "SKILL.md").write_text(VALID.replace(old, new), encoding="utf-8")
        result = self.check()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(expected, result.stdout)

    def test_valid_package_passes_without_changes(self) -> None:
        def digest() -> str:
            files = sorted(p for p in self.package.rglob("*") if p.is_file())
            return hashlib.sha256(b"".join(p.read_bytes() for p in files)).hexdigest()
        before = digest()
        result = run("check_skill_package.py", "--package", "demo-skill", cwd=self.package.parent)
        self.assertEqual((result.returncode, result.stdout), (0, "[demo-skill] 6 步，0 個問題\n"), result.stderr)
        self.assertEqual(before, digest())

    def test_each_structural_problem_is_reported(self) -> None:
        cases = [
            ("name: demo-skill", "name: Demo_Skill", "name 只能用小寫"),
            ("name: demo-skill", "name: other-skill", "與資料夾名稱"),
            ("整理會議紀錄時使用。", "Use when: notes", "YAML 會解析錯誤"),
            ("整理會議紀錄時使用。", "整理 <notes> 時使用", "XML 標籤"),
            ("整理會議紀錄時使用。", "長" * 1025, "上限 1024"),
            ("description: 整理會議紀錄時使用。\n", "", "缺少 description"),
            ("# SOP\n", "# 流程\n", "沒有「# SOP」"),
            ("## Phase 2：交付整理結果", "## Phase 3：交付整理結果", "編號應為 2"),
            ("## Phase 2：交付整理結果", "## Phase 2 - 交付", "標題不符合"),
            ("3. **ASK**", "4. **ASK**", "編號應為 3"),
            ("**WRITE** 回覆", "**回覆** 使用者", "恰好一個動詞"),
            ("**WRITE** 回覆", "**WRITE** 並 **CHECK** 回覆", "恰好一個動詞"),
            ("   - 不足 → Phase 1 步驟 3\n", "", "少於兩個分支"),
            ("不足 → Phase 1 步驟 3", "不足 → Phase 7 步驟 3", "不存在的 Phase 7 步驟 3"),
            ("不足 → Phase 1 步驟 3", "不足 → 本流程完成", "分支直接結束"),
            ("不足 → Phase 1 步驟 3", "不足就再看看", "沒有「→ Phase N 步驟 M」"),
            ("不足 → Phase 1 步驟 3", "不足 → Phase 2 步驟 1", "沒有任何路徑會走到 Phase 1 步驟 3"),
            ("足夠 → Phase 2 步驟 1", "足夠 → Phase 1 步驟 1", "到不了「本流程完成」"),
            (" → 取得答案後回到 Phase 1 步驟 1", " → 答案", "沒有寫答覆後前往何處"),
            (" → 結束碼", "", "沒有「→ <產出>」"),
            (" → 本流程完成", " → 結果", "沒有「→ 本流程完成」"),
            ("**READ** `rules/demo-要求.md`、", "**READ** ", "沒有 READ 步驟讀取 rules/demo-要求.md"),
            ("**WRITE** 回覆", "**WRITE** 依 `rules/demo-要求.md` 回覆", "不是 READ，卻點名規則檔"),
            ("`references/python-runtime.md`", "`references/missing.md`", "引用的檔案不存在：references/missing.md"),
            ("`references/python-runtime.md`、", "", "沒有 READ 步驟讀取 references/ 的執行指引"),
            ("執行 `scripts/count.py`", "執行計數", "沒有 DELEGATE 步驟執行 scripts/count.py"),
        ]
        for old, new, expected in cases:
            with self.subTest(expected=expected):
                self.assert_issue(old, new, expected)

    def test_resource_problems_are_reported(self) -> None:
        (self.package / "templates/note.example.md").unlink()
        (self.package / "scripts/count.py").write_text("print(1)\n", encoding="utf-8")
        output = self.check().stdout
        self.assertIn("templates/note.md 缺少成對的 templates/note.example.md", output)
        self.assertIn("缺少 PEP 723", output)

    def test_quoted_and_folded_descriptions_are_accepted(self) -> None:
        for value in ('"整理: 會議 # 紀錄"', ">-\n  整理: 會議\n  紀錄時使用"):
            with self.subTest(value=value):
                (self.package / "SKILL.md").write_text(VALID.replace("整理會議紀錄時使用。", value), encoding="utf-8")
                self.assertEqual(self.check().returncode, 0)

    def test_unreadable_input_exits_with_2(self) -> None:
        self.assertEqual(run("check_skill_package.py").returncode, 2)
        missing = run("check_skill_package.py", "--package", self.package / "none")
        self.assertEqual((missing.returncode, missing.stdout), (2, ""))
        (self.package / "SKILL.md").write_bytes(b"\xff\xfe\x00")
        broken = self.check()
        self.assertEqual((broken.returncode, broken.stdout), (2, ""))
        self.assertIn("UTF-8", broken.stderr)

    def test_help(self) -> None:
        for script in ("check_skill_package.py", "trace_skill_chain.py"):
            result = run(script, "--help")
            self.assertEqual(result.returncode, 0)
            self.assertIn("結束碼", result.stdout)


class TraceChain(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "技能 目錄"
        bodies = {"entry": "呼叫 `helper`", "helper": "呼叫 `../shared/SKILL.md`", "shared": "回到 `helper`",
                  "caller": "交給 entry 處理", "side": "只有 caller-side 與 entry-point，不是呼叫",
                  "example": "```text\n示範 entry\n```"}
        for name, body in bodies.items():
            (self.root / name).mkdir(parents=True)
            (self.root / name / "SKILL.md").write_text(
                f"---\nname: {name}\ndescription: 可搭配 entry 使用\n---\n{body}\n", encoding="utf-8")
        (self.root / "docs").mkdir()

    def test_chain_and_copy_set(self) -> None:
        result = run("trace_skill_chain.py", "--skills-root", self.root, "--entry", "entry")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("  caller → entry（SKILL.md:5）", result.stdout)
        self.assertIn("  helper → shared（SKILL.md:5）", result.stdout)
        copied = result.stdout.split("工作副本需複製：\n")[1].split()
        self.assertEqual(copied, ["caller", "entry", "helper", "shared"])

    def test_unknown_entry_lists_candidates(self) -> None:
        result = run("trace_skill_chain.py", "--skills-root", self.root, "--entry", "nope")
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertIn("可用的有：caller、entry", result.stderr)
        self.assertEqual(run("trace_skill_chain.py", "--skills-root", self.root / "x", "--entry", "a").returncode, 2)


if __name__ == "__main__":
    unittest.main()
