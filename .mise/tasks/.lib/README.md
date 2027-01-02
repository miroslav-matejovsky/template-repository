# Template Maintenance Library

Internal Python modules and unit tests for the repository tasks in `.mise/tasks/`.
Mise ignores this dot-prefixed folder during task discovery. `mise run init` removes it from
new projects.

- `init.py`: turns a fresh copy of this repository into a project.
- `generate.py`: generates all stacks (or named stacks) into `.tmp/<stack>` for local
  inspection.
- `update.py`: updates a project. Projects run it from a clone, so its path and its argument
  must not change.
- `check.py`: validates Python syntax, TOML/JSON/JSONC configs, skill frontmatter,
  mise task shebangs and execute permissions, root `.mise/` layout, LF line endings, the file
  list, `.claude/skills` symlink, and runs unit tests.
- `manifest.py`: reads and checks the file list in `stacks/template.toml`.
- `repository.py`: Git and file helpers for the scripts here.
- `git_fixture.py`: temporary Git repositories for tests.
- `outdated_stacks.py`: runs `mise outdated` (with optional `--bump`) in isolation for
  every stack under `stacks/` that declares `[tools]`, and runs `mise run deps` in
  `.tmp/<stack>` for every stack that declares `[tasks.deps]`.
- `test_generate.py`: tests stack generation into `.tmp/`.
- `test_init.py`: builds a project for every stack and inspects it.
- `test_manifest.py`: unit tests for the file list.
- `test_template.py`: unit tests for template validation, stack outdated checks, `clean`, and
  `work`.
- `test_update.py`: updates a project from a changed copy of this repository.
