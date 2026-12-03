"""Tests for #198: the start-to-finish example, docs/example.md. Run from the repo root:
python3 -m unittest discover -s scripts -t scripts -p test_example_doc.py

Luke settled the scope on Dec 1: a one-page static site in a new public repo of the reader's own, hosted
free on GitHub Pages, from /apb:setup through the PRD, the TDD, the cards, the Tests and hosting card (CI and Pages,
#215), and one card built, reviewed and merged. Claude's own GitHub account is skipped, and the page says what a real
project adds. It states about an hour hands-on and the total elapsed time. No advisor. The README links it.

The page quotes what Claude says at each step, so a reader can tell they are on track. The skills are the
oracle for those words: every hand-off line and every question the page quotes must appear in a skill
or the playbook word for word, so a change to a skill that the page didn't follow fails here.

The second round (Dec 2, Luke on #25, from the advisor's review items 2, 5, 8 and 9): prototype level, with
two cards on purpose after the Tests and hosting card (a working quote page live, then the "Another quote" button); one
paste block that answers every setup question and the PRD input up front, where the quotes come from
included; a "who tests what" table; one picture of the phases at the top; a line in the new project's
README pointing back to the page; and setup that doesn't recommend Claude's own account once the human
declined it up front. Item 5's measures: about an hour hands-on, no question whose answer is the default,
every stretch of work on a card, and the human never has to ask "done?".
"""
import os
import random
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join("docs", "example.md")
# The order a project goes through the skills (the playbook's steps), the oracle for the page's steps.
ORDER = ["setup", "prd", "tdd", "cards", "build"]
# The marker for a step whose exact output was inferred, not read in a skill; the page explains it once.
MARK = "[unconfirmed]"
# What the reader is told Claude says. Each is a hand-off line or a question, and appears word for word in
# the skill named, so the page can't drift from what Claude actually says.
QUOTED = {
    # Each stage's last hand-off names the next command, so the human never has to ask "done?" (item 5).
    "skills/setup/SKILL.md": ["1 thing for you to do right now: type `/apb:prd`."],
    "skills/prd/SKILL.md": ["What you need to know", "What you need to decide",
                            "1 thing for you to do right now: say yes to PR #N, or what to change.",
                            "1 thing for you to do right now: type `/apb:tdd`."],
    "skills/cards/SKILL.md": ["1 thing for you to do right now: type `/apb:build`."],
    # Gate 2's hand-off is gate 1's since #216 (#209): a summary, then a yes, not a reading.
    "skills/tdd/SKILL.md": ["1 thing for you to do right now: say yes to PR #N, or what to change."],
    "skills/review/SKILL.md": ["1 thing for you to do right now: merge PR #N."],
}
HANDOFF = re.compile(r"1 things? for you to do right now:[^`\"\n]*")


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def headings(text):
    return [line.lstrip("#").strip() for line in text.splitlines() if re.match(r"#{2,3} ", line)]


def oracle_text():
    """Every skill and the playbook, the places Claude's words come from."""
    texts = [read(os.path.join("skills", n, "SKILL.md")) for n in sorted(os.listdir(os.path.join(ROOT, "skills")))
             if os.path.isfile(os.path.join(ROOT, "skills", n, "SKILL.md"))]
    return "\n".join(texts + [read("docs/playbook.md")])


def section(text, start, end=r"^## "):
    """The page from the heading matching start up to the next heading matching end."""
    m = re.search(r"^#{2,3} [^\n]*%s.*?(?=%s|\Z)" % (start, end), text, re.S | re.M)
    return m.group(0) if m else ""


def fenced(text, lang):
    """Every fenced code block of the given language, in order."""
    return re.findall(r"^```%s\n(.*?)^```" % lang, text, re.S | re.M)


def in_order(text, words):
    """True when each word appears in text, each first appearance after the one before."""
    at = -1
    for w in words:
        i = text.find(w, at + 1)
        if i < 0:
            return False
        at = i
    return True


def prd_input_questions():
    """The PRD input questions setup step 1b puts on the issue: the oracle for the paste block."""
    skill = read("skills/setup/SKILL.md")
    body = skill[skill.index("1b. PRD input issue"):skill.index("Link the issue from docs/HISTORY.md")]
    return [re.split(r"[?:]", line.strip()[2:])[0] for line in body.splitlines() if line.strip().startswith("- ")]


def step_order_ok(text, order):
    """True when each `/apb:<name>` in order first appears in a heading, and the headings come in order."""
    heads = headings(text)
    where = []
    for name in order:
        hits = [i for i, h in enumerate(heads) if "`/apb:%s`" % name in h]
        if not hits:
            return False
        where.append(hits[0])
    return where == sorted(where) and len(set(where)) == len(where)


class Exists(unittest.TestCase):
    def test_the_page_exists_and_the_readme_links_it(self):
        self.assertTrue(os.path.isfile(os.path.join(ROOT, PAGE)))
        self.assertIn("](docs/example.md)", read("README.md"))


class Steps(unittest.TestCase):
    def setUp(self):
        self.text = read(PAGE)

    def test_one_step_per_skill_in_the_process_order(self):
        self.assertTrue(step_order_ok(self.text, ORDER))

    def test_the_order_check_refuses_a_shuffled_page(self):
        # Random-input check: any page whose step headings are out of order is refused, and the
        # right order of the same headings is accepted.
        rng = random.Random(198)
        for _ in range(200):
            names = ORDER[:]
            rng.shuffle(names)
            page = "\n".join("## Step %d: `/apb:%s`" % (i + 1, n) for i, n in enumerate(names))
            self.assertEqual(step_order_ok(page, ORDER), names == ORDER, names)
        for gone in ORDER:
            page = "\n".join("## `/apb:%s`" % n for n in ORDER if n != gone)
            self.assertFalse(step_order_ok(page, ORDER), gone)

    def test_review_runs_inside_the_build_step(self):
        # The reader never types /apb:review: build step 8 and prd step 7 run it.
        self.assertIn("/apb:review", self.text)

    def test_two_cards_after_the_setup_card(self):
        # Round 2 (advisor item 2): two cards on purpose, so the reader sees build, review and deploy twice.
        heads = headings(self.text)
        setup = next(i for i, h in enumerate(heads) if "Tests and hosting" in h)
        one = next(i for i, h in enumerate(heads) if "Card 1" in h)
        two = next(i for i, h in enumerate(heads) if "Card 2" in h)
        self.assertLess(setup, one)
        self.assertLess(one, two)
        self.assertIn("live", heads[one])
        self.assertIn("Another quote", heads[two])
        self.assertNotIn("Build only the top card", self.text)


class Scope(unittest.TestCase):
    def setUp(self):
        self.text = read(PAGE)
        self.low = self.text.lower()

    def test_public_repo_and_free_github_pages(self):
        self.assertIn("GitHub Pages", self.text)
        self.assertRegex(self.text, r"public[^.]*\.[^.]*free|free[^.]*public|public[^.]*free")

    def test_no_advisor(self):
        self.assertNotIn("advisor", self.low)
        self.assertNotIn("cowork", self.low)

    def test_claude_account_skipped_and_a_real_project_section(self):
        self.assertIn("What a real project adds", headings(self.text))
        self.assertIn("Claude's own GitHub account", self.text)

    def test_states_hands_on_and_elapsed_time(self):
        self.assertIn("about an hour", self.low)
        self.assertIn("elapsed", self.low)

    def test_ci_and_hosting_come_with_the_setup_card(self):
        # #215: CI and hosting moved from the TDD step to the Tests and hosting card, the first card built.
        setup = re.search(r"^## [^\n]*Tests and hosting[^\n]*`/apb:build`.*?(?=^## )", self.text, re.S | re.M)
        self.assertIsNotNone(setup)
        for word in ("CI", "GitHub Pages", "full-tests"):
            self.assertIn(word, setup.group(0), word)


class Picture(unittest.TestCase):
    PHASES = ["Setup", "PRD", "TDD", "Cards", "Tests and hosting", "Card 1", "Card 2"]

    def test_one_picture_of_the_phases_before_the_first_step(self):
        text = read(PAGE)
        top = text[:text.index("\n## ")]
        pictures = fenced(top, "mermaid")
        self.assertEqual(len(pictures), 1)
        self.assertEqual(len(fenced(text, "mermaid")), 1)
        self.assertTrue(in_order(pictures[0], self.PHASES), pictures[0])

    def test_the_order_check_refuses_any_other_order(self):
        rng = random.Random(1982)
        for _ in range(200):
            names = self.PHASES[:]
            rng.shuffle(names)
            self.assertEqual(in_order(" --> ".join(names), self.PHASES), names == self.PHASES, names)


class PasteBlock(unittest.TestCase):
    def setUp(self):
        self.text = read(PAGE)
        self.step1 = section(self.text, r"Step 1")
        blocks = fenced(self.step1, "text")
        self.block = blocks[0] if blocks else ""

    def test_step_1_has_one_block_to_paste(self):
        self.assertEqual(len(fenced(self.step1, "text")), 1)
        self.assertIn("/apb:setup", self.block)

    def test_it_answers_every_prd_input_question(self):
        questions = prd_input_questions()
        self.assertGreaterEqual(len(questions), 8)
        for q in questions:
            self.assertIn(q, self.block, q)

    def test_it_answers_every_setup_question(self):
        for words in ("folder", "Public", "Prototype", "anyone else", "auto", "Protect main",
                      "approvals", "Claude's own GitHub account"):
            self.assertIn(words, self.block, words)

    def test_it_says_where_the_quotes_come_from(self):
        self.assertIn("quotes come from", self.block)

    def test_it_asks_for_the_two_cards(self):
        self.assertIn("two cards", self.block)
        self.assertIn("Another quote", self.block)

    def test_the_reader_posts_nothing_at_the_prd_step(self):
        prd = section(self.text, r"Step 2")
        self.assertTrue(prd)
        self.assertNotIn("post a comment", prd.lower())
        self.assertEqual(fenced(prd, "text"), [])


class WhoTestsWhat(unittest.TestCase):
    def test_a_short_table(self):
        part = section(read(PAGE), r"Who tests what", r"^#{2,3} ")
        self.assertTrue(part, "no 'Who tests what' heading")
        rows = [l for l in part.splitlines() if l.startswith("|") and not set(l) <= set("|-: ")]
        self.assertLessEqual(len(rows), 5)
        table = "\n".join(rows)
        for words in ("builder", "GitHub", "reviewer", "quick set", "every push", "full set", "once per PR",
                      "couldn't test", "PRD", "TDD"):
            self.assertIn(words, table, words)


class ItemFive(unittest.TestCase):
    """Advisor item 5: the measures of a pleasant run."""

    def setUp(self):
        self.text = read(PAGE)

    def test_the_wait_line_gives_an_eta(self):
        self.assertIn("Nothing for you to do right now", self.text)
        self.assertIn("ETA", self.text)

    def test_the_page_asks_no_mid_step_questions_of_the_reader(self):
        # Every answer is in the paste block: no "Claude asks | You answer" table is left.
        self.assertNotIn("| Claude asks |", self.text)


class NewProjectReadme(unittest.TestCase):
    URL = "https://github.com/hornof/apb/blob/main/docs/example.md"

    def test_the_readme_template_points_back_to_the_page(self):
        self.assertIn(self.URL, read("templates/README-template.md"))


class Setup(unittest.TestCase):
    """What the setup skill does with the paste block."""

    def setUp(self):
        self.skill = read("skills/setup/SKILL.md")

    def step(self, start, end):
        return " ".join(self.skill[self.skill.index(start):self.skill.index(end)].split())

    def test_an_answer_given_up_front_is_not_asked_again(self):
        intro = self.step("---\nname: setup", "0. **Right folder")
        self.assertIn("already answers", intro)
        self.assertIn("don't ask it", intro)

    def test_prd_input_answers_given_up_front_go_on_the_issue(self):
        self.assertIn("up front", self.step("1b. PRD input issue", "2. Collaborators"))

    def test_the_whole_prd_input_part_goes_on_the_issue(self):
        # Review Fix 3 on #231: the paste block's "How to split the build" is no answer to a step 1b question,
        # so step 1b posts the whole PRD input part, extra answers included, or the split never reaches the TDD.
        self.assertIn("extra answers included", self.step("1b. PRD input issue", "2. Collaborators"))

    def test_no_recommendation_after_a_no_up_front(self):
        five = self.step("5. **Claude's GitHub account.**", "a. **The human's steps**")
        self.assertIn("already said no", five)
        self.assertIn("don't recommend", five)

    def test_main_protection_needs_no_approvals(self):
        self.assertIn("0 required approvals", self.step("e. **Protect `main`", "5. **Claude's GitHub account.**"))


def elapsed_total(page):
    """The elapsed figure on the page's Total row, such as '2½ hours'."""
    m = re.search(r"^\| \*\*Total\*\* \| [^|]* \| \*\*about ([^*]+)\*\* \|", page, re.M)
    return m.group(1) if m else None


class Readme(unittest.TestCase):
    def test_the_readme_states_the_pages_elapsed_time(self):
        # Review Fix 4 on #231: the README's line on the example and the page's Total row agree.
        total = elapsed_total(read(PAGE))
        self.assertIsNotNone(total)
        line = next(l for l in read("README.md").splitlines() if "](docs/example.md)" in l)
        # #260: the README's line names the page's total, in whatever words around it.
        self.assertIn(total, line)
        others = set(re.findall(r"about ([\d½]+ hours?|\d+ h \d+ min)", line)) - {total}
        self.assertEqual(others, set(), line)

    def test_the_total_reader_refuses_a_page_without_the_row(self):
        self.assertEqual(elapsed_total("| **Total** | **about an hour** | **about 2½ hours** |"), "2½ hours")
        self.assertEqual(elapsed_total("| **Total** | **about an hour** | **about 1 h 45 min** |"), "1 h 45 min")
        self.assertIsNone(elapsed_total("| Total | an hour | 2 hours |"))


def table_rows(page):
    """The step table's rows as (step, elapsed), Total row left out."""
    rows = []
    for line in page.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 3 and re.match(r"\d\. ", cells[0]):
            rows.append((cells[0], cells[2]))
    return rows


def minutes(text):
    """'15 min' -> 15, '1 h 45 min' -> 105, else None."""
    m = re.fullmatch(r"(?:about )?(?:(\d+) h ?)?(?:(\d+) min)?", text.strip())
    if not m or not any(m.groups()):
        return None
    return int(m.group(1) or 0) * 60 + int(m.group(2) or 0)


class Times(unittest.TestCase):
    """#238: the times of Luke's run (#218, finding 1 on #198), rounded, and what "Elapsed" means."""
    RUN = {"Setup": 15, "PRD": 10, "TDD": 5, "Cards": 5, "Tests and hosting": 10, "Card 1": 20, "Card 2": 15}

    def setUp(self):
        self.text = read(PAGE)

    def test_each_step_has_the_runs_time(self):
        rows = table_rows(self.text)
        self.assertEqual(len(rows), len(self.RUN), rows)
        for (step, elapsed), (name, want) in zip(rows, self.RUN.items()):
            self.assertIn(name, step)
            self.assertEqual(minutes(elapsed), want, step)

    def test_the_total_is_the_runs_and_the_page_explains_the_gap(self):
        # The run took 1 h 44 min from first commit to last merge (#198); its steps add to 80 min. The other
        # 25 min fell between steps, and the page says so, with the figures the rows actually add to.
        total = minutes(elapsed_total(self.text) or "")
        rows = sum(minutes(e) for _, e in table_rows(self.text))
        self.assertEqual(total, 105)
        self.assertEqual(rows, sum(self.RUN.values()))
        gap = total - rows
        self.assertIn("The steps add to %d min" % rows, self.text)
        self.assertIn("the other %d min" % gap, self.text)
        self.assertIn("between steps", self.text)

    def test_the_minutes_reader(self):
        for text, want in [("15 min", 15), ("1 h 45 min", 105), ("about 1 h 45 min", 105), ("2 h", 120),
                           ("", None), ("2½ hours", None), ("an hour", None)]:
            self.assertEqual(minutes(text), want, text)

    def test_it_says_what_elapsed_means(self):
        self.assertIn("Claude's working time", self.text)
        self.assertIn("not your reading time", self.text)

    def test_the_old_estimate_is_gone(self):
        self.assertNotIn("2½", self.text)
        self.assertNotIn("2½", read("README.md"))


class Ending(unittest.TestCase):
    """#238: the example ends with "the example is done", the live site's link and what's optional (finding 5)."""
    SITE = "https://<your login>.github.io/random-quote/"

    def setUp(self):
        self.text = read(PAGE)
        self.last = section(self.text, r"Step 7")
        self.block = fenced(section(self.text, r"Step 1"), "text")[0]

    def test_the_last_step_ends_the_example(self):
        self.assertTrue(self.last)
        self.assertTrue(in_order(self.last, ["the example is done", self.SITE, "optional"]), self.last)

    def test_the_ending_starts_no_grooming(self):
        self.assertIn("doesn't start grooming", self.last)
        self.assertNotIn("Groom the Inbox", self.text)

    def test_the_paste_block_tells_claude_how_it_ends(self):
        # Claude learns the ending from the block, kept in CLAUDE.md so a later session still knows it.
        for words in ("the example is done", "optional", "CLAUDE.md", "grooming"):
            self.assertIn(words, self.block, words)

    def test_the_ending_wins_over_the_plugin_updates_grooming_ask(self):
        # Review Fix 1 on #245: if main moved during the run, the round-end update's hand-off names the grooming
        # message. The block says Claude gives the update's first line but still ends with the example's ending.
        for words in ("If the plugin update runs", "its first line", "still end with this ending",
                      "not the grooming message"):
            self.assertIn(words, self.block, words)
        self.assertIn("If the plugin update ran", self.last)
        self.assertIn("still ends with the example's ending", self.last)

    def test_the_setup_pr_carries_the_ending_into_claude_md(self):
        # Review item 3 on #245: the reader can check the ending landed in CLAUDE.md through the Setup PR.
        step1 = section(self.text, r"Step 1")
        line = next(l for l in step1.splitlines() if "opens a PR called \"Setup\"" in l)
        self.assertIn("and the example's ending", line)

    def test_the_round_leaves_no_history_for_later(self):
        self.assertIn("Build entry", self.last)
        self.assertIn("docs/HISTORY.md", self.last)

    def test_the_build_skill_has_the_last_pr_write_the_build_entry(self):
        skill = " ".join(read("skills/build/SKILL.md").split())
        self.assertIn("the round's last card", skill)
        self.assertIn("adds the round's Build entry to `docs/HISTORY.md`", skill)
        self.assertIn("never left for the next round", skill)


class NameClash(unittest.TestCase):
    """#238: on a second run `random-quote` already exists (finding 10)."""

    def test_the_block_says_what_to_do_when_the_name_is_taken(self):
        block = fenced(section(read(PAGE), r"Step 1"), "text")[0]
        for words in ("random-quote already exists", "random-quote-2", "use that name everywhere"):
            self.assertIn(words, block, words)


class Tdd(unittest.TestCase):
    def test_the_split_named_up_front_is_used(self):
        # Review Fix 3 on #231: the tdd skill takes the split the PRD input issue or the PRD names.
        skill = read("skills/tdd/SKILL.md")
        three = " ".join(skill[skill.index("3. Break work into"):skill.index("4. Get it reviewed")].split())
        self.assertIn("If the PRD input issue or the PRD names how to split the build, use that split.", three)


class Marker(unittest.TestCase):
    def test_the_marker_is_explained_before_its_first_use(self):
        text = read(PAGE)
        self.assertIn(MARK, text)
        explained = text.find("Steps marked %s" % MARK)
        self.assertGreaterEqual(explained, 0)
        self.assertEqual(text.find(MARK), explained + len("Steps marked "))


class Quotes(unittest.TestCase):
    def setUp(self):
        self.text = read(PAGE)
        self.oracle = oracle_text()

    def test_each_quoted_line_is_in_the_page_and_its_skill(self):
        for rel, quotes in QUOTED.items():
            skill = read(rel)
            for q in quotes:
                self.assertIn(q, self.text, q)
                self.assertIn(q, skill, "%s: %s" % (rel, q))

    def test_every_hand_off_line_on_the_page_is_one_claude_says(self):
        lines = HANDOFF.findall(self.text)
        self.assertTrue(lines)
        for line in lines:
            self.assertIn(line.strip(), self.oracle, line)


class Links(unittest.TestCase):
    def test_every_relative_link_resolves(self):
        targets = re.findall(r"\]\(([^)\s]+)\)", read(PAGE))
        self.assertTrue(targets)
        for target in targets:
            if target.startswith(("http://", "https://", "#")):
                continue
            path = os.path.normpath(os.path.join(ROOT, "docs", target.split("#")[0]))
            self.assertTrue(os.path.exists(path), target)

    def test_every_anchor_names_a_heading(self):
        text = read(PAGE)
        slugs = {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in headings(text)}
        for anchor in re.findall(r"\]\(#([^)]+)\)", text):
            self.assertIn(anchor, slugs, anchor)


if __name__ == "__main__":
    unittest.main()
