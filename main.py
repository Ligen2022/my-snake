"""Thin entry that forwards to commit_msg_lint CLI."""

from __future__ import annotations

import sys

from commit_msg_lint.cli import main

if __name__ == "__main__":
    sys.exit(main())
