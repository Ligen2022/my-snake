"""Acceptance samples from requirement §7."""

from __future__ import annotations

import unittest

from commit_msg_lint.checker import check_message


VALID = [
    "feat: add commit message linter",
    "fix(api): handle empty payload",
    "docs: update readme usage",
    "chore(deps): bump linter helper",
    "refactor: extract header parser",
    "test: cover invalid type cases",
    "feat(cli): support batch file input",
]


class TestValidMessages(unittest.TestCase):
    def test_all_valid_pass(self) -> None:
        for msg in VALID:
            with self.subTest(msg=msg):
                result = check_message(msg)
                self.assertTrue(result.ok, msg)
                self.assertEqual(result.errors, [])
                self.assertIsNone(result.suggestion)

    def test_only_first_line_checked(self) -> None:
        raw = "feat: add feature\n\nLong body here.\n"
        result = check_message(raw)
        self.assertTrue(result.ok)

    def test_non_ascii_subject_allowed(self) -> None:
        result = check_message("feat: 添加校验工具")
        self.assertTrue(result.ok)


class TestInvalidMessages(unittest.TestCase):
    def test_missing_type(self) -> None:
        result = check_message("Add new feature")
        self.assertFalse(result.ok)
        self.assertTrue(result.errors)
        self.assertTrue(result.suggestion)
        self.assertIn("feat:", result.suggestion)
        joined = " ".join(result.errors).lower()
        self.assertTrue(
            "type" in joined or "match" in joined or "missing" in joined
        )

    def test_type_case(self) -> None:
        result = check_message("Feat: add x")
        self.assertFalse(result.ok)
        self.assertTrue(result.suggestion)
        self.assertEqual(result.suggestion, "feat: add x")
        self.assertTrue(any("type" in e.lower() for e in result.errors))

    def test_subject_capital(self) -> None:
        result = check_message("feat: Add x")
        self.assertFalse(result.ok)
        self.assertEqual(result.suggestion, "feat: add x")
        self.assertTrue(any("lowercase" in e.lower() for e in result.errors))

    def test_trailing_period(self) -> None:
        result = check_message("feat: add x.")
        self.assertFalse(result.ok)
        self.assertEqual(result.suggestion, "feat: add x")
        self.assertTrue(any("period" in e.lower() for e in result.errors))

    def test_trailing_period_with_whitespace(self) -> None:
        result = check_message("feat: add x. ")
        self.assertFalse(result.ok)
        self.assertEqual(result.suggestion, "feat: add x")
        self.assertTrue(any("period" in e.lower() for e in result.errors))

    def test_extra_space_after_colon(self) -> None:
        result = check_message("feat:  add x")
        self.assertFalse(result.ok)
        self.assertEqual(result.suggestion, "feat: add x")
        joined = " ".join(result.errors).lower()
        self.assertTrue("space" in joined or "colon" in joined or "whitespace" in joined)

    def test_empty_scope(self) -> None:
        result = check_message("feat(): add x")
        self.assertFalse(result.ok)
        self.assertTrue(result.suggestion)
        self.assertTrue(any("scope" in e.lower() for e in result.errors))
        # Suggestion should be a legal header without empty ().
        self.assertNotIn("()", result.suggestion)

    def test_invalid_scope_case(self) -> None:
        result = check_message("feat(API): add x")
        self.assertFalse(result.ok)
        self.assertEqual(result.suggestion, "feat(api): add x")
        self.assertTrue(any("scope" in e.lower() for e in result.errors))

    def test_missing_space_after_colon(self) -> None:
        result = check_message("feat:add x")
        self.assertFalse(result.ok)
        self.assertEqual(result.suggestion, "feat: add x")
        joined = " ".join(result.errors).lower()
        self.assertTrue("space" in joined or "colon" in joined)

    def test_unknown_type(self) -> None:
        result = check_message("unknown: do something")
        self.assertFalse(result.ok)
        self.assertTrue(result.suggestion)
        self.assertTrue(any("type" in e.lower() for e in result.errors))
        # Suggestion should use an allowed type.
        self.assertTrue(
            result.suggestion.startswith("chore:")
            or result.suggestion.startswith("feat:")
        )

    def test_empty_message(self) -> None:
        result = check_message("")
        self.assertFalse(result.ok)
        self.assertTrue(any("empty" in e.lower() for e in result.errors))
        self.assertTrue(result.suggestion)


if __name__ == "__main__":
    unittest.main()
