"""Tests for issue #217: a project's README says where things live; MAP.md and the map artifact go.
Run from the repo root: python3 -m unittest discover -s scripts -t scripts

Until #217 a project kept `docs/MAP.md`, a map artifact built from it by `scripts/map-artifact.py`,
and rules to check and rebuild both after every merge. Luke found it busy and duplicated. Now:
- the project README has a short "Where things live" section: the repo, the board, the live site and
  the local folder, one line each;
- `docs/MAP.md`, its template, the map artifact, `scripts/map-artifact.py` and every rule or hook that
  checks or rebuilds the map are gone;
- setup writes the section; the update skill moves an existing project's links into it and deletes
  `docs/MAP.md`;
- an apb project is known by its CLAUDE.md (the "# Repo rules (apb)" heading every project has had
  since apb 0.1.0), not by `docs/MAP.md` (tested in hooks/test_apb_folder.py);
- the progress page keeps the stages itself, and its link moves to a `progress page:` line in CLAUDE.md.
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# What counts as a mention of the map.
MAP_WORDS = re.compile(r"MAP\.md|MAP-template|map[- ]artifact|project map|\bthe map\b|\bmap's\b", re.I)

# Every file that holds a rule or a hook, or tells a person how a project is laid out.
RULE_FILES = ("README.md", "docs/playbook.md", "docs/example.md", "docs/collaborator-guide.md",
              "docs/product-guide.md")
RULE_FOLDERS = ("templates", "skills", "agents", "hooks", "scripts")

# The update skill names docs/MAP.md on purpose: it moves an existing project off it.
MIGRATION = "skills/update/SKILL.md"

# Two playbook lines sit in "Helping the human keep track", which PR #224 (card #188) rewrites at the
# same time as this card, and the README's row for the map script sits next to a row #224 deletes.
# Changing them here would make the two PRs conflict. They stay until both PRs have merged, then the
# one merged second drops them; this list goes with them.
WAITS_ON_224 = ("Mention a rebuilt map or page only when",
                "or a run of `scripts/map-artifact.py` or `scripts/progress-page.py`",
                "or `scripts/map-artifact.py` or `scripts/progress-page.py`, which read GitHub",
                # PR #224 deletes the README row just above this one, so this row goes in the same way.
                "| `scripts/map-artifact.py` | Builds the map artifact,")


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def flat(text):
    return " ".join(text.replace("*", "").split())


def rule_files():
    out = list(RULE_FILES)
    for top in RULE_FOLDERS:
        for folder, dirs, files in os.walk(os.path.join(ROOT, top)):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for name in files:
                rel = os.path.relpath(os.path.join(folder, name), ROOT)
                if os.path.basename(rel).startswith("test_"):
                    continue  # tests name the map to check it is gone, or as old history
                if name.endswith((".md", ".py", ".json", ".yml", ".yaml")) or "template" in name:
                    out.append(rel)
    return sorted(out)


def section(text, heading):
    """The body of the `## heading` section, up to the next `## ` heading."""
    m = re.search(r"^## %s\s*$(.*?)(?=^## |\Z)" % re.escape(heading), text, re.M | re.S)
    return m.group(1) if m else None


class TheReadmeSection(unittest.TestCase):
    def setUp(self):
        self.text = read("templates/README-template.md")
        self.body = section(self.text, "Where things live")

    def test_the_template_has_the_section(self):
        self.assertIsNotNone(self.body, "templates/README-template.md has no '## Where things live' section")

    def test_three_or_four_lines_repo_board_live_site_local_folder(self):
        items = [l for l in self.body.splitlines() if l.startswith("- ")]
        self.assertIn(len(items), (3, 4), items)
        names = [re.match(r"- \**([^:*]+)", l).group(1).strip().lower() for l in items]
        self.assertEqual(names, ["repo", "board", "live site", "local folder"])

    def test_each_line_has_a_place_to_fill(self):
        for line in [l for l in self.body.splitlines() if l.startswith("- ")]:
            self.assertRegex(line, r"<[^>]+>", line)

    def test_the_section_comes_before_files(self):
        self.assertLess(self.text.index("## Where things live"), self.text.index("## Files"))

    def test_no_map_row_and_no_second_board_link(self):
        self.assertNotRegex(self.text, MAP_WORDS)
        self.assertEqual(self.text.count("<board link>"), 1)


class TheMapIsGone(unittest.TestCase):
    def test_its_files_are_gone(self):
        for rel in ("templates/MAP-template.md", "scripts/map-artifact.py", "scripts/test_map_artifact.py",
                    "docs/MAP.md"):
            self.assertFalse(os.path.exists(os.path.join(ROOT, rel)), rel)

    def test_no_rule_or_hook_mentions_the_map(self):
        found = []
        for rel in rule_files():
            if rel == MIGRATION:
                continue
            for n, line in enumerate(read(rel).splitlines(), 1):
                if MAP_WORDS.search(line) and not any(w in line for w in WAITS_ON_224):
                    found.append("%s:%d: %s" % (rel, n, MAP_WORDS.search(line).group(0)))
        self.assertEqual(found, [])

    def test_the_scan_sees_hooks_skills_and_templates(self):
        # The test above means nothing if it reads no files.
        files = rule_files()
        for rel in ("hooks/apb_folder.py", "hooks/hooks.json", "skills/setup/SKILL.md",
                    "templates/CLAUDE-template.md", "scripts/progress-page.py", "agents/builder.md"):
            self.assertIn(rel, files)

    def test_the_words_catch_what_they_should(self):
        for text in ("docs/MAP.md", "the map artifact", "scripts/map-artifact.py", "the project map",
                     "add it to the map", "the map's rows"):
            self.assertRegex(text, MAP_WORDS)
        for text in ("pool.map(one, checks)", "map(int, x)", "a mapping", "the sitemap"):
            self.assertNotRegex(text, MAP_WORDS)


class SetupWritesIt(unittest.TestCase):
    def setUp(self):
        self.setup = flat(read("skills/setup/SKILL.md"))

    def test_setup_fills_the_section(self):
        self.assertIn("Where things live", self.setup)
        self.assertIn("README.md", self.setup)

    def test_setup_makes_the_progress_page_and_writes_its_line(self):
        self.assertIn("progress page:", self.setup)

    def test_the_claude_template_has_the_progress_page_line(self):
        claude = read("templates/CLAUDE-template.md")
        self.assertRegex(claude, r"(?m)^- progress page: ")
        rule = [l for l in claude.splitlines() if "progress-page.py" in l]
        self.assertEqual(len(rule), 1, rule)
        self.assertIn("`progress page:` line", rule[0])

    def test_the_claude_template_keeps_the_section_current(self):
        claude = flat(read("templates/CLAUDE-template.md"))
        self.assertIn("Where things live", claude)


class UpdateMovesExistingProjects(unittest.TestCase):
    def setUp(self):
        self.update = flat(read(MIGRATION))

    def test_the_update_skill_moves_the_links_and_deletes_the_map(self):
        for part in ("docs/MAP.md", "Where things live", "README.md", "delete", "progress page:",
                     "map artifact"):
            self.assertIn(part, self.update)

    def test_the_human_deletes_the_map_artifact(self):
        # Only its owner can delete a Claude artifact; the PR lists it as a step for the human.
        m = re.search(r"[^.]*map artifact[^.]*\.", self.update)
        self.assertIsNotNone(m)
        self.assertRegex(m.group(0), r"human")


if __name__ == "__main__":
    unittest.main()
