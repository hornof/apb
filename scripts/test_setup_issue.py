"""Tests for #236: setup gets its own card, and the first build card becomes "Tests and hosting". Run from
the repo root:
python3 -m unittest discover -s scripts -t scripts -p test_setup_issue.py

In Luke's run of the example (#218, findings 2 and 3 on #198), the board's only card for the first 15
minutes was "PRD input", In progress, while the work was setup. And the first build card was called
"Setup" plus what it set up (CI, deploys and a check), so two things were called "setup". Now setup opens a
"Setup" card on the board, In progress while it runs, whose body lists setup's steps and checks each off;
the Setup PR closes it. The first build card is "Tests and hosting", and "setup" means only the project
setup.

The oracle for the Setup card's checklist is the setup skill's own numbered steps: the checklist must name
each one, no more and no fewer, so a step added to or cut from the skill fails here until the checklist
follows it.
"""
import os
import random
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETUP = "skills/setup/SKILL.md"
# Built from parts, so `grep -rn "<old title>" .` (the issue's done-when check) finds nothing, this file included.
OLD_TITLE = "Setup" + ": CI, deploys"
NEW_TITLE = "Tests and hosting"
# Every place a reader or the model reads a card's name.
SWEEP = ["README.md", "docs", "skills", "agents", "templates", "scripts", "hooks", "CLAUDE.md"]


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def flat(text):
    return re.sub(r"\s+", " ", text)


def step_ids(text):
    """The setup skill's step ids, in order: '0', '1', '1a', '1b', '2', ... The top-level numbered items."""
    return re.findall(r"^(\d+[a-z]?)\. ", text, re.M)


def step(text, sid):
    m = re.search(r"^%s\. (.*?)(?=^\d+[a-z]?\. |\Z)" % re.escape(sid), text, re.S | re.M)
    return m.group(1) if m else ""


def checklist(text):
    """The step ids the Setup card's checklist names: its `- [ ] <id>. ` lines."""
    return re.findall(r"^\s*- \[[ x]\] (\d+[a-z]?)\. ", text, re.M)


def sweep_files():
    for top in SWEEP:
        path = os.path.join(ROOT, top)
        if os.path.isfile(path):
            yield path
            continue
        for d, _, fs in os.walk(path):
            for f in fs:
                if f.endswith((".md", ".py", ".yml", ".json")):
                    yield os.path.join(d, f)


class SetupCard(unittest.TestCase):
    def setUp(self):
        self.text = read(SETUP)
        self.card = step(self.text, "3a")

    def test_the_setup_card_is_its_own_step(self):
        self.assertIn("**The Setup card.**", self.card)
        self.assertIn('"Setup"', self.card)

    def test_it_is_in_progress_from_the_start(self):
        card = flat(self.card)
        self.assertIn("In progress", card)
        self.assertIn("top of In progress", card)
        # Opened right after the board exists, before the first commit: as early as there is a board.
        self.assertIn("right after", card.lower())
        self.assertIn("before the initial commit", card)
        first = flat(step(self.text, "1"))
        self.assertLess(first.index("step 3a"), first.index("Push an initial commit"))

    def test_its_checklist_names_every_setup_step_once(self):
        ids = step_ids(self.text)
        listed = checklist(self.card)
        self.assertEqual(sorted(listed), sorted(ids))
        self.assertEqual(len(listed), len(set(listed)))

    def test_the_checklist_is_in_the_skills_order(self):
        self.assertEqual(checklist(self.card), step_ids(self.text))

    def test_each_step_is_checked_off_when_it_finishes(self):
        card = flat(self.card)
        self.assertIn("check it off", card)
        self.assertIn("gh issue edit", card)

    def test_the_setup_pr_closes_it(self):
        self.assertIn("Closes #", self.card)
        seven = flat(step(self.text, "7"))
        self.assertIn("Closes #<Setup card>", seven)
        self.assertIn("Done", flat(self.card))

    def test_it_goes_to_in_review_when_the_setup_pr_opens(self):
        # Review of PR #242, Fix 1: a card In progress with a PR ready for review is flagged by the
        # consistency check and the self-check, so step 7 moves it right after `gh pr create`.
        seven = flat(step(self.text, "7"))
        move = "python3 <apb plugin folder>/scripts/board-move.py pr-ready <PR>"
        self.assertIn(move, seven)
        self.assertLess(seven.index("gh pr create"), seven.index(move))
        self.assertRegex(flat(self.card), r"In review when the Setup PR opens[^.]*Done when it merges")

    def test_it_is_not_a_build_card(self):
        # The progress page counts build cards by the label; the Setup card is a stage card like PRD input.
        self.assertIn("no `build` label", flat(self.card))

    def test_the_prd_input_card_sits_below_it(self):
        one_b = flat(step(self.text, "1b"))
        self.assertIn("below the Setup card", one_b)
        self.assertNotIn("Move the card to the top of In progress", one_b)

    def test_the_board_lists_it_with_the_stage_issues(self):
        three = flat(step(self.text, "3"))
        self.assertIn("the Setup card (step 3a)", three)


class ChecklistOracle(unittest.TestCase):
    """The checklist test must fail on a checklist that drops, repeats or reorders a step."""

    def test_the_check_refuses_any_other_list(self):
        ids = step_ids(read(SETUP))
        self.assertGreaterEqual(len(ids), 10)
        rng = random.Random(236)
        for _ in range(200):
            other = ids[:]
            kind = rng.randrange(3)
            if kind == 0:
                other.pop(rng.randrange(len(other)))
            elif kind == 1:
                other.insert(rng.randrange(len(other)), rng.choice(other))
            else:
                rng.shuffle(other)
            body = "\n".join("- [ ] %s. step" % i for i in other)
            self.assertEqual(checklist(body) == ids, other == ids, other)


class Rename(unittest.TestCase):
    def test_no_file_has_the_old_title(self):
        hits = []
        for f in sweep_files():
            if os.path.basename(f) == os.path.basename(__file__):
                continue
            with open(f, encoding="utf-8") as fh:
                for i, line in enumerate(fh, 1):
                    if OLD_TITLE in line:
                        hits.append("%s:%d" % (os.path.relpath(f, ROOT), i))
        self.assertEqual(hits, [])

    def test_setup_means_only_the_project_setup(self):
        # The first build card is no longer "the setup card", and its check is no longer "the setup check".
        hits = []
        for f in sweep_files():
            if os.path.basename(f) == os.path.basename(__file__):
                continue
            with open(f, encoding="utf-8") as fh:
                for i, line in enumerate(fh, 1):
                    if re.search(r"setup card|setup check|setup's card", line):
                        hits.append("%s:%d" % (os.path.relpath(f, ROOT), i))
        self.assertEqual(hits, [])

    def test_the_cards_skill_makes_the_tests_and_hosting_card_first(self):
        text = read("skills/cards/SKILL.md")
        first = step(text, "1")
        self.assertIn('"%s"' % NEW_TITLE, first)
        self.assertIn("**The Tests and hosting card first.**", first)


class Example(unittest.TestCase):
    def setUp(self):
        self.text = read("docs/example.md")

    def section(self, pattern):
        m = re.search(r"^## [^\n]*%s.*?(?=^## )" % pattern, self.text, re.S | re.M)
        self.assertIsNotNone(m, pattern)
        return m.group(0)

    def test_step_1_describes_the_setup_card(self):
        # #262: the rewritten step names the card, says it lists setup's steps and checks them off, and ends
        # with the card in Done. It no longer walks the card through In progress and In review.
        one = flat(self.section("Step 1"))
        self.assertRegex(one, r'"Setup", which lists setup\'s steps and checks them off')
        self.assertRegex(one, r"Setup card[^.]*Done")
        self.assertIn('Opens a PR called "Setup"', one)

    def test_the_cards_and_build_steps_name_tests_and_hosting(self):
        cards = self.section("`/apb:cards`")
        self.assertIn('"%s"' % NEW_TITLE, cards)
        build = self.section("`/apb:build`")
        self.assertIn(NEW_TITLE, build.splitlines()[0])
        self.assertIn('"%s (Card #7)"' % NEW_TITLE, build)

    def test_the_table_and_the_picture_name_it(self):
        self.assertRegex(self.text, r"\| 5\. Tests and hosting \|")
        # #262: the mermaid picture is gone; the board picture's alt text names the card.
        alts = re.findall(r'<img src="img/example-board-[a-z]+\.svg"[^>]*alt="([^"]+)"', self.text)
        self.assertEqual(len(alts), 1, alts)
        self.assertIn("Tests and hosting", alts[0])


if __name__ == "__main__":
    unittest.main()
