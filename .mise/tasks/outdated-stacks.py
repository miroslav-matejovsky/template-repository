#!/usr/bin/env python
#MISE description="Check outdated tools and dependencies across stacks/ (pass --bump to update tools)"
#MISE raw=true
"""Check outdated tools and dependencies across stacks/."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / ".lib"))
import outdated_stacks  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(outdated_stacks.main())
