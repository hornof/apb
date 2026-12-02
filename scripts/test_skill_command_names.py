"""Tests for #196 (PR #199's Note 9): one form for a command that runs an apb skill. Run from the repo root:
python3 -m unittest discover -s scripts -t scripts -p test_skill_command_names.py

The session-start note wrote `/apb:apb-update`, the form Claude Code's skill list shows for a plugin
skill, while the docs wrote `/apb-setup`. Every command now uses the full form, `/apb:apb-<name>`. A path
such as `hooks/apb-watch-start.py` is not a command and is left alone.
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = sorted(n for n in os.listdir(os.path.join(ROOT, "skills")) if n.startswith("apb-"))
# A slash command: "/apb-x" or "/apb:apb-x" not preceded by a path character.
COMMAND = re.compile(r"(?<![\w./>-])/(apb:)?(apb-[a-z]+)")


def files():
    # Every folder, test files included; only this file is skipped, since its oracle needs the short form.
    for top in ("docs", "skills", "agents", "templates", "hooks", "scripts"):
        for d, _, names in os.walk(os.path.join(ROOT, top)):
            for n in names:
                path = os.path.join(d, n)
                if n.endswith((".md", ".py")) and os.path.abspath(path) != os.path.abspath(__file__):
                    yield path
    yield os.path.join(ROOT, "README.md")


class OneForm(unittest.TestCase):
    def test_every_skill_command_has_the_full_form(self):
        found = 0
        for path in files():
            with open(path, encoding="utf-8") as f:
                for i, line in enumerate(f, 1):
                    for m in COMMAND.finditer(line):
                        if m.group(2) not in SKILLS:
                            continue
                        found += 1
                        self.assertEqual(m.group(1), "apb:", "%s:%d: %s" % (os.path.relpath(path, ROOT), i,
                                                                           m.group(0)))
        self.assertGreater(found, 0, "no skill command found: the pattern no longer matches anything")

    def test_the_playbook_states_the_form(self):
        with open(os.path.join(ROOT, "docs", "playbook.md"), encoding="utf-8") as f:
            self.assertIn("`/apb:apb-<name>`", f.read())


class Oracle(unittest.TestCase):
    def test_pattern(self):
        self.assertEqual([m.group(0) for m in COMMAND.finditer("run `/apb-setup` and /apb:apb-update")],
                         ["/apb-setup", "/apb:apb-update"])
        self.assertEqual(list(COMMAND.finditer("hooks/apb-watch-start.py and skills/apb-setup/SKILL.md")), [])


if __name__ == "__main__":
    unittest.main()
