"""Tests for #196 and #98: one form for a command that runs an apb skill. Run from the repo root:
python3 -m unittest discover -s scripts -t scripts -p test_skill_command_names.py

#196: the session-start note and the docs wrote a command in two forms; every command now uses the form
Claude Code's skill list shows for a plugin skill. #98 (Luke, Dec 1): the skills dropped the repeated
`apb-` prefix, `board` became `cards` and `loop` became `autobuild` (Claude Code ships its own `/loop`), so
a command is `/apb:<name>`, for example `/apb:update`. No alias: the old names are gone from the repo. A path such as `hooks/apb-watch-start.py` or
`scripts/apb-update.py` is a file name, not a skill name, and is left alone.
"""
import os
import re
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = sorted(n for n in os.listdir(os.path.join(ROOT, "skills"))
                if os.path.isfile(os.path.join(ROOT, "skills", n, "SKILL.md")))
# Luke's names (#98), the independent oracle for the folder listing above.
NAMES = ["autobuild", "build", "cards", "prd", "review", "setup", "tdd", "update"]
OLD = ["apb-setup", "apb-prd", "apb-tdd", "apb-board", "apb-build", "apb-loop", "apb-review", "apb-update"]
# A slash command for an apb skill, in any form: "/apb:x", "/apb:apb-x" or "/apb-x", not after a path character.
COMMAND = re.compile(r"(?<![\w./>-])/(apb:|apb-)([a-z]+(?:-[a-z]+)*)")
# Old names that may stay, each for a reason: a script's file name, and a real repo name a test keeps out
# of the docs. ARCHIVES lists files skipped whole. The playbook archive was deleted in #262 (nothing read
# it) and the Nov 22 fixture of review comments in #188, so it is empty (#264); a test checks each entry exists.
KEEP = {"apb-update.py", "apb-setup-test"}
ARCHIVES = set()


def missing(paths):
    """The paths, relative to the repo root, that aren't files in the repo."""
    return sorted(p for p in paths if not os.path.isfile(os.path.join(ROOT, p)))


def files():
    # Every folder, test files included; only this file is skipped, since its oracle names the old forms.
    for top in ("docs", "skills", "agents", "templates", "hooks", "scripts"):
        for d, _, names in os.walk(os.path.join(ROOT, top)):
            for n in names:
                path = os.path.join(d, n)
                if n.endswith((".md", ".py")) and os.path.abspath(path) != os.path.abspath(__file__):
                    yield path
    yield os.path.join(ROOT, "README.md")


def commands(line):
    """(prefix, name) for each apb skill command in line; prefix "apb:" is the right form."""
    out = []
    for m in COMMAND.finditer(line):
        if m.group(1) == "apb:":
            name = m.group(2)[4:] if m.group(2).startswith("apb-") else m.group(2)
            out.append(("apb:apb-" if m.group(2).startswith("apb-") else "apb:", name))
        else:
            out.append(("apb-", m.group(2)))
    return out


def tracked():
    out = subprocess.run(["git", "-C", ROOT, "ls-files"], capture_output=True, text=True, timeout=30)
    return [p for p in out.stdout.splitlines() if p]


class OneForm(unittest.TestCase):
    def test_the_skills_are_lukes_eight(self):
        self.assertEqual(SKILLS, NAMES)

    def test_each_skill_is_named_after_its_folder(self):
        for name in SKILLS:
            with open(os.path.join(ROOT, "skills", name, "SKILL.md"), encoding="utf-8") as f:
                head = f.read().split("---")[1]
            self.assertIn("\nname: %s\n" % name, head, name)

    def test_the_cards_description(self):
        with open(os.path.join(ROOT, "skills", "cards", "SKILL.md"), encoding="utf-8") as f:
            head = f.read().split("---")[1]
        self.assertIn("description: Turn an approved TDD's work pieces into board cards.", head)

    def test_every_skill_command_has_the_full_form(self):
        found = 0
        for path in files():
            with open(path, encoding="utf-8") as f:
                for i, line in enumerate(f, 1):
                    for prefix, name in commands(line):
                        where = "%s:%d: %s" % (os.path.relpath(path, ROOT), i, line.strip()[:120])
                        if prefix == "apb-" and "apb-" + name not in OLD:
                            continue  # a file name, such as "/apb-watch-start.py"
                        self.assertEqual(prefix, "apb:", where)
                        self.assertIn(name, SKILLS, where)
                        found += 1
        self.assertGreater(found, 0, "no skill command found: the pattern no longer matches anything")

    def test_no_old_name_is_left(self):
        # The apb- names, and the ways the loop skill was named after the prefix went: plain "loop" stays an
        # ordinary word ("the build loop", "a for loop").
        old = re.compile(r"\b(%s)\b|skills/apb-|/apb:loop\b|skills/loop\b|\bloop skill|name: loop\b|\bboard skill|skills/board\b" % "|".join(OLD))
        for rel in tracked():
            if rel in ARCHIVES or os.path.abspath(os.path.join(ROOT, rel)) == os.path.abspath(__file__):
                continue
            self.assertNotRegex(rel.replace("apb-update.py", ""), old, rel)
            try:
                with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
                    lines = f.read().splitlines()
            except (UnicodeDecodeError, FileNotFoundError):
                continue
            for i, line in enumerate(lines, 1):
                for k in KEEP:
                    line = line.replace(k, "")
                self.assertNotRegex(line, old, "%s:%d" % (rel, i))

    def test_the_playbook_states_the_form(self):
        with open(os.path.join(ROOT, "docs", "playbook.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("`/apb:<name>`", text)
        self.assertNotIn("`/apb:apb-<name>`", text)


class Archives(unittest.TestCase):
    def test_every_archive_is_in_the_repo(self):
        # #264: a deleted file left in ARCHIVES skips nothing and hides that it is gone.
        self.assertEqual(missing(ARCHIVES), [])

    def test_the_check_names_a_missing_file(self):
        self.assertEqual(missing({"README.md", "scripts/no_such_file.json"}), ["scripts/no_such_file.json"])
        self.assertEqual(missing(set()), [])


class Oracle(unittest.TestCase):
    def test_pattern(self):
        self.assertEqual(commands("run `/apb-setup`, /apb:apb-update and /apb:cards"),
                         [("apb-", "setup"), ("apb:apb-", "update"), ("apb:", "cards")])
        self.assertEqual(commands("hooks/apb-watch-start.py and skills/setup/SKILL.md"), [])
        # A quoted file name matches the pattern; the test above skips it, since it is no old skill name.
        self.assertEqual(commands('"/apb-watch-start.py"'), [("apb-", "watch-start")])
        self.assertEqual(commands("scripts/apb-update.py, the update skill, /review, /loop"), [])
        self.assertEqual(commands("/apb:autobuild, not /apb:loop"), [("apb:", "autobuild"), ("apb:", "loop")])


if __name__ == "__main__":
    unittest.main()
