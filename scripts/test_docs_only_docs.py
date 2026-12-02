"""Tests for issue #130: a change with no code runs no tests. Run from the repo root:
python3 -m unittest discover -s scripts -t scripts

On 2026-11-21 the orchestrator ran every apb test file before opening a PR that only added a
one-line CLAUDE.md, because nothing said what to do when no code changed. The rule sits where the
builder reads it (agents/builder.md, "Tests and pushes") and in the playbook's "Testing and models".
It also says plainly that a skill's SKILL.md and an agent's file are not docs, since the model runs
them as instructions.
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Not "runs no tests": GitHub's checks still run on every push in a project (review of PR #141, Fix 1).
RULE = "A PR that changes only docs needs no test run on anyone's computer"
HAND_OFF = '"no tests: docs only"'


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def section(text, name):
    m = re.search(r"^## %s\n(.*?)(?=^## |\Z)" % re.escape(name), text, re.S | re.M)
    return m.group(1) if m else ""


def flat(text):
    return " ".join(text.replace("*", "").split())


def bullets(text, prefix):
    """Each bullet starting with `prefix` (e.g. "- " or "  - "), joined with its wrapped lines, flattened."""
    out, cur = [], None
    for line in text.splitlines():
        if line.startswith(prefix):
            if cur is not None:
                out.append(flat(cur))
            cur = line[len(prefix):]
        elif cur is not None and line.startswith(" " * len(prefix)) and not line.lstrip().startswith("- "):
            cur += " " + line
        elif cur is not None:
            out.append(flat(cur))
            cur = None
    if cur is not None:
        out.append(flat(cur))
    return out


def the_rule(items):
    found = [b for b in items if b.startswith(RULE)]
    return found[0] if len(found) == 1 else None


class RuleText:
    """What both copies of the rule must say."""

    def check(self, rule):
        self.assertIsNotNone(rule, "exactly one bullet starts with the rule")
        # The hand-off line, word for word.
        self.assertIn(HAND_OFF, rule)
        # It covers the orchestrator too (it ran the tests in #130), and GitHub's checks still run.
        self.assertIn("orchestrator's", rule)
        self.assertIn("GitHub's checks still run as usual", rule)
        self.assertNotIn("runs no tests", rule)
        # How to find the test files that read a file.
        self.assertIn("grep -rl", rule)
        # What counts as docs (flat() drops the `*` of `*.md`).
        self.assertIn("Docs are `.md` files people read", rule)
        # The edge cases: instructions the model runs are not docs.
        for words in ("`SKILL.md`", "`agents/`", "not docs", "instructions", "hook or script reads"):
            self.assertIn(words, rule, words)
        # A doc a test reads still runs that test.
        self.assertIn("a test file reads", rule)


class Builder(unittest.TestCase, RuleText):
    def test_tests_and_pushes_states_the_rule(self):
        text = read("agents/builder.md")
        block = text.split("Tests and pushes:\n", 1)[1].split("\n\n", 1)[0]
        self.check(the_rule(bullets(block, "- ")))

    def test_the_rule_is_stated_once(self):
        self.assertEqual(flat(read("agents/builder.md")).count(RULE), 1)


class Playbook(unittest.TestCase, RuleText):
    def test_run_each_test_only_where_needed_states_the_rule(self):
        testing = section(read("docs/playbook.md"), "Testing and models")
        rule = the_rule(bullets(testing, "  - "))
        self.check(rule)
        # Whose report: not "its report", which points at the PR (Fix 3); the orchestrator's hand-off (Fix 2).
        self.assertIn("the builder's report and the hand-off", rule)
        self.assertNotIn("its report", rule)

    def test_the_rule_is_stated_once(self):
        self.assertEqual(flat(read("docs/playbook.md")).count(RULE), 1)


class LogLineOnlyWhereThereIsALog(unittest.TestCase):
    """#180, folded into #196: the apb repo has no LOG.md, so a builder there writes no LOG.md line and
    reports no departure for it. builder.md says so where it asks for the line."""

    def test_builder_states_the_exception(self):
        text = flat(read("agents/builder.md"))
        self.assertIn("only where the project has a `LOG.md`", text)
        self.assertIn("the apb repo has none", text)

    def test_the_apb_repo_has_no_log(self):
        self.assertFalse(os.path.exists(os.path.join(ROOT, "LOG.md")))

    def test_every_log_line_rule_carries_the_exception(self):
        # Each sentence in builder.md that asks for a LOG.md line sits in a paragraph or bullet that
        # names the exception, or points to it ("that line"), so no copy of the rule reads as unconditional.
        text = read("agents/builder.md")
        asks = [p for p in re.split(r"\n\n|\n- ", text) if "`LOG.md` line" in p or "line to `LOG.md`" in p]
        self.assertTrue(asks)
        for p in asks:
            self.assertTrue("only where the project has a `LOG.md`" in flat(p) or "no `LOG.md` line" in p
                            or "that line" in p, p)


class CodeNotDocsForClaudeMd(unittest.TestCase):
    """#196 (PR #200's Note 3): the CI template counts a project's CLAUDE.md as docs, so the rule says
    which CLAUDE.md is docs and which is code, in the same words in the playbook and builder.md."""

    def test_a_projects_claude_md_is_docs(self):
        for rel in ("docs/playbook.md", "agents/builder.md"):
            self.assertIn("a project's `CLAUDE.md`", flat(read(rel)), rel)
            self.assertNotIn("such as a `CLAUDE.md` with a line a hook parses", flat(read(rel)), rel)

    def test_the_ci_template_counts_claude_md_as_docs(self):
        self.assertIn("CLAUDE\\.md", read("templates/ci-template.yml"))


class Oracle(unittest.TestCase):
    """The bullet helper finds a rule only when it is a bullet of its own (guards against a vacuous pass)."""

    def test_rule_inside_another_bullet_is_not_found(self):
        self.assertIsNone(the_rule(bullets("- Other text. " + RULE + "\n", "- ")))

    def test_wrapped_bullet_is_joined(self):
        items = bullets("- " + RULE + "\n  and more\n- next\n", "- ")
        self.assertEqual(items, [RULE + " and more", "next"])


if __name__ == "__main__":
    unittest.main()
