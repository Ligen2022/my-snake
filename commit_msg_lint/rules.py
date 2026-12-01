"""Built-in Conventional Commits subset rules (not configurable)."""

from __future__ import annotations

import re

ALLOWED_TYPES = frozenset(
    {"feat", "fix", "docs", "chore", "refactor", "test"}
)

# Full header: type, optional scope [a-z0-9-]+, ": ", non-empty subject.
HEADER_RE = re.compile(
    r"^(?P<type>feat|fix|docs|chore|refactor|test)"
    r"(?:\((?P<scope>[a-z0-9-]+)\))?"
    r": (?P<subject>.+)$"
)

FALLBACK_SUGGESTION = "feat: describe your change"
TYPE_LIST_DISPLAY = ", ".join(sorted(ALLOWED_TYPES))
