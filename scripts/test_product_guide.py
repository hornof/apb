"""Tests for the product guide, docs/product-guide.md. Run from the repo root:
python3 -m unittest discover -s scripts -t scripts

The guide helps people do their own product management: whether a new idea belongs in the current
work, where it goes if not (the Inbox), grooming, ranking (the Backlog column), and choosing what to
build next (a round). The playbook, the README and apb-board point to it.

#194 (agreed on #25, 2026-12-01) replaced the `backlog` label and the pinned ranking issue with:
- the Inbox: open issues that aren't on the board;
- the Backlog: a board column left of Todo, ranked, top is next; at most 10 cards;
- a round: from the human picking cards into Todo until those cards are Done; only Todo means chosen;
- grooming once a round's last card is In review (Decision 9 on #201), with its caps (Inbox past 30: groom before the next card; unranked for three
  groomings and 30 days: closed as "not planned"), and a "what changed" note the human approves.
Done when: the guide describes the Inbox, the Backlog and grooming as above, and nothing in the repo
says the `backlog` label or #86 holds the ranking.
"""
import os
import re
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUIDE = "docs/product-guide.md"
SECTIONS = ["Terms", "Out of scope or not", "The Inbox", "The Backlog", "Grooming", "Priorities", "A round",
            "The board's columns"]
COLUMNS = ["Backlog", "Todo", "In progress", "In review", "Done"]


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def headings(text, level="## "):
    return [line[len(level):].strip() for line in text.splitlines() if line.startswith(level)]


def section(text, name, level="## "):
    """The body of the heading `name`, up to the next heading of the same level."""
    m = re.search(r"^%s%s\n(.*?)(?=^%s|\Z)" % (re.escape(level), re.escape(name), re.escape(level)),
                  text, re.S | re.M)
    return m.group(1) if m else ""


def flat(text):
    return " ".join(text.replace("*", "").split())


class TheGuide(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = read(GUIDE)
        cls.parts = {name: flat(section(cls.text, name)) for name in SECTIONS}

    def test_has_one_section_per_topic_in_order(self):
        self.assertEqual(headings(self.text), SECTIONS)
        for name, body in self.parts.items():
            self.assertGreater(len(body.split()), 40, name)

    def test_terms_name_the_inbox_the_backlog_and_a_round(self):
        body = self.parts["Terms"]
        for words in ("Inbox: open issues that aren't on the board", "Backlog: a board column, left of Todo",
                      "top is next", "Round: from the human picking cards into Todo until those cards are Done",
                      "Only Todo means chosen"):
            self.assertIn(words, body, words)

    def test_out_of_scope_tests_against_the_approved_prd(self):
        body = self.parts["Out of scope or not"]
        for words in ("PRD", "current card", "Inbox", "the human"):
            self.assertIn(words, body, words)

    def test_ideas_are_raised_only_in_the_hand_off(self):
        body = self.parts["Out of scope or not"]
        self.assertIn("only in the card's hand-off", body)
        self.assertIn("never in the middle of a card", body)

    def test_an_inbox_issue_is_a_write_up_off_the_board(self):
        body = self.parts["The Inbox"]
        for words in ("not on the board", "Where it came from", "Why it matters", "Size", "no:project"):
            self.assertIn(words, body, words)
        self.assertNotIn("--label", body)

    def test_an_inbox_issue_keeps_its_source_labels(self):
        # Review of #201, Fix 4: only `build` is kept off an Inbox issue; labels such as from-tahoe-tracker stay.
        self.assertIn("not on the board, and without the `build` label", self.parts["The Inbox"])
        self.assertNotIn("no label", flat(self.text))
        board = flat(read("skills/apb-board/SKILL.md"))
        self.assertIn("not on the board, and without the `build` label", board)
        self.assertNotIn("no label", board)

    def test_the_inbox_cap(self):
        body = self.parts["The Inbox"]
        self.assertIn("past 30, groom before the next card", body)
        self.assertIn("Inbox 12/30", body)

    def test_the_backlog_is_ranked_and_capped(self):
        body = self.parts["The Backlog"]
        for words in ("ranked", "top is next", "at most 10", "goes back to the Inbox", "isn't closed"):
            self.assertIn(words, body, words)

    def test_every_gh_issue_create_needs_no_prompt(self):
        # Without --title and --body (or --body-file), gh issue create prompts, and Claude's shell can't answer.
        cmds = re.findall(r"`(gh issue create[^`]*)`", self.text)
        self.assertTrue(cmds)
        for cmd in cmds:
            self.assertIn("--title", cmd, cmd)
            self.assertRegex(cmd, r"--body(-file)? ", cmd)

    def test_card_times_is_named_as_the_plugin_script(self):
        # It lives in the apb plugin, not the project: named the way the playbook and apb-build name it.
        self.assertIn("`python3 <apb plugin folder>/scripts/card-times.py --collect`", self.text)
        self.assertNotIn("`scripts/card-times.py", self.text)

    def test_one_name_for_acceptance_criteria(self):
        self.assertIn("acceptance criteria", self.text)
        self.assertNotIn("acceptance check", self.text)

    def test_written_for_the_human_not_you(self):
        self.assertIsNone(re.search(r"\b[Yy]ou(r)?\b", self.text))

    def test_grooming_lists_the_inbox_then_ranks_merges_updates_or_closes(self):
        body = self.parts["Grooming"]
        self.assertIn("once the round's last card is In review", body)
        for words in ("Rank", "Merge", "Update", "Close", "not planned"):
            self.assertIn(words, body, words)
        self.assertLess(body.index("List the Inbox"), body.index("Rank"))

    def test_one_time_for_grooming_everywhere(self):
        # Decision 9 on #201 = a: grooming starts when the round's last card is In review, not once the round is
        # Done, so nothing may say it waits for the round to end.
        for rel in (GUIDE, "docs/playbook.md", "skills/apb-board/SKILL.md"):
            text = flat(read(rel))
            self.assertNotIn("between rounds", text, rel)
            self.assertIsNone(re.search(r"[Gg]room\w*[^.]*after[^.]*Done", text), rel)
        self.assertIn("once the round's last card is In review", self.parts["Terms"])
        self.assertIn("once a round's last card is In review", flat(section(read("docs/playbook.md"),
                                                                             "Helping the human keep track")))

    def test_grooming_proposes_first_and_changes_after_the_yes(self):
        # Review of #201, Fix 5: step 2 proposes, step 3 ends with the changes made after the approval.
        body = self.parts["Grooming"]
        self.assertIn("For each Inbox issue and each Backlog card, propose one of:", body)
        self.assertIn("Once the human approves, Claude makes the changes.", body)
        step2 = body[body.index("propose one of:"):body.index("3. ")]
        self.assertNotIn("gh project", step2)

    def test_says_how_a_card_is_put_in_its_place(self):
        # Review of #201, Fix 3: gh has no command that sets a card's position.
        text = flat(self.text)
        self.assertIn("updateProjectV2ItemPosition", text)
        self.assertIn("afterId", text)
        self.assertIn("drags", text)
        self.assertIn("in its place", self.parts["Grooming"])
        self.assertIn("in its place", self.parts["A round"])

    def test_grooming_posts_a_note_the_human_approves_in_one_reply(self):
        body = self.parts["Grooming"]
        self.assertIn("\"what changed\" note on the coordination issue", body)
        self.assertIn("approves in one reply", body)

    def test_grooming_counts_opened_against_closed(self):
        body = self.parts["Grooming"]
        self.assertIn("opened and closed since the last grooming", body)
        self.assertIn("two groomings in a row", body)
        self.assertIn("filing bar is too low", body)

    def test_old_unranked_issues_close_and_can_come_back(self):
        body = self.parts["Grooming"]
        self.assertIn("three groomings and at least 30 days", body)
        self.assertIn("reopened with the new evidence", body)

    def test_parked_ideas_close_unless_the_human_drives_them(self):
        body = self.parts["Grooming"]
        self.assertIn("Parked ideas close as \"not planned\"", body)
        self.assertIn("unless the human is driving them", body)

    def test_the_backlog_label_is_retired(self):
        body = self.parts["Grooming"]
        self.assertIn("`backlog` label", body)
        self.assertIn("gh label delete backlog", body)

    def test_priorities_rank_by_value_then_check_size_against_closed_cards(self):
        body = self.parts["Priorities"]
        self.assertIn("value", body)
        self.assertIn("card-times.py --collect", body)
        self.assertLess(body.index("value"), body.index("card-times.py --collect"))

    def test_ranking_example_is_in_the_guides_own_format(self):
        # Three lines, best first, each: number, link, result, then value and size, as the guide asks.
        body = section(self.text, "Priorities")
        block = re.search(r"```\n(.*?)```", body, re.S)
        self.assertIsNotNone(block, "the Priorities section shows an example ranking")
        lines = block.group(1).strip().splitlines()
        self.assertEqual(len(lines), 3)
        sizes = re.findall(r"(small|medium|large) \(", section(self.text, "The Inbox"))
        self.assertEqual(sizes, ["small", "medium", "large"])
        for n, line in enumerate(lines, 1):
            m = re.fullmatch(r"(\d+)\. #\d+ [A-Z][^:]+: [^,]+, (\w+)", line)
            self.assertIsNotNone(m, line)
            self.assertEqual(int(m.group(1)), n, line)
            self.assertIn(m.group(2), sizes, line)

    def test_links_to_no_other_project(self):
        # A reusable doc: an example lives in the guide, not behind a link to one project's issue.
        # The one GitHub link allowed is the placeholder form, github.com/<owner>/<repo>/...
        self.assertEqual(re.findall(r"github\.com/(?!<owner>/<repo>/)\S*", self.text), [])

    def test_a_round_starts_with_the_humans_pick_into_todo(self):
        body = self.parts["A round"]
        for words in ("into Todo", "--add-label build", "gh project item-edit", "Mid-round adds",
                      "straight to Todo"):
            self.assertIn(words, body, words)

    def test_the_next_round_is_ready_before_this_one_ends(self):
        # Grooming waits for the round's last card to be In review, not Done, so a builder isn't left idle.
        body = self.parts["A round"]
        self.assertIn("last card is In review", body)

    def test_the_board_has_the_five_columns(self):
        body = self.parts["The board's columns"]
        self.assertIn("Backlog, Todo, In progress, In review and Done", body)
        self.assertIn("No Status", body)
        self.assertIn("Auto-add", body)
        # The columns it names are the board's real columns, as apb-board and board-view.py set them up.
        self.assertIn(" / ".join(COLUMNS), read("skills/apb-board/SKILL.md"))
        self.assertIn('COLUMNS = [("Backlog", ', read("scripts/board-view.py"))

    def test_an_issue_carries_build_only_once_chosen(self):
        # The map artifact counts `build` issues as cards; an idea must not count until chosen.
        text = flat(self.text)
        self.assertIn("An issue in the Inbox or the Backlog never carries `build`", text)

    def test_one_name_for_the_label(self):
        for rel in (GUIDE, "docs/playbook.md", "README.md", "skills/apb-board/SKILL.md"):
            self.assertNotIn("future work", read(rel).lower(), rel)

    def test_collect_is_a_real_option_of_card_times(self):
        # Independent check: ask the script itself, rather than trusting its docstring.
        out = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "card-times.py"), "--help"],
                             capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("--collect", out.stdout)

    def test_every_repo_file_it_names_exists(self):
        # A project's own files, such as "the project's `docs/MAP.md`", aren't in apb; their template is.
        project_files = {"docs/MAP.md": "templates/MAP-template.md"}
        named = re.findall(r"`((?:agents|hooks|scripts|skills|templates|docs)/[\w./-]+)`", self.text)
        self.assertTrue(named)
        for rel in named:
            self.assertTrue(os.path.exists(os.path.join(ROOT, project_files.get(rel, rel))), rel)
        for rel in project_files:
            if rel in named:
                self.assertIn("project's `%s`" % rel, self.text, "%s is named as the project's own file" % rel)

    def test_every_playbook_section_it_points_to_exists(self):
        names = headings(read("docs/playbook.md"))
        refs = re.findall(r'playbook\'s "([^"]+)"', self.text)
        self.assertTrue(refs)
        for ref in refs:
            self.assertIn(ref, names, ref)

    def test_is_timeless(self):
        # A reusable doc: no years, no project names, no story of where a rule came from.
        self.assertIsNone(re.search(r"\b20\d\d\b", self.text))
        for word in ("sketch-gallery", "trial", "we learned"):
            self.assertNotIn(word, self.text.lower(), word)


class OtherDocsPointToIt(unittest.TestCase):
    def test_readme_lists_it(self):
        rows = section(read("README.md"), "What's in the box")
        self.assertIn("| `%s` |" % GUIDE, rows)

    def test_playbook_points_to_it(self):
        self.assertIn("`%s`" % GUIDE, section(read("docs/playbook.md"), "Helping the human keep track"))

    def test_builder_is_told_what_the_guide_says_it_does(self):
        text = flat(read("agents/builder.md"))
        self.assertIn("When you find an idea outside your issue, leave it out of the PR and name it in your "
                      "final report.", text)
        self.assertIn("`agents/builder.md`", section(read(GUIDE), "Out of scope or not"))

    def test_map_template_has_an_inbox_row(self):
        rows = [l for l in section(read("templates/MAP-template.md"), "GitHub").splitlines()
                if l.startswith("| Inbox:")]
        self.assertEqual(len(rows), 1)
        self.assertIn("is:open+is:issue+no:project", rows[0])
        self.assertIn("`docs/product-guide.md`", rows[0])

    def test_map_template_has_no_ranking_issue_or_label_row(self):
        rows = section(read("templates/MAP-template.md"), "GitHub")
        self.assertNotIn("| Backlog ranking:", rows)
        self.assertNotIn("label:backlog", rows)

    def test_apb_board_points_to_the_guide_and_makes_no_label(self):
        board = read("skills/apb-board/SKILL.md")
        self.assertNotIn("gh label create backlog", board)
        self.assertIn("`%s`" % GUIDE, board)


class NothingSaysTheLabelHoldsTheRanking(unittest.TestCase):
    """#194's Done when: nothing in the repo says the `backlog` label or #86 holds the ranking. The guide
    names the label once, to retire it; LOG.md is history and keeps its old lines."""

    def files(self):
        for folder, _, names in os.walk(ROOT):
            rel = os.path.relpath(folder, ROOT)
            if rel.split(os.sep)[0] in (".git", ".claude", "node_modules"):
                continue
            for name in names:
                if name.endswith(".md") and name != "LOG.md":
                    yield os.path.normpath(os.path.join(rel, name))

    def test_no_doc_uses_the_label_or_the_ranking_issue(self):
        found = list(self.files())
        self.assertIn(GUIDE, found)
        for rel in found:
            text = flat(read(rel))
            for words in ("label:backlog", "--label backlog", "labeled `backlog`", "gh label create backlog",
                          '"Backlog ranking"', "issues/86"):
                self.assertNotIn(words, text, "%s: %s" % (rel, words))
            self.assertIsNone(re.search(r"#86\b", text), rel)


if __name__ == "__main__":
    unittest.main()
