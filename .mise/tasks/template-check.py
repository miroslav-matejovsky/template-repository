#!/usr/bin/env python
#MISE description="Validate template configs, tasks, skills, and unit tests"
"""Validate template configs, tasks, skills, and unit tests."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / ".lib"))
import check  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(check.main())
