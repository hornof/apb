"""Tests for #198: the start-to-finish example, docs/example.md. Run from the repo root:
python3 -m unittest discover -s scripts -t scripts -p test_example_doc.py

Luke settled the scope on Dec 1: a one-page static site in a new public repo of the reader's own, hosted
free on GitHub Pages, from /apb:setup through the PRD, the TDD, the cards, the setup card (CI and Pages,
#215), and one card built, reviewed and merged. Claude's own GitHub account is skipped, and the page says what a real
project adds. It states about an hour hands-on and the total elapsed time. No advisor. The README links it.

The page quotes what Claude says at each step, so a reader can tell they are on track. The skills are the
oracle for those words: every hand-off line and every question the page quotes must appear in a skill
or the playbook word for word, so a change to a skill that the page didn't follow fails here.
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
    "skills/setup/SKILL.md": ["is that right?",
                              "What's the project called, and what does it do in one sentence?"],
    "skills/prd/SKILL.md": ["What you need to know", "What you need to decide",
                            "1 thing for you to do right now: say yes to PR #N, or what to change."],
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

    def test_one_card_only(self):
        self.assertIn("Build only the top card", self.text)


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
        # #215: CI and hosting moved from the TDD step to the setup card, the first card built.
        setup = re.search(r"^## [^\n]*setup card[^\n]*`/apb:build`.*?(?=^## )", self.text, re.S | re.M)
        self.assertIsNotNone(setup)
        for word in ("CI", "GitHub Pages", "full-tests"):
            self.assertIn(word, setup.group(0), word)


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
