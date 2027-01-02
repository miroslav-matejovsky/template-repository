# Development tooling

How this repository configures projects and how to maintain it. The tasks that every project
gets are described in [`stacks/common/.mise/tasks/README.md`](../stacks/common/.mise/tasks/README.md).

## Three kinds of files

| Kind | Where | In a new project |
| --- | --- | --- |
| Shared | Root, listed in `[shared]` of `stacks/template.toml` | Kept |
| Stack | `stacks/common/` and `stacks/<name>/` | Copied into the root |
| Tool | Everything else | Removed |

Shared files are used here and in every project. They must not refer to stack or tool files.

Daily work in a project must not involve the template. Only `.mise/template.toml`,
`.mise/conf.d/00-common.toml`, and the `template:update` task know about it. `AGENTS.md`,
skills, guides, and documentation in a project never mention it. The tests check both rules.

## File list

`stacks/template.toml` lists every file a new project gets, by its path in the project:

- `[shared]`: files in the root of this repository. A root file that is not listed is a tool
  file.
- `[common]`: files in `stacks/common/`, for every project.
- `[<stack>]`: files in `stacks/<stack>/`. Every file in `stacks/` must be listed.
- `update`: replaced by `template:update`.
- `keep`: copied once, then owned by the project. `README.md`, `go.mod`, `.gitignore`, and
  `.gitattributes` must be here, because `init` builds them.

`validate` fails when the list and the files differ. `init` writes the matching sections
to `.mise/template.toml` in the project.

## Creating a project

`mise run init <stack>` changes a fresh copy of this repository in place:

1. Checks everything first. It stops when `origin` is this repository (`TEMPLATE_REPO`), when
   there are uncommitted changes, when the stack is unknown, and when two stacks provide the
   same file.
2. Deletes all tracked files that are not shared. Files ignored by Git stay.
3. Copies the files from `stacks/common/` and the stack. `.gitignore` and `.gitattributes` are
   joined from all parts. `{{project}}` in `README.md` and `go.mod` becomes the folder name.
4. Writes `.mise/template.toml`.

It does not commit. Before the first commit, `git restore . && git clean -fd` brings the copy
back.

## Updating a project

`mise run template:update` in a project clones this repository and runs
`.mise/tasks/.lib/update.py` from the clone. The project has only a small starter script, so
the latest update rules always apply. The path of `update.py` and its single argument, the
project folder, must not change. Every project depends on them.

The project's `.mise/template.toml` decides what happens:

| Situation | Result |
| --- | --- |
| Listed under `update` | Replaced |
| Listed under `keep` | Not touched |
| New `update` file here, project has no such file | `added`, and listed under `update` |
| New `update` file here, project has its own | `kept`, and listed under `keep` |
| New `keep` file here | Not copied |
| Listed under `update`, but no longer part of the template | `gone`, reported until its line is removed |

The task requires a clean Git state. Review with `git diff`, undo a file with
`git restore <path>`.

Useful in a project:

- Stop updates of a file: move its line to `keep`.
- Pin a tool version or change a task: define it in `.mise/config.toml`.
- Project rules for agents: write a skill, for example `.agents/skills/project/SKILL.md`.
  Rules written into `AGENTS.md` are lost with the next update, unless it is under `keep`.
- `work/issues/README.md` and `work/backlog/README.md` contain lists of the project. Restore
  them after an update, or move them to `keep`.
- Use another source: set `TEMPLATE_REPO` or `TEMPLATE_BRANCH` in `.mise/config.local.toml`.

## Tasks of this repository

Root `.mise/config.toml` declares `[tools]`, `[tasks.default]`, `[tasks.all]`, and
`[tasks.doctor]`. Mise discovers all other repository tasks from `.mise/tasks/`. Helper modules
and unit tests live in `.mise/tasks/.lib/`, which mise ignores.

| Task | Behavior |
| --- | --- |
| `all` | Runs `clean` and `validate`. |
| `clean` | Removes `.test-results`, `.cache`, `site`, `bin`, and `.exe` files. |
| `doctor` | Runs `outdated` to check tools and stack dependencies. Not part of `all`. |
| `gcpr` | Recreates `mirmat-wip` from `main` after its pull request merges. |
| `generate` | Generates all stacks (or named stacks) into `.tmp/<stack>` for local inspection. |
| `init` | Turns a fresh copy of this repository into a project. |
| `outdated` | Runs `mise outdated` in isolation for every stack that declares `[tools]` (pass `--bump` to raise tool versions), and generates each stack into `.tmp/` to run `mise run deps`. |
| `validate` | Validates Python syntax, TOML/JSON/JSONC configs, skill frontmatter, task shebangs and execute permissions, root `.mise/` layout, LF line endings, the file list, and the `.claude/skills` symlink. Runs the unit tests, which build a project for every stack. |
| `work` | Shows an overview of `work/`. |

Run `mise outdated --bump` for the tools of this repository itself.

## mise configuration

This repository and projects own separate `.mise/` folders:

- Root `.mise/` belongs only to this repository. It contains only `.mise/config.toml` and
  `.mise/tasks/`, with no `.mise/conf.d/`.
- Project base settings live in `stacks/common/.mise/`. That folder contains
  `.mise/conf.d/00-common.toml` (Python version, template address, default task),
  `.mise/config.toml`, `.mise/config.local.toml.example`, and the base project task scripts.
- Stack settings live in `stacks/<stack>/.mise/conf.d/<stack>.toml` and
  `stacks/<stack>/.mise/tasks/`.

In a project, mise reads `conf.d/` by name, and later files win. The prefix `00-` lets stacks
override common settings. `.mise/config.toml` wins over all of `conf.d/`.

## Line endings

`.gitattributes` sets `* text=auto eol=lf` here and in every project. Without it, Git may
write CRLF into a clone, and template updates would report changes that are not real.
