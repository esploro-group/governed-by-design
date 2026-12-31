"""Tests for scripts/controls.py, the control catalogue generator and check.

Run with: python3 -m unittest discover -s scripts/tests
"""

import importlib.util
import sys
import unittest
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_SCRIPTS))
_spec = importlib.util.spec_from_file_location("controls", _SCRIPTS / "controls.py")
controls = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(controls)

OBJECTIVES = {"policy-gate": "Policy", "kill-switch": "Kill switches"}

CHAPTER = r"""
\chapter{Controls}\label{ch:9}

\section{Processing Controls}

\subsection{Transaction Limits}
\controlid{GBD-GOV9-TXN-LIMITS}{policy-gate}

Transaction limits bound the impact of \emph{potential} errors \& manipulation.
Value limits set a maximum.

Evidence required for audit includes limit specifications.

\section{System Controls}

\subsection{Kill Switches}\label{sec:kill}
\controlid{GBD-GOV9-KILL-SWITCH}{kill-switch}
Kill switches enable immediate shutdown.
"""


def build(text=CHAPTER, previous=None, extra=None):
    return controls.build([("governance", "GOV-9", "GOV-9.tex", text)], OBJECTIVES, previous, extra)


class ParseTest(unittest.TestCase):
    def test_entries_come_from_the_book(self):
        cat, errors = build()
        self.assertEqual(errors, [])
        first, second = cat["controls"]
        self.assertEqual(first["id"], "GBD-GOV9-TXN-LIMITS")
        self.assertEqual(first["title"], "Transaction Limits")
        self.assertEqual(first["statement"], "Transaction limits bound the impact of potential errors & manipulation. Value limits set a maximum.")
        self.assertEqual(first["section"], "Processing Controls")
        self.assertEqual(first["label"], "ctl:GBD-GOV9-TXN-LIMITS")
        self.assertEqual(first["web"], "/governance/gov-9#GBD-GOV9-TXN-LIMITS")
        self.assertEqual(second["section"], "System Controls")
        self.assertEqual(second["statement"], "Kill switches enable immediate shutdown.")

    def test_macro_must_follow_a_subsection(self):
        _, errors = build(CHAPTER.replace("Value limits set a maximum.\n", "Value limits set a maximum.\n\\controlid{GBD-GOV9-VALUE}{policy-gate}\n"))
        self.assertTrue(any("straight after a \\subsection" in e for e in errors), errors)

    def test_bad_id_form(self):
        _, errors = build(CHAPTER.replace("GBD-GOV9-KILL-SWITCH", "gbd-kill"))
        self.assertTrue(any("should look like" in e for e in errors), errors)

    def test_duplicate_id(self):
        _, errors = build(CHAPTER.replace("GBD-GOV9-KILL-SWITCH", "GBD-GOV9-TXN-LIMITS"))
        self.assertTrue(any("duplicate control id GBD-GOV9-TXN-LIMITS" in e for e in errors), errors)

    def test_unknown_objective(self):
        _, errors = build(CHAPTER.replace("{kill-switch}", "{no-such-objective}"))
        self.assertTrue(any("unknown objective 'no-such-objective'" in e for e in errors), errors)

    def test_unknown_macro_in_statement_is_an_error(self):
        _, errors = build(CHAPTER.replace("Kill switches enable", "\\newthing{Kill} switches enable"))
        self.assertTrue(any("plain text" in e for e in errors), errors)


class DriftTest(unittest.TestCase):
    def test_mention_of_unknown_id_fails(self):
        text = CHAPTER + "\nSee GBD-GOV9-TXN-LIMIT for the limits.\n"
        _, errors = build(text)
        self.assertTrue(any("GBD-GOV9-TXN-LIMIT is not a control id" in e for e in errors), errors)

    def test_mention_of_known_id_passes(self):
        _, errors = build(CHAPTER + "\nSee GBD-GOV9-TXN-LIMITS.\n")
        self.assertEqual(errors, [])

    def test_unknown_id_in_exercises_fails(self):
        _, errors = build(extra={"exercises/governance/GOV-9.yml": "answer: implement GBD-GOV9-NOPE\n"})
        self.assertTrue(any("exercises/governance/GOV-9.yml:1: GBD-GOV9-NOPE" in e for e in errors), errors)

    def test_removed_id_is_retired_and_cannot_return(self):
        cat, _ = build()
        without = CHAPTER.split("\\section{System Controls}")[0]
        cat2, errors = build(without, previous=cat)
        self.assertEqual(errors, [])
        self.assertEqual([r["id"] for r in cat2["retired"]], ["GBD-GOV9-KILL-SWITCH"])
        _, errors = build(previous=cat2)
        self.assertTrue(any("GBD-GOV9-KILL-SWITCH was retired" in e for e in errors), errors)

    def test_rename_keeps_the_id(self):
        cat, _ = build()
        cat2, errors = build(CHAPTER.replace("{Kill Switches}", "{Emergency Stop}"), previous=cat)
        self.assertEqual(errors, [])
        self.assertEqual(cat2["retired"], [])
        self.assertEqual(cat2["controls"][1]["title"], "Emergency Stop")


class RepositoryTest(unittest.TestCase):
    """The committed catalogue matches the chapters (what `make controls-check` runs)."""

    def test_catalogue_is_in_step_with_the_book(self):
        d = controls.d
        objectives = d.load_yaml(controls.TOOLS_FILE)["controls"]
        previous = d.load_yaml(controls.CATALOGUE_FILE)
        chapters = [(b, p.stem, d.rel(p), p.read_text(encoding="utf-8")) for b, p in controls.chapter_files()]
        cat, errors = controls.build(chapters, objectives, previous)
        self.assertEqual(errors, [])
        self.assertEqual(controls.CATALOGUE_FILE.read_text(encoding="utf-8"), controls.render_yaml(cat))
        self.assertEqual(controls.WEB_FILE.read_text(encoding="utf-8"), controls.render_json(cat, objectives))
        ids = {c["id"] for c in cat["controls"] if c["chapter"] == "GOV-9"}
        self.assertIn("GBD-GOV9-TXN-LIMITS", ids)
        self.assertIn("GBD-GOV9-HUMAN-IN-THE-LOOP", ids)
        self.assertEqual(len(ids), 16)


if __name__ == "__main__":
    unittest.main()
