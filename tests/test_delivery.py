"""Check the real delivery chain without modifying user installations."""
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
            batch, = set(backups.iterdir()) - existing
            run("rollback", batch.name)
            self.assertEqual(links(), original)
            self.assertTrue(new.is_dir())
            catalog.write_text(previous)
            run("check")


if __name__ == "__main__":
    unittest.main()
