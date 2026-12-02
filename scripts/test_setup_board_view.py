"""Tests for the kanban view in the setup skill's board step. Run from the repo root:
python3 -m unittest discover -s scripts -t scripts -p test_setup_board_view.py

Done when (issue #93): a fresh setup ends with the board showing a "kanban" board view grouped by
Status, with no manual step; it works for user-owned boards with the human's `gh` login; and the
hand-off names what, if anything, still needs a manual step. The script's behaviour is tested in
test_board_view.py; these check that setup runs it, as the human, and carries its result through.

Done when (issue #194): a new board gets the five columns, Backlog / Todo / In progress / In review /
Done, and an existing project that runs the update skill after #194 ends up with the Backlog column. A change to
a board isn't a file, so it reaches a project only as a setup step: the update skill shows the project the diff
of skills/setup/SKILL.md (scripts/apb-update.py's PROJECT_FILE), and step 4 of the update skill
does a new setup step that applies to a project already set up. Step 3 says to run board-view.py again,
which adds Backlog in place (test_board_view.py's ExistingBoard).
"""
import importlib.util
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETUP = "skills/setup/SKILL.md"


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def flat(text):
    return " ".join(text.replace("*", "").split())


def steps():
    parts = re.split(r"^(\d+[a-z]?)\. ", read(SETUP), flags=re.M)
    return {parts[i]: flat(parts[i + 1]) for i in range(1, len(parts), 2)}


class BoardStepRunsTheScript(unittest.TestCase):
    def body(self):
        return steps()["3"]

    def test_runs_board_view(self):
        self.assertIn("python3 <apb plugin folder>/scripts/board-view.py <owner> <board number>", self.body())

    def test_names_the_target(self):
        body = self.body()
        self.assertIn('"kanban"', body)
        self.assertRegex(body, r"board layout[^.]*grouped by Status")
        self.assertIn("Backlog / Todo / In progress / In review / Done", body)
        self.assertIn("View 1", body)

    def test_says_a_rerun_changes_nothing(self):
        self.assertIn("Running it again changes nothing.", self.body())
        self.assertNotIn("Run twice", self.body())

    def test_runs_after_the_board_exists(self):
        body = self.body()
        self.assertLess(body.index("create"), body.index("board-view.py"))

    def test_runs_as_the_humans_login_and_says_why(self):
        body = self.body()
        self.assertRegex(body, r"human's own `gh` login")
        self.assertIn("drops `GH_TOKEN` and `GITHUB_TOKEN`", body)
        self.assertRegex(body, r"fine-grained[^.]*(App|app)")
        self.assertIn("user-owned", body)

    def test_failure_goes_to_the_hand_off(self):
        body = self.body()
        self.assertIn("Manual step", body)
        self.assertRegex(body, r"hand-off")

    def test_no_sentence_has_the_human_build_the_view(self):
        for sentence in re.split(r"(?<=[.!?])\s", flat(read(SETUP))):
            if "kanban" in sentence and re.search(r"(ask|tell) the human", sentence):
                self.assertRegex(sentence, r"[Oo]nly if|fails|Manual step", sentence)


class ExistingProjectsGetBacklog(unittest.TestCase):
    """#194: an existing project that runs the update skill after this card ends up with the Backlog column."""

    def test_step_3_tells_an_existing_project_to_run_it_again(self):
        body = steps()["3"]
        self.assertRegex(body, r"[Aa] project set up before the Backlog column[^.]*the update skill")
        self.assertRegex(body, r"runs? `?board-view\.py`? again[^.]*adds Backlog")
        self.assertIn("every card stays in its column", body)

    def test_apb_update_shows_the_setup_skills_diff(self):
        # The oracle is the script the update skill runs, not its docs.
        spec = importlib.util.spec_from_file_location("apb_update", os.path.join(ROOT, "scripts", "apb-update.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertTrue(mod.PROJECT_FILE.fullmatch(SETUP))

    def test_apb_update_does_a_new_setup_step_on_a_project_already_set_up(self):
        text = flat(read("skills/update/SKILL.md"))
        self.assertIn("A change to `skills/setup/SKILL.md` is a setup step", text)
        self.assertRegex(text, r"[Dd]o the new part if it applies to a project already set up[^.]*board")

    def test_a_project_with_no_version_line_runs_it_too(self):
        # Review of #201, Fix 1: with no diff to read, the project still takes the setup steps, board-view.py
        # among them. tahoe-tracker and sketch-gallery take this path.
        text = flat(read("skills/update/SKILL.md"))
        bullet = text[text.index("A project with no `apb version:` line"):]
        bullet = bullet[:bullet.index("5. ")]
        self.assertIn("`skills/setup/SKILL.md`", bullet)
        self.assertIn("run `board-view.py` again", bullet)


class HandOffNamesManualSteps(unittest.TestCase):
    def test_last_step_names_board_view_manual_steps(self):
        s = steps()
        last = s[max(s, key=lambda k: (int(re.match(r"\d+", k).group()), k))]
        self.assertRegex(last, r"hand-off[^.]*every \"Manual step\" line[^.]*board-view\.py[^.]*step 3")

    def test_general_words_not_a_login(self):
        self.assertNotIn("hornof", read(SETUP).lower())


if __name__ == "__main__":
    unittest.main()
