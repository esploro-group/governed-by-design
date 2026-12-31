"""Tests for scripts/latex-to-content.py, the LaTeX to web reader converter.

Run with: python3 -m unittest discover -s scripts/tests
"""

import importlib.util
import unittest
from pathlib import Path

_SCRIPT = Path(__file__).resolve().parent.parent / "latex-to-content.py"
_spec = importlib.util.spec_from_file_location("latex_to_content", _SCRIPT)
latex_to_content = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(latex_to_content)


def convert(body: str) -> str:
    converter = latex_to_content.LatexToMarkdownConverter()
    info = latex_to_content.ChapterInfo(book="implementation", chapter_num=1, title="T")
    markdown = converter.convert(body, info)
    return markdown.split("---\n", 2)[2]  # drop the front matter


class QuoteRuleTest(unittest.TestCase):
    def test_code_fences_survive(self):
        # Issue #165: the quote rule turned ``` into "` and broke every code block.
        out = convert(
            "Intro.\n\\begin{lstlisting}[language=Python]\nx = 1\n\\end{lstlisting}\n"
            "Middle.\n\\begin{verbatim}\npublic class A {}\n\\end{verbatim}\n"
        )
        fences = [line for line in out.splitlines() if line.startswith("```")]
        self.assertEqual(fences, ["```", "```", "```java", "```"])
        self.assertNotIn('"`', out)

    def test_quotes_inside_code_are_kept(self):
        out = convert("\\begin{verbatim}\nname = ''\nquote = ``x''\n\\end{verbatim}\n")
        self.assertIn("name = ''", out)
        self.assertIn("quote = ``x''", out)

    def test_inline_code_is_not_quoted(self):
        out = convert("Pass \\texttt{''} as the default.\n")
        self.assertIn("Pass `''` as the default.", out)

    def test_prose_quotes_are_still_converted(self):
        out = convert("He said ``approve it'' and left.\n")
        self.assertIn('He said "approve it" and left.', out)

    def test_prose_quotes_next_to_inline_code(self):
        out = convert("Set \\texttt{mode} to ``strict''.\n")
        self.assertIn('Set `mode` to "strict".', out)



# Issue #182: the other cleanup rules (dashes, % comments, whitespace and
# backslash escapes) must not change code either.
LISTING = """\
#!/bin/sh
deploy --force --dry-run
echo "---"
printf '%s: %d%%\\n' "$name" "$count"
SELECT * FROM t WHERE name LIKE '%x%';
cmd a \\& b
"""

PYTHON = """\
def check(x):
    if x:
        return  {'a':  1}


    return None
"""

YAML = """\
apiVersion: v1
kind: Config
spec:
  rules:
    - name: a   # aligned
      value: 2
"""


class CodeIsNotCleanedTest(unittest.TestCase):
    def assert_kept(self, code: str, out: str):
        self.assertIn(code.rstrip("\n"), out)

    def test_lstlisting_is_unchanged(self):
        out = convert("\\begin{lstlisting}[language=bash]\n" + LISTING + "\\end{lstlisting}\n")
        self.assert_kept(LISTING, out)

    def test_verbatim_is_unchanged(self):
        out = convert("\\begin{verbatim}\n" + LISTING + "\\end{verbatim}\n")
        self.assert_kept(LISTING, out)

    def test_python_indentation_is_kept(self):
        out = convert("\\begin{lstlisting}[language=Python]\n" + PYTHON + "\\end{lstlisting}\n")
        self.assert_kept(PYTHON, out)

    def test_yaml_indentation_is_kept(self):
        out = convert("\\begin{verbatim}\n" + YAML + "\\end{verbatim}\n")
        self.assert_kept(YAML, out)

    def test_inline_code_keeps_dashes_and_spaces(self):
        out = convert("Run \\texttt{opa test --threshold 80} or \\texttt{a  ---  b}.\n")
        self.assertIn("Run `opa test --threshold 80` or `a  ---  b`.", out)

    def test_inline_code_still_unescapes_latex(self):
        # In \texttt, \% and \& are LaTeX escapes for % and &.
        out = convert("Use \\texttt{50\\% \\& more} here.\n")
        self.assertIn("Use `50% & more` here.", out)

    def test_placeholder_like_text_is_not_confused_with_code(self):
        out = convert("A\x000\x00B \\texttt{x}\n\\begin{verbatim}\ny\n\\end{verbatim}\n")
        self.assertIn("A0B `x`", out)
        self.assertNotIn("\x00", out)


class ListingEdgesTest(unittest.TestCase):
    # Issue #187: only blank lines are trimmed; the first line's indentation stays.
    def test_first_line_indentation_is_kept(self):
        body = "    return value\n  # dedented comment\n"
        for env, opt in (("lstlisting", "[language=Python]"), ("verbatim", "")):
            with self.subTest(env=env):
                out = convert(f"\\begin{{{env}}}{opt}\n{body}\\end{{{env}}}\n")
                self.assertIn("\n    return value\n  # dedented comment\n```", out)

    def test_leading_and_trailing_blank_lines_are_removed(self):
        out = convert(
            "\\begin{verbatim}\n\n   \n    indented: 1\nlast: 2\n\n  \n\\end{verbatim}\n"
        )
        self.assertIn("```\n    indented: 1\nlast: 2\n```", out)


class ProseIsStillCleanedTest(unittest.TestCase):
    def test_prose_around_code(self):
        out = convert(
            "Pages 1--2 --- see below. % a comment\n"
            "Fees \\& costs   rose 40\\% this year.\n"
            "\\begin{lstlisting}[language=bash]\n" + LISTING + "\\end{lstlisting}\n"
            "After 3--4 --- done.   % gone\n"
        )
        self.assertIn("Pages 1\u20132 \u2014 see below.", out)
        self.assertIn("Fees & costs rose 40% this year.", out)
        self.assertIn("After 3\u20134 \u2014 done.", out)
        self.assertNotIn("comment", out)
        self.assertNotIn("gone", out)
        self.assertIn(LISTING.rstrip("\n"), out)

    def test_blank_lines_in_prose_still_collapse(self):
        out = convert("One.\n\n\n\n\nTwo.\n")
        self.assertIn("One.\n\nTwo.", out)


# Issue #199: a control id becomes a component that anchors the section.
class ControlIdTest(unittest.TestCase):
    def test_control_id_becomes_a_component(self):
        out = convert(
            "\\subsection{Transaction Limits}\n\\controlid{GBD-GOV9-TXN-LIMITS}{policy-gate}\n\n"
            "Transaction limits bound the impact.\n"
        )
        self.assertIn("### Transaction Limits", out)
        self.assertIn('::control-id{control="GBD-GOV9-TXN-LIMITS" objective="policy-gate"}\n::', out)
        self.assertNotIn("\\controlid", out)


if __name__ == "__main__":
    unittest.main()
