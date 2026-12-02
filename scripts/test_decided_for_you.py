"""Tests for #216: the human is asked only when the answer matters; everything else is listed as
"Decided for you". Run from the repo root:
python3 -m unittest discover -s scripts -t scripts -p test_decided_for_you.py

In the random-quote run all five reviewer Decisions were resolved with the recommended answer, and none
got a reply. A Decision was "a matter of taste or a trade-off", with no test of whether the answer
mattered; the PRD's open questions and Notes that end in "no action" had the same gap. #216 puts one test
everywhere the human could be asked: ask only when a different answer would change what gets built and
would be costly to change later. Everything else the reviewer or the orchestrator decides, and lists in one
"Decided for you" block the human can overturn at any time. A Note whose answer would be "no action"
isn't posted. Merged in from #209: the TDD step ends the way the PRD step does (#190), with a short
know-and-decide summary, not "read PR #N and say yes".

The oracle for the wording is the playbook rule: every other file states the test in the same words, so
the files can't drift apart.
"""
import importlib.util
import os
import random
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAYBOOK = "docs/playbook.md"
REVIEWER = "agents/reviewer.md"
PRD_SKILL = "skills/prd/SKILL.md"
TDD_SKILL = "skills/tdd/SKILL.md"
REVIEW_SKILL = "skills/review/SKILL.md"
PRD_TEMPLATE = "templates/PRD-template.md"
RULE = "Ask the human only when the answer matters."
TEST = "a different answer would change what gets built and would be costly to change later"
BLOCK = "Decided for you"
OLD_DECISION = "a matter of taste or a trade-off, and nothing else"
OLD_GATE_2 = "read PR #N and say yes"


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def flat(text):
    return " ".join(text.replace("*", "").split())


def section(text, name):
    m = re.search(r"^## %s\n(.*?)(?=^## |\Z)" % re.escape(name), text, re.S | re.M)
    return m.group(1) if m else ""


def bullet(text, start):
    """The bullet whose text starts with `start`, with its sub-bullets, flattened."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        stripped = line.lstrip()
        if stripped.startswith("- ") and flat(stripped[2:]).startswith(start):
            indent = len(line) - len(stripped)
            out = [stripped[2:]]
            for nxt in lines[i + 1:]:
                s = nxt.lstrip()
                if s and (len(nxt) - len(s)) <= indent:
                    break
                out.append(s)
            return flat("\n".join(out))
    return ""


def steps(rel):
    """The numbered steps of a skill, each with its sub-bullets, as {number: flat text}."""
    parts = re.split(r"^(\d+)\. ", read(rel), flags=re.M)
    return {int(parts[i]): flat(parts[i + 1]) for i in range(1, len(parts), 2)}


def step_with(rel, words):
    found = [(n, body) for n, body in steps(rel).items() if words in body]
    assert len(found) == 1, (rel, words, [n for n, _ in found])
    return found[0]


def quoted_hand_offs(text):
    return re.findall(r'"(1 thing for you to do right now:[^"]*)"', text)


class TheRule(unittest.TestCase):
    """The playbook holds the rule once; it is the oracle for every other file."""

    @classmethod
    def setUpClass(cls):
        cls.reviews = section(read(PLAYBOOK), "How the human reviews")
        cls.rule = bullet(cls.reviews, RULE)

    def test_the_rule_is_in_how_the_human_reviews(self):
        self.assertTrue(self.rule, "no bullet starts with %r" % RULE)

    def test_the_rule_states_the_test_with_both_halves(self):
        self.assertIn(TEST, self.rule)

    def test_the_rule_names_everywhere_it_applies(self):
        for words in ("reviewer's Decisions", "PRD's open questions", "TDD", "orchestrator"):
            self.assertIn(words, self.rule, words)

    def test_the_rest_is_decided_and_listed_in_one_block_the_human_can_overturn(self):
        for words in ('"%s"' % BLOCK, "one", "overturn", "at any time", "by its number"):
            self.assertIn(words, self.rule, words)

    def test_no_action_notes_are_not_posted(self):
        self.assertIn('A Note whose answer would be "no action" isn\'t posted', self.rule)


class SameWordsEverywhere(unittest.TestCase):
    """Each file that asks the human something states the test in the playbook's words."""

    FILES = (PLAYBOOK, REVIEWER, PRD_SKILL, TDD_SKILL, PRD_TEMPLATE)

    def test_every_file_states_the_test_word_for_word(self):
        for rel in self.FILES:
            self.assertIn(TEST, flat(read(rel)), rel)

    def test_every_file_names_the_block(self):
        for rel in self.FILES + (REVIEW_SKILL,):
            self.assertIn(BLOCK, flat(read(rel)), rel)

    def test_the_old_definition_is_gone(self):
        for rel in (PLAYBOOK, REVIEWER, REVIEW_SKILL):
            self.assertNotIn(OLD_DECISION, flat(read(rel)), rel)


class Reviewer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = read(REVIEWER)
        cls.text = flat(cls.raw)

    def test_a_decision_carries_the_test(self):
        decision = bullet(self.raw, "Decision:")
        self.assertIn(TEST, decision)
        self.assertIn("Both must hold", decision)

    def test_the_decision_shape_says_what_would_be_built_differently(self):
        decision = bullet(self.raw, "Decision:")
        self.assertIn("what would be built differently", decision)
        self.assertIn("why it would be costly to change later", decision)

    def test_decided_for_you_is_a_bucket_of_its_own(self):
        item = bullet(self.raw, "%s:" % BLOCK)
        for words in ("fails the ask test", "You pick the answer", "applies it straight away, like a Fix",
                      "overturn", "at any time", "by its number"):
            self.assertIn(words, item, words)

    def test_a_low_stakes_review_posts_no_decision_threads(self):
        self.assertIn("A review whose items are all low-stakes posts no Decision threads", self.text)

    def test_no_action_notes_are_not_posted(self):
        note = bullet(self.raw, "Note:")
        self.assertIn('A Note whose answer would be "no action" isn\'t posted', note)

    def test_the_review_says_four_buckets(self):
        self.assertIn("One round, four buckets.", self.text)
        self.assertNotIn("three buckets", self.text)

    def test_the_post_has_a_decided_for_you_part_with_no_threads(self):
        part = bullet(self.raw, "%s items" % BLOCK)
        self.assertIn("no threads", part)
        self.assertIn("commit", part)

    def test_the_index_counts_decided_for_you(self):
        index = bullet(self.raw, "The index")
        self.assertIn("decided for you", index.lower())


class PlaybookBuckets(unittest.TestCase):
    def test_the_steps_list_four_buckets_and_decided_for_you(self):
        text = flat(read(PLAYBOOK))
        self.assertIn("one of four buckets", text)
        self.assertIn("%s: " % BLOCK, text)

    def test_the_merge_hand_off_accepts_decided_for_you(self):
        reviews = section(read(PLAYBOOK), "How the human reviews")
        self.assertIn("The merge accepts the Fix items and the %s items" % BLOCK, flat(reviews))
        self.assertIn("The merge accepts the Fix items and the %s items" % BLOCK, flat(read(REVIEW_SKILL)))


class Prd(unittest.TestCase):
    def test_a_gap_in_the_input_is_asked_only_when_it_passes_the_test(self):
        _, body = step_with(PRD_SKILL, "Fill in every section of the template.")
        self.assertIn(TEST, body)
        self.assertIn("section 13 (Open questions)", body)
        self.assertIn("section 12 (Decisions so far)", body)
        self.assertIn(BLOCK, body)

    def test_the_summary_carries_the_block(self):
        _, body = step_with(PRD_SKILL, "What you need to know")
        before = body[:body.index("Only the open questions")]
        self.assertIn('"%s"' % BLOCK, before)
        self.assertIn("overturn", before)

    def test_the_template_keeps_open_questions_to_the_test(self):
        open_q = section(read(PRD_TEMPLATE), "13. Open questions")
        self.assertIn(TEST, flat(open_q))
        decided = section(read(PRD_TEMPLATE), "12. Decisions so far")
        self.assertIn(BLOCK, flat(decided))


class Tdd(unittest.TestCase):
    """Gate 2 ends with a know-and-decide summary, as gate 1 does (#209)."""

    def review_step(self):
        return step_with(TDD_SKILL, "run `/apb:review`")

    def test_the_tdd_hand_off_is_a_know_and_decide_summary(self):
        _, body = self.review_step()
        for words in ("short summary", "What you need to know", "What you need to decide", "a few lines",
                      'never "go read', "as prd step 7 does"):
            self.assertIn(words, body, words)

    def test_the_summary_links_decisions_and_lists_the_rest(self):
        _, body = self.review_step()
        for words in ("linked to its thread", '"%s"' % BLOCK, TEST, "one at a time"):
            self.assertIn(words, body, words)

    def test_gate_2_hand_off_asks_for_a_yes_not_a_reading(self):
        _, body = self.review_step()
        lines = quoted_hand_offs(body)
        self.assertEqual(lines, ["1 thing for you to do right now: say yes to PR #N, or what to change."])
        self.assertNotIn(OLD_GATE_2, flat(read(TDD_SKILL)))

    def test_the_playbook_gate_rule_covers_both_gates(self):
        text = flat(read(PLAYBOOK))
        start = text.index("At gates 1 and 2 (PRD and TDD), get the yes before the merge.")
        rule = text[start:text.index(" ## ", start)]
        n, _ = self.review_step()
        self.assertIn("(tdd step %d)" % n, rule)
        self.assertIn(BLOCK, rule)
        self.assertNotIn(OLD_GATE_2, rule)

    def test_no_file_keeps_the_old_gate_2_hand_off(self):
        for rel in (PLAYBOOK, TDD_SKILL, "docs/example.md", "docs/collaborator-guide.md"):
            self.assertNotIn(OLD_GATE_2, flat(read(rel)), rel)


# ------------------------------------------------ the end-of-turn check reads the new section

def load_consistency_check():
    spec = importlib.util.spec_from_file_location("consistency_check",
                                                  os.path.join(ROOT, "scripts", "consistency-check.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cc = load_consistency_check()
HEADINGS = {
    "fix": ["## Fix", "**Fix items**", "Fix:", "### Fix (2)"],
    "notes": ["## Notes", "**Notes**", "Notes:", "Note (1)"],
    # Review fix 1 on #222: "Decided for you items" is the name the reviewer file and the playbook use.
    "decided": ["## Decided for you", "**Decided for you**", "Decided for you:", "Decided for you (3)",
                "### Decided for you", "## Decided for you items", "**Decided for you items**",
                "Decided for you items:", "Decided for you items (2)"],
    "decisions": ["## Decisions", "**Decisions**", "Decisions:"],
}


def review_post(order, rng):
    """A made-up review post with the given sections in order, numbered straight through, and the oracle:
    {kind: [item numbers]}."""
    lines, want, k = ["Index: some items.", ""], {}, 0
    for kind in order:
        lines.append(rng.choice(HEADINGS[kind]))
        for _ in range(rng.randint(1, 3)):
            k += 1
            want.setdefault(kind, []).append(k)
            lines.append("%d. item %d text." % (k, k))
            if rng.random() < 0.3:
                lines.append("   more about item %d." % k)
        lines.append("")
    lines.append("— Claude (reviewer)")
    return "\n".join(lines), want


class ConsistencyCheckSections(unittest.TestCase):
    """consistency-check.py reads the reviewer's post: a Decided-for-you item is never a Note, and it holds
    the merge until it has a commit, as a Fix item does."""

    def test_random_posts_split_into_the_right_sections(self):
        rng = random.Random(216)
        kinds = ["fix", "notes", "decided"]
        for _ in range(300):
            order = rng.sample(kinds, rng.randint(1, 3))
            if rng.random() < 0.3:
                order.append("decisions")
            body, want = review_post(order, rng)
            notes, _ = cc.note_items(body)
            self.assertEqual(sorted(notes), want.get("notes", []), body)
            applied = cc.fix_items(body)
            self.assertEqual(sorted(applied), sorted(want.get("fix", []) + want.get("decided", [])), body)

    def test_a_decided_item_after_the_notes_is_not_a_note(self):
        body = "## Notes\n2. Slow.\nDecided for you:\n3. Blue button.\n"
        notes, _ = cc.note_items(body)
        self.assertEqual(sorted(notes), [2])

    def test_a_note_after_a_decided_section_is_still_a_note(self):
        body = "Decided for you:\n3. Blue button.\nNotes:\n4. Slow.\n"
        notes, _ = cc.note_items(body)
        self.assertEqual(sorted(notes), [4])
        self.assertEqual(sorted(cc.fix_items(body)), [3])

    def test_the_decided_label_needs_the_whole_words(self):
        # "Decided" alone, or a sentence that starts with the words, opens no section.
        for line in ("Decided:", "Decided for you all, here is why.", "Decision 3 is yours."):
            body = "## Notes\n2. Slow.\n%s\n3. Still a note.\n" % line
            notes, _ = cc.note_items(body)
            self.assertEqual(sorted(notes), [2, 3], line)
            self.assertEqual(cc.fix_items(body), {}, line)


class ReviewFixes(unittest.TestCase):
    """The docs side of the review of PR #222: fixes 3 and 4, and notes 5 to 7."""

    def test_the_no_repeat_exception_covers_both_gates(self):
        text = flat(read(PLAYBOOK))
        start = text.index("Don't repeat the review items in chat.")
        rule = text[start:text.index(" - ", start)]
        for words in ("Decided for you items", "(prd step 7)", "At gate 2", "(tdd step 4)",
                      "under their review numbers"):
            self.assertIn(words, rule, words)

    def test_a_moved_decision_lands_in_the_post_and_the_index(self):
        _, body = step_with(REVIEW_SKILL, "Check before the hand-off.")
        for words in ("delete its thread", "add the item under its own number to the Decided for you post",
                      "correct the counts in the index", "before the human sees the PR"):
            self.assertIn(words, body, words)

    def test_an_item_that_keeps_the_pr_is_marked_and_the_check_accepts_the_mark(self):
        item = bullet(read(REVIEWER), "%s:" % BLOCK)
        self.assertIn('"kept as it is"', item)
        self.assertIn("kept as it is", flat(read(REVIEW_SKILL)))
        self.assertTrue(cc.WHY_NOT.search("Grey button: kept as it is."))
        self.assertFalse(cc.WHY_NOT.search("Grey button: it is kept."))

    def test_the_gate_blocks_keep_the_review_numbers(self):
        for rel in (PRD_SKILL, TDD_SKILL):
            self.assertIn("keep their review numbers", flat(read(rel)), rel)

    def test_the_tdd_template_records_gate_2_choices(self):
        section_text = section(read("templates/TDD-template.md"), BLOCK)
        self.assertIn("overturn", section_text)
        self.assertIn("ask test", section_text)
        self.assertIn('"%s" section' % BLOCK, flat(read(TDD_SKILL)))


class DecidedItemsHoldTheMerge(unittest.TestCase):
    """Review fix 2 on #222: through the whole check, a Decided-for-you item with no commit holds the merge,
    as a Fix item does, and one with a commit on the PR, or marked "kept as it is" (note 5), passes."""

    def setUp(self):
        import test_consistency_check as t
        self.t = t

    def found(self, item, heading="## Decided for you items"):
        t = self.t
        review = ("Index: 1 Fix, 1 decided for you.\n\n## Fix\n1. Rename the flag. abc1234\n\n%s\n2. %s\n\n"
                  "— Claude (reviewer)" % (heading, item))
        p = t.pr(120, assignees=[t.HUMAN], comments=[t.comment(review)], commits=[t.OID])
        return cc.check(t.snap(prs=[p]), {"prs": [120], "merge": [120], "issues": [], "decisions": []})

    def test_an_item_with_no_commit_is_flagged_by_its_kind(self):
        for heading in HEADINGS["decided"]:
            found = self.found("Blue button: it matches the logo.", heading)
            self.assertEqual(self.t.cases(found), ["merge-with-open-request"], heading)
            self.assertIn("Decided for you item 2", found[0]["problem"], heading)

    def test_an_item_with_a_commit_on_the_pr_passes(self):
        self.assertEqual(self.found("Blue button: it matches the logo. Applied in abc1234."), [])

    def test_an_item_that_keeps_the_pr_as_it_is_passes(self):
        for item in ("Keep the grey button: kept as it is.", "Keep the label. Kept as is."):
            self.assertEqual(self.found(item), [], item)

    def test_a_commit_not_on_the_pr_is_still_flagged(self):
        self.assertEqual(self.t.cases(self.found("Blue button. Applied in 1234567.")), ["merge-with-open-request"])


if __name__ == "__main__":
    unittest.main()
