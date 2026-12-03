"""Tests for how the PRD step hands its result to the human (#190). Run from the repo root:
python3 -m unittest discover -s scripts -t scripts -p test_prd_summary.py

The human needs a few answers and a few decisions from the PRD stage, not a stack of research docs to
read. The prd skill ends with a short summary: what the human needs to know, and what they need to
decide. Research docs are still made and kept, as reference for Claude. The decisions are asked one at
a time, the way the playbook's "Several items?" rule asks them.
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRD_SKILL = "skills/prd/SKILL.md"
TDD_SKILL = "skills/tdd/SKILL.md"
PLAYBOOK = "docs/playbook.md"
GUIDE = "docs/collaborator-guide.md"
ONE_AT_A_TIME = "Several items? Overview first, then one at a time."


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def flat(text):
    return " ".join(text.replace("*", "").split())


def prd_steps():
    """The numbered steps of the prd skill, each with its sub-bullets, as [(number, flat text)]."""
    parts = re.split(r"^(\d+)\. ", read(PRD_SKILL), flags=re.M)
    return [(int(parts[i]), flat(parts[i + 1])) for i in range(1, len(parts), 2)]


def step_with(words):
    found = [(n, body) for n, body in prd_steps() if words in body]
    assert len(found) == 1, (words, [n for n, _ in found])
    return found[0]


def quoted_hand_offs(text):
    """Every quoted hand-off line ("1 thing for you to do right now: ...") in `text`."""
    return re.findall(r'"(1 thing for you to do right now:[^"]*)"', text)


def asks_to_read(line):
    """True when a hand-off line sends the human off to read something."""
    return re.search(r"\b(go )?read\b", line, re.I) is not None


class Summary(unittest.TestCase):
    def summary_step(self):
        return step_with("What you need to know")

    def test_the_summary_says_what_to_know_and_what_to_decide_in_a_few_lines(self):
        _, body = self.summary_step()
        for words in ("short summary", "What you need to know", "What you need to decide", "a few lines"):
            self.assertIn(words, body, words)

    def test_the_summary_comes_after_the_review_and_before_the_yes(self):
        n, _ = self.summary_step()
        review, _ = step_with("Run `/apb:review`")
        yes, _ = step_with("Get the human's yes before the merge")
        self.assertLessEqual(review, n)
        self.assertLess(n, yes)

    def test_the_summary_never_sends_the_human_to_read_the_docs(self):
        _, body = self.summary_step()
        self.assertIn('Never "go read these docs"', body)

    def test_each_decision_carries_a_recommended_answer(self):
        _, body = self.summary_step()
        self.assertIn("recommended answer", body)

    def test_each_decision_links_where_it_lives(self):
        # A decision lives on the PR or the card; the hand-off links it.
        _, body = self.summary_step()
        self.assertIn("Each decision line links where it lives", body)
        self.assertIn("Decision thread", body)
        self.assertIn("section 13 (Open questions)", body)

    def test_each_open_question_gets_context_and_its_link_not_files(self):
        # The playbook rule it follows gives "the exact files to look at"; step 7 overrides that.
        _, body = self.summary_step()
        self.assertIn("one line of context and the link to its line, instead of files to look at", body)

    def test_reviewer_decisions_are_linked_not_asked_in_chat(self):
        # Decision 9 = b: the reviewer's Decisions stay as conversations on the PRD PR.
        _, body = self.summary_step()
        for words in ("The reviewer's Decisions stay as conversations on the PRD PR",
                      "with its thread link and recommendation", "doesn't ask it in chat",
                      '"Resolve conversation"'):
            self.assertIn(words, body, words)

    def test_only_the_open_questions_are_asked_in_chat_one_at_a_time(self):
        _, body = self.summary_step()
        asked = body[body.index("Only the open questions"):]
        self.assertIn("section 13 (Open questions)", asked)
        self.assertIn("are asked in chat: one at a time", asked)
        self.assertNotIn("Decision", asked)

    def test_the_prd_links_the_research_not_the_pr(self):
        _, body = self.summary_step()
        self.assertIn("The PRD links the research docs and findings files", body)
        self.assertNotIn("linked from the PR ", body)

    def test_the_gate_1_hand_off_asks_for_a_yes_not_a_reading(self):
        _, body = step_with("Get the human's yes before the merge")
        lines = quoted_hand_offs(body)
        self.assertEqual(len(lines), 1, lines)
        self.assertFalse(asks_to_read(lines[0]), lines[0])
        self.assertIn("say yes", lines[0])
        self.assertIn("PR #N", lines[0])

    def test_no_hand_off_in_the_skill_asks_the_human_to_read(self):
        for line in quoted_hand_offs(read(PRD_SKILL)):
            self.assertFalse(asks_to_read(line), line)

    def test_the_reading_filter_works_both_ways(self):
        # Caught: lines that send the human off to read. Passed: lines that only ask for a yes.
        for line in ("1 thing for you to do right now: read PR #N and say yes.",
                     "1 thing for you to do right now: go read docs/spikes/ and decide.",
                     "1 thing for you to do right now: Read the PRD."):
            self.assertTrue(asks_to_read(line), line)
        for line in ("1 thing for you to do right now: say yes to PR #N, or what to change.",
                     "1 thing for you to do right now: answer decision 1 above (ready when you are)."):
            self.assertFalse(asks_to_read(line), line)


class ResearchDocs(unittest.TestCase):
    def test_research_docs_are_still_made_and_kept_as_reference_for_claude(self):
        _, body = step_with("Keep the PRD short")
        self.assertIn("research", body)
        self.assertIn("as reference for Claude", body)

    def test_research_docs_are_not_the_human_s_reading(self):
        _, body = step_with("Keep the PRD short")
        self.assertIn("not reading for the human", body)


class OneAtATime(unittest.TestCase):
    def test_decisions_are_asked_one_at_a_time_like_the_tdd_stage(self):
        _, body = step_with("What you need to know")
        self.assertIn("one at a time", body)
        self.assertIn("as in the TDD stage", body)
        self.assertIn('"%s"' % ONE_AT_A_TIME, body)

    def test_the_rule_it_names_exists_in_the_playbook(self):
        self.assertIn("**%s**" % ONE_AT_A_TIME, read(PLAYBOOK))


class RestatedEndings(unittest.TestCase):
    """Every doc that restates the PRD step's ending agrees with the skill."""

    def gate_rule(self):
        text = flat(read(PLAYBOOK))
        start = text.index("At gates 1 and 2 (PRD and TDD), get the yes before the merge.")
        return text[start:text.index(" ## ", start)]

    def test_playbook_gate_1_hand_off_is_the_skill_s(self):
        _, body = step_with("Get the human's yes before the merge")
        skill_line = quoted_hand_offs(body)[0]
        rule = self.gate_rule()
        self.assertIn('"%s"' % skill_line, rule)
        gate_1 = rule[rule.index("At gate 1"):]
        self.assertFalse(asks_to_read(quoted_hand_offs(gate_1)[0]), gate_1)

    def test_playbook_gate_rule_names_the_summary(self):
        # The summary's two headings are what the human reads, so they're kept word for word; the rest of
        # the rule is prose and can be reworded (#188).
        rule = self.gate_rule()
        for words in ("What you need to know", "What you need to decide", "prd step"):
            self.assertIn(words, rule, words)

    def test_every_prd_step_the_playbook_names_is_the_summary_step(self):
        # A fact, not wording: each "(prd step N)" in the playbook points at the step that ends with the
        # summary. It replaces the sentence-by-sentence check of the no-repeat rule (#188).
        n, _ = step_with("What you need to know")
        named = re.findall(r"\(prd step (\d+)\)", flat(read(PLAYBOOK)))
        self.assertTrue(named)
        self.assertEqual(set(named), {str(n)})

    def test_collaborator_guide_sends_decisions_to_the_pr(self):
        # #262: the rewritten guide links the reviewer's questions from chat; the human answers each on the PR.
        step = self.guide_step(4, "Review the PRD.")
        self.assertIn("linked from chat", step)
        self.assertIn("answer each on the PR", step)

    def test_playbook_names_the_right_prd_step(self):
        n, _ = step_with("What you need to know")
        self.assertIn("(prd step %d)" % n, self.gate_rule())

    def guide_step(self, n, start):
        text = read(GUIDE)
        found = re.search(r"^%d\. \*\*%s\*\*(.*?)(?=^\d+\. \*\*)" % (n, re.escape(start)), text, re.S | re.M)
        self.assertIsNotNone(found, start)
        return flat(found.group(1))

    def test_collaborator_guide_prd_review_names_the_summary_not_a_reading(self):
        # #262: the three parts are a table, one row each, checked by their names, not by a sentence.
        step = self.guide_step(4, "Review the PRD.")
        self.assertIn("short summary", step)
        rows = re.findall(r"\| ([^|]+?) \| [^|]+ \|", step)
        for part in ("What you need to know", "What you need to decide", "Decided for you"):
            self.assertIn(part, rows, part)
        self.assertNotIn("what to read", step)

    def test_collaborator_guide_tdd_review_ends_like_the_prd(self):
        # #216 (from #209): gate 2 ends with the same short summary as gate 1, then a yes, not a reading.
        # #262: the step is "Approve the TDD." and says it in its own words: the same summary, then a yes.
        step = self.guide_step(5, "Approve the TDD.")
        self.assertIn("same three-part summary", step)
        self.assertRegex(step, r"Say yes, then merge")
        self.assertNotIn("read the PR", step)

    def test_tdd_skill_no_longer_speaks_for_gate_1(self):
        # Gate 1's hand-off lives in the prd skill now; the tdd skill speaks only for gate 2.
        text = flat(read(TDD_SKILL))
        self.assertNotIn("At gates 1 and 2", text)
        self.assertIn("At gate 2", text)


class Timeless(unittest.TestCase):
    def test_no_names_or_years(self):
        for rel in (PRD_SKILL, TDD_SKILL, PLAYBOOK, GUIDE):
            text = read(rel)
            self.assertIsNone(re.search(r"\b(Luke|tahoe)\b", text, re.I), rel)
        self.assertIsNone(re.search(r"\b20\d\d\b", read(PRD_SKILL)))


if __name__ == "__main__":
    unittest.main()
