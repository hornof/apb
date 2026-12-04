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

#262 copied in the human's and the advisor's rewrite of the page. The checks became structural where the
page's sentences changed (the "Testing" table, the step table's columns, the pictures, the last step), so the
page can be reworded without a test change. The paste block is unchanged from main and stays pinned word for
word (PasteBlock.PINNED). Where the rewrite dropped what a test read, the test now checks what is left and
says so.
"""
import hashlib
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
                            "say yes to PR #N, or what to change",
                            "1 thing for you to do right now: type `/apb:tdd`."],
    "skills/cards/SKILL.md": ["1 thing for you to do right now: type `/apb:build`."],
    # Gate 2's hand-off is gate 1's since #216 (#209): a summary, then a yes, not a reading.
    "skills/tdd/SKILL.md": ["say yes to PR #N, or what to change"],
    "skills/review/SKILL.md": ["1 thing for you to do right now: merge PR #N."],
}
HANDOFF = re.compile(r"1 things? for you to do right now:[^`\"\n]*")
# The paste block, copied here from main at 55f31b4 (#262): the page's rewrite left it unchanged.
PINNED = """/apb:setup

Answers up front, from apb's start-to-finish example. Don't ask these again.

Setup:
- The folder: this session's folder.
- The project: random-quote, a one-page site that shows a random quote, with a button for another.
- If <my login>/random-quote already exists, pick another name, such as random-quote-2, and use that name everywhere it appears in this block.
- Public or private? Public, so GitHub Pages hosting is free.
- Level: Prototype.
- Will anyone else work on it? No.
- Add "defaultMode": "auto" to my ~/.claude/settings.json if it isn't there: yes.
- Protect main: yes, require a pull request, with 0 required approvals.
- Claude's own GitHub account: no. Don't recommend one and don't look for an earlier one; post under my login.

PRD input, to post on the PRD input issue:
- What should it do? Show one quote at random, with its author, from a list of 20 kept in the repo. An "Another quote" button shows a different one, never the same quote twice in a row.
- Who is it for? Me, and anyone I send the link to. It isn't a trial run for someone else.
- What similar products do you like? None in particular.
- What's a must-have, and what's a nice-to-have? Must-have: a random quote on load; the "Another quote" button; readable on a 375 px phone screen. Nice-to-have: none.
- Where the quotes come from: Claude picks 20 short, well-known quotes old enough to be in the public domain, checks each one's wording and author on Wikiquote, and keeps them in one file in the repo.
- Public or private? Public.
- Where will people use it? A website, at my GitHub Pages address for random-quote.
- Anything you're not sure is technically possible, or that depends on another site or service cooperating? No.
- Any deadline? No.
- How to split the build: two cards after the Tests and hosting card. Card 1: the page with a random quote, live on GitHub Pages. Card 2: the "Another quote" button.

How the example ends, to keep in the project's CLAUDE.md:
- This project is apb's start-to-finish example. When card 2 merges and the live page works, say the example is done, link the live site, and say the rest is optional. Don't start grooming or a next round. If the plugin update runs at the end, give its first line, but still end with this ending, not the grooming message.
"""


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
        # #264: the hands-on total is the sum of the "Your time" rows, in minutes, not "about an hour".
        header, _, total = step_table(self.text)
        self.assertIsNotNone(minutes(total[header.index("Your time")]))
        self.assertIn("elapsed", self.low)

    def test_ci_and_hosting_come_with_the_setup_card(self):
        # #215: CI and hosting moved from the TDD step to the Tests and hosting card, the first card built.
        # #262: the step names the CI by its tool; at prototype level the `full-tests` label starts nothing,
        # so the rewritten page no longer names it.
        setup = re.search(r"^## [^\n]*Tests and hosting[^\n]*`/apb:build`.*?(?=^## )", self.text, re.S | re.M)
        self.assertIsNotNone(setup)
        for word in ("GitHub Actions", "GitHub Pages"):
            self.assertIn(word, setup.group(0), word)
        for other in ("## Step 3", "## Step 4"):
            self.assertNotIn("GitHub Actions", section(self.text, re.escape(other[3:])), other)


BOARD = ["docs/img/example-board-light.svg", "docs/img/example-board-dark.svg"]
# #269: the original board pictures, as at 69604a2 (#263), which match the advisor's source files.
BOARD_SHA256 = {
    "docs/img/example-board-light.svg": "340710fff91d595d797ef6f58fea2902885464a73ab799c53f42fe3fd3054696",
    "docs/img/example-board-dark.svg": "79137b2804c0082beb02f776ddde0644a51ff2de2d02fe7a0b9cdf2a0afd3bcf",
}
# How wide GitHub shows a picture on a 375 px phone, as #263's review measured it, and the smallest text
# size, in px on that screen, that counts as readable: about what the old picture gave on a desktop.
PHONE = 309
READABLE = 9


def shown_text_px(svg, shown_width):
    """The smallest font size in the SVG, in screen px, when the picture is shown shown_width px wide."""
    width = float(re.search(r'viewBox="[\d.]+ [\d.]+ ([\d.]+) ', svg).group(1))
    sizes = [float(s) for s in re.findall(r'font-size="([\d.]+)"', svg)]
    return min(sizes) * shown_width / width


def images(text):
    """Every image path the page names, in <img src> and <source srcset>, in order."""
    return re.findall(r'(?:src|srcset)="([^"]+)"', text)


class Picture(unittest.TestCase):
    PHASES = ["Setup", "PRD", "TDD", "Cards", "Tests and hosting", "Card 1", "Card 2"]

    def test_one_picture_of_the_phases_before_the_first_step(self):
        # #262: the mermaid picture became the step table, and a picture of the finished page sits above
        # the title. The phases are the table's rows, in order; the first picture comes before the title.
        text = read(PAGE)
        top = text[:text.index("\n## ")]
        self.assertEqual(fenced(text, "mermaid"), [])
        self.assertLess(top.index("<img "), top.index("\n# "))
        steps = " ".join(step for step, _ in table_rows(text))
        self.assertTrue(in_order(steps, self.PHASES), steps)

    def test_every_picture_resolves_and_has_alt_text(self):
        text = read(PAGE)
        paths = images(text)
        self.assertGreaterEqual(len(paths), 3, paths)
        for path in paths:
            self.assertTrue(os.path.isfile(os.path.join(ROOT, "docs", path)), path)
        for tag in re.findall(r"<img [^>]*>", text):
            self.assertRegex(tag, r'alt="[^"]{10,}"', tag)

    def test_the_board_picture_has_a_dark_and_a_light_form(self):
        text = read(PAGE)
        for pic in re.findall(r"<picture>(.*?)</picture>", text, re.S):
            dark = re.search(r'prefers-color-scheme: dark\)" srcset="([^"]+)"', pic).group(1)
            light = re.search(r'<img src="([^"]+)"', pic).group(1)
            self.assertNotEqual(dark, light)
            self.assertEqual(dark.replace("-dark.", "-light."), light)

    def test_each_board_picture_is_the_original_byte_for_byte(self):
        # #269: Luke's rule is that on a laptop the board is the original picture (one row of five columns,
        # from #263); on a phone a shrunken picture is fine. #264's two-row redraw for bigger phone text is
        # undone, and a redraw fails here, as the README diagram's check does.
        for rel, digest in BOARD_SHA256.items():
            with open(os.path.join(ROOT, rel), "rb") as f:
                self.assertEqual(hashlib.sha256(f.read()).hexdigest(), digest, rel)

    def test_the_readable_check_refuses_the_old_picture(self):
        old = '<svg viewBox="0 0 888 372"><text font-size="13">a</text><text font-size="15">b</text></svg>'
        self.assertAlmostEqual(shown_text_px(old, PHONE), 13 * PHONE / 888)
        self.assertLess(shown_text_px(old, PHONE), READABLE)

    def test_the_light_and_dark_boards_differ_only_in_colour(self):
        # Keep the two in step: the same shapes, text and sizes; only fill and stroke colours differ, and
        # each file's own provenance metadata.
        drop = lambda s: re.sub(r"<metadata>.*?</metadata>", "", re.sub(r'(fill|stroke)="#[0-9A-Fa-f]{6}"', r'\1=""', s), flags=re.S)
        light, dark = (drop(read(rel)) for rel in BOARD)
        self.assertEqual(light, dark)

    def test_the_page_shows_the_board_no_wider_than_its_own_size(self):
        # #269: the page shows the picture no wider than it was drawn (720 <= 888), so it is never blown up.
        drawn = float(re.search(r'viewBox="0 0 ([\d.]+) ', read(BOARD[0])).group(1))
        tag = re.search(r'<img src="img/example-board-light\.svg"[^>]*>', read(PAGE)).group(0)
        shown = float(re.search(r'width="([\d.]+)"', tag).group(1))
        self.assertLessEqual(shown, drawn, tag)
        # And exactly the original 720 px, as at 69604a2 (#263), so #264's narrower 544 fails here.
        self.assertEqual(shown, 720, tag)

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

    def test_the_block_is_pinned_word_for_word(self):
        # #262: the rewrite left the block as it was on main; it stays exactly this.
        self.assertEqual(self.block, PINNED)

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
        # #262: the section is "Testing", a When | Who | What happens table, one row per tester. At prototype
        # level every push runs the full set, so the quick and full sets are no longer named here.
        part = section(read(PAGE), r"Testing", r"^#{2,3} ")
        self.assertTrue(part, "no 'Testing' heading")
        rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in part.splitlines()
                if l.startswith("|") and not set(l) <= set("|-: ")]
        self.assertLessEqual(len(rows), 5)
        self.assertEqual([c.lower() for c in rows[0]], ["when", "who", "what happens"])
        who = [r[1] for r in rows[1:]]
        self.assertEqual(who, ["Builder", "GitHub Actions", "Reviewer", "You"])
        for row in rows[1:]:
            self.assertTrue(all(row), row)
        table = "\n".join(" | ".join(r) for r in rows)
        for words in ("Every push", "PRD", "TDD", "What to look at"):
            self.assertIn(words, table, words)

    def test_a_docs_only_push_skips_the_browser_tests(self):
        # #264 (Decision 4 on #263): the prototype CI skips the browser tests on a push that changes only
        # docs, and the GitHub Actions row says so, so it no longer says every push runs them.
        part = section(read(PAGE), r"Testing", r"^#{2,3} ")
        row = next(l for l in part.splitlines() if "| GitHub Actions |" in l)
        self.assertRegex(row, r"only docs[^|]*skips the browser tests")
        template = " ".join(read("templates/ci-prototype-template.yml").replace("#", " ").split())
        self.assertIn("A change to docs only (LOG.md, README.md, CLAUDE.md, docs/) skips the browser tests", template)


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
    # #262: the row has a cell per column, some empty; the elapsed figure is its last cell.
    m = re.search(r"^\| \*\*Total\*\* \|.*\| \*\*about ([^*]+)\*\* \|\s*$", page, re.M)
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

    def test_the_readme_states_the_pages_hands_on_time(self):
        # #264: the "Try it" line's hands-on time is the page's "Your time" total, not "about an hour".
        header, _, total = step_table(read(PAGE))
        hands_on = minutes(total[header.index("Your time")])
        line = next(l for l in read("README.md").splitlines() if "](docs/example.md)" in l)
        self.assertRegex(line, r"about %d min(utes)? of your time" % hands_on)
        self.assertNotIn("an hour", line)

    def test_the_total_reader_refuses_a_page_without_the_row(self):
        self.assertEqual(elapsed_total("| **Total** | **about an hour** | **about 2½ hours** |"), "2½ hours")
        self.assertEqual(elapsed_total("| **Total** | **about an hour** | **about 1 h 45 min** |"), "1 h 45 min")
        self.assertEqual(elapsed_total("| **Total** | | **about an hour** | **about 1 h 45 min** |"), "1 h 45 min")
        self.assertIsNone(elapsed_total("| Total | an hour | 2 hours |"))


def table_rows(page):
    """The step table's rows as (step, elapsed), Total row left out. #262: Elapsed is the last column."""
    rows = []
    for line in page.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 3 and re.match(r"\d\. ", cells[0]):
            rows.append((cells[0], cells[-1]))
    return rows


def step_table_header(page):
    return next([c.strip() for c in l.strip().strip("|").split("|")] for l in page.splitlines()
                if l.startswith("| Step |"))


def step_table(page):
    """The step table as (header, rows, total). Rows are the lines between the header and the Total row,
    as lists of cells; total is the Total row's cells with the bold and any "about" taken off."""
    lines = page.splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("| Step |"))
    cells = lambda l: [c.strip() for c in l.strip().strip("|").split("|")]
    rows, total = [], None
    for line in lines[start + 2:]:
        if not line.startswith("|"):
            break
        if line.startswith("| **Total**"):
            total = [re.sub(r"^\*\*(?:about )?|\*\*$", "", c) for c in cells(line)]
            break
        rows.append(cells(line))
    return cells(lines[start]), rows, total


TIME_COLUMNS = ["Your time", "Elapsed"]


def mismatches(page):
    """The time columns whose rows don't add to the Total row, as (column, rows' sum, total). A row's
    empty cell counts as 0; a cell or a total that isn't a time is a mismatch (its value is None)."""
    header, rows, total = step_table(page)
    out = []
    for name in TIME_COLUMNS:
        i = header.index(name)
        values = [minutes(r[i]) if r[i] else 0 for r in rows]
        got = None if None in values else sum(values)
        want = minutes(total[i]) if total else None
        if got is None or want is None or got != want:
            out.append((name, got, want))
    return out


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
        # #262: the rewrite dropped the sentence that explained the 25 min between steps. #264 (Decision 4
        # on #263): a "Between steps" row, just before the Total, holds them, with no Your time.
        header, steps, _ = step_table(self.text)
        last = steps[-1]
        self.assertEqual(last[0], "Between steps")
        self.assertEqual(last[header.index("Your time")], "")
        self.assertEqual(minutes(last[header.index("Elapsed")]), total - rows)
        self.assertIn("from a real run", self.text)

    def test_the_minutes_reader(self):
        for text, want in [("15 min", 15), ("1 h 45 min", 105), ("about 1 h 45 min", 105), ("2 h", 120),
                           ("", None), ("2½ hours", None), ("an hour", None)]:
            self.assertEqual(minutes(text), want, text)

    def test_it_says_what_elapsed_means(self):
        # #262: the rewrite says it by its columns, your time and elapsed time side by side, not in a sentence.
        self.assertEqual(step_table_header(self.text), ["Step", "You type", "Your time", "Elapsed"])
        # #264: the Your time total is a figure in minutes (its sum is TimesAddUp's), not "about an hour".
        total = next(l for l in self.text.splitlines() if l.startswith("| **Total**"))
        self.assertNotIn("an hour", total)

    def test_the_old_estimate_is_gone(self):
        self.assertNotIn("2½", self.text)
        self.assertNotIn("2½", read("README.md"))


def render(rows, totals):
    """A step table with the given (your time, elapsed) rows, in minutes (None for an empty cell), and Total."""
    fmt = lambda m: "" if m is None else ("%d h %d min" % divmod(m, 60) if m >= 60 else "%d min" % m)
    lines = ["| Step | You type | Your time | Elapsed |", "|---|---|---|---|"]
    lines += ["| %d. Step | nothing | %s | %s |" % (i + 1, fmt(y), fmt(e)) for i, (y, e) in enumerate(rows)]
    lines.append("| **Total** | | **about %s** | **about %s** |" % (fmt(totals[0]), fmt(totals[1])))
    return "\n".join(lines) + "\n\nText after.\n"


class TimesAddUp(unittest.TestCase):
    """#264 (Decision 4 on #263, the human: "these don't add up"): each time column of the step table adds
    to its Total row, read from the table itself, so the two can't drift apart again."""

    def test_each_column_adds_to_its_total(self):
        self.assertEqual(mismatches(read(PAGE)), [])

    def test_the_check_refuses_a_table_that_doesnt_add_up(self):
        # Random-input check, both ways: a table whose totals are its sums passes; one off by any amount in
        # either column is refused, naming that column. The oracle is the generator's own sums.
        rng = random.Random(264)
        for _ in range(300):
            rows = [(rng.choice([None, rng.randint(1, 30)]), rng.randint(1, 40)) for _ in range(rng.randint(1, 9))]
            sums = [sum(r[i] or 0 for r in rows) for i in (0, 1)]
            self.assertEqual(mismatches(render(rows, sums)), [], rows)
            col = rng.randint(0, 1)
            off = sums[:]
            off[col] = max(0, off[col] + rng.choice([-1, 1]) * rng.randint(1, 30))
            if off[col] == sums[col]:
                off[col] += 1
            bad = mismatches(render(rows, off))
            self.assertEqual([b[0] for b in bad], [TIME_COLUMNS[col]], (rows, off))

    def test_a_total_in_words_is_refused(self):
        # The old Total, "about an hour", is no sum of anything.
        page = render([(10, 15), (5, 10)], [15, 25]).replace("**about 15 min**", "**about an hour**")
        self.assertEqual(mismatches(page), [("Your time", 15, None)])


class Ending(unittest.TestCase):
    """#238: the example ends with "the example is done", the live site's link and what's optional (finding 5)."""
    SITE = "https://<your login>.github.io/random-quote/"

    def setUp(self):
        self.text = read(PAGE)
        self.last = section(self.text, r"Step 7")
        self.block = fenced(section(self.text, r"Step 1"), "text")[0]

    def test_the_last_step_ends_the_example(self):
        # #262: the last step's "Done when" names the ending; the site's address is given at step 5.
        self.assertTrue(self.last)
        done = next(l for l in self.last.splitlines() if l.startswith("**Done when:**"))
        self.assertTrue(in_order(done, ["the example is done", "live site"]), done)
        self.assertIn(self.SITE, section(self.text, r"Step 5"))

    def test_the_ending_starts_no_grooming(self):
        self.assertIn("doesn't start a next round", self.last)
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
        # #262: the last step no longer repeats it; it points back to the block's last line.
        self.assertIn("your block's last line", self.last)

    def test_the_setup_pr_carries_the_ending_into_claude_md(self):
        # Review item 3 on #245: the reader can check the ending landed in CLAUDE.md through the Setup PR.
        # #262: the rewritten step 1 no longer says the Setup PR carries the ending (a Decision on the PR).
        # What is left: the block asks for the ending to be kept in CLAUDE.md, and step 1 opens the Setup PR.
        step1 = section(self.text, r"Step 1")
        self.assertTrue(any("Opens a PR called \"Setup\"" in l for l in step1.splitlines()), step1[-400:])
        self.assertIn("How the example ends, to keep in the project's CLAUDE.md:", self.block)

    def test_the_round_leaves_no_history_for_later(self):
        # #262: the rewritten last step no longer names the Build entry (a Decision on the PR); the build
        # skill still writes it (next test). What is left here: the page leaves no history step to the reader.
        self.assertNotIn("HISTORY", self.text)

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
        # #262: the rewrite marks no step, so there is nothing to explain (a Decision on the PR). If a marker
        # comes back, it must be explained before its first use.
        text = read(PAGE)
        if MARK not in text:
            self.assertNotIn("Steps marked", text)
            return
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
