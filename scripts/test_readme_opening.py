"""Tests for the README's opening, the line under the picture, the PRD row and the key ideas. Run from the
repo root: python3 -m unittest discover -s scripts -t scripts -p test_readme_opening.py

#258 set the wording and checked it exactly. #260 shortened it again and made these checks structural, so
the README can be reworded without a test change: one bold-led paragraph under the title, a single line
between the picture and "How a project runs", a PRD row in that table, and a "Key ideas" list whose
bullets each start with a bold label. No check here pins a sentence. "Where a project lives" moved to
docs/reference.md (#260); the last class checks it there.

#262 copied in the human's and the advisor's rewrite: the key ideas are no longer a "## Key ideas" section
but a list under the picture, introduced by one line that ends with a colon, with a line of prose after it,
all before "How a project runs". The checks follow that shape and still pin no sentence.
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOW_IT_RUNS = "How a project runs"
WHERE = "Where a project lives"
REFERENCE = "docs/reference.md"
# A paragraph or bullet that opens with a bold label: "**Label.** text". The label holds no asterisk and
# ends inside the bold; some text follows it.
BOLD_LED = re.compile(r"^\*\*[^*\s][^*]*\*\*\s+\S")


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def headings(text):
    return [line[3:].strip() for line in text.splitlines() if line.startswith("## ")]


def section(text, name):
    m = re.search(r"^## %s\n(.*?)(?=^## |\Z)" % re.escape(name), text, re.S | re.M)
    return m.group(1) if m else ""


def blocks(text):
    """The non-blank lines, in order."""
    return [l for l in text.splitlines() if l.strip()]


def paragraphs(text):
    """The blank-line-separated blocks, each as a list of its lines."""
    return [p.splitlines() for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]


def table(body):
    """The rows of the first markdown table in `body`, as lists of cells, header first."""
    rows = [l.strip() for l in body.splitlines() if l.strip().startswith("|")]
    cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows]
    return [c for c in cells if not all(re.fullmatch(r":?-+:?", x) for x in c)]


def is_prose(line):
    """A plain line of text: not a heading, a table row, a list item, an HTML tag or a code fence."""
    s = line.strip()
    return bool(s) and not s.startswith(("#", "|", "- ", "* ", "<", "```"))


class Opening(unittest.TestCase):
    def setUp(self):
        self.readme = read("README.md")
        self.paras = paragraphs(self.readme)

    def test_the_title_comes_first(self):
        self.assertEqual(len(self.paras[0]), 1, self.paras[0])
        self.assertTrue(self.paras[0][0].startswith("# "), self.paras[0])

    def test_one_bold_led_paragraph_sits_under_the_title(self):
        opening = self.paras[1]
        self.assertEqual(len(opening), 1, "the opening is one paragraph on one line: %r" % opening)
        self.assertRegex(opening[0], BOLD_LED)
        # Only one paragraph before the picture.
        self.assertTrue(self.paras[2][0].startswith("<p"), self.paras[2])

    def test_its_bold_lead_appears_once(self):
        lead = re.match(r"^\*\*[^*]+\*\*", self.paras[1][0]).group(0)
        self.assertEqual(self.readme.count(lead), 1, lead)

    def test_the_old_opening_is_gone(self):
        readme = read("README.md")
        for old in ("small engineering team", "Claude writes the requirements", "Nothing merges without you"):
            self.assertNotIn(old, readme, old)

    def test_who_its_for_is_gone(self):
        self.assertNotIn("Who it's for", headings(self.readme))
        self.assertNotIn("Who it's for", self.readme)


def under_the_picture():
    """The non-blank lines between the picture's closing tag and "How a project runs"."""
    lines = blocks(read("README.md"))
    # Oracle: the picture's closing tag and the next heading, not the lines' own indexes.
    return lines[lines.index("</p>") + 1:lines.index("## " + HOW_IT_RUNS)]


class UnderThePicture(unittest.TestCase):
    def setUp(self):
        self.between = under_the_picture()

    def test_a_single_line_sits_between_the_picture_and_how_a_project_runs(self):
        # #262: a line that introduces the key ideas, their list, then one line of prose. Nothing else:
        # no heading, table, picture or code between the picture and the table.
        self.assertGreaterEqual(len(self.between), 3, self.between)
        self.assertTrue(is_prose(self.between[0]), self.between[0])
        self.assertTrue(self.between[0].endswith(":"), self.between[0])
        self.assertTrue(is_prose(self.between[-1]), self.between[-1])
        for line in self.between[1:-1]:
            self.assertTrue(line.startswith("- "), line)


class PrdRow(unittest.TestCase):
    def test_the_table_has_a_prd_row_with_its_command(self):
        rows = table(section(read("README.md"), HOW_IT_RUNS))
        self.assertTrue(rows, "README.md has no table under '## %s'" % HOW_IT_RUNS)
        prd = [r for r in rows[1:] if r[0].replace("*", "").strip() == "PRD"]
        self.assertEqual(len(prd), 1, rows)
        self.assertEqual(len(prd[0]), len(rows[0]), prd[0])
        self.assertIn("`/apb:prd`", prd[0])
        # Claude's cell says what it does.
        self.assertTrue(prd[0][2], prd[0])


class KeyIdeas(unittest.TestCase):
    # #262: the key ideas are the list under the picture, not a section of their own.
    def setUp(self):
        self.body = "\n".join(l for l in under_the_picture() if l.startswith("- "))

    def test_the_section_is_a_list_and_nothing_else(self):
        self.assertNotIn("Key ideas", headings(read("README.md")))
        lines = blocks(self.body)
        self.assertGreaterEqual(len(lines), 2, lines)
        for line in lines:
            self.assertTrue(line.startswith("- "), line)
        # The list is one block: its bullets are next to each other under the picture.
        between = under_the_picture()
        first = between.index(lines[0])
        self.assertEqual(between[first:first + len(lines)], lines)

    def test_each_bullet_starts_with_a_bold_label(self):
        for line in blocks(self.body):
            self.assertRegex(line[2:], BOLD_LED, line)

    def test_no_two_bullets_share_a_label(self):
        labels = [re.match(r"\*\*([^*]+)\*\*", l[2:]).group(1) for l in blocks(self.body)
                  if BOLD_LED.match(l[2:])]
        self.assertEqual(len(labels), len(set(labels)), labels)


class WhereAProjectLives(unittest.TestCase):
    # #260: the table moved, unchanged, from the README to a section of the same name in docs/reference.md.
    def test_the_readme_no_longer_has_it(self):
        self.assertNotIn(WHERE, headings(read("README.md")))

    def test_the_reference_has_it_with_its_table(self):
        reference = read(REFERENCE)
        self.assertIn(WHERE, headings(reference))
        rows = table(section(reference, WHERE))
        self.assertEqual([h.lower() for h in rows[0]], ["place", "what's there"])
        self.assertGreaterEqual(len(rows), 2, rows)
        for row in rows[1:]:
            self.assertEqual(len(row), 2, row)
            self.assertTrue(all(row), row)

    def test_the_readme_links_the_reference(self):
        self.assertIn("](%s)" % REFERENCE, read("README.md"))


class TheChecksCatchBreakage(unittest.TestCase):
    """The structural checks refuse the broken shapes #260 names. Oracle: hand-built bad lines."""

    def test_bold_led_refuses_a_bullet_without_a_bold_label(self):
        for text in ("Thin by design. apb adds a layer.", "**Thin by design.**", "*Thin.* text",
                     "** Thin.** text", "Thin **by design.** text"):
            self.assertIsNone(BOLD_LED.match(text), text)
        for text in ("**Thin by design.** apb adds a layer.", "**A software factory.** You describe."):
            self.assertIsNotNone(BOLD_LED.match(text), text)

    def test_is_prose_refuses_what_is_not_a_line_of_text(self):
        for line in ("## Heading", "| a | b |", "- bullet", "<p>", "```bash", "   "):
            self.assertFalse(is_prose(line), line)
        self.assertTrue(is_prose("apb has been in use since July 2026."))


if __name__ == "__main__":
    unittest.main()
