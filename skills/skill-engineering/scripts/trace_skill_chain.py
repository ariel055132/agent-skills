#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""列出入口 Skill 的上下游呼叫鏈，以及製作工作副本時需要一併複製的 Skill。只讀取，不修改任何檔案。"""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import sys

FENCE = re.compile(r"^\s*(`{3,}|~{3,})")


class InputError(Exception):
    """輸入無法產生呼叫鏈（結束碼 2）。"""


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise InputError(f"無法讀取：{path}（{error}）") from None


def body_lines(text: str) -> list:
    """回傳 [(行號, 內容)]，略過 frontmatter 與程式碼圍欄；兩者提到的名稱不是呼叫。"""
    lines, start = text.splitlines(), 0
    if lines and lines[0].strip() == "---":
        for index, line in enumerate(lines[1:], start=1):
            if line.strip() == "---":
                start = index + 1
                break
    result, opening = [], ""
    for number, line in enumerate(lines[start:], start=start + 1):
        match = FENCE.match(line)
        if opening:
            if match and match[1][0] == opening[0] and len(match[1]) >= len(opening):
                opening = ""
        elif match:
            opening = match[1]
        else:
            result.append((number, line))
    return result


def find_calls(root: Path) -> dict:
    """回傳 {Skill: {被引用的 Skill: [行號]}}，只看各 SKILL.md 的主體。"""
    names = sorted(p.name for p in root.iterdir() if (p / "SKILL.md").is_file())
    patterns = {name: re.compile(rf"(?<![\w-]){re.escape(name)}(?![\w-])") for name in names}
    calls = {}
    for caller in names:
        found = {}
        for number, line in body_lines(read_text(root / caller / "SKILL.md")):
            for callee, pattern in patterns.items():
                if callee != caller and pattern.search(line):
                    found.setdefault(callee, []).append(number)
        calls[caller] = found
    return calls


def closure(edges: dict, starts: list) -> set:
    seen, pending = set(), list(starts)
    while pending:
        name = pending.pop()
        if name not in seen:
            seen.add(name)
            pending.extend(edges.get(name, ()))
    return seen


def print_edges(title: str, calls: dict, callers: set, callees: set) -> None:
    print(title)
    rows = [(a, b, lines) for a in sorted(callers) for b, lines in sorted(calls[a].items()) if b in callees]
    for caller, callee, lines in rows:
        print(f"  {caller} → {callee}（SKILL.md:{','.join(map(str, lines))}）")
    if not rows:
        print("  （無）")


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="結束碼：0 已取得呼叫鏈；2 參數或檔案無法讀取。只依 SKILL.md 主體的文字引用判斷，提到名稱不一定代表會執行。")
    parser.add_argument("--skills-root", required=True, type=Path, metavar="DIR",
                        help="存放各 Skill 資料夾的根目錄；相對路徑以目前工作目錄為準")
    parser.add_argument("--entry", nargs="+", required=True, metavar="NAME", help="一個以上的入口 Skill 名稱")
    args = parser.parse_args()
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    try:
        if not args.skills_root.is_dir():
            raise InputError(f"不是資料夾：{args.skills_root}")
        calls = find_calls(args.skills_root)
        missing = [name for name in args.entry if name not in calls]
        if missing:
            raise InputError(f"{args.skills_root} 中沒有 {'、'.join(missing)}；可用的有：{'、'.join(calls) or '無'}")
    except InputError as error:
        print(f"錯誤：{error}", file=sys.stderr)
        return 2
    callers = {}
    for caller, callees in calls.items():
        for callee in callees:
            callers.setdefault(callee, []).append(caller)
    entry = set(args.entry)
    upstream, downstream = closure(callers, args.entry), closure(calls, args.entry)
    print(f"入口：{'、'.join(sorted(entry))}")
    print_edges("上游（會用到入口的 Skill）：", calls, upstream, upstream)
    print_edges("下游（入口會用到的 Skill）：", calls, downstream, downstream)
    print("工作副本需複製：")
    for name in sorted(closure(calls, list(upstream))):
        print(f"  {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
