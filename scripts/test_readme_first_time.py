"""Tests for #197: the README gets a first-time user from install to the example. Run from the repo root:
python3 -m unittest discover -s scripts -t scripts -p test_readme_first_time.py

The reader has never seen apb. From the README alone they install it and find the start-to-finish
example. So the README opens with that path (what you need, install, the commands in order, the
example) and keeps its reference sections below it. The commands are the names settled in #98. The
advisor stays out, apart from one line saying an optional second reviewer can read the coordination
issue (Luke on #25, Dec 1). The example is card #198: until it is built, one marked line holds its place.

Since #254 the README is the short version Luke approved, and the reference is docs/reference.md. Each
fact the old README held is checked where it now lives (Decision 6 a on PR #255): the README where it has
an equivalent, otherwise the doc that says it, with a check that the README doesn't contradict it.
"""
import hashlib
import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# The first-time path, in the order a newcomer reads it, then the first reference section.
WHAT_YOU_NEED = "What you need"
INSTALL = "Install"
FIRST_PROJECT = "Your first project"
EXAMPLE = "The start-to-finish example"
REFERENCE = "The process"
# Since #254 the install commands and the example link sit together under one heading.
TRY_IT = "Try it"
HOW_IT_RUNS = "How a project runs"
LEARN_MORE = "Learn more"
REFERENCE_DOC = "docs/reference.md"
PROCESS = "The process"
PLAYBOOK_PROCESS = "The steps"
EXAMPLE_DOC = "docs/example.md"
# The reference sections other tests read; each stays, below the first-time path.
REFERENCE_SECTIONS = ["The process", "How apb checks quality", "How the orchestrator and the agents talk",
                      "What's in the box"]
# The line that holds the example's place until #198 links it. #198 replaces it with the link.
PLACEHOLDER = ("Placeholder for #198: the example is being written, and its link goes here "
               "([#198](https://github.com/hornof/apb/issues/198)).")
# The order a project goes through the skills (the playbook's process), the oracle for the steps.
ORDER = ["setup", "prd", "tdd", "cards", "build"]


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def headings(text):
    return [line[3:].strip() for line in text.splitlines() if line.startswith("## ")]


def section(text, name):
    m = re.search(r"^## %s\n(.*?)(?=^## |\Z)" % re.escape(name), text, re.S | re.M)
    return m.group(1) if m else ""


def first_time(text):
    """Everything above the first reference section: what a newcomer reads before the reference."""
    m = re.search(r"^## %s\n" % re.escape(REFERENCE), text, re.M)
    return text[:m.start()] if m else text


def skills():
    return sorted(n for n in os.listdir(os.path.join(ROOT, "skills"))
                  if os.path.isfile(os.path.join(ROOT, "skills", n, "SKILL.md")))


def table(body):
    """The rows of the first markdown table in `body`, as lists of cells, header first."""
    rows = [l.strip() for l in body.splitlines() if l.strip().startswith("|")]
    cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows]
    return [c for c in cells if not all(re.fullmatch(r":?-+:?", x) for x in c)]


class Order(unittest.TestCase):
    # Since #254 (Decision 6 a on PR #255) the README is the short first-time path: what apb is, how a
    # project runs, then "Try it" (needs, install, the example), and last "Learn more", which links the
    # reference. The old headings are gone; the same facts are checked where they now live.
    def setUp(self):
        self.names = headings(read("README.md"))

    def test_the_first_time_path_comes_first_in_order(self):
        path = [HOW_IT_RUNS, TRY_IT, LEARN_MORE]
        for name in path:
            self.assertIn(name, self.names)
        # The path in order, and nothing after it: the pointer to the reference is the last section.
        self.assertEqual([n for n in self.names if n in path], path)
        self.assertEqual(self.names[-2:], [TRY_IT, LEARN_MORE])

    def test_the_reference_sections_stay_below_it(self):
        # The three moved sections live in docs/reference.md, and the whole process in the playbook's
        # "The steps"; the README keeps none of them above the first-time path and links both below it.
        reference = headings(read(REFERENCE_DOC))
        for name in REFERENCE_SECTIONS:
            if name == PROCESS:
                self.assertIn(PLAYBOOK_PROCESS, headings(read("docs/playbook.md")))
            else:
                self.assertIn(name, reference, name)
            self.assertNotIn(name, self.names, name)
        readme = read("README.md")
        for target in ("(%s)" % REFERENCE_DOC, "(docs/playbook.md)"):
            self.assertIn(target, section(readme, LEARN_MORE), target)
            self.assertNotIn(target, readme[:readme.index("## %s\n" % TRY_IT)], target)


class WhatYouNeed(unittest.TestCase):
    def test_names_claude_code_github_and_gh(self):
        # "What you need" is now the first paragraph of "Try it".
        body = section(read("README.md"), TRY_IT)
        for word in ("Claude Code", "GitHub", "`gh`"):
            self.assertIn(word, body, word)


class Install(unittest.TestCase):
    def setUp(self):
        self.body = section(read("README.md"), TRY_IT)
        market = json.loads(read(".claude-plugin/marketplace.json"))
        self.market = market["name"]
        self.plugin = market["plugins"][0]["name"]

    def test_gives_the_commands_the_marketplace_file_implies(self):
        # Oracle: the marketplace file's own names, not the README's.
        self.assertIn("claude plugin marketplace add hornof/apb", self.body)
        self.assertIn("claude plugin install %s@%s" % (self.plugin, self.market), self.body)

    def test_the_collaborator_guide_gives_the_same_commands(self):
        guide = read("docs/collaborator-guide.md")
        for line in ("claude plugin marketplace add hornof/apb", "claude plugin install apb@apb"):
            self.assertIn(line, guide)
            self.assertIn(line, self.body)


class FirstProject(unittest.TestCase):
    def setUp(self):
        self.readme = read("README.md")
        self.body = section(self.readme, FIRST_PROJECT)

    def test_names_every_skill_as_a_command(self):
        # Oracle: the skills folder. Since #254 the README names only the commands the human types;
        # the start-to-finish example, which the README sends every newcomer to, names every one.
        example = read(EXAMPLE_DOC)
        for name in skills():
            self.assertIn("`/apb:%s`" % name, example, name)
        # The README doesn't contradict it: test_names_no_command_without_a_skill below.

    def test_names_no_command_without_a_skill(self):
        for name in re.findall(r"/apb:([a-z]+)", self.readme):
            self.assertIn(name, skills(), name)

    def test_the_steps_follow_the_process(self):
        # The example's step headings give every step in process order, `/apb:cards` included.
        steps = [h for h in headings(read(EXAMPLE_DOC)) if h.startswith("Step ")]
        text = "\n".join(steps)
        where = [text.find("`/apb:%s`" % name) for name in ORDER]
        self.assertNotIn(-1, where, ORDER)
        self.assertEqual(where, sorted(where))
        # The README's "How a project runs" table gives the commands the human types in the same order;
        # cards is not typed (Claude runs it on its own), so the table leaves it out.
        rows = table(section(self.readme, HOW_IT_RUNS))
        self.assertEqual([h.lower() for h in rows[0][:2]], ["phase", "you type"])
        typed = [re.findall(r"`/apb:([a-z]+)`", r[1]) for r in rows[1:]]
        typed = [t[0] for t in typed if t]
        self.assertEqual(typed, [n for n in ORDER if n != "cards"])

    def test_a_teammate_is_sent_to_the_collaborator_guide(self):
        self.assertIn("(docs/collaborator-guide.md)", first_time(self.readme))


ISSUE_198 = "https://github.com/hornof/apb/issues/198"


def example_problems(body):
    """What is wrong with the example section: [] when it holds exactly one of the placeholder or a link
    to the example. The link may be relative (it must exist, without any #fragment) or external, such
    as the example's own repo. The #198 issue link inside the placeholder doesn't count as one."""
    links = [t for t in re.findall(r"\]\(([^)\s]+)\)", body) if t != ISSUE_198]
    held = body.count(PLACEHOLDER)
    problems = []
    # Exactly one of the two: a placeholder next to a link means #198 forgot to remove it.
    if held > 1 or (held == 1) == bool(links):
        problems.append("placeholder %d time(s), links %r" % (held, links))
    for target in links:
        if target.startswith(("http://", "https://")):
            continue
        if not os.path.exists(os.path.join(ROOT, target.split("#")[0])):
            problems.append("missing: %s" % target)
    return problems


class Example(unittest.TestCase):
    def setUp(self):
        self.body = section(read("README.md"), TRY_IT)

    def test_links_the_example_or_holds_its_place(self):
        self.assertEqual(example_problems(self.body), [])

    def test_the_check_accepts_each_way_198_can_fill_it_in(self):
        for link in ("https://github.com/hornof/apb-example", "docs/playbook.md",
                     "docs/playbook.md#the-process"):
            self.assertEqual(example_problems("Run [the example](%s).\n" % link), [], link)

    def test_the_check_refuses_each_wrong_state(self):
        external = "Run [the example](https://github.com/hornof/apb-example).\n"
        for body in ("Nothing here yet.\n",                        # neither
                     PLACEHOLDER + "\n" + external,                 # both
                     PLACEHOLDER + "\n" + PLACEHOLDER + "\n",       # placeholder twice
                     "Run [the example](docs/no-such-example.md).\n",
                     "Run [the example](docs/no-such-example.md#start).\n"):
            self.assertNotEqual(example_problems(body), [], body)

    def test_the_placeholder_is_its_own_line(self):
        lines = [l for l in self.body.splitlines() if PLACEHOLDER in l]
        for line in lines:
            self.assertEqual(line.strip(), PLACEHOLDER)


class Advisor(unittest.TestCase):
    def setUp(self):
        self.readme = read("README.md")

    def test_the_advisor_is_left_out(self):
        self.assertNotIn("advisor", self.readme.lower())
        self.assertNotIn("cowork", self.readme.lower())

    def test_one_line_names_the_optional_second_reviewer(self):
        # Since #254 the README leaves the optional second reader out. The coordination issue's own
        # first comment, which setup step 5h writes into every project, names it in one sentence.
        m = re.search(r"\"(This is the project's coordination issue[^\"]*)\"", read("skills/setup/SKILL.md"))
        self.assertIsNotNone(m)
        body = m.group(1)
        lines = [s for s in re.split(r"(?<=[.!?])\s+", body) if "second" in s.lower()]
        self.assertEqual(len(lines), 1, lines)
        self.assertIn("optional", lines[0].lower())
        self.assertIn("coordination issue", body)
        # The README doesn't contradict it: any line on a second reviewer or advisor says optional.
        for line in self.readme.splitlines():
            if "second reviewer" in line.lower() or "advisor" in line.lower():
                self.assertIn("optional", line.lower(), line)


class Links(unittest.TestCase):
    def test_every_relative_link_resolves(self):
        targets = re.findall(r"\]\(([^)\s]+)\)", read("README.md"))
        self.assertTrue(targets)
        for target in targets:
            if target.startswith(("http://", "https://", "#")):
                continue
            self.assertTrue(os.path.exists(os.path.join(ROOT, target.split("#")[0])), target)

    def test_every_anchor_names_a_heading(self):
        readme = read("README.md")
        slugs = {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in headings(readme)}
        for anchor in re.findall(r"\]\(#([^)]+)\)", readme):
            self.assertIn(anchor, slugs, anchor)


class Picture(unittest.TestCase):
    # #256: the newer picture (approved Dec 2) shows that Claude runs all six steps and which input the
    # PRD and TDD take. Its alt text says the same in words, for a reader who can't see it.
    ALT = ("How an apb project runs. Claude runs six steps. Once per project: Setup, the PRD, which takes "
           "your idea and which you approve, and the TDD, which takes your requirements and which you "
           "approve. Then, for each card: Build, Review, which ends when you merge, and Deploy.")
    FILES = ["docs/img/how-apb-works-light.svg", "docs/img/how-apb-works-dark.svg"]
    # SHA-256 of the files approved on Dec 2 (PR #257 review), with the Requirements pill's outline made solid
    # on Dec 3 (#267): any other bytes are not the approved picture.
    APPROVED = {
        "docs/img/how-apb-works-light.svg": "97e446c14c99ad9e3fd99ae6c72a76a95533e592a133c29bd2ce225410df2b92",
        "docs/img/how-apb-works-dark.svg": "072f6448f193273962cb97ca4fcc9df4cc11e40480a03ba7226b7bf8406ed7f6",
    }

    def test_each_file_is_the_approved_one_byte_for_byte(self):
        for rel, digest in self.APPROVED.items():
            with open(os.path.join(ROOT, rel), "rb") as f:
                self.assertEqual(hashlib.sha256(f.read()).hexdigest(), digest, rel)

    def test_the_alt_text_says_what_the_picture_shows(self):
        # #276: the banner is a second <img>; this checks the one that shows this picture.
        alts = re.findall(r'<img src="docs/img/how-apb-works-light\.svg"[^>]*alt="([^"]*)"', read("README.md"))
        self.assertEqual(alts, [self.ALT])

    def test_the_readme_uses_both_files(self):
        readme = read("README.md")
        self.assertIn('srcset="docs/img/how-apb-works-dark.svg"', readme)
        self.assertIn('src="docs/img/how-apb-works-light.svg"', readme)

    def test_each_file_has_a_title_and_a_description(self):
        for rel in self.FILES:
            svg = read(rel)
            self.assertRegex(svg, r"<title[^>]*>[^<]+</title>", rel)
            self.assertRegex(svg, r"<desc[^>]*>[^<]+</desc>", rel)


if __name__ == "__main__":
    unittest.main()
