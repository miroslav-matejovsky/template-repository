#!/usr/bin/env python
#MISE description="Turn a fresh copy of this repository into a project: mise run init <stack>"
#MISE raw=true
"""Turn a fresh copy of this repository into a project."""

from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent / ".lib"))
import init  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(init.main())
