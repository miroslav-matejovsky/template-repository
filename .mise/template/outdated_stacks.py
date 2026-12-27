"""Check outdated tools and dependencies across stacks (pass --bump to update tools)."""

import os
from pathlib import Path
import subprocess
import sys
import tomllib
from typing import Optional, Sequence

import generate
from manifest import ManifestError
from repository import RepositoryError

# Starter manifests that indicate a stack carries project dependencies for `mise run deps`.
DEPENDENCY_MANIFESTS = (
    "package.json",
    "go.mod",
    "mix.exs",
    "Cargo.toml",
    "pyproject.toml",
)


def project_root() -> Path:
    """Resolve the target project root from MISE_PROJECT_ROOT or cwd."""
    env_root = os.environ.get("MISE_PROJECT_ROOT", "").strip()
    return Path(env_root) if env_root else Path.cwd()


def _iter_stack_dirs(root: Path) -> list[Path]:
    stacks_dir = root / "stacks"
    if not stacks_dir.is_dir():
        return []
    return [
        entry
        for entry in sorted(stacks_dir.iterdir(), key=lambda path: path.name.lower())
        if entry.is_dir()
    ]


def _load_stack_configs(stack_dir: Path) -> list[dict[str, object]]:
    conf_dir = stack_dir / ".mise" / "conf.d"
    if not conf_dir.is_dir():
        return []
    return [
        tomllib.loads(toml_file.read_text(encoding="utf-8"))
        for toml_file in sorted(conf_dir.glob("*.toml"))
    ]


def discover_tool_stacks(root: Path) -> list[Path]:
    """Return stack directories under stacks/ that declare at least one [tools] entry."""
    return [
        entry
        for entry in _iter_stack_dirs(root)
        if any(config.get("tools") for config in _load_stack_configs(entry))
    ]


def discover_dependency_stacks(root: Path) -> list[Path]:
    """Return stack directories with both a [tasks.deps] task and a dependency manifest."""
    found: list[Path] = []
    for entry in _iter_stack_dirs(root):
        if not any((entry / name).is_file() for name in DEPENDENCY_MANIFESTS):
            continue
        has_deps_task = any(
            isinstance(config.get("tasks"), dict) and "deps" in config["tasks"]
            for config in _load_stack_configs(entry)
        )
        if has_deps_task:
            found.append(entry)
    return found


def _isolated_mise_env(ceiling: Path) -> dict[str, str]:
    """Build an environment isolating mise config discovery and trust to ceiling."""
    resolved = str(ceiling.resolve())
    env = os.environ.copy()
    env.pop("MISE_PROJECT_ROOT", None)
    env.pop("MISE_CONFIG_ROOT", None)
    env["MISE_CEILING_PATHS"] = resolved
    existing_trusted = env.get("MISE_TRUSTED_CONFIG_PATHS", "").strip()
    env["MISE_TRUSTED_CONFIG_PATHS"] = (
        f"{existing_trusted}{os.pathsep}{resolved}" if existing_trusted else resolved
    )
    return env


def run_outdated(root: Path, extra_args: Sequence[str]) -> int:
    """Check outdated tools and dependencies in isolation for each stack."""
    tool_stacks = {path.name: path for path in discover_tool_stacks(root)}
    dep_stacks = {path.name: path for path in discover_dependency_stacks(root)}
    stack_names = sorted(set(tool_stacks) | set(dep_stacks), key=str.lower)
    if not stack_names:
        print("outdated-stacks: no stacks with [tools] or dependencies found")
        return 0

    stacks_dir = root / "stacks"
    tmp_dir = root / generate.OUTPUT_DIR
    exit_code = 0
    for name in stack_names:
        print(f"=== stack: {name} ===", flush=True)
        if name in tool_stacks:
            result = subprocess.run(
                ["mise", "outdated", *extra_args],
                cwd=tool_stacks[name],
                env=_isolated_mise_env(stacks_dir),
                check=False,
            )
            if result.returncode != 0:
                exit_code = result.returncode
        if name in dep_stacks:
            # Generate after tool checks so --bump updates are reflected in .tmp/<stack>.
            generate.generate_stacks(root, tmp_dir, [name])
            print(f"--- {name} dependencies ---", flush=True)
            result = subprocess.run(
                ["mise", "run", "deps"],
                cwd=tmp_dir / name,
                env=_isolated_mise_env(tmp_dir),
                check=False,
            )
            if result.returncode != 0:
                exit_code = result.returncode
    return exit_code


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Forward CLI arguments (such as --bump) to 'mise outdated' and check stack deps."""
    args = list(sys.argv[1:] if argv is None else argv)
    try:
        return run_outdated(project_root(), args)
    except (ManifestError, RepositoryError, OSError) as error:
        print(f"outdated-stacks: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
