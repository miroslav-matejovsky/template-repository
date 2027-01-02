"""Unit tests for template validation and maintenance scripts."""

import importlib.util
from pathlib import Path
import stat
import sys
import tempfile
import tomllib
from types import ModuleType
import unittest
from unittest import mock

LIB_DIR = Path(__file__).resolve().parent
TASKS_DIR = LIB_DIR.parent
COMMON_TASKS_DIR = LIB_DIR.parents[2] / "stacks" / "common" / ".mise" / "tasks"
if str(LIB_DIR) not in sys.path:
    sys.path.insert(0, str(LIB_DIR))

import git_fixture  # noqa: E402
import outdated  # noqa: E402
import validate  # noqa: E402


def _load_module(path: Path, name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


CLEAN_MODULES = {
    "repo": _load_module(TASKS_DIR / "clean.py", "repo_clean"),
    "common": _load_module(COMMON_TASKS_DIR / "clean.py", "common_clean"),
}
WORK_MODULES = {
    "repo": _load_module(TASKS_DIR / "work.py", "repo_work"),
    "common": _load_module(COMMON_TASKS_DIR / "work.py", "common_work"),
}


class StripJsoncCommentsTest(unittest.TestCase):
    """Verify JSONC comment stripping preserves string literals."""

    def test_strips_line_and_block_comments_outside_strings(self) -> None:
        raw = """
        {
          // full-line comment
          "url": "https://example.com//keep",
          "inline": true, // trailing comment
          /* block comment */
          "star": "/* keep */"
        }
        """
        parsed = validate.parse_jsonc(raw)
        self.assertEqual(parsed["url"], "https://example.com//keep")
        self.assertTrue(parsed["inline"])
        self.assertEqual(parsed["star"], "/* keep */")


class ValidateRepoTest(unittest.TestCase):
    """Verify validate.validate_repo catches structural and syntax defects."""

    def _build_valid_repo(self, root: Path) -> None:
        (root / ".mise" / "tasks" / ".lib").mkdir(parents=True)
        (root / ".agents" / "skills").mkdir(parents=True)
        (root / ".claude").mkdir(parents=True)
        (root / ".claude" / "skills").symlink_to("../.agents/skills")
        (root / ".vscode").mkdir(parents=True)

        (root / ".mise" / "config.toml").write_text(
            '[tools]\npython = "3.15.3"\n', encoding="utf-8",
        )
        (root / ".claude" / "settings.json").write_text(
            '{"env": {"ENABLE_LSP_TOOL": "1"}}\n', encoding="utf-8",
        )
        (root / ".vscode" / "settings.json").write_text(
            '{\n  // comment\n  "editor.tabSize": 2\n}\n', encoding="utf-8",
        )

        task = root / ".mise" / "tasks" / "sample.py"
        task.write_text(
            "#!/usr/bin/env python\n#MISE description=\"Sample\"\nprint('ok')\n",
            encoding="utf-8",
        )
        task.chmod(0o755)
        helper = root / ".mise" / "tasks" / ".lib" / "helper.py"
        helper.write_text("VALUE = 1\n", encoding="utf-8")
        helper.chmod(0o644)

        stack = root / "stacks" / "go"
        (stack / ".mise" / "conf.d").mkdir(parents=True)
        (stack / ".mise" / "tasks").mkdir(parents=True)
        (stack / ".agents" / "skills" / "go").mkdir(parents=True)
        (stack / ".claude").mkdir(parents=True)
        (stack / ".mise" / "conf.d" / "go.toml").write_text(
            '[tools]\ngo = "1.27.5"\n', encoding="utf-8",
        )
        stack_task = stack / ".mise" / "tasks" / "test.py"
        stack_task.write_text(
            "#!/usr/bin/env python\n#MISE description=\"Test\"\nprint('ok')\n",
            encoding="utf-8",
        )
        stack_task.chmod(0o755)
        (stack / ".agents" / "skills" / "go" / "SKILL.md").write_text(
            "---\nname: go\ndescription: Go skill.\n---\n\n# Go\n",
            encoding="utf-8",
        )
        (stack / ".claude" / "settings.json").write_text(
            '{"env": {"ENABLE_LSP_TOOL": "1"}}\n', encoding="utf-8",
        )
        (root / "stacks" / "template.toml").write_text(
            "[shared]\n"
            'update = [".mise/tasks/sample.py"]\n'
            'keep = [".claude/skills"]\n'
            "[go]\n"
            'update = [".agents/skills/go/SKILL.md", ".mise/conf.d/go.toml", ".mise/tasks/test.py"]\n'
            'keep = [".claude/settings.json"]\n',
            encoding="utf-8",
        )
        git_fixture.init_repo(root)

    def test_valid_repo_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._build_valid_repo(root)
            errors = validate.validate_repo(root)
            self.assertEqual(errors, [])

    def test_detects_unlisted_stack_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._build_valid_repo(root)
            (root / "stacks" / "go" / "extra.yml").write_text("a: 1\n", encoding="utf-8")
            errors = validate.validate_repo(root)
            self.assertEqual(len(errors), 1, errors)
            self.assertIn("stacks/go/extra.yml", errors[0])

    def test_detects_stack_root_readme_collision(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._build_valid_repo(root)
            for name in ("go", "common"):
                (root / "stacks" / name).mkdir(exist_ok=True)
                (root / "stacks" / name / "README.md").write_text("# Clash\n", encoding="utf-8")
            errors = validate.validate_repo(root)
            self.assertTrue(any("stacks/go/README.md: remove" in err for err in errors), errors)
            self.assertFalse(any("stacks/common/README.md: remove" in err for err in errors), errors)

    def test_detects_crlf_in_any_text_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._build_valid_repo(root)
            (root / "notes.md").write_bytes(b"# Notes\r\n")
            (root / "image.png").write_bytes(b"\x89PNG\r\n\x1a\n\x00")
            errors = validate.validate_repo(root)
            self.assertEqual(len(errors), 1, errors)
            self.assertIn("notes.md", errors[0])

    def test_detects_invalid_toml(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._build_valid_repo(root)
            (root / "stacks" / "go" / ".mise" / "conf.d" / "go.toml").write_text(
                "[tools\ngo = 1\n", encoding="utf-8",
            )
            errors = validate.validate_repo(root)
            self.assertTrue(any("go.toml" in err for err in errors))

    def test_allows_json_comments_only_where_tools_accept_them(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._build_valid_repo(root)
            for name in ("tsconfig.json", "biome.jsonc", "package.json"):
                (root / "stacks" / "go" / name).write_text('{\n  // reason\n  "a": 1\n}\n', encoding="utf-8")
            (root / "stacks" / "go" / "broken.jsonc").write_text("{\n", encoding="utf-8")
            errors = [error for error in validate.validate_repo(root) if "invalid JSON" in error]
            self.assertEqual(len(errors), 2, errors)
            self.assertIn("stacks/go/broken.jsonc", errors[0])
            self.assertIn("stacks/go/package.json", errors[1])

    def test_detects_skill_name_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._build_valid_repo(root)
            (root / "stacks" / "go" / ".agents" / "skills" / "go" / "SKILL.md").write_text(
                "---\nname: wrong\ndescription: Mismatched.\n---\n", encoding="utf-8",
            )
            errors = validate.validate_repo(root)
            self.assertTrue(any("SKILL.md" in err and "name" in err for err in errors))

    def test_detects_crlf_and_missing_shebang_in_task(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._build_valid_repo(root)
            task = root / ".mise" / "tasks" / "sample.py"
            task.write_bytes(b"print('no shebang')\r\n")
            errors = validate.validate_repo(root)
            self.assertTrue(any("shebang" in err for err in errors))
            self.assertTrue(any("LF" in err for err in errors))

    def test_detects_non_executable_task_on_posix(self) -> None:
        if sys.platform == "win32":
            self.skipTest("executable bit check is POSIX-only")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._build_valid_repo(root)
            task = root / ".mise" / "tasks" / "sample.py"
            task.chmod(stat.S_IRUSR | stat.S_IWUSR)
            errors = validate.validate_repo(root)
            self.assertTrue(any("executable" in err for err in errors))

    def test_checks_nested_mise_tasks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._build_valid_repo(root)
            nested = root / ".mise" / "tasks" / "group" / "nested.py"
            nested.parent.mkdir(parents=True)
            nested.write_text("print('no shebang')\n", encoding="utf-8")
            nested.chmod(stat.S_IRUSR | stat.S_IWUSR)
            errors = validate.validate_repo(root)
            self.assertTrue(any("group/nested.py" in err and "shebang" in err for err in errors), errors)
            if sys.platform != "win32":
                self.assertTrue(any("group/nested.py" in err and "executable" in err for err in errors), errors)

    def test_detects_unexpected_folder_in_root_mise(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._build_valid_repo(root)
            (root / ".mise" / "conf.d").mkdir()
            errors = validate.validate_repo(root)
            self.assertTrue(any(".mise/conf.d" in err for err in errors), errors)

    def test_detects_duplicate_skill_names(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._build_valid_repo(root)
            dup = root / ".agents" / "skills" / "go"
            dup.mkdir(parents=True)
            (dup / "SKILL.md").write_text(
                "---\nname: go\ndescription: Duplicate Go skill.\n---\n",
                encoding="utf-8",
            )
            errors = validate.validate_repo(root)
            self.assertTrue(any("duplicate skill" in err for err in errors))


class OutdatedStacksTest(unittest.TestCase):
    """Verify stack discovery and isolated mise invocation."""

    def test_discovers_only_stacks_with_tools(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "stacks" / "go" / ".mise" / "conf.d").mkdir(parents=True)
            (root / "stacks" / "go" / ".mise" / "conf.d" / "go.toml").write_text(
                '[tools]\ngo = "1.27.5"\n', encoding="utf-8",
            )
            (root / "stacks" / "tasks-only" / ".mise" / "conf.d").mkdir(parents=True)
            (root / "stacks" / "tasks-only" / ".mise" / "conf.d" / "tasks.toml").write_text(
                '[tasks.run]\nrun = "echo run"\n', encoding="utf-8",
            )
            found = outdated.discover_tool_stacks(root)
            self.assertEqual([path.name for path in found], ["go"])

    def test_discovers_only_stacks_with_deps_task(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            go = root / "stacks" / "go"
            (go / ".mise" / "conf.d").mkdir(parents=True)
            (go / ".mise" / "conf.d" / "go.toml").write_text(
                '[tasks.deps]\nrun = "go list -m all"\n', encoding="utf-8",
            )

            no_task = root / "stacks" / "no-task"
            (no_task / ".mise" / "conf.d").mkdir(parents=True)
            (no_task / ".mise" / "conf.d" / "no-task.toml").write_text(
                '[tools]\nnode = "26.15.1"\n', encoding="utf-8",
            )

            found = outdated.discover_deps_stacks(root)
            self.assertEqual([path.name for path in found], ["go"])

    def test_passes_ceiling_and_extra_args_to_mise(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stack = root / "stacks" / "go"
            (stack / ".mise" / "conf.d").mkdir(parents=True)
            (stack / ".mise" / "conf.d" / "go.toml").write_text(
                '[tools]\ngo = "1.27.5"\n', encoding="utf-8",
            )
            fake_result = mock.Mock(returncode=0)
            with mock.patch("outdated.subprocess.run", return_value=fake_result) as run_mock:
                rc = outdated.run_outdated(root, ["--bump"])
            self.assertEqual(rc, 0)
            run_mock.assert_called_once()
            args, kwargs = run_mock.call_args
            self.assertEqual(args[0], ["mise", "outdated", "--bump"])
            self.assertEqual(kwargs["cwd"], stack)
            self.assertEqual(kwargs["env"]["MISE_CEILING_PATHS"], str((root / "stacks").resolve()))

    def test_checks_dependencies_in_every_generated_tmp_stack(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            git_fixture.copy_template(root)

            def fake_run(cmd: list[str], **kwargs: object) -> mock.Mock:
                is_astro_deps = cmd == ["mise", "run", "deps"] and kwargs["cwd"] == root / ".tmp" / "astro"
                return mock.Mock(returncode=1 if is_astro_deps else 0)

            with (
                mock.patch.dict("os.environ", {"MISE_PROJECT_ROOT": str(root)}),
                mock.patch("outdated.subprocess.run", side_effect=fake_run) as run_mock,
            ):
                rc = outdated.run_outdated(root, ["--bump"])

            self.assertEqual(rc, 1)
            calls = [(call.args[0], call.kwargs["cwd"], call.kwargs["env"]) for call in run_mock.call_args_list]
            self.assertEqual(
                [(cmd, cwd) for cmd, cwd, _ in calls],
                [
                    (["mise", "outdated", "--bump"], root / "stacks" / "astro"),
                    (["mise", "run", "deps"], root / ".tmp" / "astro"),
                    (["mise", "outdated", "--bump"], root / "stacks" / "common"),
                    (["mise", "outdated", "--bump"], root / "stacks" / "go"),
                    (["mise", "run", "deps"], root / ".tmp" / "go"),
                    (["mise", "outdated", "--bump"], root / "stacks" / "phoenix"),
                    (["mise", "run", "deps"], root / ".tmp" / "phoenix"),
                ],
            )
            for cmd, _, env in calls:
                if cmd == ["mise", "run", "deps"]:
                    self.assertEqual(env["MISE_CEILING_PATHS"], str((root / ".tmp").resolve()))
                    self.assertNotIn("MISE_PROJECT_ROOT", env)
            self.assertTrue((root / ".tmp" / "astro" / "package.json").is_file())
            self.assertTrue((root / ".tmp" / "go" / "go.mod").is_file())
            self.assertTrue((root / ".tmp" / "phoenix" / ".mise" / "template.toml").is_file())


class CleanTaskTest(unittest.TestCase):
    """Verify clean skips dependency and build directories for all stacks."""

    def test_clean_skips_stack_dependency_and_build_dirs(self) -> None:
        for label, clean_mod in CLEAN_MODULES.items():
            with self.subTest(label), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / ".test-results").mkdir()
                (root / ".test-results" / "unit.log").write_text("log", encoding="utf-8")
                (root / "app.exe").write_bytes(b"bin")
                preserved = []
                for folder in ("node_modules", "_build", "deps", "target", ".astro", "vendor", ".venv"):
                    path = root / folder / "tool.exe"
                    path.parent.mkdir(parents=True)
                    path.write_bytes(b"keep")
                    preserved.append(path)

                clean_mod.clean(root)

                self.assertFalse((root / ".test-results").exists())
                self.assertFalse((root / "app.exe").exists())
                for path in preserved:
                    self.assertTrue(path.exists(), f"expected {path} to be preserved")


class WorkTaskTest(unittest.TestCase):
    """Verify work overview scans work/ deterministically without principles."""

    def test_scans_working_record_categories_only(self) -> None:
        for label, work_mod in WORK_MODULES.items():
            with self.subTest(label):
                self.assertEqual(work_mod.CATEGORIES, ("plans", "studies", "issues", "backlog"))
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    (root / "work" / "plans" / "refactor").mkdir(parents=True)
                    (root / "work" / "plans" / "refactor" / "README.md").write_text(
                        "# Refactor Plan\n", encoding="utf-8",
                    )
                    (root / "work" / "plans" / "refactor" / "01-start.md").write_text(
                        "# Step 1\n", encoding="utf-8",
                    )
                    (root / "work" / "studies" / "cache").mkdir(parents=True)
                    (root / "work" / "studies" / "cache" / "README.md").write_text(
                        "# Cache Study\n", encoding="utf-8",
                    )
                    (root / "work" / "studies" / "cache" / "open-questions.md").write_text(
                        "# Questions\n", encoding="utf-8",
                    )
                    (root / "work" / "issues").mkdir(parents=True)
                    (root / "work" / "issues" / "bug.md").write_text(
                        "---\nseverity: major\nstatus: Observed\n---\n# Bug One\n",
                        encoding="utf-8",
                    )
                    (root / "work" / "backlog").mkdir(parents=True)
                    (root / "work" / "backlog" / "item.md").write_text(
                        "---\nvalue: High\neffort: S\n---\n# Backlog One\n",
                        encoding="utf-8",
                    )
                    (root / "docs" / "principles").mkdir(parents=True)
                    (root / "docs" / "principles" / "p1.md").write_text(
                        "# Principle One\n", encoding="utf-8",
                    )

                    reports = work_mod.scan_work(root)
                    by_name = {report.name: report for report in reports}
                    self.assertNotIn("principles", by_name)
                    self.assertEqual(by_name["plans"].items[0].title, "Refactor Plan")
                    self.assertEqual(by_name["plans"].items[0].steps, 1)
                    self.assertTrue(by_name["studies"].items[0].has_open_questions)
                    self.assertEqual(by_name["issues"].items[0].metadata["severity"], "major")
                    self.assertEqual(by_name["backlog"].items[0].metadata["value"], "High")

                    summary = work_mod.format_overview(reports)
                    self.assertTrue(summary.startswith("work overview (summary)"))
                    self.assertNotIn("principles", summary)

                    detailed = work_mod.format_overview(reports, detailed=True)
                    self.assertTrue(detailed.startswith("work overview (detailed)"))
                    self.assertIn("Refactor Plan (1 step)", detailed)
                    self.assertIn("Cache Study [open-questions.md]", detailed)

    def test_missing_work_dir_raises(self) -> None:
        for label, work_mod in WORK_MODULES.items():
            with self.subTest(label), tempfile.TemporaryDirectory() as tmp:
                with self.assertRaisesRegex(FileNotFoundError, "work directory not found"):
                    work_mod.scan_work(Path(tmp))


class DoctorTaskTest(unittest.TestCase):
    """Verify the repository doctor task checks outdated stack dependencies."""

    def test_doctor_task_runs_outdated_and_is_not_part_of_all(self) -> None:
        config = tomllib.loads(
            (git_fixture.TOOL_ROOT / ".mise" / "config.toml").read_text(encoding="utf-8")
        )
        tasks = config["tasks"]
        self.assertEqual(tasks["doctor"]["run"], [{"task": "outdated"}])
        self.assertNotIn({"task": "doctor"}, tasks["all"]["run"])


if __name__ == "__main__":
    unittest.main()
