"""Tests for #258: the README's opening, track record and key ideas match the picture. Run from the repo root:
python3 -m unittest discover -s scripts -t scripts -p test_readme_opening.py

The picture (#256) shows the requirements coming from the human, so the opening no longer says Claude
writes them. "Who it's for" repeated the opening and the key ideas, so it goes; its last line, the track
record, stays on its own under the picture. The wording is Luke's (card #258) and is checked exactly.
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

OPENING = ("**A Claude Code plugin that builds software with a small team of AI agents.** You describe what "
           "you want to build, plus any technical requirements. The agents write the product spec, the "
           "design, the tests and the code, and a second agent reviews every change. You approve the plans "
           "and merge the code.")
TRACK_RECORD = ("apb has been in use since July 2026. It built [hornof.org](https://hornof.org), eclipse-sim "
                "and apb itself.")
KEY_IDEAS = [
    "**Three roles, three agents.** An orchestrator runs the project, a builder writes the code, a reviewer "
    "checks it. The builder never reviews its own work.",
    "**You hold the gates.** You approve the PRD, the TDD and every merge.",
    "**GitHub is the memory.** Cards, pull requests and comments hold the state. Nothing important lives "
    "only in a chat.",
    "**Tests come first.** The builder writes tests before code, and GitHub's CI runs them.",
    "**Claude asks only when it's necessary.** It decides the small things and tells you what it decided "
    "(you can overturn any of them).",
    "**Thin by design.** apb adds a small layer on top of Claude Code and GitHub. It uses their features, "
    "benefits from their improvements, and doesn't require learning a new tool.",
]


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def headings(text):
    return [line[3:].strip() for line in text.splitlines() if line.startswith("## ")]


def section(text, name):
    m = re.search(r"^## %s\n(.*?)(?=^## |\Z)" % re.escape(name), text, re.S | re.M)
    return m.group(1) if m else ""


def blocks(text):
    """The README's non-blank lines, in order."""
    return [l for l in text.splitlines() if l.strip()]


class Opening(unittest.TestCase):
    def setUp(self):
        self.lines = blocks(read("README.md"))

    def test_the_paragraph_under_the_title_is_lukes_wording(self):
        self.assertTrue(self.lines[0].startswith("# "), self.lines[0])
        self.assertEqual(self.lines[1], OPENING)

    def test_it_appears_once(self):
        self.assertEqual(read("README.md").count(OPENING), 1)

    def test_the_old_opening_is_gone(self):
        readme = read("README.md")
        for old in ("small engineering team", "Claude writes the requirements", "Nothing merges without you"):
            self.assertNotIn(old, readme, old)


class TrackRecord(unittest.TestCase):
    def setUp(self):
        self.readme = read("README.md")
        self.lines = blocks(self.readme)

    def test_who_its_for_is_gone(self):
        self.assertNotIn("Who it's for", headings(self.readme))
        self.assertNotIn("Who it's for", self.readme)

    def test_the_track_record_sits_alone_under_the_picture(self):
        # Oracle: the picture's closing tag and the next heading, not the line's own index.
        i = self.lines.index(TRACK_RECORD)
        self.assertEqual(self.lines[i - 1].strip(), "</p>")
        self.assertEqual(self.lines[i + 1], "## How a project runs")
        self.assertEqual(self.readme.count(TRACK_RECORD), 1)

    def test_nothing_else_sits_between_the_picture_and_how_a_project_runs(self):
        start = self.lines.index("</p>")
        end = self.lines.index("## How a project runs")
        self.assertEqual(self.lines[start + 1:end], [TRACK_RECORD])


class PrdRow(unittest.TestCase):
    # Added to #258 by Luke (Dec 3): the table's PRD row says "product spec", like the opening.
    def test_the_prd_row_says_product_spec(self):
        rows = [l for l in blocks(section(read("README.md"), "How a project runs")) if l.startswith("| **PRD**")]
        self.assertEqual(rows, ["| **PRD** | `/apb:prd` | Writes the product spec, with clickable mock-ups | "
                                "Approve by merging |"])


class KeyIdeas(unittest.TestCase):
    def test_the_six_bullets_are_lukes_wording_in_order(self):
        body = section(read("README.md"), "Key ideas")
        self.assertTrue(body, "README.md has no '## Key ideas' section")
        bullets = [l[2:] for l in blocks(body) if l.startswith("- ")]
        self.assertEqual(bullets, KEY_IDEAS)
        # Nothing but the six bullets in the section.
        self.assertEqual(len(blocks(body)), len(KEY_IDEAS))


if __name__ == "__main__":
    unittest.main()
