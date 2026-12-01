"""Commit message linter for a Conventional Commits subset."""

from .checker import CheckResult, check_message

__all__ = ["CheckResult", "check_message"]
__version__ = "0.1.0"
