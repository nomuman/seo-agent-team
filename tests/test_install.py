from contextlib import contextmanager
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
import unittest

import install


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

    def test_shortened_remove_options_cannot_delete_an_installation(self):
        self.install()
        for option in ("--r", "--rem", "--remov"):
            with self.subTest(option=option):
                self.install(option, success=False)
                self.assertEqual(self.install("--check").strip(), "Already installed")
        self.install("--remove")
        self.assertEqual(self.install("--remove", "--check").strip(), "Nothing to remove")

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

    def test_interrupted_removal_restores_files_and_allows_retry(self):
        self.install()
        before = {name: (self.project / name).read_bytes() for name in install.package()}
        unlink = Path.unlink
        removed = []

        def fail_partway(path):
            if len(removed) == 3:
                raise PermissionError("locked", str(self.project))
            unlink(path)
            removed.append(path)

        with patch.object(Path, "unlink", fail_partway), self.assertRaises(PermissionError):
            install.apply(self.project, remove=True)

        self.assertEqual(len(removed), 3)
        self.assertEqual(before, {name: (self.project / name).read_bytes() for name in before})
        self.assertEqual(self.install("--check").strip(), "Already installed")
        self.install("--remove")

    def test_edit_during_removal_survives_and_other_files_are_restored(self):
        self.install()
        unlink = Path.unlink
        changed = self.agents / "seo-research.md"
        edited = False

        def edit_next_file(path):
            nonlocal edited
            unlink(path)
            if not edited:
                changed.write_text("keep new text")
                edited = True

        with patch.object(Path, "unlink", edit_next_file), self.assertRaises(ValueError) as caught:
            install.apply(self.project, remove=True)
        self.assertNotIn(str(self.project), str(caught.exception))
        self.assertIn("seo-research.md", str(caught.exception))
        self.assertEqual(changed.read_text(), "keep new text")
        self.assertTrue(all((self.project / name).is_file() for name in install.package()))

    def test_failed_install_keeps_user_edit_while_cleaning_up(self):
        original = Path.open
        custom = self.agents / "seo-architect.md"

        def fail_third(path, mode="r", *args, **kwargs):
            if mode == "xb" and path.name == "seo-publisher.md":
                custom.write_text("new work")
                raise PermissionError("cannot write")
            return original(path, mode, *args, **kwargs)

        with patch.object(Path, "open", fail_third), self.assertRaises(ValueError) as caught:
            install.apply(self.project)
        self.assertIsInstance(caught.exception.__cause__, PermissionError)
        self.assertIn("seo-architect.md", str(caught.exception))
        self.assertNotIn("new work", str(caught.exception))
        self.assertEqual(custom.read_text(), "new work")
        self.assertFalse((self.agents / "seo-keyword.md").exists())

    def test_partial_write_is_preserved_and_reported_before_retry(self):
        original = Path.open
        partial = self.agents / "seo-keyword.md"

        @contextmanager
        def interrupt_write(path, mode="r", *args, **kwargs):
            with original(path, mode, *args, **kwargs) as stream:
                if mode == "xb" and path == partial:
                    def short_write(content):
                        stream.write(content[:14])
                        raise OSError("no space")

                    yield SimpleNamespace(write=short_write)
                    return
                yield stream

        with patch.object(Path, "open", interrupt_write), self.assertRaises(ValueError) as caught:
            install.apply(self.project)
        message = str(caught.exception)
        self.assertIn(".claude/agents/seo-keyword.md", message)
        self.assertIn("--check", message)
        self.assertNotIn(str(self.project), message)
        prefix = (ROOT / "agents/seo-keyword.md").read_bytes()[:14]
        self.assertNotIn(prefix.decode(), message)
        self.assertEqual(list(self.agents.iterdir()), [partial])
        self.assertEqual(partial.read_bytes(), prefix)
        self.assertIn("Different:", self.install("--check", success=False))
        self.assertEqual(partial.read_bytes(), prefix)

    def test_failed_cleanup_reports_locked_file_and_continues_rollback(self):
        original_open = Path.open
        original_unlink = Path.unlink
        locked = self.agents / "seo-keyword.md"

        def fail_third(path, mode="r", *args, **kwargs):
            if mode == "xb" and path.name == "seo-publisher.md":
                raise OSError("no space")
            return original_open(path, mode, *args, **kwargs)

        def fail_cleanup(path):
            if path == locked:
                raise PermissionError("locked", str(path))
            original_unlink(path)

        with patch.object(Path, "open", fail_third), patch.object(Path, "unlink", fail_cleanup):
            with self.assertRaises(ValueError) as caught:
                install.apply(self.project)
        message = str(caught.exception)
        self.assertIn(".claude/agents/seo-keyword.md", message)
        self.assertIn("--check", message)
        self.assertNotIn(str(self.project), message)
        self.assertEqual(list(self.agents.iterdir()), [locked])
        locked.unlink()
        self.assertIn("Ready to install", self.install("--check"))
        self.install()
        self.assertEqual(self.install("--check").strip(), "Already installed")

    def test_recovery_leaves_replacement_file_and_lists_unrestored_path(self):
        self.install()
        unlink = Path.unlink
        first = self.agents / "seo-architect.md"

        def replace_first(path):
            if path == first:
                unlink(path)
                first.write_text("new work")
            else:
                raise PermissionError("locked")

        with patch.object(Path, "unlink", replace_first), self.assertRaises(ValueError) as caught:
            install.apply(self.project, remove=True)
        self.assertNotIn(str(self.project), str(caught.exception))
        self.assertIn("seo-architect.md", str(caught.exception))
        self.assertEqual(first.read_text(), "new work")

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
