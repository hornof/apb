"""Tests for issue #96: the orchestrator rereads a decision's thread before asking it again. Run from
the repo root: python3 -m unittest discover -s scripts -t scripts

In tahoe-tracker the human answered a decision on the card's issue, the watcher then reported a
merge, and the orchestrator asked the decision again without rereading its thread. The rule sits
where the orchestrator reads it: the playbook's "While Claude waits", next to "Check before
stating", and the two skills it follows while decisions are open, the build and review skills.
"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playbook_rules import times_named  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULE = "Reread a decision's thread before asking it again."
# `gh pr view N --comments` leaves out review-thread replies and resolved state, so the rule names this.
DECISION_CHECK = "python3 <apb plugin folder>/scripts/decision-check.py N"


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def section(text, name):
    m = re.search(r"^## %s\n(.*?)(?=^## |\Z)" % re.escape(name), text, re.S | re.M)
    return m.group(1) if m else ""


def flat(text):
    return " ".join(text.replace("*", "").split())


def bullet(text, start):
    """The top-level bullet that starts with `start`, without its markup."""
    for line in text.splitlines():
        if line.startswith("- ") and flat(line[2:]).startswith(start):
            return flat(line[2:])
    return ""


class Playbook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playbook = read("docs/playbook.md")
        cls.waits = section(cls.playbook, "While Claude waits")

    # The rule is checked by its name and the commands it gives, not its sentences (#188). The watcher's
    # side, an issue comment on its own line, is tested against the watcher in scripts/test_apb_watch.py.

    def test_the_rule_is_named_once_in_while_claude_waits(self):
        self.assertEqual(times_named(RULE, self.waits), 1)
        self.assertEqual(times_named(RULE), 1)

    def test_the_rule_gives_the_commands_to_run(self):
        rule = bullet(self.waits, RULE)
        for command in (DECISION_CHECK, "gh issue view N --comments"):
            self.assertIn(command, rule, command)


class Skills(unittest.TestCase):
    def test_apb_build_and_apb_review_say_it(self):
        for skill in ("skills/build/SKILL.md", "skills/review/SKILL.md"):
            text = flat(read(skill))
            self.assertRegex(text, r"Before you ask a [dD]ecision again, or say it is still open, read its thread",
                             skill)
            self.assertIn("same turn", text, skill)
            self.assertIn(DECISION_CHECK, text, skill)
            self.assertIn("gh issue view N --comments", text, skill)
            self.assertIn("merge", text, skill)


if __name__ == "__main__":
    unittest.main()
