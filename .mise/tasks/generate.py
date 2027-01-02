#!/usr/bin/env python
#MISE description="Generate all stacks into .tmp/ for local inspection"
#MISE raw=true
"""Generate all stacks into .tmp/ for local inspection."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / ".lib"))
import generate  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(generate.main())
