#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""檢查 Skill 的標頭與資源。預設嚴格檢查 SOP，既有非 SOP 須明確指定。只讀取，不修改任何檔案。"""

from __future__ import annotations

import argparse
import hashlib
import stat
from urllib.parse import unquote, urlsplit
from dataclasses import dataclass, field
from pathlib import Path
import re
import sys

VERBS = ("READ", "THINK", "WRITE", "ASK", "CHECK", "DELEGATE")
END_MARK = "本流程完成"
RESOURCE_DIRS = ("rules", "templates", "references", "scripts", "assets")

# 官方限制：https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices
NAME_LIMIT = 64
DESCRIPTION_LIMIT = 1024
BODY_LINE_LIMIT = 500
RESERVED_WORDS = ("anthropic", "claude")

FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
PHASE = re.compile(r"^## Phase (\d+)：(\S.*)$")
STEP = re.compile(r"^(\d+)\. (.*)$")
BRANCH = re.compile(r"^\s+[-*] (.*)$")
BOLD = re.compile(r"\*\*([^*]+)\*\*")
JUMP = re.compile(r"Phase (\d+) 步驟 (\d+)")
CODE = re.compile(r"`([^`]+)`")
LINK = re.compile(r"\]\(([^)\s#]+)")

StepId = tuple  # (Phase 編號, 步驟編號)


class InputError(Exception):
    """輸入的套件無法讀取（結束碼 2）。"""


@dataclass(frozen=True)
class Issue:
    line: int
    kind: str
    message: str


@dataclass
class Step:
    phase: int
    number: int
    line: int
    text: str
    branches: list = field(default_factory=list)  # [(行號, 內容)]

    @property
    def label(self) -> str:
        return f"Phase {self.phase} 步驟 {self.number}"

    @property
    def verb(self) -> str:
        bold = BOLD.findall(self.text)
        return bold[0] if len(bold) == 1 and bold[0] in VERBS else ""

    @property
    def full_text(self) -> str:
        return "\n".join([self.text, *(text for _, text in self.branches)])


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise InputError(f"找不到檔案：{path}") from None
    except UnicodeDecodeError as error:
        raise InputError(f"不是有效的 UTF-8 檔案：{path}（{error}）") from None
    except OSError as error:
        raise InputError(f"無法讀取：{path}（{error}）") from None


def blank_fences(lines: list) -> list:
    """清空程式碼圍欄內的文字，保留行號，避免把示範內容當成流程。"""
    result, opening = [], ""
    for line in lines:
        match = FENCE.match(line)
        if opening:
            if match and match[1][0] == opening[0] and len(match[1]) >= len(opening):
                opening = ""
            result.append("")
        elif match:
            opening = match[1]
            result.append("")
        else:
            result.append(line)
    return result


def split_frontmatter(lines: list) -> tuple:
    """回傳 ({鍵: (行號, 原始值, 續行)}, 主體起始索引)；沒有 frontmatter 時索引為 0。"""
    if not lines or lines[0].strip() != "---":
        return {}, 0
    fields, current = {}, None
    for index, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            return fields, index + 1
        match = re.match(r"^([A-Za-z][\w-]*):(?:\s+(.*))?$", line)
        if match:
            current = match[1]
            fields[current] = (index + 1, (match[2] or "").strip(), [])
        elif current and line.strip():
            fields[current][2].append(line.strip())
    return {}, 0


def scalar_value(raw: str, extra: list) -> tuple:
    """解析單一 YAML 字串值，回傳 (內容, 語法問題)。"""
    if re.match(r"^[|>][+-]?\d?$", raw):
        return " ".join(extra), ""
    text = " ".join([raw, *extra]).strip()
    if text[:1] in ("'", '"'):
        if len(text) < 2 or text[-1] != text[0]:
            return text, "引號沒有成對"
        return text[1:-1], ""
    if ": " in text or text.endswith(":") or " #" in text:
        return text, "未加引號的值含有「: 」或「 #」，YAML 會解析錯誤或截斷"
    if text[:1] in tuple("[]{}*&!%@`|>,?") or text.startswith("- "):
        return text, "未加引號的值以 YAML 特殊符號開頭"
    return text, ""


def check_frontmatter(package: Path, lines: list) -> tuple:
    fields, body_start = split_frontmatter(lines)
    if not body_start:
        return [Issue(1, "frontmatter", "缺少以 --- 包住的 frontmatter")], 0
    issues, values = [], {}
    for key in ("name", "description"):
        if key not in fields:
            issues.append(Issue(1, "frontmatter", f"缺少 {key}"))
            continue
        line, raw, extra = fields[key]
        value, problem = scalar_value(raw, extra)
        values[key] = (line, value)
        if problem:
            issues.append(Issue(line, "frontmatter", f"{key} {problem}"))
        if not value:
            issues.append(Issue(line, "frontmatter", f"{key} 是空的"))
        if re.search(r"</?[A-Za-z][^>]*>", value):
            issues.append(Issue(line, "frontmatter", f"{key} 含有 XML 標籤"))
    if values.get("name", (0, ""))[1]:
        line, name = values["name"]
        if not re.fullmatch(r"[a-z0-9-]+", name) or len(name) > NAME_LIMIT:
            issues.append(Issue(line, "frontmatter", f"name 只能用小寫英數字與連字號，最多 {NAME_LIMIT} 字元"))
        if any(word in name for word in RESERVED_WORDS):
            issues.append(Issue(line, "frontmatter", f"name 含有保留字（{'、'.join(RESERVED_WORDS)}）"))
        if name != package.name:
            issues.append(Issue(line, "frontmatter", f"name「{name}」與資料夾名稱「{package.name}」不同"))
    if len(values.get("description", (0, ""))[1]) > DESCRIPTION_LIMIT:
        line, text = values["description"]
        issues.append(Issue(line, "frontmatter", f"description 有 {len(text)} 字元，上限 {DESCRIPTION_LIMIT}"))
    return issues, body_start


def parse_sop(lines: list, body_start: int) -> tuple:
    """回傳 (步驟清單或 None, 格式問題)。lines 必須已清空程式碼圍欄。"""
    starts = [i for i in range(body_start, len(lines)) if lines[i].strip() == "# SOP"]
    if not starts:
        return None, [Issue(body_start + 1, "SOP", "沒有「# SOP」區段")]
    issues = [Issue(i + 1, "SOP", "「# SOP」區段重複") for i in starts[1:]]
    steps, phase, current = [], 0, None
    for index in range(starts[0] + 1, len(lines)):
        line, number = lines[index], index + 1
        if line.startswith("# "):
            break
        if line.startswith("## "):
            match, current = PHASE.match(line), None
            if not match:
                issues.append(Issue(number, "Phase", f"標題不符合「## Phase N：<里程碑>」：{line}"))
                phase = 0
                continue
            expected = max((step.phase for step in steps), default=0) + 1
            phase = int(match[1])
            if phase != expected:
                issues.append(Issue(number, "Phase", f"編號應為 {expected}，實際是 {phase}（或前一個 Phase 沒有步驟）"))
            continue
        match = STEP.match(line)
        if match and phase:
            current = Step(phase, int(match[1]), number, match[2])
            expected = sum(step.phase == phase for step in steps) + 1
            if current.number != expected:
                issues.append(Issue(number, "步驟", f"{current.label} 的編號應為 {expected}"))
            steps.append(current)
            continue
        match = BRANCH.match(line)
        if match and current:
            current.branches.append((number, match[1]))
    if not steps:
        issues.append(Issue(starts[0] + 1, "SOP", "「# SOP」沒有任何步驟"))
    return steps, issues


def jump_target(text: str) -> StepId | None:
    match = JUMP.search(text.rsplit("→", 1)[-1]) if "→" in text else None
    return (int(match[1]), int(match[2])) if match else None


def check_flow(steps: list) -> list:
    issues, edges, ends = [], {}, set()
    by_id = {(step.phase, step.number): step for step in steps}

    def connect(step: Step, line: int, target: StepId) -> None:
        if target in by_id:
            edges[(step.phase, step.number)].append(target)
        else:
            issues.append(Issue(line, "跳轉", f"{step.label} 指向不存在的 Phase {target[0]} 步驟 {target[1]}"))

    for position, step in enumerate(steps):
        key = (step.phase, step.number)
        edges.setdefault(key, [])
        bold = BOLD.findall(step.text)
        if not step.verb or not step.text.startswith(f"**{step.verb}**"):
            issues.append(Issue(step.line, "動詞", f"{step.label} 須以恰好一個動詞開頭（{'、'.join(VERBS)}），目前是 {bold or '沒有粗體動詞'}"))
        if step.verb == "CHECK":
            if len(step.branches) < 2:
                issues.append(Issue(step.line, "分支", f"{step.label} 的 CHECK 少於兩個分支"))
            for line, text in step.branches:
                target = jump_target(text)
                if target:
                    connect(step, line, target)
                    continue
                if "→" in text and END_MARK in text.rsplit("→", 1)[-1]:
                    ends.add(key)
                    issues.append(Issue(line, "分支", f"{step.label} 的分支直接結束，應指向以「→ {END_MARK}」結尾的步驟：{text}"))
                else:
                    issues.append(Issue(line, "分支", f"{step.label} 的分支沒有「→ Phase N 步驟 M」：{text}"))
            continue
        if "→" not in step.text:
            issues.append(Issue(step.line, "產出", f"{step.label} 沒有「→ <產出>」"))
        elif END_MARK in step.text.rsplit("→", 1)[-1]:
            ends.add(key)
            continue
        if step.verb == "ASK":
            target = jump_target(step.text)
            if target:
                connect(step, step.line, target)
            else:
                issues.append(Issue(step.line, "跳轉", f"{step.label} 的 ASK 沒有寫答覆後前往何處"))
        elif position + 1 < len(steps):
            following = steps[position + 1]
            edges[key].append((following.phase, following.number))
        else:
            issues.append(Issue(step.line, "結束", f"最後的 {step.label} 沒有「→ {END_MARK}」"))

    reachable = closure(edges, [(steps[0].phase, steps[0].number)])
    for key, step in by_id.items():
        if key not in reachable:
            issues.append(Issue(step.line, "路徑", f"沒有任何路徑會走到 {step.label}"))
        elif not closure(edges, [key]) & ends:
            issues.append(Issue(step.line, "路徑", f"從 {step.label} 出發到不了「{END_MARK}」"))
    return issues


def closure(edges: dict, starts: list) -> set:
    seen, pending = set(), list(starts)
    while pending:
        key = pending.pop()
        if key not in seen:
            seen.add(key)
            pending.extend(edges.get(key, []))
    return seen


def local_paths(text: str) -> list:
    """取出指向套件內資源或相鄰 Skill 的檔案路徑，略過代稱與目錄。"""
    prefixes = tuple(f"{name}/" for name in RESOURCE_DIRS) + ("../",)
    found = [*CODE.findall(text), *LINK.findall(text)]
    return [p for p in found if p.startswith(prefixes) and not re.search(r"[<>{}*\s]", p) and Path(p).suffix]


def files_in(package: Path, name: str) -> list:
    folder = package / name
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.rglob("*")
                  if p.is_file() and not any(part.startswith((".", "__")) for part in p.relative_to(folder).parts))


def check_resources(package: Path, steps: list) -> list:
    issues, read, delegated = [], set(), set()
    for step in steps:
        paths = local_paths(step.full_text)
        if step.verb == "READ":
            read.update(paths)
        elif step.verb == "DELEGATE":
            delegated.update(paths)
        if step.verb != "READ":
            issues.extend(Issue(step.line, "載入", f"{step.label} 不是 READ，卻點名規則檔 {p}")
                          for p in paths if p.startswith("rules/"))
        if step.verb in ("READ", "DELEGATE"):
            issues.extend(Issue(step.line, "引用", f"{step.label} 引用的檔案不存在：{p}")
                          for p in paths if not (package / p).exists())

    for path in [*files_in(package, "rules"), *files_in(package, "templates")]:
        relative = path.relative_to(package).as_posix()
        if relative not in read:
            issues.append(Issue(0, "載入", f"沒有 READ 步驟讀取 {relative}"))

    templates = {p.relative_to(package / "templates").as_posix() for p in files_in(package, "templates")}
    for name in sorted(templates):
        stem, suffix = name[: -len(Path(name).suffix)] if Path(name).suffix else name, Path(name).suffix
        partner = f"{stem[:-len('.example')]}{suffix}" if stem.endswith(".example") else f"{stem}.example{suffix}"
        if partner not in templates:
            issues.append(Issue(0, "樣板", f"templates/{name} 缺少成對的 templates/{partner}"))

    issues.extend(check_scripts(package, delegated))
    if any(p.startswith("scripts/") for p in delegated) and not any(p.startswith("references/") for p in read):
        issues.append(Issue(0, "腳本", "SOP 會執行腳本，但沒有 READ 步驟讀取 references/ 的執行指引"))
    return issues


def check_scripts(package: Path, delegated: set, *, prose: bool = False) -> list:
    issues = []
    for path in files_in(package, "scripts"):
        if path.suffix != ".py":
            continue
        relative = path.relative_to(package).as_posix()
        if path.is_symlink() or (package / "scripts").is_symlink():
            issues.append(Issue(0, "腳本", f"不可透過連結讀取 {relative}"))
            continue
        header = re.search(r"^# /// script\n((?:#.*\n)*?)# ///$", read_text(path), re.MULTILINE)
        if relative in delegated or prose:
            if not header or "requires-python" not in header[1] or "dependencies" not in header[1]:
                issues.append(Issue(0, "腳本", f"{relative} 缺少 PEP 723 的 requires-python 或 dependencies"))
        elif header:
            issues.append(Issue(0, "腳本", f"沒有 DELEGATE 步驟執行 {relative}"))
    return issues


def local_links(text: str):
    """Markdown links are relative to the package. Inline code often names user files."""
    for path in LINK.findall(text):
        if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:|^//", path):
            value = unquote(urlsplit(path).path)
            if value:
                yield value
    for path in CODE.findall(text):
        path = path.removeprefix("./")
        sibling = re.fullmatch(r"\.\./[a-z0-9-]+/(?:SKILL\.md|(?:rules|references|scripts|templates|assets)/.+)", path)
        if sibling or path.startswith(tuple(k + "/" for k in RESOURCE_DIRS)):
            if Path(path).suffix and not re.search(r"[<>{}*\s]", path):
                yield path.split("#", 1)[0]


def valid_reference(package: Path, ref: str) -> bool:
    parts = Path(ref).parts
    if not parts or Path(ref).is_absolute() or "\\" in ref or "\x00" in ref:
        return False
    base = package
    if parts[0] == "..":
        if len(parts) < 3 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", parts[1]):
            return False
        base, parts = package.parent, parts[1:]
    for part in parts:
        if part == "..":
            return False
        base = base / part
        if base.is_symlink():
            return False
    return base.is_file()


def check_prose(package: Path, lines: list, body_start: int) -> list:
    issues, refs = [], set()
    body = lines[body_start:]
    if not any(line.strip() and not line.lstrip().startswith("#") for line in body):
        issues.append(Issue(body_start + 1, "主體", "缺少可執行的文字指引"))
    for number, line in enumerate(body, body_start + 1):
        if re.match(r"^\s*(?:#{1,6}\s*SOP\b|##\s*Phase\s+\d+|\d+\.\s+\*\*(?:"
                    + "|".join(VERBS) + r")\*\*)", line, re.I):
            issues.append(Issue(number, "SOP", "含 SOP 標記，請用嚴格 SOP 模式檢查"))
            break
        for ref in sorted(set(local_links(line))):
            if not valid_reference(package, ref):
                issues.append(Issue(number, "引用", f"引用的檔案不存在或路徑不安全：{ref}"))
            refs.add(Path(ref).as_posix())
    scripts = {p.relative_to(package).as_posix() for p in files_in(package, "scripts") if p.suffix == ".py"}
    issues.extend(check_scripts(package, refs, prose=True))
    for script in sorted(scripts - refs):
        issues.append(Issue(0, "腳本", f"主體未引用 {script}"))
    if scripts and not any(r.startswith("references/") and r.endswith(".md") for r in refs):
        issues.append(Issue(0, "腳本", "主體缺少 references/ 的執行指引"))
    return issues


def original_files(root: Path) -> dict:
    """Snapshot every file and directory except the top-level evaluations tree."""
    files = {}

    def visit(folder):
        for child in folder.iterdir():
            mode = child.lstat().st_mode
            key = child.relative_to(root).as_posix()
            if key == "evaluations" and stat.S_ISDIR(mode):
                continue
            if stat.S_ISDIR(mode):
                files[key] = ("directory",)
                visit(child)
            elif stat.S_ISREG(mode) and child.stat().st_nlink == 1:
                files[key] = (mode & 0o111, hashlib.sha256(child.read_bytes()).digest())
            else:
                raise InputError(f"不是獨立普通檔案：{key}")
    visit(root)
    return files


def evaluation_scope(package: Path, previous: Path) -> list:
    previous = previous.absolute()
    if (previous.is_symlink() or package.is_symlink() or not previous.is_dir()
            or previous.name != package.name or previous.samefile(package)):
        raise InputError("需要另一份同名實體舊版套件")
    evaluation = package / "evaluations"
    if evaluation.is_symlink() or not evaluation.is_dir():
        return [Issue(0, "驗收範圍", "候選缺少獨立 evaluations/ 目錄")]
    old, new = original_files(previous), original_files(package)
    return [Issue(0, "驗收範圍", f"超出 evaluations/ 的異動：{path}")
            for path in sorted(old.keys() | new.keys()) if old.get(path) != new.get(path)]


def check_package(package: Path, *, mode: str = "sop", previous: Path | None = None) -> tuple:
    """回傳 (步驟數, 問題清單)。"""
    if package.is_symlink() or (package / "SKILL.md").is_symlink():
        raise InputError(f"請使用獨立實體副本：{package}")
    if not package.is_dir():
        raise InputError(f"不是資料夾：{package}")
    package = package.absolute()
    raw = read_text(package / "SKILL.md").splitlines()
    issues, body_start = check_frontmatter(package, raw)
    if len(raw) - body_start > BODY_LINE_LIMIT:
        issues.append(Issue(1, "長度", f"SKILL.md 主體有 {len(raw) - body_start} 行，上限 {BODY_LINE_LIMIT}"))
    lines = blank_fences(raw)
    if previous is not None:
        issues.extend(evaluation_scope(package, previous))
    if mode == "non-sop":
        issues.extend(check_prose(package, lines, body_start))
        return 0, sorted(issues, key=lambda issue: (issue.line or sys.maxsize, issue.kind))
    steps, sop_issues = parse_sop(lines, body_start)
    issues.extend(sop_issues)
    if steps:
        issues.extend(check_flow(steps))
        issues.extend(check_resources(package, steps))
    return len(steps or []), sorted(issues, key=lambda issue: (issue.line or sys.maxsize, issue.kind))


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="結束碼：0 沒有問題；1 發現結構問題；2 參數或檔案無法讀取。")
    parser.add_argument("--package", nargs="+", required=True, type=Path, metavar="DIR",
                        help="一個以上的 Skill 套件資料夾；相對路徑以目前工作目錄為準")
    parser.add_argument("--format", choices=("sop", "non-sop"), default="sop",
                        help="預設 sop。僅明確保留原有非 SOP 格式時使用 non-sop")
    parser.add_argument("--evaluations-only-from", type=Path, metavar="OLD",
                        help="只補案例時比對一份未改動的舊套件，拒絕 evaluations/ 外的變更")
    args = parser.parse_args()
    if args.evaluations_only_from and len(args.package) != 1:
        parser.error("--evaluations-only-from 限單一套件")
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    try:
        results = [(path, *check_package(path, mode=args.format, previous=args.evaluations_only_from))
                   for path in args.package]
    except (InputError, OSError, ValueError) as error:
        print(f"錯誤：{error}", file=sys.stderr)
        return 2
    for path, step_count, issues in results:
        label = "非 SOP" if args.format == "non-sop" else f"{step_count} 步"
        print(f"[{path.absolute().name}] {label}，{len(issues)} 個問題")
        for issue in issues:
            location = f"SKILL.md:{issue.line}" if issue.line else "套件"
            print(f"  - {location} [{issue.kind}] {issue.message}")
    return 1 if any(issues for _, _, issues in results) else 0


if __name__ == "__main__":
    sys.exit(main())
