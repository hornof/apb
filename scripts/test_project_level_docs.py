"""Tests for #213: a project is prototype or commercial grade, chosen once at setup. Run from the repo root:
python3 -m unittest discover -s scripts -t scripts -p test_project_level_docs.py

Done when:
- The playbook names both levels and lists every add-on.
- Setup asks the level once and writes the CLAUDE.md line (`- level: prototype` or `- level: commercial`).
- A project with no level line is treated as commercial grade, so existing projects don't change.

The oracle for "every add-on" is the card's own list (hornof/apb#213, "Change"), copied here as
ADD_ONS, not read from the playbook. No apb script or hook reads the `level:` line, so the tests
check the docs that state the rule, not a parser of their own.
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAYBOOK = "docs/playbook.md"
SETUP = "skills/setup/SKILL.md"
TEMPLATE = "templates/CLAUDE-template.md"
SECTION = "Prototype or commercial grade"

# The card's list of what commercial grade adds, each as the words that must name it.
ADD_ONS = {
    "three browsers at two widths": [r"three browsers", r"two (screen )?widths"],
    "mutation testing": [r"mutation testing"],
    "property-based tests": [r"property-based tests"],
    "the Lighthouse speed check": [r"Lighthouse speed check"],
    "the size limit": [r"size limit"],
    "accessibility checks": [r"accessibility"],
    "contrast checks": [r"contrast"],
    "the live smoke test": [r"live smoke test"],
    "the rollback trial": [r"rollback trial"],
    "the README setup check": [r"README setup check"],
    "full-length PRD and TDD": [r"full-length PRD and TDD"],
}
# The card's prototype base.
BASE = [r"one browser at one (screen )?width", r"plain unit tests", r"one page each for the PRD and (the )?TDD"]
# Sections card #188 rewrites at the same time: this card stays out of them.
NOT_HERE = ["Helping the human keep track", "Rules a script can check"]


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def flat(text):
    return " ".join(text.replace("*", "").split())


def sections(text):
    """The playbook's `## ` sections, keyed by heading."""
    parts = re.split(r"^## (.+)$", text, flags=re.M)
    return {parts[i].strip(): parts[i + 1] for i in range(1, len(parts), 2)}


def steps():
    parts = re.split(r"^(\d+[a-z]?)\. ", read(SETUP), flags=re.M)
    return {parts[i]: flat(parts[i + 1]) for i in range(1, len(parts), 2)}


LEVEL_LINE = re.compile(r"^- level: (prototype|commercial)\s*$", re.M)


def section():
    return flat(sections(read(PLAYBOOK))[SECTION])


class PlaybookNamesBothLevels(unittest.TestCase):
    def test_the_section_exists_once(self):
        heads = re.findall(r"^## (.+)$", read(PLAYBOOK), flags=re.M)
        self.assertEqual(heads.count(SECTION), 1, heads)

    def test_both_levels_are_named_in_bold(self):
        text = sections(read(PLAYBOOK))[SECTION]
        self.assertIn("**Prototype**", text)
        self.assertIn("**Commercial grade**", text)

    def test_one_process_nothing_dropped(self):
        s = section()
        self.assertRegex(s, r"one process")
        self.assertRegex(s, r"base plus (the )?(named )?add-ons|the base plus")
        self.assertRegex(s, r"no phase, agent or skill is dropped")

    def test_every_add_on_is_listed(self):
        s = section()
        missing = [name for name, pats in ADD_ONS.items() if not all(re.search(p, s) for p in pats)]
        self.assertEqual(missing, [])

    def test_add_ons_are_a_list_one_bullet_each(self):
        # Each add-on on its own bullet, so a reader can tick them off and a project can see what it skips.
        text = sections(read(PLAYBOOK))[SECTION]
        bullets = [flat(b) for b in re.findall(r"^\s+- (.+)$", text, flags=re.M)]
        for name, pats in ADD_ONS.items():
            hits = [b for b in bullets if re.search(pats[0], b)]
            self.assertTrue(hits, "no bullet for %s" % name)

    def test_the_base_is_described(self):
        s = section()
        for p in BASE:
            self.assertRegex(s, p)

    def test_the_base_line_names_no_add_on(self):
        # Both directions: the add-ons aren't in the base, and the base isn't sold as an add-on.
        text = sections(read(PLAYBOOK))[SECTION]
        base = flat(next(l for l in text.splitlines() if "**Prototype**" in l))
        for name, pats in ADD_ONS.items():
            if name in ("accessibility checks", "contrast checks", "the size limit"):
                continue  # words too common to forbid in a sentence; the bullets carry them
            self.assertFalse(all(re.search(p, base) for p in pats), name)

    def test_both_lines_and_the_default_are_given(self):
        s = section()
        self.assertIn("`- level: prototype`", s)
        self.assertIn("`- level: commercial`", s)
        self.assertRegex(s, r"no (`level:` |level )line[^.]*commercial grade")
        self.assertRegex(s, r"existing projects|set up before")

    def test_chosen_once_at_setup(self):
        s = section()
        self.assertRegex(s, r"[Ss]etup asks[^.]*once")
        self.assertRegex(s, r"[Pp]rototype is the default")

    def test_every_browser_means_the_one_browser_in_a_prototype(self):
        # The playbook's testing rules say "every browser"; in a prototype that is its one browser.
        s = section()
        self.assertRegex(s, r"\"every browser\"[^.]*one browser")

    def test_the_section_is_outside_188s_sections(self):
        heads = re.findall(r"^## (.+)$", read(PLAYBOOK), flags=re.M)
        self.assertNotIn(SECTION, NOT_HERE)
        for other in NOT_HERE:
            self.assertNotIn("level: prototype", sections(read(PLAYBOOK)).get(other, ""), other)
        self.assertIn(SECTION, heads)

    def test_the_steps_point_at_the_section(self):
        steps_text = flat(sections(read(PLAYBOOK))["The steps"])
        self.assertIn('"%s"' % SECTION, steps_text)

    def test_testing_section_marks_the_commercial_tests(self):
        testing = flat(sections(read(PLAYBOOK))["Testing and models"])
        self.assertRegex(testing, r"[Cc]ommercial grade")


class SetupAsksOnce(unittest.TestCase):
    def setUp(self):
        self.step = steps()["1"]

    def test_asks_as_a_multiple_choice_question(self):
        self.assertRegex(self.step, r"as a multiple-choice question, which level")

    def test_prototype_is_first_and_the_default(self):
        m = re.search(r"which level(.*?)Write the answer", self.step)
        self.assertIsNotNone(m, self.step[:300])
        ask = m.group(1)
        self.assertLess(ask.index("Prototype"), ask.index("Commercial grade"))
        self.assertRegex(ask, r"Prototype \(recommended\)")
        self.assertRegex(ask, r"[Pp]rototype is the default")

    def test_asked_once(self):
        self.assertRegex(self.step, r"[Aa]sk it once")
        whole = flat(read(SETUP))
        self.assertEqual(len(re.findall(r"which level", whole)), 1)

    def test_no_other_skill_asks_the_level(self):
        for name in os.listdir(os.path.join(ROOT, "skills")):
            if name == "setup":
                continue
            path = os.path.join("skills", name, "SKILL.md")
            if os.path.exists(os.path.join(ROOT, path)):
                self.assertNotRegex(flat(read(path)), r"ask[^.]*which level", path)

    def test_writes_the_line(self):
        self.assertIn("`- level: prototype`", self.step)
        self.assertIn("`- level: commercial`", self.step)

    def test_asked_before_the_initial_commit(self):
        self.assertLess(self.step.index("which level"), self.step.index("Push an initial commit"))
        self.assertGreater(self.step.index("which level"), self.step.index("public or private"))


class TemplateLine(unittest.TestCase):
    def test_one_line_for_setup_to_fill(self):
        lines = [l for l in read(TEMPLATE).splitlines() if l.startswith("- level:")]
        self.assertEqual(len(lines), 1)
        self.assertRegex(lines[0], r"^- level: <[^>]+>$")
        self.assertIn("prototype", lines[0])
        self.assertIn("commercial", lines[0])

    def test_unfilled_template_line_is_not_a_level(self):
        # The placeholder isn't a level; setup must replace it (setup step 1 fills every placeholder).
        self.assertIsNone(LEVEL_LINE.search(read(TEMPLATE)))

    def test_after_the_apb_version_line(self):
        lines = read(TEMPLATE).splitlines()
        v = next(i for i, l in enumerate(lines) if l.startswith("- apb version:"))
        self.assertTrue(lines[v + 1].startswith("- level:"), lines[v + 1])


class NoLineMeansCommercial(unittest.TestCase):
    def test_update_skill_adds_no_level_line(self):
        body = flat(read("skills/update/SKILL.md"))
        self.assertRegex(body, r"`level:` line")
        self.assertRegex(body, r"[Nn]ever add[^.]*`level:` line|[Dd]on't add[^.]*`level:` line")
        self.assertRegex(body, r"commercial grade")


class StagesFollowTheLevel(unittest.TestCase):
    def test_prd_and_tdd_are_one_page_in_a_prototype(self):
        for rel in ("skills/prd/SKILL.md", "skills/tdd/SKILL.md"):
            body = flat(read(rel))
            self.assertIn("`level:` line", body, rel)
            self.assertRegex(body, r"one page", rel)
            self.assertRegex(body, r"[Cc]ommercial grade", rel)

    def test_tdd_test_plan_follows_the_level(self):
        body = flat(read("skills/tdd/SKILL.md"))
        self.assertRegex(body, r"one browser at one width")
        self.assertIn('"%s"' % SECTION, body)

    def test_cards_ci_follows_the_level(self):
        body = flat(read("skills/cards/SKILL.md"))
        self.assertRegex(body, r"[Pp]rototype[^.]*one browser[^.]*one width")


if __name__ == "__main__":
    unittest.main()
