"""Parse and validate a single commit message header."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Tuple

from . import rules


@dataclass(frozen=True)
class CheckResult:
    ok: bool
    errors: List[str]
    suggestion: Optional[str]


def check_message(raw: str) -> CheckResult:
    """Validate *raw* commit message; only the first line (header) is checked."""
    if raw is None:
        return _fail(["commit message is empty"], rules.FALLBACK_SUGGESTION)

    lines = raw.splitlines()
    header = lines[0] if lines else raw
    if header.strip() == "":
        return _fail(["commit message is empty"], rules.FALLBACK_SUGGESTION)

    match = rules.HEADER_RE.match(header)
    if match:
        return _check_subject(
            match.group("type"),
            match.group("scope"),
            match.group("subject"),
        )

    return _diagnose(header)


def _check_subject(
    type_: str,
    scope: Optional[str],
    subject: str,
) -> CheckResult:
    errors: List[str] = []
    fixed = subject

    if subject.strip() == "":
        errors.append("subject must be non-empty")
        fixed = "describe your change"
    else:
        # Clarified rule: exactly one space after ':' — subject must not
        # begin with additional whitespace captured by the regex.
        if subject[0] in " \t":
            errors.append(
                "exactly one space required after colon; "
                "found extra whitespace before subject"
            )
            fixed = subject.lstrip()

        # Strip trailing whitespace before period / emptiness-adjacent checks
        # so "add x. " cannot bypass the no-trailing-period rule.
        trimmed = fixed.rstrip()
        if trimmed != fixed:
            fixed = trimmed

        if fixed:
            first = fixed[0]
            if "A" <= first <= "Z":
                errors.append(
                    "subject must start with a lowercase letter "
                    "(when the first character is Latin)"
                )
                fixed = first.lower() + fixed[1:]
            if fixed.endswith("."):
                errors.append("subject must not end with a period (.)")
                fixed = fixed[:-1].rstrip()

    if errors:
        return _fail(errors, _format_header(type_, scope, fixed.strip()))
    return CheckResult(ok=True, errors=[], suggestion=None)


def _diagnose(header: str) -> CheckResult:
    """Readable errors + rewrite suggestion when the strict regex fails."""
    parsed = _loose_parse(header)

    if parsed is None:
        guess = _normalize_subject_guess(header)
        return _fail(
            [
                "missing type / does not match "
                "'<type>(optional-scope): <subject>'"
            ],
            f"feat: {guess}",
        )

    type_raw, scope_raw, has_parens, colon_style, subject_raw = parsed
    errors: List[str] = []

    type_lower = type_raw.lower()
    if type_raw != type_lower or type_lower not in rules.ALLOWED_TYPES:
        if type_lower in rules.ALLOWED_TYPES and type_raw != type_lower:
            errors.append(
                f"type must be lowercase; {type_raw!r} is not allowed "
                f"(allowed: {rules.TYPE_LIST_DISPLAY})"
            )
            use_type = type_lower
        else:
            errors.append(
                f"type {type_raw!r} is not allowed "
                f"(allowed: {rules.TYPE_LIST_DISPLAY})"
            )
            # Prefer chore when the invalid token looks like a placeholder.
            use_type = "chore" if type_lower == "unknown" else "feat"
    else:
        use_type = type_lower

    use_scope: Optional[str]
    if has_parens:
        if scope_raw == "":
            errors.append(
                "scope must be non-empty when parentheses are present"
            )
            use_scope = None
        elif not _is_valid_scope(scope_raw):
            errors.append(
                f"scope must match [a-z0-9-]+ (got {scope_raw!r})"
            )
            use_scope = _fix_scope(scope_raw)
        else:
            use_scope = scope_raw
    else:
        use_scope = None

    if colon_style == "missing_space":
        errors.append(
            "missing space after colon; expected ': ' before subject"
        )
    elif colon_style == "missing":
        errors.append(
            "missing type / does not match "
            "'<type>(optional-scope): <subject>'"
        )

    subject = _normalize_subject_guess(subject_raw)
    # If we only failed structural probes with no typed errors, keep a
    # generic format message.
    if not errors:
        errors.append(
            "missing type / does not match "
            "'<type>(optional-scope): <subject>'"
        )

    return _fail(errors, _format_header(use_type, use_scope, subject))


def _loose_parse(
    header: str,
) -> Optional[Tuple[str, str, bool, str, str]]:
    """
    Best-effort parse into:
      (type_raw, scope_raw, has_parens, colon_style, subject_raw)

    colon_style: 'ok' | 'missing_space' | 'missing'
    Returns None when the string does not look like a typed header at all.
    """
    # type(scope)... or type...
    i = 0
    n = len(header)
    while i < n and (("A" <= header[i] <= "Z") or ("a" <= header[i] <= "z")):
        i += 1
    if i == 0:
        return None

    type_raw = header[:i]
    rest = header[i:]

    # Unstructured free text like "Add new feature" (letters + space, no ':')
    if ":" not in rest and not rest.startswith("("):
        # Looks like plain English, not a typed header.
        if rest.startswith(" ") or rest == "":
            return None
        return None

    has_parens = False
    scope_raw = ""
    if rest.startswith("("):
        close = rest.find(")")
        if close < 0:
            return None
        has_parens = True
        scope_raw = rest[1:close]
        rest = rest[close + 1 :]

    if rest.startswith(": "):
        return type_raw, scope_raw, has_parens, "ok", rest[2:]
    if rest.startswith(":"):
        return type_raw, scope_raw, has_parens, "missing_space", rest[1:]
    # Had type[/scope] but no colon — treat as unstructured if nothing else.
    if has_parens:
        return type_raw, scope_raw, has_parens, "missing", rest
    return None


def _is_valid_scope(scope: str) -> bool:
    if not scope:
        return False
    for ch in scope:
        ok = ("a" <= ch <= "z") or ("0" <= ch <= "9") or ch == "-"
        if not ok:
            return False
    return True


def _fix_scope(scope: str) -> str:
    fixed = scope.lower().replace("_", "-").replace(" ", "-")
    cleaned = "".join(
        ch
        for ch in fixed
        if ("a" <= ch <= "z") or ("0" <= ch <= "9") or ch == "-"
    )
    return cleaned or "scope"


def _normalize_subject_guess(text: str) -> str:
    s = (text or "").strip()
    if not s:
        return "describe your change"
    if s.endswith("."):
        s = s[:-1].rstrip()
    if s and "A" <= s[0] <= "Z":
        s = s[0].lower() + s[1:]
    return s or "describe your change"


def _format_header(type_: str, scope: Optional[str], subject: str) -> str:
    subject = (subject or "").strip() or "describe your change"
    if scope:
        return f"{type_}({scope}): {subject}"
    return f"{type_}: {subject}"


def _fail(errors: List[str], suggestion: str) -> CheckResult:
    return CheckResult(ok=False, errors=list(errors), suggestion=suggestion)
