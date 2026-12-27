"""在暫存家目錄測試安裝、資料保護和還原。"""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


class InstallTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        self.home = base / "使用者 首頁"
        self.repo = base / "checkout 空格"
        self.home.mkdir()
        self.repo.mkdir()
        (self.repo / "scripts").mkdir()
        self.script = self.repo / "scripts/skills.py"
        shutil.copyfile(Path(__file__).resolve().parents[1] / "scripts/skills.py", self.script)
        self.catalog = self.repo / "skills.txt"
        self.catalog.write_text("one\ntwo\n")
        self.skills = self.repo / "skills"
        for name in ("one", "two"):
            package = self.skills / name
            package.mkdir(parents=True)
            (package / "SKILL.md").write_text(f"---\nname: {name}\ndescription: demo\n---\n")
        self.agents = self.home / ".agents/skills"
        self.claude = self.home / ".claude/skills"
        self.legacy = self.home / ".codex/skills"
        self.backups = self.home / ".local/share/agent-skills/backups"

    def call(self, *args, fail=False):
        done = subprocess.run([sys.executable, "-B", str(self.script), *args],
                              cwd=self.home, env=dict(os.environ, HOME=str(self.home)),
                              capture_output=True, text=True, timeout=15)
        self.assertEqual(done.returncode == 0, not fail, done.stdout + done.stderr)
        return done.stdout

    def backup(self):
        folders = [p for p in self.backups.iterdir() if p.is_dir()]
        self.assertEqual(len(folders), 1)
        return folders[0]

    def old_install(self):
        shutil.copytree(self.skills / "one", self.agents / "one")
        self.claude.mkdir(parents=True)
        (self.claude / "one").symlink_to(self.agents / "one")
        shutil.copytree(self.skills / "two", self.legacy / "two")

    def test_new_mac_live_edits_reinstall_and_undo(self):
        self.call("plan")
        self.assertFalse(list(self.home.iterdir()))
        self.call("install")
        self.call("check")
        key = self.backup().name
        source = self.skills / "one/SKILL.md"
        source.write_text(source.read_text() + "changed\n")
        for root in (self.agents, self.claude):
            self.assertTrue((root / "one/SKILL.md").samefile(source))
            self.assertIn("changed", (root / "one/SKILL.md").read_text())
        self.call("install")
        self.assertEqual(self.backup().name, key)
        self.call("rollback", key)
        self.assertFalse(os.path.lexists(self.agents / "one"))
        self.assertFalse(os.path.lexists(self.claude / "two"))
        self.assertIn("changed", source.read_text())

    def test_adopt_and_restore_exact_layout(self):
        self.old_install()
        other = self.agents / "untouched"
        other.mkdir()
        self.call("install", fail=True)
        self.call("install", "--migrate")
        self.assertFalse((self.legacy / "two").exists())
        self.assertTrue((self.claude / "two").samefile(self.skills / "two"))
        key = self.backup().name
        self.call("rollback", key)
        self.call("rollback", key)
        self.assertFalse((self.agents / "one").is_symlink())
        self.assertEqual(os.readlink(self.claude / "one"), str(self.agents / "one"))
        self.assertTrue((self.legacy / "two/SKILL.md").is_file())
        self.assertTrue(other.is_dir())

    def test_extra_local_file_stops_everything(self):
        self.old_install()
        extra = self.legacy / "two/.local"
        extra.write_text("keep")
        self.call("install", "--migrate", fail=True)
        self.assertFalse((self.agents / "one").is_symlink())
        self.assertEqual(extra.read_text(), "keep")

    def test_foreign_link_and_symlinked_parent(self):
        self.claude.mkdir(parents=True)
        (self.claude / "two").symlink_to(self.home / "missing")
        self.call("install", "--migrate", fail=True)
        self.assertFalse(self.agents.exists())
        self.agents.parent.mkdir()
        self.agents.symlink_to(self.skills)
        self.call("install", "--migrate", fail=True)

    def test_reject_invalid_names_and_incomplete_sources(self):
        for value in ("../outside\n", "one\none\n", "synced\n", "missing\n"):
            self.catalog.write_text(value)
            self.call("plan", fail=True)
        self.catalog.write_text("one\n")
        entry = self.skills / "one/SKILL.md"
        entry.write_text(entry.read_text() + "`../two/SKILL.md`\n")
        self.call("install", fail=True)
        self.assertFalse(self.agents.exists())

    def test_only_never_repairs_a_different_skill(self):
        self.call("install")
        (self.agents / "one").unlink()
        self.call("plan", "--only", "one")
        (self.claude / "two").unlink()  # 預演後，其他套件的入口改變
        self.call("install", "--only", "one", fail=True)
        self.assertFalse(os.path.lexists(self.agents / "one"))
        self.assertFalse(os.path.lexists(self.claude / "two"))
        self.backup()  # 沒有第二批安裝
        self.call("install", "--only", "one", "two")
        self.call("check")
        self.call("install", "--only", "one")

    def test_only_never_adopts_or_overwrites(self):
        self.old_install()
        for args in (("one", "two"), ("one", "--migrate"), ("absent",)):
            self.call("install", "--only", *args, fail=True)
        self.assertFalse((self.agents / "one").is_symlink())
        self.assertTrue((self.legacy / "two/SKILL.md").is_file())

    def test_stale_managed_links_are_reported_not_removed(self):
        self.call("install")
        self.catalog.write_text("one\n")
        self.call("check", fail=True)
        self.call("install", fail=True)
        self.assertTrue((self.agents / "two").is_symlink())
        self.call("rollback", self.backup().name)

    def test_altered_backup_blocks_rollback(self):
        self.old_install()
        self.call("install", "--migrate")
        backup = self.backup()
        (backup / ".agents/skills/one/SKILL.md").write_text("altered")
        self.call("rollback", backup.name, fail=True)
        self.call("check")

    def test_changed_entry_blocks_entire_rollback(self):
        self.call("install")
        changed = self.agents / "one"
        changed.unlink()
        changed.symlink_to(self.skills / "two")
        self.call("check", fail=True)
        self.call("rollback", self.backup().name, fail=True)
        self.assertTrue((self.claude / "two").is_symlink())
        self.assertTrue(changed.samefile(self.skills / "two"))

    def test_interrupted_install_restores_originals(self):
        self.old_install()
        spec = importlib.util.spec_from_file_location("installer", self.script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.HOME, module.BACKUPS = self.home, self.backups
        self.backups.mkdir(parents=True)
        names = module.packages()
        changes = module.plan(names, True)
        original = Path.symlink_to

        def interrupt(path, *args, **kwargs):
            if path == self.claude / "two":
                raise OSError("test interruption")
            original(path, *args, **kwargs)

        with mock.patch.object(Path, "symlink_to", interrupt):
            with self.assertRaisesRegex(OSError, "test interruption"):
                module.install(names, changes)
        self.assertEqual(changes, module.plan(names, True))
        self.assertFalse((self.agents / "two").exists())


if __name__ == "__main__":
    unittest.main()
