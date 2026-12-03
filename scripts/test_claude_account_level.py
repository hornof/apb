"""Tests for #233: Claude's own GitHub account is an off-by-default add-on, not offered at prototype level.
Run from the repo root: python3 -m unittest discover -s scripts -t scripts -p test_claude_account_level.py

Done when (the card's own words):
- A new prototype project's setup asks nothing about Claude's account.
- A commercial-grade setup lists it as an off-by-default add-on, and turning it on still works as it does today.
- The self-check passes on a prototype project where `gh` posts as the human. After review item 8 on PR #250
  the line follows whether the add-on is on (GH_TOKEN in .claude/settings.local.json), not the level
  (hooks/test_apb_selfcheck.py, class AccountAddOn, runs the hook; this file checks the docs that describe it).

Both directions are checked: prototype doesn't offer it and commercial does; the account is off by default
at commercial grade, never a step the human must decline. Steps a to e, which turn the account on, are
still tested by test_claude_account_docs.py.
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = "Claude's own GitHub account"


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def flat(text):
    return " ".join(text.replace("*", "").split())


def sections(text):
    parts = re.split(r"^## (.+)$", text, flags=re.M)
    return {parts[i].strip(): parts[i + 1] for i in range(1, len(parts), 2)}


def setup_step5():
    """Step 5 of the setup skill, from its number to step 6, flattened."""
    text = read("skills/setup/SKILL.md")
    m = re.search(r"^5\. \*\*Claude's GitHub account\.\*\*(.*?)(?=^6\. )", text, re.S | re.M)
    return flat(m.group(1)) if m else ""


def step5_intro():
    """Step 5's opening, before its first sub-step (a. The human's steps)."""
    s = setup_step5()
    return s[:s.index("a. The human's steps")]


class SetupAtPrototype(unittest.TestCase):
    """At prototype level setup doesn't offer the account and asks nothing about it."""

    def setUp(self):
        self.intro = step5_intro()

    def test_reads_the_level_line(self):
        self.assertIn("`level:` line", self.intro)

    def test_prototype_offers_nothing_and_asks_nothing(self):
        m = re.search(r"At prototype level(.*?)(?=At commercial grade)", self.intro)
        self.assertIsNotNone(m, self.intro[:400])
        proto = m.group(1)
        for words in ("don't offer", "don't ask", "don't look for an earlier"):
            self.assertIn(words, proto, words)
        self.assertNotIn("claude-account-sources.py", proto, "no search for an earlier account at prototype")
        self.assertNotRegex(proto, r"\?\"", "no question to the human at prototype")

    def test_prototype_says_in_one_line_what_it_adds_and_how_to_turn_it_on(self):
        proto = re.search(r"At prototype level(.*?)(?=At commercial grade)", self.intro).group(1)
        self.assertIn("human's login", proto)
        self.assertRegex(proto, r"one line")
        self.assertRegex(proto, r"turn it on later")
        self.assertIn("Approve", proto, "what it adds: the human can approve Claude's PRs")

    def test_the_prototype_branch_comes_before_the_search(self):
        s = setup_step5()
        self.assertLess(s.index("At prototype level"), s.index("claude-account-sources.py"))

    def test_held_changes_and_later_steps_still_run_without_the_account(self):
        proto = re.search(r"At prototype level(.*?)(?=At commercial grade)", self.intro).group(1)
        self.assertRegex(proto, r"commits the `setup` branch changes held since step 1")
        self.assertIn("5g", proto)
        self.assertIn("5h", proto)


class SetupAtCommercial(unittest.TestCase):
    """At commercial grade the account is an add-on, off by default, that the human can turn on."""

    def setUp(self):
        self.intro = step5_intro()
        self.commercial = self.intro[self.intro.index("At commercial grade"):]

    def test_offered_as_an_off_by_default_add_on(self):
        for words in ("add-on", "off by default", "turn it on"):
            self.assertIn(words, self.commercial, words)

    def test_not_a_step_to_decline(self):
        s = setup_step5()
        for words in ("Otherwise recommend it", "recommend a new account", "if they decline", "If the human says no",
                      "recommends reusing"):
            self.assertNotIn(words, s, words)
        self.assertIn("not a step they must decline", self.commercial)

    def test_no_answer_leaves_it_off(self):
        self.assertRegex(self.commercial, r"[Nn]o answer[^.]*off|stays off")

    def test_turning_it_on_still_looks_for_an_earlier_account_first(self):
        self.assertIn("claude-account-sources.py", self.commercial)
        self.assertIn("Use <account>, copying its token from <project>?", self.commercial)
        self.assertLess(self.commercial.index("first look for an earlier account"),
                        self.commercial.index("Use <account>"))

    def test_turning_it_on_runs_steps_a_to_h(self):
        # Review Fix 1: the yes path still needs 5f (expiry), 5g ("Item closed") and 5h (coordination issue).
        s = setup_step5()
        for step in ("a. The human's steps", "b. Give the account access", "c. Store the token",
                     "d. Accept the repo invitations", "e. Check.", "f. Note the token's expiry",
                     "g. Check the board's", "h. Open the coordination issue"):
            self.assertIn(step, s, step)
        self.assertIn("On a yes, go on with steps a to h (below).", self.commercial)
        self.assertNotIn("steps a to e (below)", self.commercial)

    def test_a_no_up_front_comes_first_and_says_where_to_go(self):
        # Review Fix 2.
        no = self.commercial.index("If the human already said no up front (above)")
        self.assertLess(no, self.commercial.index("first look for an earlier account"))
        # "don't recommend it" stays from #198 (test_example_doc pins it), inside the review's rewrite.
        self.assertIn("If the human already said no up front (above), don't recommend it, don't look for an earlier "
                      "account and don't ask: go on as at prototype level, from \"Then, with the account off\".",
                      self.commercial)
        self.assertIn("Then, with the account off", self.intro)

    def test_turning_it_on_later_fits_a_project_already_set_up(self):
        # Review Fix 3: no second "Turn it on?", no commit of long-merged held changes, no Setup PR to note in.
        later = re.search(r"When the human asks to turn it on later(.*?)(?= - )", self.intro)
        self.assertIsNotNone(later)
        later = later.group(1)
        self.assertIn("at either level", later)
        self.assertIn("Look before asking", later)
        self.assertIn("reuse question", later)
        self.assertIn("without 5e's commit of held changes", later)
        self.assertIn("expiry on the coordination issue", later)
        self.assertIn("5b and 5d for every repo", later)
        self.assertNotIn("commercial-grade part", later)
        self.assertNotIn("5f", later)


class SetupElsewhere(unittest.TestCase):
    def test_description_calls_it_an_add_on(self):
        front = read("skills/setup/SKILL.md").split("---")[1]
        self.assertIn("Claude's GitHub account", front)
        self.assertRegex(front, r"off by default|add-on")

    def test_step_1_holds_changes_until_the_account_or_its_absence(self):
        step1 = flat(re.search(r"^1\. Repo:(.*?)(?=^1a\. )", read("skills/setup/SKILL.md"), re.S | re.M).group(1))
        self.assertNotIn("the human said no to it in step 5", step1)
        self.assertRegex(step1, r"account stays off")
        # Review Fix 4: with the account off, the commits aren't by it.
        self.assertIn("commit them all at once, so that, with the account on, every `setup` commit is by it", step1)
        self.assertNotIn("so every `setup` commit is by the account", step1)

    def test_coordination_issue_without_the_account(self):
        s = setup_step5()
        self.assertNotIn("If the human said no to the account", s)
        self.assertRegex(s, r"If the account is off, the issue is opened under the human's login")


class Playbook(unittest.TestCase):
    def setUp(self):
        self.text = read("docs/playbook.md")
        self.levels = sections(self.text)["Prototype or commercial grade"]

    def test_listed_as_a_commercial_grade_add_on_off_by_default(self):
        bullets = [flat(b) for b in re.findall(r"^\s+- (.+)$", self.levels, flags=re.M)]
        hits = [b for b in bullets if NAME in b]
        self.assertEqual(len(hits), 1, bullets)
        self.assertIn("off by default", hits[0])

    def test_with_the_other_add_ons_after_commercial_grade(self):
        commercial = self.levels.index("**Commercial grade**")
        self.assertGreater(self.levels.index(NAME), commercial)
        self.assertLess(self.levels.index(NAME), self.levels.index("Setup asks"))

    def test_the_prototype_line_doesnt_offer_it(self):
        base = flat(next(l for l in self.levels.splitlines() if "**Prototype**" in l))
        self.assertNotIn(NAME, base)
        self.assertRegex(flat(self.levels), r"[Aa]t prototype level, setup doesn't offer")

    def test_who_acts_on_github_depends_on_the_add_on(self):
        roles = flat(sections(self.text)["Who does what"])
        self.assertNotIn("the orchestrator, the builders and the reviewers all act as Claude's own GitHub "
                         "account, a second account the human makes once", roles)
        self.assertRegex(roles, r"posts under the human.s login")
        self.assertIn("off by default", roles)

    def test_self_check_account_line_follows_the_add_on(self):
        # Review item 8: whether the add-on is on, not the level.
        m = re.search(r"2\. \*\*GitHub account:\*\*([^\n]*)", self.text)
        self.assertIsNotNone(m)
        line = m.group(1)
        self.assertNotIn("prototype", line)
        self.assertIn("settings.local.json", line)
        self.assertIn("GH_TOKEN", line)
        self.assertRegex(line, r"off[^.]*✅")
        self.assertRegex(line, r"on[^.]*❌")


class Readme(unittest.TestCase):
    def setUp(self):
        self.text = read("README.md")

    # Review Fixes 5 and 6: "offer" once, and the prototype case last.
    SAYS = ("At commercial grade, setup also offers Claude its own GitHub account, an add-on that is off by "
            "default; at prototype level it isn't offered.")

    def test_step_1_doesnt_offer_it_at_prototype(self):
        # Since #254 the README has no step list (Decision 6 a on PR #255). Its "Two levels" table says
        # it: Claude posts under your login at prototype level; the own account is optional, and only at
        # commercial grade.
        self.assertNotIn("offers Claude a GitHub account of its own", self.text)
        row = [l for l in self.text.splitlines() if l.startswith("| Claude's GitHub account |")]
        self.assertEqual(len(row), 1, row)
        cells = [c.strip() for c in row[0].strip().strip("|").split("|")]
        self.assertEqual(len(cells), 3, cells)
        # #260: the cells are checked for what they say, not word for word, so the README can be reworded.
        self.assertTrue(cells[1], cells)
        self.assertNotIn("own account", cells[1])
        self.assertIn("optional", cells[2].lower())
        self.assertIn("own account", cells[2])
        header = [l for l in self.text.splitlines() if l.startswith("| | Prototype")]
        self.assertEqual(len(header), 1, header)
        self.assertIn("Commercial grade", header[0])
        # The longer wording, off by default and not offered at prototype level, is in the example.
        line = next(l for l in read("docs/example.md").splitlines() if "an add-on that is off by default" in l)
        self.assertIn("setup doesn't offer at prototype level", line)
        self.assertIn("Claude posts under your GitHub login", line)
        self.assertEqual(line.count("offer"), 1, line)

    def test_setup_row_calls_it_optional(self):
        # The pieces table moved to docs/reference.md (#254).
        row = next(l for l in read("docs/reference.md").splitlines() if l.startswith("| `skills/setup` |"))
        self.assertIn("At commercial grade it also offers Claude its own GitHub account, an add-on that is off by "
                      "default; at prototype level it isn't offered.", row)
        self.assertEqual(row.count("offers"), 1, row)


class Example(unittest.TestCase):
    def setUp(self):
        self.text = read("docs/example.md")

    def test_the_startup_check_is_green_at_prototype(self):
        line = next(l for l in self.text.splitlines() if "startup check, one line per check" in l)
        self.assertNotIn("❌", line)
        self.assertIn("✅", line)

    def test_the_intro_doesnt_call_it_part_of_every_real_project(self):
        # Review Fix 7: a real prototype doesn't have the account either.
        self.assertNotIn("The example skips one part of a real project: Claude's own GitHub account", self.text)
        self.assertIn("The example leaves out Claude's own GitHub account, an add-on that is off by default and "
                      "that setup doesn't offer at prototype level.", self.text)

    def test_what_a_real_project_adds_calls_it_an_add_on(self):
        adds = sections(self.text)["What a real project adds"]
        bullet = flat(next(l for l in adds.splitlines() if NAME in l))
        self.assertNotIn("setup recommends it", bullet)
        self.assertIn("off by default", bullet)
        self.assertIn("commercial grade", bullet)


class SelfCheckDocstring(unittest.TestCase):
    def test_item_2_names_the_add_on_rule(self):
        # Review item 8: the line follows the add-on (GH_TOKEN in settings.local.json), not the level.
        doc = read("hooks/apb-selfcheck.py")
        m = re.search(r"^2\. GitHub account:(.*?)(?=^3\. )", doc, re.S | re.M)
        self.assertIsNotNone(m)
        item = flat(m.group(1))
        self.assertIn("settings.local.json", item)
        self.assertIn("off by default", item)
        self.assertNotIn("level: prototype", item)

    def test_check_account_doesnt_read_the_level(self):
        src = read("hooks/apb-selfcheck.py")
        body = re.search(r"^def check_account\(ctx\):(.*?)(?=^def |^# -)", src, re.S | re.M).group(1)
        self.assertNotIn("level", body)


if __name__ == "__main__":
    unittest.main()
