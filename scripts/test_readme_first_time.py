"""Tests for #197: the README gets a first-time user from install to the example. Run from the repo root:
python3 -m unittest discover -s scripts -t scripts -p test_readme_first_time.py

The reader has never seen apb. From the README alone they install it and find the start-to-finish
example. So the README opens with that path (what you need, install, the commands in order, the
example) and keeps its reference sections below it. The commands are the names settled in #98. The
advisor stays out, apart from one line saying an optional second reviewer can read the coordination
issue (Luke on #25, Dec 1). The example is card #198: until it is built, one marked line holds its place.
"""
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


class Order(unittest.TestCase):
    def setUp(self):
        self.names = headings(read("README.md"))

    def test_the_first_time_path_comes_first_in_order(self):
        path = [WHAT_YOU_NEED, INSTALL, FIRST_PROJECT, EXAMPLE]
        for name in path:
            self.assertIn(name, self.names)
        self.assertEqual(self.names[:len(path)], path)

    def test_the_reference_sections_stay_below_it(self):
        for name in REFERENCE_SECTIONS:
            self.assertIn(name, self.names)
            self.assertGreater(self.names.index(name), self.names.index(EXAMPLE), name)


class WhatYouNeed(unittest.TestCase):
    def test_names_claude_code_github_and_gh(self):
        body = section(read("README.md"), WHAT_YOU_NEED)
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
        # Oracle: the skills folder.
        top = first_time(self.readme)
        for name in skills():
            self.assertIn("`/apb:%s`" % name, top, name)

    def test_names_no_command_without_a_skill(self):
        for name in re.findall(r"/apb:([a-z]+)", self.readme):
            self.assertIn(name, skills(), name)

    def test_the_steps_follow_the_process(self):
        where = [self.body.find("`/apb:%s`" % name) for name in ORDER]
        self.assertNotIn(-1, where, ORDER)
        self.assertEqual(where, sorted(where))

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
        lines = [l for l in self.readme.splitlines() if "second reviewer" in l.lower()]
        self.assertEqual(len(lines), 1, lines)
        self.assertIn("optional", lines[0].lower())
        self.assertIn("coordination issue", lines[0])
        self.assertIn(lines[0], first_time(self.readme))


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


if __name__ == "__main__":
    unittest.main()
