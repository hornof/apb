"""Tests for #215: no work happens without a card. Run from the repo root:
python3 -m unittest discover -s scripts -t scripts -p test_setup_card_docs.py

In random-quote the board showed every card in Done for about 35 minutes while CI and hosting were set up,
because the tdd skill's setup steps (5 to 7) ran before the cards step and had no card. Now the cards skill
runs right after the TDD merges, and its first card is "Tests and hosting", which
holds what tdd steps 5 to 7 did. The tdd skill sets up nothing itself.

The oracle is the old tdd skill's setup work, named by the phrases that carried it: each must now be in the
cards skill's Tests and hosting card and nowhere in the tdd skill, and no doc may still send a reader to "tdd step 5".
"""
import importlib.util
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TITLE = "Tests and hosting"
# Luke's rule (Dec 2, PR #219): no non-trivial work without a card; the glue between cards needs none.
RULE = "No non-trivial work happens without a card"
NON_TRIVIAL = "anything important, or that takes more than a few minutes"
GLUE = ["merging", "moving cards", "hand-offs", "grooming", "the plugin update"]
TDD = "skills/tdd/SKILL.md"
CARDS = "skills/cards/SKILL.md"
# The phrases that carried tdd steps 5 to 7 (CI, hosting, admin settings, the README, the go-live check).
SETUP_WORK = ["templates/ci-template.yml", "gh label create full-tests", "env -u GH_TOKEN",
              "preview URLs", "\"Using it\"", "every step"]
# Every place a reader or the model is sent to a step by name.
SWEEP = ["README.md", "docs", "skills", "agents", "templates", "scripts", "hooks"]
STALE = re.compile(r"tdd step 5|tdd skill's step 5|tdd skill.{0,3} step 5|skills/tdd/SKILL\.md`? step 5"
                   r"|after the TDD \(tdd step|right after the TDD is approved \(tdd", re.I)


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def flat(text):
    return re.sub(r"\s+", " ", text)


def steps(text):
    """The top-level numbered steps of a skill, by number."""
    return {int(m.group(1)): m.group(2) for m in
            re.finditer(r"^(\d+)\. (.*?)(?=^\d+\. |^#|\Z)", text, re.S | re.M)}


def setup_card(text):
    """The cards skill's section or step that makes the Tests and hosting card."""
    for n, body in sorted(steps(text).items()):
        if TITLE in body:
            return n, body
    return None, ""


class TddSetsUpNothing(unittest.TestCase):
    def setUp(self):
        self.text = read(TDD)

    def test_no_setup_work_is_left_in_the_tdd_skill(self):
        for phrase in SETUP_WORK:
            self.assertNotIn(phrase, self.text, phrase)
        self.assertNotRegex(self.text, r"(?i)prove the setup works|connect the repo to the host")

    def test_the_tdd_skill_runs_the_cards_skill_right_after_the_merge(self):
        last = steps(self.text)[max(steps(self.text))]
        self.assertIn("/apb:cards", last)
        self.assertIn("right after", last.lower())
        self.assertIn(TITLE, last)
        self.assertIn("sets up nothing", flat(last))

    def test_the_pieces_leave_the_setup_to_the_cards_skill(self):
        # Step 3 splits the work; the Tests and hosting card is not one of the TDD's pieces, the cards skill adds it.
        self.assertIn("Tests and hosting card", flat(steps(self.text)[3]))


class CardsMakeTheSetupCardFirst(unittest.TestCase):
    def setUp(self):
        self.text = read(CARDS)
        self.n, self.card = setup_card(self.text)

    def test_the_setup_card_is_the_first_step(self):
        self.assertEqual(self.n, 1)

    def test_the_setup_card_holds_all_the_old_setup_work(self):
        for phrase in SETUP_WORK:
            self.assertIn(phrase, self.card, phrase)
        self.assertIn("setup step 5", self.card)

    def test_the_setup_card_comes_from_the_tdd_and_goes_on_top(self):
        card = flat(self.card)
        self.assertIn("from the TDD", card)
        self.assertIn("top of Todo", card)
        self.assertIn("Needs nothing", card)
        self.assertIn("Label it `build`", card)

    def test_the_setup_card_creates_the_build_label(self):
        # Review of #219, Fix 2: the Tests and hosting card is the first build issue, so its step creates the label.
        self.assertIn("gh label create build --force", self.card)
        rest = "".join(b for n, b in steps(self.text).items() if n != 1)
        self.assertNotIn("gh label create build", rest)

    def test_every_other_card_needs_the_setup_card(self):
        self.assertRegex(flat(self.text), r"Every other card needs the Tests and hosting card merged first")

    def test_the_description_says_it_runs_right_after_the_tdd(self):
        head = self.text.split("---")[1]
        self.assertIn("Turn an approved TDD's work pieces into board cards.", head)
        self.assertIn("right after", head)
        self.assertIn("Tests and hosting card", head)


class PlaybookStages(unittest.TestCase):
    def setUp(self):
        text = read("docs/playbook.md")
        self.stages = text.split("## The steps", 1)[1].split("## Who does what", 1)[0]
        self.setup = text.split("## One-time setup", 1)[1].split("## ", 1)[0]

    def test_the_cards_stage_starts_with_the_setup_card(self):
        step = re.search(r"^3\. (.*?)(?=^\d\. )", self.stages, re.S | re.M).group(1)
        step = flat(step)
        # The card's title and Luke's wording of the rule are kept word for word; where the step sits is
        # checked by the diagram test below, not by its sentences (#188).
        self.assertIn(TITLE, step)
        self.assertIn(RULE, step)
        self.assertIn("every stretch of non-trivial work", step)

    def test_the_diagram_still_puts_cards_before_build(self):
        line = [l for l in self.stages.splitlines() if l.startswith("Idea")][0]
        self.assertLess(line.index("TDD"), line.index("cards"))
        self.assertLess(line.index("cards"), line.index("Build"))

    def test_hosting_is_connected_by_the_setup_card(self):
        self.assertIn(TITLE, self.setup)
        self.assertNotIn("connected right after it's approved", self.setup)


class NonTrivialWork(unittest.TestCase):
    """Luke's wording (Dec 2, PR #219): the rule is about non-trivial work, and names the glue that needs no card."""

    def test_the_playbook_and_the_cards_skill_say_it(self):
        for rel in ("docs/playbook.md", CARDS):
            text = flat(read(rel))
            m = re.search(re.escape(RULE) + r"[^\n]*?the plugin update\.", text)
            self.assertIsNotNone(m, rel)
            sentence = m.group(0)
            self.assertIn(NON_TRIVIAL, sentence, rel)
            self.assertIn("glue between cards needs no card", sentence, rel)
            for glue in GLUE:
                self.assertIn(glue, sentence, "%s: %s" % (rel, glue))

    def test_nothing_says_the_old_strict_rule(self):
        for rel in ("docs/playbook.md", CARDS, TDD, "docs/reviewer-notes.md"):
            text = flat(read(rel))
            self.assertNotIn("No work happens without a card", text, rel)
            self.assertNotIn("every stretch of work", text, rel)

    def test_the_reviewer_notes_hold_the_rule(self):
        notes = flat(read("docs/reviewer-notes.md"))
        line = [l for l in read("docs/reviewer-notes.md").splitlines() if "non-trivial" in l]
        self.assertEqual(len(line), 1)
        self.assertIn("PR #219", line[0])
        for glue in GLUE:
            self.assertIn(glue, line[0], glue)
        self.assertIn("## Settled, don't raise again", notes)


class Builder(unittest.TestCase):
    def test_a_card_with_nothing_to_test_first(self):
        # Review of #219, Note 4: the Tests and hosting card has no tests to write first; its proof is CI and the deploy.
        text = flat(read("agents/builder.md"))
        m = re.search(r"On a card with nothing to test first[^\n]*?PR description\.", text)
        self.assertIsNotNone(m)
        for part in ("Tests and hosting card", "CI running on its own PR", "going live"):
            self.assertIn(part, m.group(0), part)


class CollaboratorGuide(unittest.TestCase):
    """Review of #219, Fix 1: the guide's TDD step ends at gate 2, and its build step names the Tests and hosting card."""

    def item(self, n):
        text = read("docs/collaborator-guide.md")
        return flat(re.search(r"^%d\. (.*?)(?=^\d+\. |\Z)" % n, text, re.S | re.M).group(1))

    # #262: the rewritten guide is checked by its shape: step 5 is the TDD and ends at the second approval,
    # step 6 is the build and its first card is the tests and hosting.
    def test_the_tdd_step_sets_up_nothing(self):
        step = self.item(5)
        self.assertRegex(step, r"^\*\*[^*]*TDD\.\*\*")
        self.assertRegex(step.rstrip(), r"second approval\.$")
        for gone in ("sets up", "proves the setup", "small PR", "hosting"):
            self.assertNotIn(gone, step, gone)

    def test_the_build_step_starts_with_the_setup_card(self):
        step = self.item(6)
        self.assertIn("**Build.**", step)
        first = next(s for s in step.split(". ") if "first card" in s.lower())
        for words in ("hosting", "tests"):
            self.assertIn(words, first, first)


class ClaudeRunsTheCardsStep(unittest.TestCase):
    """Decision 7 on PR #219, answered "a" by Luke: Claude runs /apb:cards on its own right after the TDD
    merges; the human doesn't type it."""

    def test_the_readme_says_claude_runs_it(self):
        # Since #254 the README has no step list (Decision 6 a on PR #255). The example's step 4, where the
        # README sends newcomers, says it, and so does the cards skill itself.
        # #262: the rewritten step says it by its first line, "You type nothing", under a heading that names
        # the command.
        m = re.search(r"^## Step 4: Cards, `/apb:cards`\n(.*?)(?=^## |\Z)", read("docs/example.md"), re.S | re.M)
        self.assertIsNotNone(m)
        first = m.group(1).strip().split("\n\n")[0]
        self.assertTrue(first.startswith("You type nothing."), first)
        self.assertIn("Right after the TDD merges", first)
        skill = flat(read(CARDS))
        self.assertIn("Claude runs this skill on its own right after the TDD merges", skill)
        self.assertIn("the human doesn't type `/apb:cards`", skill)
        # The README doesn't contradict it: it never tells the human to type `/apb:cards`.
        self.assertNotIn("/apb:cards", read("README.md"))

    def test_the_example_says_claude_runs_it(self):
        text = read("docs/example.md")
        step = re.search(r"^## [^\n]*`/apb:cards`.*?(?=^## )", text, re.S | re.M).group(0)
        self.assertNotIn("type `/apb:cards`", step)
        self.assertNotIn("skip typing", step)
        # #262: the step table at the top says the reader types nothing at the cards step.
        row = next(l for l in text.splitlines() if l.startswith("| 4. Cards |"))
        self.assertEqual(row.split("|")[2].strip(), "nothing", row)
        first = step.split("\n\n")[1]
        self.assertNotIn("[unconfirmed]", first)
        self.assertTrue(first.startswith("You type nothing."), first)

    def test_the_skills_and_guide_agree(self):
        # The skills are what Claude runs, so they're checked; the playbook's sentence is prose (#188).
        tdd = steps(read(TDD))
        self.assertIn("on your own", tdd[max(tdd)])
        self.assertIn("don't wait for the human to type it", tdd[max(tdd)])
        self.assertIn("Claude runs this skill on its own", flat(read(CARDS)))
        # #262: the guide's build step says Claude puts the cards on the board right after the TDD merges.
        guide = flat(read("docs/collaborator-guide.md"))
        self.assertRegex(guide, r"Right after the TDD merges, Claude puts the work on the project's [^.]*board")
        self.assertNotIn("type `/apb:cards`", guide)


class ReviewNotes3And6(unittest.TestCase):
    """Notes 3 and 6 of the review of PR #219."""

    def test_late_approval_updates_go_on_the_setup_card(self):
        # Note 3: when the human merges the TDD first, its approval updates are not a PR with no card.
        tdd = flat(read(TDD))
        self.assertNotIn("in a follow-up PR", tdd)
        self.assertIn("make these updates in the Tests and hosting card's PR", tdd)
        card = flat(setup_card(read(CARDS))[1])
        for part in ("merged the TDD before", "approved marker", "`docs/HISTORY.md`"):
            self.assertIn(part, card, part)
        self.assertNotIn("MAP.md", card)  # #217: the project map went

    def test_a_project_set_up_before_the_setup_card_counts_as_past_it(self):
        # Note 6: random-quote ran the old tdd setup steps; its next update must not redo CI and hosting.
        step = flat(steps(read("skills/update/SKILL.md"))[4])
        m = re.search(r"A project that ran the tdd skill's old setup steps[^.]*\.[^.]*\.", step)
        self.assertIsNotNone(m)
        for part in ("no Tests and hosting card", "counts as past its Tests and hosting card", "don't redo its CI and hosting"):
            self.assertIn(part, m.group(0), part)


class NoDocPointsAtTheOldStep(unittest.TestCase):
    def test_no_file_sends_a_reader_to_tdd_step_5(self):
        hits = []
        for top in SWEEP:
            path = os.path.join(ROOT, top)
            files = [path] if os.path.isfile(path) else [
                os.path.join(d, f) for d, _, fs in os.walk(path) for f in fs]
            for f in files:
                if os.path.basename(f) == "test_setup_card_docs.py" or not f.endswith((".md", ".py", ".yml")):
                    continue
                with open(f, encoding="utf-8") as fh:
                    for i, line in enumerate(fh, 1):
                        if STALE.search(line):
                            hits.append("%s:%d" % (os.path.relpath(f, ROOT), i))
        self.assertEqual(hits, [])

    def test_setup_skill_points_at_the_setup_card(self):
        text = flat(read("skills/setup/SKILL.md"))
        self.assertIn("the Tests and hosting card", text)


class UpdateReadsTheCardsSkill(unittest.TestCase):
    """The setup work a project went through now lives in the cards skill, so the update reads that one."""

    def setUp(self):
        spec = importlib.util.spec_from_file_location("apb_update", os.path.join(ROOT, "scripts", "apb-update.py"))
        self.update = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.update)

    def test_the_cards_skill_is_a_project_file_and_the_tdd_skill_is_not(self):
        self.assertTrue(self.update.PROJECT_FILE.fullmatch(CARDS))
        self.assertFalse(self.update.PROJECT_FILE.fullmatch(TDD))

    def test_the_docs_name_the_cards_skill(self):
        # The pieces table moved from the README to docs/reference.md (#254); the README still names no TDD.
        for rel in ("scripts/apb-update.py", "skills/update/SKILL.md"):
            text = read(rel)
            self.assertIn(CARDS, text, rel)
            self.assertNotIn(TDD, text, rel)
        # #262: the rewritten reference names the skill by its folder and no longer lists the files the update
        # reads (a Decision on the PR).
        reference = read("docs/reference.md")
        self.assertIn("`%s`" % os.path.dirname(CARDS), reference)
        self.assertNotIn(TDD, reference)
        self.assertNotIn(TDD, read("README.md"), "README.md")


class Example(unittest.TestCase):
    def setUp(self):
        self.text = read("docs/example.md")

    def section(self, pattern):
        m = re.search(r"^## [^\n]*%s.*?(?=^## )" % pattern, self.text, re.S | re.M)
        self.assertIsNotNone(m, pattern)
        return m.group(0)

    def test_the_cards_step_puts_the_setup_card_on_top(self):
        # #262: the step lists the cards in build order, the Tests and hosting card first.
        cards = self.section("`/apb:cards`")
        self.assertIn(TITLE, cards)
        self.assertIn("in build order", cards)
        items = [l for l in cards.splitlines() if re.match(r"\d\. ", l)]
        self.assertTrue(items[0].startswith("1. \"%s\"" % TITLE), items)

    def test_ci_and_hosting_are_built_as_the_setup_card(self):
        setup = self.section("Tests and hosting[^\n]*`/apb:build`")
        # #198 round 2: one /apb:build builds the cards one after another, so the reader no longer
        # tells it to stop after the top card.
        # #262: the step names the CI by its tool, GitHub Actions; at prototype level the `full-tests` label
        # starts nothing, so the rewritten page doesn't name it.
        for word in (TITLE, "GitHub Actions", "GitHub Pages", "one after another"):
            self.assertIn(word, setup, word)

    def test_the_tdd_step_sets_up_nothing(self):
        tdd = self.section("`/apb:tdd`")
        self.assertNotIn("full-tests", tdd)
        self.assertNotIn("Settings → Pages", tdd)

    def test_the_setup_card_comes_before_the_first_feature_card(self):
        heads = [l for l in self.text.splitlines() if l.startswith("## ")]
        # #198 round 2: the reader types /apb:build once, on the Tests and hosting card; card 1 and card 2 follow.
        builds = [i for i, h in enumerate(heads) if "`/apb:build`" in h]
        self.assertEqual(len(builds), 1)
        self.assertIn("Tests and hosting", heads[builds[0]])
        cards = [i for i, h in enumerate(heads) if re.search(r"\bCard [12]\b", h)]
        self.assertEqual(len(cards), 2)
        self.assertTrue(all(i > builds[0] for i in cards))


if __name__ == "__main__":
    unittest.main()
