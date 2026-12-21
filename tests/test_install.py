from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]


class InstallerTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name) / "new project"
        self.project.mkdir()
        self.agents = self.project / ".claude/agents"
        self.skill = self.project / ".claude/skills/seo-agent-team"

    def install(self, *args, success=True):
        result = subprocess.run([sys.executable, ROOT / "install.py", self.project, *args],
                                cwd=self.project, text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout if success else result.stderr

    def test_preview_install_repeat_and_remove(self):
        self.install("--check")
        self.assertEqual(list(self.project.iterdir()), [])
        self.install()
        self.assertEqual(len(list(self.agents.glob("seo-*.md"))), 7)
        self.assertEqual(len(list((self.skill / "templates").glob("*.md"))), 3)
        self.assertEqual((self.skill / "SKILL.md").read_bytes(), (ROOT / "SKILL.md").read_bytes())
        self.assertEqual((self.skill / "docs/architecture.md").read_bytes(),
                         (ROOT / "docs/architecture.md").read_bytes())
        for path in (ROOT / "agents").glob("*.md"):
            self.assertEqual((self.agents / path.name).read_bytes(), path.read_bytes())
        for path in (ROOT / "templates").glob("*.md"):
            self.assertEqual((self.skill / "templates" / path.name).read_bytes(), path.read_bytes())
        user_file = self.agents / "my-agent.md"
        user_file.write_text("keep")
        self.install()
        self.install("--remove")
        self.assertEqual(user_file.read_text(), "keep")
        self.assertEqual(list(self.agents.glob("seo-*.md")), [])
        self.assertFalse((self.skill / "SKILL.md").exists())

    def test_preview_matches_the_exact_files_installed_and_removed(self):
        preview = self.install("--check")
        self.assertEqual(list(self.project.iterdir()), [])
        self.install()
        actual = sorted(p.relative_to(self.project).as_posix()
                        for p in self.project.rglob("*") if p.is_file())
        self.assertEqual(preview.splitlines(), ["Ready to install", *actual])
        self.assertEqual(self.install("--check").strip(), "Already installed")
        extra = self.skill / "draft.md"
        extra.write_text("private")
        removal = self.install("--remove", "--check")
        self.assertEqual(removal.splitlines(), ["Ready to remove", *actual])
        self.assertTrue(all((self.project / name).is_file() for name in actual))
        self.install("--remove")
        self.assertEqual(extra.read_text(), "private")
        self.assertEqual(self.install("--check", "--remove").strip(), "Nothing to remove")

    def test_partial_install_lists_all_conflicts_before_changes(self):
        self.install()
        edited = self.agents / "seo-writer.md"
        edited.write_text("private edits")
        missing = self.skill / "SKILL.md"
        missing.unlink()
        for mode in [("--check",), ("--remove",)]:
            error = self.install(*mode, success=False)
            self.assertIn("seo-writer.md", error)
            self.assertIn("SKILL.md", error)
            self.assertNotIn(str(self.project), error)
            self.assertNotIn("private edits", error)
            self.assertEqual(edited.read_text(), "private edits")
            self.assertTrue((self.skill / ".installed").exists())
            self.assertFalse(missing.exists())

    def test_existing_file_blocks_the_whole_install(self):
        self.agents.mkdir(parents=True)
        own = self.agents / "seo-writer.md"
        own.write_text("existing")
        self.install(success=False)
        self.assertEqual(list(self.agents.iterdir()), [own])
        self.assertEqual(own.read_text(), "existing")
        self.assertFalse(self.skill.exists())

    def test_remove_preserves_edited_files(self):
        self.install()
        changed = self.skill / "templates/article-brief.md"
        changed.write_text("customized")
        self.install("--remove", success=False)
        self.assertEqual(changed.read_text(), "customized")
        self.assertTrue((self.agents / "seo-research.md").exists())

    def test_does_not_write_through_symlinks(self):
        outside = self.project.parent / "outside"
        outside.mkdir()
        (self.project / ".claude").symlink_to(outside, target_is_directory=True)
        self.install(success=False)
        self.assertEqual(list(outside.iterdir()), [])

    def test_installed_definitions_resolve_their_references(self):
        self.install()
        files = [self.skill / "SKILL.md", self.skill / "docs/architecture.md",
                 *self.agents.glob("seo-*.md")]
        for path in files:
            text = path.read_text(encoding="utf-8")
            if path.parent == self.agents:
                self.assertIn(f"\nname: {path.stem}\n", text)
            for reference in re.findall(r"`(\.claude/[^`*]+\.md)`", text):
                self.assertTrue((self.project / reference).is_file(), reference)
            self.assertNotIn("`templates/", text)
