"""Unit tests for generating all stacks into a local .tmp directory."""

import contextlib
import io
import os
from pathlib import Path
import sys
import tempfile
import tomllib
import unittest
from unittest import mock

import generate
import git_fixture
import init
import manifest


def _collect_tree(root: Path) -> dict[str, tuple[str, object]]:
    """Snapshot all files and symlinks under root, excluding .git."""
    entries: dict[str, tuple[str, object]] = {}
    for current, folders, files in os.walk(root, followlinks=False):
        folders[:] = [name for name in sorted(folders) if name != ".git"]
        current_path = Path(current)
        for name in list(folders):
            path = current_path / name
            if path.is_symlink():
                rel = path.relative_to(root).as_posix()
                entries[rel] = ("symlink", os.readlink(path).replace("\\", "/"))
                folders.remove(name)
        for name in sorted(files):
            path = current_path / name
            rel = path.relative_to(root).as_posix()
            if path.is_symlink():
                entries[rel] = ("symlink", os.readlink(path).replace("\\", "/"))
            else:
                executable = sys.platform == "win32" or os.access(path, os.X_OK)
                entries[rel] = ("file", (path.read_bytes(), executable))
    return entries


class GenerateStacksTest(unittest.TestCase):
    """Verify generated stacks match init output and handle edge cases safely."""

    def test_generated_stacks_match_init_output(self) -> None:
        defaults = manifest.load_manifest(git_fixture.TOOL_ROOT / manifest.DEFAULTS_PATH)
        expected_stacks = manifest.available_stacks(defaults)

        with tempfile.TemporaryDirectory() as tmp:
            output_dir = Path(tmp) / ".tmp"
            generated = generate.generate_stacks(git_fixture.TOOL_ROOT, output_dir)
            self.assertEqual(generated, expected_stacks)

            for stack in expected_stacks:
                with self.subTest(stack):
                    init_dir = Path(tmp) / "init" / stack
                    git_fixture.copy_template(init_dir)
                    init.init_project(init_dir, [stack], "https://github.com/example/tool.git")

                    generated_dir = output_dir / stack
                    self.assertEqual(_collect_tree(generated_dir), _collect_tree(init_dir))
                    self.assertFalse((generated_dir / ".git").exists())
                    self.assertFalse((generated_dir / ".mise" / "tasks" / ".lib").exists())
                    self.assertFalse((generated_dir / ".mise" / "tasks" / "generate.py").exists())

                    config = tomllib.loads(
                        (generated_dir / ".mise" / "config.toml").read_text(encoding="utf-8")
                    )
                    self.assertNotIn("generate", config.get("tasks", {}))

    def test_regenerating_replaces_stale_files_and_keeps_unrelated_tmp_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            output_dir = Path(tmp) / ".tmp"
            stale = output_dir / "go" / "stale.txt"
            stale.parent.mkdir(parents=True)
            stale.write_text("old\n", encoding="utf-8")
            unrelated = output_dir / "notes.txt"
            unrelated.write_text("keep\n", encoding="utf-8")

            generate.generate_stacks(git_fixture.TOOL_ROOT, output_dir, ["go"])

            self.assertFalse(stale.exists())
            self.assertTrue((output_dir / "go" / "README.md").is_file())
            self.assertEqual(unrelated.read_text(encoding="utf-8"), "keep\n")
            self.assertFalse((output_dir / "phoenix").exists())

    def test_works_with_uncommitted_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            git_fixture.copy_template(repo)
            marker = "# dirty working tree\n"
            gitignore = repo / "stacks" / "go" / ".gitignore"
            gitignore.write_text(gitignore.read_text(encoding="utf-8") + marker, encoding="utf-8")

            output_dir = repo / ".tmp"
            generate.generate_stacks(repo, output_dir, ["go"])

            generated_ignore = (output_dir / "go" / ".gitignore").read_text(encoding="utf-8")
            self.assertTrue(generated_ignore.endswith(marker))

    def test_fails_fast_without_modifying_existing_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            output_dir = Path(tmp) / ".tmp"
            existing = output_dir / "go" / "keep.txt"
            existing.parent.mkdir(parents=True)
            existing.write_text("unchanged\n", encoding="utf-8")

            with self.assertRaisesRegex(manifest.ManifestError, "unknown stack 'rust'"):
                generate.generate_stacks(git_fixture.TOOL_ROOT, output_dir, ["go", "rust"])

            self.assertEqual(existing.read_text(encoding="utf-8"), "unchanged\n")

    def test_missing_shared_file_fails_fast(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            git_fixture.copy_template(repo)
            (repo / "AGENTS.md").unlink()
            output_dir = repo / ".tmp"

            with self.assertRaisesRegex(manifest.ManifestError, "AGENTS.md"):
                generate.generate_stacks(repo, output_dir, ["go"])

            self.assertFalse((output_dir / "go").exists())

    def test_rejects_stack_name_escaping_output_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            (repo / "stacks").mkdir(parents=True)
            (repo / "stacks" / "template.toml").write_text(
                '[shared]\nupdate = []\nkeep = []\n'
                '["../escape"]\nupdate = []\nkeep = []\n',
                encoding="utf-8",
            )
            output_dir = repo / ".tmp"

            with self.assertRaisesRegex(manifest.ManifestError, "invalid stack name"):
                generate.generate_stacks(repo, output_dir)

    @unittest.skipIf(sys.platform == "win32", "symlinks are POSIX-only")
    def test_unlinks_symlink_target_without_deleting_pointed_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            outside = Path(tmp) / "outside"
            outside.mkdir()
            sentinel = outside / "safe.txt"
            sentinel.write_text("keep\n", encoding="utf-8")

            output_dir = Path(tmp) / ".tmp"
            output_dir.mkdir()
            (output_dir / "go").symlink_to(outside)

            generate.generate_stacks(git_fixture.TOOL_ROOT, output_dir, ["go"])

            self.assertTrue(sentinel.is_file())
            self.assertFalse((output_dir / "go").is_symlink())
            self.assertTrue((output_dir / "go" / "README.md").is_file())


class MainTest(unittest.TestCase):
    """Verify the CLI output and exit codes of generate.py."""

    def _run(self, root: Path, *args: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch.dict(os.environ, {"MISE_PROJECT_ROOT": str(root)}),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            code = generate.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_generates_all_stacks_by_default_and_reports_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            git_fixture.copy_template(repo)

            code, out, err = self._run(repo)
            self.assertEqual((code, err), (0, ""))
            for stack in ("go", "phoenix", "astro"):
                self.assertIn(f".tmp/{stack}", out)
                self.assertTrue((repo / ".tmp" / stack / ".mise" / "template.toml").is_file())

            code, _, err = self._run(repo, "unknown")
            self.assertEqual(code, 1)
            self.assertIn("generate: unknown stack 'unknown'", err)


if __name__ == "__main__":
    unittest.main()
