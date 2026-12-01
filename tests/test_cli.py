"""CLI smoke tests: single / batch / exit codes."""

from __future__ import annotations

import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr
from unittest import mock

from commit_msg_lint.cli import main


class TestCliSingle(unittest.TestCase):
    def test_valid_message_exit_0(self) -> None:
        err = io.StringIO()
        with redirect_stderr(err):
            code = main(["feat: add commit message linter"])
        self.assertEqual(code, 0)
        self.assertEqual(err.getvalue(), "")

    def test_invalid_message_exit_1_with_suggestion(self) -> None:
        err = io.StringIO()
        with redirect_stderr(err):
            code = main(["Add new feature"])
        self.assertEqual(code, 1)
        text = err.getvalue()
        self.assertIn("error:", text)
        self.assertIn("suggestion:", text)


class TestCliBatch(unittest.TestCase):
    def test_batch_file_mixed(self) -> None:
        content = (
            "feat: ok one\n"
            "Add new feature\n"
            "fix(api): ok two\n"
            "feat: Bad subject\n"
        )
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", delete=False, suffix=".txt"
        ) as fh:
            fh.write(content)
            path = fh.name
        try:
            err = io.StringIO()
            with redirect_stderr(err):
                code = main(["-f", path])
            self.assertEqual(code, 1)
            text = err.getvalue()
            self.assertIn("line 2:", text)
            self.assertIn("line 4:", text)
            self.assertIn("suggestion:", text)
        finally:
            os.unlink(path)

    def test_batch_skips_empty_lines(self) -> None:
        content = "feat: ok\n\nfix: also ok\n"
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", delete=False, suffix=".txt"
        ) as fh:
            fh.write(content)
            path = fh.name
        try:
            err = io.StringIO()
            with redirect_stderr(err):
                code = main(["-f", path])
            self.assertEqual(code, 0)
            self.assertEqual(err.getvalue(), "")
        finally:
            os.unlink(path)

    def test_stdin_multiline_batch(self) -> None:
        stdin = io.StringIO("feat: ok\nAdd new feature\n")
        err = io.StringIO()
        with mock.patch("sys.stdin", stdin), redirect_stderr(err):
            code = main(["-"])
        self.assertEqual(code, 1)
        self.assertIn("line 2:", err.getvalue())

    def test_stdin_single_line(self) -> None:
        stdin = io.StringIO("feat: ok from stdin\n")
        err = io.StringIO()
        with mock.patch("sys.stdin", stdin), redirect_stderr(err):
            code = main(["-"])
        self.assertEqual(code, 0)


class TestCliUsage(unittest.TestCase):
    def test_no_input_on_tty(self) -> None:
        err = io.StringIO()
        fake_stdin = mock.Mock()
        fake_stdin.isatty.return_value = True
        with mock.patch("sys.stdin", fake_stdin), redirect_stderr(err):
            code = main([])
        self.assertEqual(code, 1)
        self.assertIn("no commit message", err.getvalue())


if __name__ == "__main__":
    unittest.main()
