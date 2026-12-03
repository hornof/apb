"""Tests for #195's docs: the next card starts in the same session after a merge.
Run from the repo root: python3 -m unittest discover -s scripts -t scripts

The card's last acceptance criterion: the playbook says all of it in one place, "Run the current apb
plugin and checkout". The other places that used to say a version-raising merge means a new session
(build step 11, the README's plugin-update.py row) point to that section instead of restating it.
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playbook_rules import times_named  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SECTION = "Run the current apb plugin and checkout"
GROOM = "Groom the Inbox and Backlog and propose the next round."


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def playbook_rule():
    """The playbook's bullet "Run the current apb plugin and checkout", with its sub-bullets."""
    text = read("docs", "playbook.md")
    start = text.index("- **%s.**" % SECTION)
    end = text.index("\n- **", start + 1)
    return text[start:end]


def apb_build_step_11():
    text = read("skills", "build", "SKILL.md")
    start = text.index("\n11. ")
    end = re.search(r"\n(\d+\. |#)", text[start + 1:])
    return text[start:start + 1 + end.start()] if end else text[start:]


class ThePlaybookSaysItInOnePlace(unittest.TestCase):
    # Each change is checked by the name of its rule, and by the words a reader types or sends, not by its
    # sentences (#188). What the wakes say is hooks/apb-version.py's behavior, tested in
    # hooks/test_apb_version.py.
    NAMES = ("A round runs in one session, on the plugin version it started with.",
             "One exception: the next card needs what merged.",
             "The plugin update happens once, at the end of the round.",
             "A long session hands off anyway, between cards.",
             "The hand-off always says what to send.",
             "At session start the version is said as information.")

    def test_the_section_is_named_once(self):
        self.assertEqual(times_named(SECTION + "."), 1)

    def test_each_change_is_a_named_rule_in_the_section(self):
        rule = playbook_rule()
        for name in self.NAMES:
            self.assertEqual(times_named(name, rule), 1, name)

    def test_the_section_gives_the_command_and_what_to_send(self):
        rule = playbook_rule()
        for part in ("scripts/plugin-update.py", "`Start #N.`", GROOM):
            self.assertIn(part, rule)

    def test_no_new_session_at_session_start(self):
        # The old rule had the first message say "then open a new session" when main was newer.
        self.assertNotIn('"then open a new session"', playbook_rule())


class TheOtherPlacesPointToIt(unittest.TestCase):
    def test_apb_build_step_11_points_to_the_playbook(self):
        step = apb_build_step_11()
        self.assertIn(SECTION, step)
        self.assertNotRegex(step, r"update the plugin yourself: `python3")

    def test_the_readme_row_says_once_per_round(self):
        row = [l for l in read("docs/reference.md").splitlines() if l.startswith("| `scripts/plugin-update.py`")]
        self.assertEqual(len(row), 1)
        self.assertIn("once at the end of a round", row[0])
        # #262: the rewritten row no longer names the playbook section (a Decision on the PR); it still
        # doesn't say a merge that raises the version means a new session.
        self.assertNotIn("new session", row[0])

    def test_nothing_else_says_a_version_raising_merge_means_a_new_session(self):
        # Every doc the orchestrator reads, outside the playbook's section.
        files = [os.path.join("docs", "playbook.md"), "README.md", os.path.join("docs", "reference.md")]
        for folder in ("skills", "agents"):
            for here, _, names in os.walk(os.path.join(ROOT, folder)):
                files += [os.path.relpath(os.path.join(here, n), ROOT) for n in names if n.endswith(".md")]
        rule = playbook_rule()
        for path in files:
            text = read(path).replace(rule, "")
            for sentence in re.split(r"(?<=[.!?])\s+|\n", text):
                if re.search(r"(raises?|raised|newer).{0,80}plugin version|plugin version.{0,80}(raises?|raised)",
                             sentence, re.I | re.S):
                    self.assertNotIn("new session", sentence, (path, sentence))


if __name__ == "__main__":
    unittest.main()
