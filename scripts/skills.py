"""在 macOS 上共用同一份 Skills。只管理 skills.txt 列出的個人入口。"""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import sys
import time

REPO = Path(__file__).resolve().parents[1]
HOME = Path.home().resolve()
BACKUPS = HOME / ".local/share/agent-skills/backups"
ACTIVE = (".agents", ".claude")
LEGACY = ".codex"
NAME = r"[a-z0-9]+(?:-[a-z0-9]+)*"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def plain(path):
    require(path.resolve() == path, f"路徑含有非預期的連結：{path}")


def packages():
    catalog = REPO / "skills.txt"
    plain(catalog)
    names = catalog.read_text(encoding="utf-8").splitlines()
    require(names and len(set(names)) == len(names), "skills.txt 空白或含有重複名稱")
    for root in (*ACTIVE, LEGACY):
        parent = HOME / root / "skills"
        plain(parent)
        require(parent not in REPO.parents and parent != REPO, f"請將 repo 放在 {parent} 外")
        if not parent.exists():
            continue
        for path in parent.iterdir():
            if path.name not in names and path.is_symlink():
                target = Path(os.readlink(path))
                require(target.parent != REPO / "skills", f"有清單外的舊入口，請先核對：{path}")
    for name in names:
        require(re.fullmatch(NAME, name) and name != "synced", f"無效的套件名稱：{name!r}")
        entry = REPO / "skills" / name / "SKILL.md"
        plain(entry)
        text = entry.read_text(encoding="utf-8")
        header = text.split("\n---\n", 1)
        require(len(header) == 2 and text.startswith("---\n") and
                re.search(rf"(?m)^name: *{re.escape(name)} *$", header[0]) and
                re.search(r"(?m)^description: *\S", header[0]), f"請檢查 {entry} 的標頭")
        for ref in re.findall(r"`\.\./([a-z0-9-]+/[^`\n]+)`", text):
            sibling = ref.split("/", 1)[0]
            if sibling in names or sibling.startswith("skill-") or ref.endswith("/SKILL.md"):
                require(sibling in names and
                        (REPO / "skills" / ref).is_file(), f"{name} 缺少相依檔案：{ref}")
    return names


def fingerprint(folder):
    """比對所有檔案、空目錄和執行位元。遇到巢狀連結或特殊檔案就保留原狀。"""
    files = []
    for path in sorted(folder.rglob("*")):
        require(not path.is_symlink(), f"套件內有連結：{path}")
        if path.is_dir():
            value = "dir"
        else:
            require(path.is_file(), f"特殊檔案：{path}")
            value = hashlib.sha256(path.read_bytes()).hexdigest()
        files.append((str(path.relative_to(folder)), path.stat().st_mode & 0o111, value))
    return hashlib.sha256(json.dumps(files).encode()).hexdigest()


def inspect(path):
    if path.is_symlink():
        return "link:" + os.readlink(path)
    if not path.exists():
        return None
    require(path.is_dir(), f"同名檔案：{path}")
    return "dir:" + fingerprint(path)


def destination(root, name):
    return None if root == LEGACY else "link:" + str(REPO / "skills" / name)


def plan(names, migrate, only=None):
    if only is not None:
        require(not migrate and only and set(only) <= set(names),
                "限定安裝只能指定清單內的套件，不能同時接管舊版")
    changes = []
    for name in names:
        source = REPO / "skills" / name
        for root in (LEGACY, *ACTIVE):
            path = HOME / root / "skills" / name
            plain(path.parent)
            current = inspect(path)
            expected = destination(root, name)
            if current == expected:
                continue
            if only is not None:
                require(name in only and root in ACTIVE and current is None,
                        f"超出本次新增入口的範圍：{path}")
            if current is not None:
                require(migrate, f"已有同名入口：{path}，請先比對，再用 plan --migrate 預覽")
                if current.startswith("dir:"):
                    require(current == "dir:" + fingerprint(source), f"內容不同，保留原目錄：{path}")
                else:
                    old = HOME / ".agents" / "skills" / name
                    require(root == ".claude" and path.resolve(strict=True) == old and
                            old.is_dir() and not old.is_symlink(), f"保留未知連結：{path}")
            changes.append([root, name, current])
    return changes


def check(names):
    problems = []
    for name in names:
        source = REPO / "skills" / name / "SKILL.md"
        for root in ACTIVE:
            path = HOME / root / "skills" / name
            plain(path.parent)
            if inspect(path) != destination(root, name) or not (path / "SKILL.md").samefile(source):
                problems.append(str(path))
        old = HOME / LEGACY / "skills" / name
        plain(old.parent)
        if os.path.lexists(old):
            problems.append(f"舊入口 {old}")
    require(not problems, "需檢查下列入口\n" + "\n".join(problems))
    print(f"已驗證 {len(names)} 套，{2 * len(names)} 個入口都指向 {REPO / 'skills'}")


def undo(folder, changes):
    """先檢查整批入口和備份。容許安裝中斷，也容許重複還原。"""
    actions = []
    for root, name, before in reversed(changes):
        require(root in (*ACTIVE, LEGACY) and re.fullmatch(NAME, name), "備份項目無效")
        rel = Path(root) / "skills" / name
        path, saved = HOME / rel, folder / rel
        plain(path.parent)
        plain(saved.parent)
        current = inspect(path)
        if current == before and not os.path.lexists(saved):
            continue
        require(current in (None, destination(root, name)), f"入口已變更，停止還原：{path}")
        require(inspect(saved) == before, f"備份缺少或內容已變更：{saved}")
        actions.append((path, saved, current, before))
    for path, saved, current, before in actions:
        require(inspect(path) == current, f"入口已變更：{path}")
        if current is not None:
            path.unlink()  # 上一步已確認是本工具建立的直接連結
        if before is not None:
            path.parent.mkdir(parents=True, exist_ok=True)
            require(not os.path.lexists(path), f"目的地已存在：{path}")
            saved.rename(path)
    (folder / "restored").touch()
    print(f"已還原 {len(actions)} 個入口")


def restore(key):
    require(re.fullmatch(r"\d{8}-\d{6}-[a-f0-9]{8}", key), "請指定備份 ID")
    folder = BACKUPS / key
    plain(folder / "manifest.json")
    data = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    require(data["repo"] == str(REPO), "請從原本的 repo 位置還原")
    if (folder / "restored").exists():
        print("這批入口已還原")
        return
    undo(folder, data["changes"])


def install(names, changes):
    if not changes:
        check(names)
        return
    folder = BACKUPS / (time.strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(4))
    folder.mkdir(mode=0o700)
    record = {"repo": str(REPO), "changes": changes}
    (folder / "manifest.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"本機還原紀錄：{folder}", flush=True)
    try:
        for root, name, before in changes:
            rel = Path(root) / "skills" / name
            path, saved = HOME / rel, folder / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            plain(path.parent)
            require(inspect(path) == before, f"入口在安裝期間變動：{path}")
            if before is not None:
                saved.parent.mkdir(parents=True, exist_ok=True)
                path.rename(saved)
                require(inspect(saved) == before, f"備份比對失敗：{saved}")
            if root in ACTIVE:
                path.symlink_to(REPO / "skills" / name, target_is_directory=True)
        check(names)
    except (Exception, KeyboardInterrupt):
        print(f"安裝未完成，嘗試還原 {folder.name}", file=sys.stderr)
        undo(folder, changes)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for cmd, help_text in (("plan", "唯讀預覽"), ("install", "安裝並驗證")):
        mode = sub.add_parser(cmd, help=help_text).add_mutually_exclusive_group()
        mode.add_argument("--migrate", action="store_true",
                          help="接管內容相同的舊套件和既有的 Claude 至 Codex 連結")
        mode.add_argument("--only", nargs="+", metavar="NAME",
                          help="僅允許建立指定套件缺少的入口，發現額外變更就整批停止")
    sub.add_parser("check", help="檢查兩端入口與來源")
    sub.add_parser("rollback", help="復原一次安裝").add_argument("backup_id")
    args = parser.parse_args()
    if args.action == "check":
        check(packages())
    elif args.action == "plan":
        changes = plan(packages(), args.migrate, args.only)
        for root, name, before in changes:
            action = "保留舊版到備份區" if root == LEGACY else "備份並連結" if before else "建立連結"
            print(f"{action}  ~/{root}/skills/{name}")
        print(f"共 {len(changes)} 項變更")
    else:
        plain(BACKUPS)
        BACKUPS.mkdir(mode=0o700, parents=True, exist_ok=True)
        plain(BACKUPS / ".lock")
        with (BACKUPS / ".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if args.action == "rollback":
                restore(args.backup_id)
            else:
                names = packages()
                # 鎖內驗證後直接套用同一批變更，避免預覽後擴大範圍。
                install(names, plan(names, args.migrate, args.only))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, KeyError, TypeError) as exc:
        sys.exit(f"未完成：{exc}")
