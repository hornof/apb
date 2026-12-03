"""Tests for issue #186: projects pull apb updates; apb keeps no project list. Run from the repo root:
python3 -m unittest discover -s scripts -t scripts

Until #186, apb pushed each of its changes into the projects using it, so it kept a list of them
(docs/projects.md, #145), a test pinned the list's rows, setup step 7 opened a PR on the apb repo to
add each new project's row, and the Stop hook held back an apb PR's hand-off until its description had a
"Projects:" line. Every project start or stop needed an apb PR, and the pinned rows failed CI (#185).

Now projects depend on apb, and apb doesn't know its users:
- each project records the apb version it last took, in an `apb version:` line in its CLAUDE.md, which
  setup writes from the template;
- the update skill, run in the project, takes what changed since then in a PR in the project;
- the session-start self-check says when the project's version is behind the plugin (hooks/apb-version.py's
  project_note, tested in hooks/test_apb_selfcheck.py);
- docs/projects.md, its test, setup's apb PR and the Stop hook's Projects check are gone.
"""
import json
import os
import re
import shutil
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULE = "A project takes apb's changes through its own update PR."
OLD_RULE = "An apb change reaches the projects already using apb in the same round"
UPDATE_SKILL = "skills/update/SKILL.md"


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def flat(text):
    return " ".join(text.replace("*", "").split())


def tracked_text_files(root=ROOT):
    out = []
    for top in ("README.md", "CLAUDE.md", "docs", "agents", "skills", "templates", "hooks", "scripts", ".github"):
        path = os.path.join(root, top)
        if os.path.isfile(path):
            out.append(top)
            continue
        for folder, dirs, files in os.walk(path):
            dirs[:] = [d for d in dirs if d != "__pycache__"]  # Python's compiled files, never text
            for name in files:
                if name.endswith((".md", ".py", ".json", ".yml", ".yaml")) or "template" in name:
                    out.append(os.path.relpath(os.path.join(folder, name), root))
    return out


def scan(needles, root=ROOT, skip=lambda rel: False):
    """(file, needle) for each needle found in the repo's text files under root."""
    found = []
    for rel in tracked_text_files(root):
        if skip(rel):
            continue
        try:
            with open(os.path.join(root, rel), encoding="utf-8") as f:
                text = f.read()
        except UnicodeDecodeError:
            continue  # not UTF-8 text, so no person or model reads a rule in it
        found.extend((rel, n) for n in needles if n in text)
    return found


def the_rule(playbook):
    items = [flat(b)[2:] for b in re.split(r"\n(?=- )", "\n" + playbook) if b.startswith("- ")]
    found = [b for b in items if b.startswith(RULE)]
    return found[0] if len(found) == 1 else None


def setup_step(n):
    text = read("skills/setup/SKILL.md")
    m = re.search(r"^%d\. (.*?)(?=^\d+[a-z]?\. |\Z)" % n, text, re.S | re.M)
    return flat(m.group(1)) if m else ""


class NoProjectList(unittest.TestCase):
    """apb knows nothing about its users: no list, no file that names one."""

    def test_the_list_and_its_test_are_gone(self):
        self.assertFalse(os.path.exists(os.path.join(ROOT, "docs", "projects.md")))
        self.assertFalse(os.path.exists(os.path.join(ROOT, "scripts", "test_projects_list_docs.py")))

    def test_no_file_points_at_the_list_or_the_old_rule(self):
        me = os.path.relpath(os.path.abspath(__file__), ROOT)
        found = scan(("projects.md", OLD_RULE, "marked in use", "Projects: none", "projects-line-missing",
                      "forgotten projects", "no Projects line"), skip=lambda rel: rel == me)
        self.assertEqual(found, [])

    def test_no_file_names_a_project_that_uses_apb(self):
        # The projects known when #186 was built; apb's own files never list them as users again. Tests
        # may still use their names as sample data.
        found = scan(("hornof/tahoe-tracker", "~/src/claude/tahoe-tracker", "~/src/claude/sketch-gallery"),
                     skip=lambda rel: os.path.basename(rel).startswith("test_"))
        self.assertEqual(found, [])

    def test_the_scan_reads_only_text(self):
        # GitHub's run (46740916280) hit a compiled file the hook tests left in the checkout,
        # hooks/__pycache__/...template...pyc: not UTF-8, so reading it raised UnicodeDecodeError.
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root, True)
        os.makedirs(os.path.join(root, "scripts", "__pycache__"))
        os.makedirs(os.path.join(root, "templates"))
        with open(os.path.join(root, "scripts", "__pycache__", "test_ci_template.cpython-313.pyc"), "wb") as f:
            f.write(b"\xf3\r\r\n\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\xe3projects.md")
        with open(os.path.join(root, "templates", "odd-template"), "wb") as f:
            f.write(b"\xe3\x00 projects.md")
        with open(os.path.join(root, "templates", "CLAUDE-template.md"), "w", encoding="utf-8") as f:
            f.write("see docs/projects.md\n")
        self.assertEqual(scan(("projects.md",), root=root), [("templates/CLAUDE-template.md", "projects.md")])


class StopHook(unittest.TestCase):
    def test_the_projects_line_check_is_gone(self):
        text = read("hooks/apb-stop.py")
        for gone in ("projects_line_missing", "has_projects_line", "changes_projects", "Projects:",
                     "projects-line-missing"):
            self.assertNotIn(gone, text)
        self.assertNotIn("Projects:", read("hooks/hooks.json"))


class Setup(unittest.TestCase):
    def test_setup_opens_no_pr_on_the_apb_repo(self):
        step = setup_step(7)
        self.assertTrue(step, "step 7 exists")
        for gone in ("gh repo clone", "-R <apb repo>", "apb's list of projects", "permissions.push", "<clone>"):
            self.assertNotIn(gone, step)
        self.assertNotIn("apb PR", flat(read("skills/setup/SKILL.md")))

    def test_setup_writes_the_version_line(self):
        step = setup_step(1)
        self.assertIn("`apb version:`", step)
        self.assertIn(".claude-plugin/plugin.json", step)

    def test_the_template_has_the_line_for_setup_to_fill(self):
        lines = [l for l in read("templates/CLAUDE-template.md").splitlines() if "apb version:" in l]
        self.assertEqual(len(lines), 1)
        self.assertRegex(lines[0], r"^- apb version: <[^>]+>$")


class UpdateSkill(unittest.TestCase):
    def setUp(self):
        self.text = read(UPDATE_SKILL)
        self.body = flat(self.text)

    def test_front_matter(self):
        head = self.text.split("---")[1]
        self.assertIn("name: update", head)
        self.assertRegex(head, r"description: .+")

    def test_runs_the_script_and_opens_a_pr_in_the_project(self):
        self.assertIn("scripts/apb-update.py", self.body)
        self.assertIn("gh pr create", self.body)
        self.assertIn("in the project", self.body)
        self.assertIn("never on the apb repo", self.body)

    def test_moves_the_version_line_and_keeps_the_projects_own_values(self):
        self.assertIn("`apb version:`", self.body)
        self.assertIn("project's own", self.body)

    def test_no_pr_when_nothing_changes_a_project(self):
        self.assertIn("no project file changed", self.body)
        self.assertIn("no PR", self.body)

    def test_a_project_with_no_line_compares_the_templates(self):
        self.assertIn("no `apb version:` line", self.body)
        self.assertIn("templates/", self.body)

    def test_step_2_handles_every_verdict(self):
        step2 = flat(re.search(r"^2\. (.*?)(?=^3\. )", self.text, re.S | re.M).group(1))
        for verdict in ("nothing to take", "no project file changed", "no recorded version", "exits 1"):
            self.assertIn(verdict, step2)

    def test_the_main_checkout_stays_on_main(self):
        # Builders' shells start in the main checkout, and the self-check expects it on main (review of #199, Fix 6).
        self.assertNotIn("git switch", self.body)
        self.assertIn("git worktree add", self.body)
        self.assertIn("origin/main", self.body)
        self.assertIn("stays on `main`", self.body)

    def test_human_merges(self):
        self.assertIn("human merges", self.body)

    def test_the_behind_note_is_said_once_per_plugin_version(self):
        # Decision 12 b (review of #199): said once per plugin version; a missing line every time.
        # When the note is said is hooks/apb-selfcheck.py's behavior, tested in hooks/test_apb_selfcheck.py
        # (test_behind_is_said_once_per_plugin_version_then_quiet); only the update skill is read here (#188).
        skill = flat(read(UPDATE_SKILL))
        self.assertNotIn("keeps saying", skill)
        self.assertIn("once per plugin version", skill)


class Playbook(unittest.TestCase):
    def setUp(self):
        self.text = read("docs/playbook.md")
        self.rule = the_rule(self.text)

    def test_the_new_rule_replaces_the_old(self):
        self.assertIsNotNone(self.rule, "exactly one bullet starts with the new rule")
        self.assertNotIn(OLD_RULE, self.text)

    def test_the_self_checks_version_item_names_the_project_part(self):
        items = [l for l in self.text.splitlines() if l.strip().startswith("5. **Version:**")]
        self.assertEqual(len(items), 1)
        item = flat(items[0])
        self.assertIn("`apb version:`", item)
        self.assertIn("missing", item)
        self.assertIn("never ❌", item)

    def test_the_rule_says_how(self):
        # The line, the skill and the paths, not the sentences around them (#188).
        for part in ("`apb version:`", "the update skill", "templates/", "skills/setup/SKILL.md"):
            self.assertIn(part, self.rule)


class SetupCardStep(unittest.TestCase):
    """The Tests and hosting card (cards step 1) sets things up in each project too, so the update reads it (review of #199,
    Fix 5). It was the tdd skill's fifth step until #215 moved it."""

    def test_named_wherever_the_project_files_are(self):
        for rel in ("scripts/apb-update.py", UPDATE_SKILL):
            self.assertIn("skills/cards/SKILL.md", read(rel), rel)
        # #262: the rewritten reference no longer lists the files the update reads (a Decision on the PR); its
        # row for the script still says what it is for.
        row = next(l for l in read("docs/reference.md").splitlines() if l.startswith("| `scripts/apb-update.py` |"))
        self.assertIn("update skill", row)
        self.assertIn("skills/cards/SKILL.md", the_rule(read("docs/playbook.md")))
        skill = read(UPDATE_SKILL)
        for n in (2, 4):
            step = re.search(r"^%d\. (.*?)(?=^\d\. |\Z)" % n, skill, re.S | re.M).group(1)
            self.assertIn("skills/cards/SKILL.md", step, "step %d" % n)


class Readme(unittest.TestCase):
    def test_lists_the_new_pieces(self):
        text = read("docs/reference.md")
        self.assertIn("`skills/update`", text)
        self.assertIn("`scripts/apb-update.py`", text)


class HooksDescription(unittest.TestCase):
    def test_says_the_self_check_names_the_project_version(self):
        desc = json.loads(read("hooks/hooks.json"))["description"]
        self.assertIn("apb version:", desc)


if __name__ == "__main__":
    unittest.main()
