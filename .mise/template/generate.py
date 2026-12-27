"""Generate all stacks into .tmp/ for local inspection: mise run generate."""

import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import shutil
import sys
from typing import Optional, Sequence

from init import ProjectFile, render_project_files
from manifest import (
    DEFAULTS_PATH,
    SHARED,
    ManifestError,
    available_stacks,
    load_manifest,
    resolve_sections,
    source_path,
)
from repository import RepositoryError, write_file

OUTPUT_DIR = ".tmp"


def project_root() -> Path:
    """Resolve the target project root from MISE_PROJECT_ROOT or cwd."""
    env_root = os.environ.get("MISE_PROJECT_ROOT", "").strip()
    return Path(env_root) if env_root else Path.cwd()


def _select_stacks(available: Sequence[str], requested: Optional[Sequence[str]]) -> list[str]:
    if not available:
        raise ManifestError(f"{DEFAULTS_PATH}: no stacks defined")
    if not requested:
        return list(available)
    selected: list[str] = []
    for stack in requested:
        if stack not in available:
            raise ManifestError(f"unknown stack '{stack}', expected one of: {', '.join(available)}")
        if stack not in selected:
            selected.append(stack)
    return selected


def _validate_stack_name(stack: str) -> None:
    """Accept only single-segment directory names without path separators or traversal."""
    posix = PurePosixPath(stack)
    if (
        not stack
        or "/" in stack
        or "\\" in stack
        or stack in (".", "..")
        or PureWindowsPath(stack).drive
        or posix.parts != (stack,)
    ):
        raise ManifestError(f"invalid stack name '{stack}'")


def _remove_existing(path: Path, parent: Path) -> None:
    """Remove an existing file, link, junction, or directory inside parent."""
    if path.is_symlink():
        path.unlink()
    elif path.is_junction():
        path.rmdir()
    elif path.exists():
        if not path.resolve().is_relative_to(parent.resolve()):
            raise RepositoryError(f"output path escapes target folder: {path}")
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()


def generate_stacks(
    root: Path, output_dir: Path, stacks: Optional[Sequence[str]] = None
) -> list[str]:
    """Generate each stack as a standalone project under output_dir/<stack>."""
    defaults = load_manifest(root / DEFAULTS_PATH)
    if SHARED not in defaults:
        raise ManifestError(f"{DEFAULTS_PATH}: missing section [{SHARED}]")
    selected = _select_stacks(available_stacks(defaults), stacks)

    shared_files = defaults[SHARED].files
    for path in shared_files:
        source = source_path(root, SHARED, path)
        if not source.is_symlink() and not source.exists():
            raise ManifestError(f"{path}: listed in {DEFAULTS_PATH} [{SHARED}] but missing")

    planned: list[tuple[str, dict[str, ProjectFile]]] = []
    for stack in selected:
        _validate_stack_name(stack)
        sections = resolve_sections(defaults, [stack])
        files = render_project_files(root, defaults, sections, stack)
        planned.append((stack, files))

    output_dir.mkdir(parents=True, exist_ok=True)
    for stack, files in planned:
        target = output_dir / stack
        _remove_existing(target, output_dir)
        target.mkdir(parents=True, exist_ok=True)
        for path in shared_files:
            source = source_path(root, SHARED, path)
            destination = target / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination, follow_symlinks=False)
        for path, file in files.items():
            write_file(target / path, file.content, file.mode)
    return selected


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Generate all stacks (or only those named as arguments) into .tmp/."""
    stacks = list(sys.argv[1:] if argv is None else argv)
    root = project_root()
    output_dir = root / OUTPUT_DIR
    try:
        generated = generate_stacks(root, output_dir, stacks or None)
    except (ManifestError, RepositoryError, OSError) as error:
        print(f"generate: {error}", file=sys.stderr)
        return 1
    for stack in generated:
        print(f"  {OUTPUT_DIR}/{stack}")
    print(f"generate: generated {', '.join(generated)} in {OUTPUT_DIR}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
