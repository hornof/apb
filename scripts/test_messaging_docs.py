"""Tests for how the docs describe the orchestrator's messages to the human. Run from the repo root:
python3 -m unittest discover -s scripts -t scripts

The playbook's "Helping the human keep track" holds every rule for those messages, so a new project's
orchestrator follows them with nothing else to read. It has the four ask lines word for word, names each
rule once and names no project, person or date. A rule is checked by its name, not its sentences (#188).
The project CLAUDE.md template lists the same four lines. The ask is the last thing in a hand-off (#153),
and no place that says where it goes still puts it first.
"""
import ast
import importlib.util
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playbook_rules import times_named  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SECTION = "Helping the human keep track"
ALL_CLEAR = "All clear: <boards> empty, no open PRs, as of <time>."
NOTHING = "Nothing for you to do right now. Waiting on <what>, ETA <time>."


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def section(text, name, level="## "):
    """The body of the heading `name`, up to the next heading of the same level."""
    m = re.search(r"^%s%s\n(.*?)(?=^%s|\Z)" % (re.escape(level), re.escape(name), re.escape(level)),
                  text, re.S | re.M)
    return m.group(1) if m else ""


def flat(text):
    return " ".join(text.replace("*", "").split())


class Playbook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = section(read("docs/playbook.md"), SECTION)
        cls.text = flat(cls.body)

    def test_has_four_ask_lines(self):
        # The four ask lines are the product, kept word for word (#188).
        for line in (NOTHING, "1 thing for you to do right now: <the thing>.",
                     "N things for you to do right now:", ALL_CLEAR):
            self.assertIn(line, self.text, line)

    # Each rule below is checked by its name only, so its sentences can be reworded, merged or cut
    # without editing this file (#188). What the Stop hook enforces is tested against the hook:
    # hooks/test_apb_stop.py and hooks/test_apb_stop_checks.py.
    NAMES = ("The human and Claude are never both idle at once.", "All clear.",
             "Say when you notice something the human did.", "Discuss a card on the card.",
             "Hand-offs are short and complete.", "Alert only when it's the human's turn.",
             "Never say it's late or that the human seems tired, and never suggest stopping.",
             "Keep what works.", "What counts as a change.", "Copy a go-ahead from chat onto the card.",
             "Plain English.")

    def test_each_rule_is_named_once_in_the_section(self):
        for name in self.NAMES:
            self.assertEqual(times_named(name, self.body), 1, name)
            self.assertEqual(times_named(name), 1, name)

    def test_the_rules_from_other_sections_are_named_once(self):
        for name in ("Check before asking the human to act.", "Say when each step should finish."):
            self.assertEqual(times_named(name), 1, name)

    def test_no_eta_in_minutes_from_now(self):
        # An ETA is a clock time: the old "about M minutes" form is gone.
        self.assertNotIn("about M minutes", flat(read("docs/playbook.md")))

    def test_template_has_no_old_first_line(self):
        self.assertNotIn("about M minutes", flat(read("templates/CLAUDE-template.md")))

    def test_never_say_its_late_names_no_time_of_day(self):
        self.assertNotIn("time of day", self.text)

    def test_names_no_project_person_or_date(self):
        for words in ("sketch-gallery", "Luke", "Sam", "2026"):
            self.assertNotIn(words, self.body, words)


class Template(unittest.TestCase):
    def test_lists_the_four_ask_lines(self):
        text = flat(read("templates/CLAUDE-template.md"))
        self.assertIn("one of four lines", text)
        self.assertIn(ALL_CLEAR, text)
        self.assertNotIn("one of three lines", text)

    def test_same_words_as_the_playbook_on_stopping(self):
        text = flat(read("templates/CLAUDE-template.md"))
        self.assertIn("Never say it's late or that the human seems tired, and never suggest stopping.", text)
        self.assertNotIn("time of day", text)


class AskGoesLast(unittest.TestCase):
    """#153: the ask is the last thing in a hand-off. None of the playbook, the Stop hook that checks it,
    the review skill's hand-off step and the CLAUDE template still puts the ask in the first line. What the
    hook accepts as the ask is tested in hooks/test_apb_stop.py (FinalAsk), not the playbook's words (#188)."""

    def places(self):
        hook = ast.get_docstring(ast.parse(read("hooks/apb-stop.py")))
        skill = read("skills/review/SKILL.md")
        step5 = re.search(r"^5\. (.*?)(?=^6\. )", skill, re.S | re.M)
        return {"docs/playbook.md": section(read("docs/playbook.md"), SECTION),
                "hooks/apb-stop.py": hook or "",
                "skills/review/SKILL.md step 5": step5.group(1) if step5 else "",
                "templates/CLAUDE-template.md": read("templates/CLAUDE-template.md")}

    def test_no_place_puts_the_ask_first(self):
        for where, text in self.places().items():
            for words in ("first line", "starts with one of", "start the message with"):
                self.assertNotIn(words, flat(text).lower(), (where, words))

    def test_the_hooks_send_back_says_end_the_message_with(self):
        spec = importlib.util.spec_from_file_location("apb_stop", os.path.join(ROOT, "hooks", "apb-stop.py"))
        hook = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(hook)
        self.assertIn("so end the message with one of these lines", hook.REASON)
        self.assertNotIn("start the message with", hook.REASON)

    def test_the_popup_check_says_end_the_message_with(self):
        spec = importlib.util.spec_from_file_location("apb_popups", os.path.join(ROOT, "hooks", "apb-popups.py"))
        popups = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(popups)
        self.assertIn("end the message with", popups.HAND_OFF)
        self.assertIn("The ask is the last thing in the message.", popups.HAND_OFF)
        self.assertNotIn("start with", popups.HAND_OFF)
        self.assertNotIn("start with", popups.__doc__)

    def test_the_status_lines_go_above_the_ask_in_the_template(self):
        # The template is what a project carries; the playbook's own sentence is prose (#188).
        self.assertIn("Above the ask, one line per card in In progress and In review",
                      flat(read("templates/CLAUDE-template.md")))


if __name__ == "__main__":
    unittest.main()
