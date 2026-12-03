"""Tests for #187: the setup skill creates the project's coordination issue. Run from the repo root:
python3 -m unittest discover -s scripts -t scripts -p test_setup_coordination_issue.py

Done when: a new project's setup ends with a coordination issue in its repo and its number on
CLAUDE.md's `coordination:` line, as part of the Setup PR. The issue's first comment (its body) says what
it is for: the thread between the human and the orchestrator, which an optional advisor may also read
and post on (Luke on #25, Dec 1). The places that speak of the advisor call it optional and never need it.
From PR #206's review: the README's step 1 lists the coordination issue among what setup ends with, so
its optional second-reviewer line, which sends people to that issue, reads true.

The oracle for the `coordination:` line is the watcher hook's own parser (hooks/apb-watch-start.py):
the line setup writes must be one the hook reads back as the issue, and the template's line before setup
must be one it reads as no issue.
"""
import importlib.util
import os
import random
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETUP = "skills/setup/SKILL.md"
TEMPLATE = "templates/CLAUDE-template.md"
STEP = "h"  # the lettered part of setup step 5 that opens the coordination issue


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def flat(text):
    return " ".join(text.replace("*", "").split())


def steps():
    parts = re.split(r"^(\d+[a-z]?)\. ", read(SETUP), flags=re.M)
    return {parts[i]: flat(parts[i + 1]) for i in range(1, len(parts), 2)}


def substeps(step):
    found = re.findall(r"(?:^| )([a-h])\. (.*?)(?= [a-h]\. |$)", steps()[step])
    return dict(found), [letter for letter, _ in found]


def hook():
    spec = importlib.util.spec_from_file_location("apb_watch_start",
                                                  os.path.join(ROOT, "hooks", "apb-watch-start.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def coordination_line(text):
    lines = [l for l in text.splitlines() if re.match(r"^- coordination:", l)]
    return lines


def first_comment():
    """The coordination issue's body as the setup skill gives it: the quoted lines of step 5h."""
    body = substeps("5")[0][STEP]
    m = re.search(r"\"(This is the project's coordination issue[^\"]*)\"", body)
    return m.group(1) if m else ""


class SetupOpensTheIssue(unittest.TestCase):
    def setUp(self):
        self.body = substeps("5")[0].get(STEP, "")

    def test_the_step_exists_after_the_account_works(self):
        _, order = substeps("5")
        self.assertIn(STEP, order)
        self.assertEqual(order[-1], STEP)
        self.assertGreater(order.index(STEP), order.index("e"))

    def test_it_opens_an_issue_in_the_projects_repo(self):
        self.assertIn("gh issue create", self.body)
        self.assertIn("coordination issue", self.body)

    def test_it_writes_the_number_on_the_coordination_line(self):
        self.assertIn("`- coordination: #<N>`", self.body)
        self.assertIn("CLAUDE.md", self.body)

    def test_it_lands_through_the_setup_pr(self):
        self.assertIn("`setup` branch", self.body)
        self.assertIn("Setup PR", self.body)

    def test_it_stays_off_the_board(self):
        # The board's selfcheck and grooming leave the coordination issue out of the Inbox; it is no card.
        self.assertRegex(self.body, r"never a card|off the board|not on the board")

    def test_no_map_row(self):
        # #217: the project map went; CLAUDE.md's coordination line is where the issue is named.
        self.assertNotIn("docs/MAP.md", self.body)

    def test_it_skips_when_a_coordination_issue_is_already_named(self):
        # Review Fix 1: the update skill re-runs new setup steps on projects already set up, some with an
        # issue in another repo (apb's own #25). The skip comes first, before the command that opens one.
        rule = "Skip this step if CLAUDE.md's `coordination:` line already names an issue."
        self.assertIn(rule, self.body)
        self.assertLess(self.body.index(rule), self.body.index("gh issue create"))

    def test_the_skip_rule_agrees_with_the_hook(self):
        # Oracle: the hook's parser. Before setup the line names no issue (so 5h runs); after 5h, or with
        # another repo's issue, it names one (so 5h is skipped).
        mod = hook()
        template = read(TEMPLATE)
        old = coordination_line(template)[0]
        self.assertEqual(mod.coordination(template), (None, None))
        for line in ("- coordination: #12", "- coordination: hornof/apb#25"):
            self.assertIsNotNone(mod.coordination(template.replace(old, line))[1], line)

    def test_the_no_account_path_still_opens_it(self):
        # #233: the account is an off-by-default add-on, so the path is "the account off", not "says no".
        self.assertRegex(steps()["5"], r"account off[^.]*step 5%s" % STEP)

    def test_the_setup_pr_and_hand_off_name_it(self):
        last = steps()["7"]
        self.assertIn("coordination issue", last)
        self.assertLess(last.index("coordination issue"), last.index("setup-done"))


class TheFirstComment(unittest.TestCase):
    def setUp(self):
        self.text = first_comment()

    def test_the_skill_gives_it(self):
        self.assertTrue(self.text)
        self.assertIn("--body", substeps("5")[0][STEP])

    def test_says_it_is_the_human_and_orchestrator_thread(self):
        self.assertIn("the thread between the human and the orchestrator", self.text)

    def test_the_advisor_is_optional_and_may_read_and_post(self):
        self.assertRegex(self.text, r"[Aa]n optional advisor[^.]*may also read[^.]*post")
        self.assertNotRegex(self.text.lower(), r"advisor (must|needs)|requires? an advisor")

    def test_no_sentence_is_long(self):
        # Review Fix 3: the first sentence was 45 words.
        for s in re.split(r"(?<=[.!?])\s", self.text):
            self.assertLessEqual(len(s.split()), 30, s)

    def test_holds_no_placeholder(self):
        self.assertNotRegex(self.text, r"<[^>]+>")


class TheCoordinationLine(unittest.TestCase):
    def setUp(self):
        self.mod = hook()

    def test_the_template_has_one_line(self):
        self.assertEqual(len(coordination_line(read(TEMPLATE))), 1)

    def test_before_setup_the_hook_reads_no_issue(self):
        self.assertEqual(self.mod.coordination(read(TEMPLATE)), (None, None))

    def test_the_template_line_points_to_setup_not_to_the_advisor(self):
        line = coordination_line(read(TEMPLATE))[0]
        self.assertIn("step 5%s" % STEP, line)
        self.assertNotIn("advisor", line)

    def test_the_template_line_says_setup_writes_only_this_repos_form(self):
        # Review Fix 4: setup writes `#N`; `owner/name#N` is for a human pointing at another repo.
        line = coordination_line(read(TEMPLATE))[0]
        self.assertIn("writes `#N` here.", line)
        self.assertIn("For an issue in another repo, write `owner/name#N`.", line)

    def test_the_line_setup_writes_is_read_back_by_the_hook(self):
        # Property: for any issue number, the template with its line replaced as step 5h says is read by
        # the hook as that issue, in this repo; the rest of the template is unchanged.
        template = read(TEMPLATE)
        old = coordination_line(template)[0]
        rng = random.Random(187)
        for _ in range(200):
            n = rng.randint(1, 99999)
            filled = template.replace(old, "- coordination: #%d" % n)
            self.assertEqual(self.mod.coordination(filled), (None, n))
            self.assertEqual(filled.replace("- coordination: #%d" % n, old), template)

    def test_another_repos_issue_is_read_too(self):
        self.assertEqual(self.mod.coordination("- coordination: hub/team#7\n"), ("hub/team", 7))


class TheAdvisorIsOptional(unittest.TestCase):
    """The card's list of places that speak of the advisor. Where they define it or the coordination
    issue, they call it optional; none says the coordination issue is the advisor's channel."""
    PLACES = ["templates/CLAUDE-template.md", "README.md", "docs/reference.md", "docs/playbook.md", SETUP,
              "skills/review/SKILL.md", "scripts/card-times.py", "scripts/comment-author.py",
              "scripts/consistency-check.py", "scripts/decision-check.py"]
    OPTIONAL = re.compile(r"optional|if the project has one|if there is one", re.I)

    def sentences(self, rel):
        return re.split(r"(?<=[.!?])\s", flat(read(rel)))

    def test_every_sentence_on_the_coordination_issue_and_the_advisor_says_optional(self):
        for rel in self.PLACES:
            for s in self.sentences(rel):
                if "coordination" in s.lower() and "advisor" in s.lower():
                    self.assertRegex(s, self.OPTIONAL, "%s: %s" % (rel, s))

    def test_the_old_orchestrator_and_advisor_wording_is_gone(self):
        for rel in self.PLACES:
            text = flat(read(rel))
            self.assertNotIn("where the orchestrator and the advisor talk", text, rel)
            self.assertNotIn("once the orchestrator and the advisor have an issue", text, rel)

    def test_the_role_definitions_say_optional(self):
        template = [l for l in read(TEMPLATE).splitlines() if l.startswith("- **Advisor**")]
        self.assertEqual(len(template), 1)
        self.assertIn("optional", template[0])
        row = [l for l in read("docs/playbook.md").splitlines() if l.startswith("| **Advisor**")]
        self.assertEqual(len(row), 1)
        self.assertIn("optional", row[0])

    def test_the_setup_and_template_mentions_say_optional(self):
        # In the files a new project is made from, every line naming the advisor says it is optional.
        for rel in (SETUP, TEMPLATE):
            for line in read(rel).splitlines():
                if "advisor" in line.lower():
                    self.assertRegex(line, self.OPTIONAL, "%s: %s" % (rel, line))

    def test_the_playbook_rules_name_the_advisor_only_if_there_is_one(self):
        # Review Fix 2.
        # The old wordings that made the advisor a given are gone; the new sentences aren't pinned (#188).
        text = flat(read("docs/playbook.md"))
        self.assertNotIn("Then the advisor sees it", text)
        self.assertNotIn("A question for the human or the advisor", text)

    def test_the_playbook_says_what_the_coordination_issue_is(self):
        # The line the hook reads, word for word; the sentence that defines the issue is prose (#188).
        text = flat(read("docs/playbook.md"))
        for line in ("`coordination: #N`", "`coordination: owner/name#N`"):
            self.assertIn(line, text)


class TheReadme(unittest.TestCase):
    def setUp(self):
        self.readme = read("README.md")

    # Since #254 the README has no step list and no second-reviewer line (Decision 6 a on PR #255): what
    # setup ends with is in the start-to-finish example and setup's own hand-off step, and the optional
    # second reader is on the project CLAUDE.md template's line about the coordination issue.

    def test_step_1_lists_the_coordination_issue(self):
        # #262: the rewritten example no longer lists what setup's last message links (a Decision on the PR).
        # What is left: setup's own hand-off step still links the issue, and the example doesn't contradict it.
        self.assertNotIn("- Setup's last message", read("docs/example.md"))
        self.assertIn("links the coordination issue", steps()["7"])
        # The README doesn't contradict it: its Setup row says what setup does, nothing it ends with.
        row = [l for l in self.readme.splitlines() if l.startswith("| **Setup** |")]
        self.assertEqual(len(row), 1, row)
        self.assertNotIn("ends with", row[0])

    def test_the_second_reviewer_line_reads_true(self):
        # It sends people to the issue on the `coordination:` line; setup now writes that line.
        lines = read(TEMPLATE).splitlines()
        line = [i for i, l in enumerate(lines) if "optional advisor" in l.lower()]
        self.assertEqual(len(line), 1, line)
        self.assertIn("coordination issue named here", lines[line[0]])
        self.assertRegex(lines[line[0] + 1], r"^- coordination:")
        self.assertIn("`- coordination: #<N>`", substeps("5")[0][STEP])
        # The README doesn't contradict it: it names no second reviewer.
        self.assertNotIn("second reviewer", self.readme.lower())


if __name__ == "__main__":
    unittest.main()
