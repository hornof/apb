"""Tests for #262: the four docs a first-time user reads, checked by their structure. Run from the repo root:
python3 -m unittest discover -s scripts -t scripts -p test_reader_docs.py

The README, the example, the collaborator guide and the reference were rewritten by the human and the
advisor outside the repo and copied in word for word. As #260 did for the README, these checks pin no
sentence, so the docs can be reworded later without a test change. They check:
- each doc's sections are there, in order;
- every relative link and every picture resolves, and an anchor names a heading in its target;
- a picture with a dark form has a light one, and every picture has alt text;
- the install commands and every `/apb:<name>` command are real;
- the reference lists every skill, agent, hook and script in the repo, and names nothing that isn't there;
- none of them uses the level's old name.

Oracles: the section lists below are written from the copied docs as the card settled them; the repo's
own folders are the oracle for the reference's lists, and the file system for links and pictures.
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = {
    "README.md": ["How a project runs", "Two levels", "Try it", "Learn more"],
    "docs/example.md": ["Before you start", "How to read this page", "What you'll use", "Step 1: Setup, `/apb:setup`",
                        "Step 2: PRD, `/apb:prd`", "Step 3: TDD, `/apb:tdd`", "Step 4: Cards, `/apb:cards`",
                        "Step 5: Tests and hosting, `/apb:build`", "Step 6: Card 1, the quote page, live",
                        "Step 7: Card 2, the \"Another quote\" button", "Testing", "What a real project adds",
                        "When you're done"],
    "docs/collaborator-guide.md": ["The steps"],
    "docs/reference.md": ["How apb checks quality", "How the orchestrator and the agents talk", "Where a project lives",
                          "What's in the box"],
}
INSTALL = ["claude plugin marketplace add hornof/apb", "claude plugin install apb@apb"]


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def prose(text):
    """The text outside fenced code blocks."""
    return re.sub(r"^```.*?^```", "", text, flags=re.S | re.M)


def headings(text, level="## "):
    return [l[len(level):].strip() for l in prose(text).splitlines() if l.startswith(level)]


def slug(heading):
    """GitHub's anchor for a heading: lower case, punctuation dropped, spaces to dashes."""
    return re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")


def links(text):
    """Every markdown link target outside code."""
    return re.findall(r"\]\(([^)\s]+)\)", prose(text))


def pictures(text):
    """Every picture path, from <img src> and <source srcset>."""
    return re.findall(r'(?:src|srcset)="([^"]+)"', text)


def table_paths(text, heading):
    """The backticked paths in the first column of the tables under a ### heading."""
    m = re.search(r"^### %s\n(.*?)(?=^##|\Z)" % re.escape(heading), text, re.S | re.M)
    out = []
    for line in (m.group(1) if m else "").splitlines():
        if line.startswith("| `"):
            out += re.findall(r"`([^`]+)`", line.split("|")[1])
    return out


class Sections(unittest.TestCase):
    def test_each_doc_has_its_sections_in_order(self):
        for rel, want in DOCS.items():
            heads = headings(read(rel))
            where = [heads.index(h) if h in heads else -1 for h in want]
            self.assertNotIn(-1, where, "%s: %s" % (rel, [h for h, i in zip(want, where) if i < 0]))
            self.assertEqual(where, sorted(where), rel)

    def test_each_doc_has_one_title(self):
        for rel in DOCS:
            titles = [l for l in prose(read(rel)).splitlines() if l.startswith("# ")]
            self.assertEqual(len(titles), 1, rel)

    def test_the_order_check_refuses_a_swap(self):
        # The check above, run on hand-built headings: a swapped pair is refused.
        want = ["A", "B", "C"]
        for heads, ok in ((["A", "B", "C"], True), (["B", "A", "C"], False), (["A", "C"], False)):
            where = [heads.index(h) if h in heads else -1 for h in want]
            self.assertEqual(-1 not in where and where == sorted(where), ok, heads)


class LinksAndPictures(unittest.TestCase):
    def test_every_relative_link_resolves(self):
        for rel in DOCS:
            here = os.path.dirname(os.path.join(ROOT, rel))
            for target in links(read(rel)):
                if target.startswith(("http://", "https://", "mailto:")):
                    continue
                path, _, anchor = target.partition("#")
                full = os.path.normpath(os.path.join(here, path)) if path else os.path.join(ROOT, rel)
                self.assertTrue(os.path.exists(full), "%s: %s" % (rel, target))
                if anchor and full.endswith(".md"):
                    with open(full, encoding="utf-8") as f:
                        slugs = {slug(h) for h in headings(f.read())}
                    self.assertIn(anchor, slugs, "%s: %s" % (rel, target))

    def test_every_picture_resolves(self):
        for rel in DOCS:
            here = os.path.dirname(os.path.join(ROOT, rel))
            for path in pictures(read(rel)):
                self.assertTrue(os.path.isfile(os.path.join(here, path)), "%s: %s" % (rel, path))

    def test_every_picture_has_alt_text(self):
        for rel in DOCS:
            for tag in re.findall(r"<img [^>]*>", read(rel)):
                self.assertRegex(tag, r'alt="[^"]{10,}"', "%s: %s" % (rel, tag))

    def test_a_dark_picture_has_its_light_form(self):
        for rel in DOCS:
            for block in re.findall(r"<picture>(.*?)</picture>", read(rel), re.S):
                dark = re.findall(r'prefers-color-scheme: dark\)" srcset="([^"]+)"', block)
                light = re.findall(r'<img src="([^"]+)"', block)
                self.assertEqual(len(dark), 1, rel)
                self.assertEqual(len(light), 1, rel)
                self.assertEqual(dark[0].replace("-dark.", "-light."), light[0], rel)

    def test_every_new_picture_is_used(self):
        # Both directions: each picture in docs/img is shown by a reader doc.
        shown = set()
        for rel in DOCS:
            here = os.path.dirname(os.path.join(ROOT, rel))
            shown |= {os.path.normpath(os.path.join(here, p)) for p in pictures(read(rel))}
        for name in os.listdir(os.path.join(ROOT, "docs", "img")):
            self.assertIn(os.path.join(ROOT, "docs", "img", name), shown, name)


class Commands(unittest.TestCase):
    def test_the_install_commands_are_there(self):
        for rel in ("README.md", "docs/collaborator-guide.md"):
            text = read(rel)
            for cmd in INSTALL:
                self.assertIn(cmd, text, "%s: %s" % (rel, cmd))

    def test_every_apb_command_is_a_skill(self):
        skills = set(os.listdir(os.path.join(ROOT, "skills")))
        for rel in DOCS:
            for name in re.findall(r"/apb:([a-z]+)", read(rel)):
                self.assertIn(name, skills, "%s: /apb:%s" % (rel, name))

    def test_the_readme_names_each_command_the_reader_types(self):
        # The four the example's reader types, and the one for later: each in the README's table or text.
        text = read("README.md")
        for name in ("setup", "prd", "tdd", "build", "autobuild"):
            self.assertIn("`/apb:%s`" % name, text, name)


class ReferenceLists(unittest.TestCase):
    def setUp(self):
        self.text = read("docs/reference.md")

    def test_every_skill_is_listed_and_every_listed_skill_exists(self):
        listed = table_paths(self.text, "Skills")
        real = sorted("skills/" + n for n in os.listdir(os.path.join(ROOT, "skills"))
                      if os.path.isfile(os.path.join(ROOT, "skills", n, "SKILL.md")))
        self.assertEqual(sorted(listed), real)

    def test_every_agent_is_listed(self):
        listed = table_paths(self.text, "Agents")
        real = sorted("agents/" + n[:-3] for n in os.listdir(os.path.join(ROOT, "agents")) if n.endswith(".md"))
        self.assertEqual(sorted(listed), real)

    def test_every_hook_and_script_is_listed_and_exists(self):
        for top in ("hooks", "scripts"):
            listed = table_paths(self.text, top.capitalize())
            real = sorted("%s/%s" % (top, n) for n in os.listdir(os.path.join(ROOT, top))
                          if n.endswith(".py") and not n.startswith("test_"))
            self.assertEqual(sorted(listed), real, top)

    def test_the_paths_reader_refuses_a_missing_table(self):
        self.assertEqual(table_paths("### Skills\n\nno table\n", "Skills"), [])
        self.assertEqual(table_paths("### Skills\n| `a`, `b` | x |\n", "Skills"), ["a", "b"])


class OldName(unittest.TestCase):
    def test_no_reader_doc_uses_the_old_level_name(self):
        # #262: the heavier level is called production.
        for rel in DOCS:
            self.assertNotRegex(read(rel), r"[Cc]ommercial", rel)

    def test_the_readme_names_both_levels(self):
        heads = [l for l in read("README.md").splitlines() if l.startswith("| | Prototype")]
        self.assertEqual(len(heads), 1, heads)
        self.assertIn("Production", heads[0])


if __name__ == "__main__":
    unittest.main()
