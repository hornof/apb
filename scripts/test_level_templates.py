"""Tests for #214: the templates and the prd, tdd and cards skills follow the project's level. Run from the repo root:
python3 -m unittest discover -s scripts -t scripts -p test_level_templates.py

Done when:
- A prototype project's PRD, TDD and CI follow the prototype forms; each skill reads the level.
- A production project (called commercial grade until #262) gets exactly what it got before #214.

Oracles, written here and not read from the files under test:
- ADD_ONS is the card's own list of what a prototype leaves out (hornof/apb#214, "Change"), less the README
  go-live check, which #213's review took off the add-on list (PR #225, Decided for you 6): it is the Tests and
  hosting card's own check and stays at both levels.
- The prototype CI's rule is written out in plain Python in `expected_jobs`: the unit tests run on every event
  that starts CI, and the one browser job runs when the change is more than docs. No label changes anything.
- "Exactly what it gets today": the production templates' headings and CI jobs, copied here from main at
  1883bbc (plugin 0.3.93), the commit #214 was built on.
"""
import json
import os
import re
import shutil
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CI = "templates/ci-template.yml"
CI_PROTO = "templates/ci-prototype-template.yml"
PRD = "templates/PRD-template.md"
PRD_PROTO = "templates/PRD-prototype-template.md"
TDD = "templates/TDD-template.md"
TDD_PROTO = "templates/TDD-prototype-template.md"
SKILLS = ("skills/prd/SKILL.md", "skills/tdd/SKILL.md", "skills/cards/SKILL.md")
# Each skill's words for leaving the add-ons out at prototype level.
LEAVE_OUT = {
    "skills/prd/SKILL.md": "write no requirement",
    "skills/tdd/SKILL.md": "leave out",
    "skills/cards/SKILL.md": "make no card",
}

# The card's list of what a prototype leaves out unless the human asks, as the words that must name each one.
ADD_ONS = {
    "rollback trial": r"rollback trial",
    "smoke test": r"smoke test",
    "Lighthouse": r"Lighthouse",
    "size limit": r"size limit",
    "accessibility checks": r"accessibility",
}

# What production gets today (main at 1883bbc).
PRD_HEADINGS_TODAY = [
    "1. What & why", "2. Goals and how we'll know", "3. Who it's for", "4. User journeys", "5. Requirements",
    "6. Design and UX", "7. Content", "8. Hosting and sharing", "9. Not in this build",
    "10. Risks and assumptions", "11. Technical uncertainties", "12. Decisions so far", "13. Open questions",
]
TDD_HEADINGS_TODAY = ["Stack & architecture", "Test plan", "Work pieces", "Risks", "Decided for you"]
CI_JOBS_TODAY = {"changes", "unit", "browsers-quick", "browsers-full"}

# One page: about what fits on a printed page, counting non-blank lines.
ONE_PAGE_LINES = 45


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def flat(text):
    return " ".join(text.replace("*", "").split())


def headings(rel):
    return [h.strip() for h in re.findall(r"^## (.+)$", read(rel), flags=re.M)]


def load_yaml(rel):
    script = "require 'yaml'; require 'json'; puts JSON.generate(YAML.load_file(ARGV[0]))"
    out = subprocess.run(["ruby", "-e", script, os.path.join(ROOT, rel)],
                         capture_output=True, text=True, timeout=30, check=True)
    return json.loads(out.stdout)


def condition(job):
    return re.sub(r"\s+", " ", job.get("if", "")).strip()


def prototype_sentences(rel):
    """The sentences of a skill that talk about a prototype."""
    return [s for s in re.split(r"(?<=[.:])\s", flat(read(rel))) if re.search(r"[Pp]rototype", s)]


class PrototypeTemplatesExist(unittest.TestCase):
    def test_each_prototype_form_exists(self):
        for rel in (CI_PROTO, PRD_PROTO, TDD_PROTO):
            self.assertTrue(os.path.exists(os.path.join(ROOT, rel)), rel)


class PrototypePrd(unittest.TestCase):
    def test_same_numbered_sections_as_the_full_prd(self):
        # The prd skill names sections by number (11, 12, 13), so both forms keep the same headings.
        self.assertEqual(headings(PRD_PROTO), PRD_HEADINGS_TODAY)

    def test_one_page(self):
        lines = [l for l in read(PRD_PROTO).splitlines() if l.strip()]
        self.assertLessEqual(len(lines), ONE_PAGE_LINES)
        self.assertLess(len(read(PRD_PROTO)), len(read(PRD)))

    def test_requirements_still_end_with_a_check(self):
        self.assertRegex(flat(read(PRD_PROTO)), r"Check:")

    def test_says_it_is_the_prototype_form(self):
        self.assertRegex(flat(read(PRD_PROTO)), r"[Pp]rototype")
        self.assertIn('"Prototype or production"', read(PRD_PROTO))

    def test_no_add_on_requirement_unless_asked(self):
        # The full PRD asks for an accessibility line; the prototype's names it only as left out unless asked.
        text = flat(read(PRD_PROTO))
        self.assertNotRegex(text, r"\*\*Accessibility:\*\*")
        self.assertRegex(text, r"unless the human asks")


class PrototypeTdd(unittest.TestCase):
    def test_same_sections_as_the_full_tdd(self):
        self.assertEqual(headings(TDD_PROTO), TDD_HEADINGS_TODAY)

    def test_one_page(self):
        lines = [l for l in read(TDD_PROTO).splitlines() if l.strip()]
        self.assertLessEqual(len(lines), ONE_PAGE_LINES)

    def test_test_plan_is_the_prototype_base(self):
        plan = flat(re.split(r"^## ", read(TDD_PROTO), flags=re.M)[2])
        self.assertTrue(plan.startswith("Test plan"), plan[:40])
        self.assertRegex(plan, r"one browser at one width")
        self.assertRegex(plan, r"plain unit tests")
        self.assertRegex(plan, r"time limit")

    def test_test_plan_leaves_out_every_add_on_unless_asked(self):
        plan = flat(re.split(r"^## ", read(TDD_PROTO), flags=re.M)[2])
        for name, pat in ADD_ONS.items():
            self.assertRegex(plan, pat, name)
        self.assertRegex(plan, r"unless the human asks")
        self.assertRegex(plan, r"[Nn]o (mutation|[a-z ,-]*mutation)")

    def test_no_width_specific_line(self):
        # One width only, so there are no tests that run at every width.
        self.assertNotRegex(flat(read(TDD_PROTO)), r"run at every width")


@unittest.skipUnless(shutil.which("ruby"), "needs ruby to parse YAML")
class PrototypeCi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = load_yaml(CI_PROTO)
        cls.jobs = cls.wf["jobs"]
        cls.full = load_yaml(CI)

    def all_runs(self):
        return " ".join(s.get("run", "") for job in self.jobs.values() for s in job.get("steps", []))

    def test_jobs_are_the_unit_tests_and_one_browser_job(self):
        self.assertEqual(set(self.jobs), {"changes", "unit", "browsers"})

    def test_one_browser_at_one_width(self):
        runs = " ".join(s.get("run", "") for s in self.jobs["browsers"]["steps"])
        tests = re.findall(r"npx playwright test[^\n]*", runs)
        self.assertEqual(len(tests), 1, tests)
        projects = re.findall(r"--project=(\S+)", runs + " " + " ".join(self.wf.get("env", {}).values()))
        self.assertEqual(len(set(projects)), 1, projects)
        installs = re.findall(r"npx playwright install[^\n]*", runs)
        self.assertEqual(len(installs), 1, installs)
        browsers = [w for w in installs[0].split() if w in ("chromium", "firefox", "webkit")]
        self.assertEqual(len(browsers), 1, installs[0])

    def test_no_mutation_perf_or_full_tests_job(self):
        text = read(CI_PROTO)
        runs = self.all_runs()
        for word in ("stryker", "lighthouse", "lhci", "size-limit", "axe", "smoke"):
            self.assertNotIn(word, runs.lower(), word)
        self.assertNotIn("full-tests", "".join(condition(j) for j in self.jobs.values()))
        self.assertNotIn("only-changed", text)

    def test_triggers_ignore_labels(self):
        on = self.wf.get("on", self.wf.get("true"))
        self.assertEqual(on["push"]["branches"], ["main"])
        self.assertEqual(set(on["pull_request"]["types"]), {"opened", "synchronize", "reopened"})

    def test_every_event_runs_the_right_jobs(self):
        for event in ("push", "pull_request"):
            for code in (False, True):
                ctx = dict(event=event, code=code)
                runs = {name: self.runs(job, ctx) for name, job in self.jobs.items()}
                self.assertEqual(runs, self.expected_jobs(code), ctx)

    @staticmethod
    def expected_jobs(code):
        return {"changes": True, "unit": True, "browsers": code}

    def runs(self, job, ctx):
        needs = job.get("needs", [])
        if needs and not all(self.runs(self.jobs[n], ctx) for n in needs):
            return False
        cond = condition(job)
        if not cond:
            return True
        cond = cond.replace("needs.changes.outputs.code", repr("true" if ctx["code"] else "false"))
        cond = cond.replace("github.event_name", repr(ctx["event"]))
        cond = cond.replace("&&", " and ").replace("||", " or ").replace("!(", " not (")
        self.assertNotRegex(cond, r"github\.|needs\.|contains\(", "unknown expression left: " + cond)
        return eval(cond, {"__builtins__": {}})

    def test_docs_only_rule_is_the_same_as_production(self):
        def pattern(wf):
            runs = " ".join(s.get("run", "") for s in wf["jobs"]["changes"]["steps"])
            return re.search(r"grep -qvE '([^']+)'", runs).group(1)
        self.assertEqual(pattern(self.wf), pattern(self.full))

    def test_build_and_unit_steps_match_production(self):
        # The prototype drops browsers, not the unit tests: its unit job is production's, step for step.
        self.assertEqual(self.jobs["unit"], self.full["jobs"]["unit"])
        # The docs check is production's too; only its label condition goes, since no label starts this CI.
        self.assertEqual(self.jobs["changes"]["steps"], self.full["jobs"]["changes"]["steps"])
        self.assertEqual(self.jobs["changes"]["outputs"], self.full["jobs"]["changes"]["outputs"])
        self.assertNotIn("if", self.jobs["changes"])

    def test_every_job_has_a_time_limit(self):
        for name, job in self.jobs.items():
            self.assertIn("timeout-minutes", job, name)

    def test_comment_names_the_level(self):
        head = read(CI_PROTO).split("name:", 1)[0]
        self.assertRegex(head, r"[Pp]rototype")
        self.assertIn("ci-template.yml", head)


@unittest.skipUnless(shutil.which("ruby"), "needs ruby to parse YAML")
class ProductionUnchanged(unittest.TestCase):
    def test_production_ci_jobs_are_todays(self):
        self.assertEqual(set(load_yaml(CI)["jobs"]), CI_JOBS_TODAY)


class ProductionTemplatesUnchanged(unittest.TestCase):
    def test_prd_headings_are_todays(self):
        self.assertEqual(headings(PRD), PRD_HEADINGS_TODAY)

    def test_tdd_headings_are_todays(self):
        self.assertEqual(headings(TDD), TDD_HEADINGS_TODAY)

    def test_full_prd_keeps_its_accessibility_line(self):
        self.assertIn("**Accessibility:**", read(PRD))

    def test_production_templates_say_nothing_of_prototypes(self):
        for rel in (CI, PRD, TDD):
            self.assertNotRegex(read(rel), r"[Pp]rototype", rel)


class SkillsReadTheLevel(unittest.TestCase):
    def test_each_skill_reads_the_level_line(self):
        for rel in SKILLS:
            body = flat(read(rel))
            self.assertIn("`level:` line", body, rel)
            self.assertIn("CLAUDE.md", body, rel)

    def test_no_line_means_production(self):
        for rel in SKILLS:
            self.assertRegex(flat(read(rel)), r"no level line[^.]*(production|full)", rel)

    def test_the_old_name_means_production(self):
        # #262: a project set up before the rename has `- level: commercial`; each skill reads it as production.
        for rel in SKILLS:
            self.assertRegex(flat(read(rel)), r"old name `commercial`[^.]*(production|full)", rel)

    def test_each_skill_leaves_out_every_add_on_unless_asked(self):
        # One prototype sentence must hold the skill's leave-out words, every add-on and "unless the human
        # asks", so turning the rule around ("write a requirement for each") fails the test.
        for rel, leave_out in LEAVE_OUT.items():
            hits = [s for s in prototype_sentences(rel)
                    if leave_out in s and "unless the human asks" in s
                    and all(re.search(p, s) for p in ADD_ONS.values())]
            self.assertTrue(hits, "%s: no prototype sentence that says %r about every add-on" % (rel, leave_out))

    def test_setup_check_stays_at_both_levels(self):
        # #213 Decided for you 6: the Tests and hosting card's own go-live check is no add-on.
        for rel in SKILLS:
            self.assertNotRegex(" ".join(prototype_sentences(rel)), r"[Nn]o[^.]*README go-live check", rel)

    def test_prd_skill_picks_the_template_by_level(self):
        body = flat(read("skills/prd/SKILL.md"))
        self.assertIn("`%s`" % PRD_PROTO, body)
        self.assertIn("`%s`" % PRD, body)

    def test_tdd_skill_picks_the_template_by_level(self):
        body = flat(read("skills/tdd/SKILL.md"))
        self.assertIn("`%s`" % TDD_PROTO, body)
        self.assertIn("`%s`" % TDD, body)

    def test_cards_skill_picks_the_ci_template_by_level(self):
        body = flat(read("skills/cards/SKILL.md"))
        self.assertIn("`%s`" % CI_PROTO, body)
        self.assertIn("`%s`" % CI, body)

    def test_prototype_template_is_named_with_prototype_and_full_with_production(self):
        # Both directions: the prototype path sits in a prototype sentence, and the full path in a sentence
        # that names both production and the no-line default.
        pairs = {"skills/prd/SKILL.md": (PRD_PROTO, PRD), "skills/tdd/SKILL.md": (TDD_PROTO, TDD),
                 "skills/cards/SKILL.md": (CI_PROTO, CI)}
        for rel, (proto, full) in pairs.items():
            sentences = re.split(r"(?<=[.:;])\s", flat(read(rel)))
            self.assertTrue(any(proto in s and re.search(r"[Pp]rototype", s) for s in sentences), rel)
            self.assertTrue(any(re.search(r"`%s`" % re.escape(full), s) and re.search(r"[Pp]roduction", s)
                                and "no level line" in s for s in sentences), rel)

    def test_update_skill_knows_the_prototype_ci(self):
        self.assertIn(CI_PROTO, read("skills/update/SKILL.md"))


class ReadmeListsTheForms(unittest.TestCase):
    def test_templates_row_names_the_prototype_forms(self):
        row = next(l for l in read("docs/reference.md").splitlines() if l.startswith("| `templates/`"))
        self.assertRegex(row, r"[Pp]rototype")


if __name__ == "__main__":
    unittest.main()
