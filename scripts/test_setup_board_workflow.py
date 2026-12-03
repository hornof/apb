"""Tests for the board's "Item closed" workflow in the setup skill. Run from the repo root:
python3 -m unittest discover -s scripts -t scripts -p test_setup_board_workflow.py

Done when (#237): with "Item closed" already on, setup goes on without Chrome and without asking the
human anything; with it off, setup asks for the four clicks once and confirms through the API.

GitHub's API can't switch the workflow on; only the board's Workflows page in a browser can, and
only for a board admin. It can read it, though: `ProjectV2.workflows` gives each workflow's `name`
and `enabled`. Since #237, step 5g reads it with `scripts/board-workflow.py`. If it's on (often, as
on a new board), setup says so in one line and goes on, with no Chrome and no question. If it's off,
the human gets the board's link and the clicks once, and the script reads it again to confirm. The
board is made in step 3, before Claude's GitHub account exists (step 5), so the read waits for 5g,
after 5e, once the account works and is Admin on the board (5b). Cards step 3 reads it the same way.
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETUP = "skills/setup/SKILL.md"
CLICKS = "Workflows → Item closed → Edit → set Status to Done → Save and turn on"
WORKFLOW_STEP = "g"
CARDS = "skills/cards/SKILL.md"
EXAMPLE = "docs/example.md"
READ_COMMAND = "scripts/board-workflow.py <owner> <board number>"


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def flat(text):
    return " ".join(text.replace("*", "").split())


def steps():
    parts = re.split(r"^(\d+[a-z]?)\. ", read(SETUP), flags=re.M)
    return {parts[i]: flat(parts[i + 1]) for i in range(1, len(parts), 2)}


def substeps(step):
    """Lettered parts (`a.` ... ) of a numbered step, in order, keyed by letter."""
    body = steps()[step]
    found = re.findall(r"(?:^| )([a-h])\. (.*?)(?= [a-h]\. |$)", body)
    return dict(found), [letter for letter, _ in found]


def substep(step, letter):
    return substeps(step)[0][letter]


class BoardStepHandsNothingToTheHuman(unittest.TestCase):
    def test_step_3_points_to_the_later_step(self):
        body = steps()["3"]
        self.assertIn("Item closed", body)
        self.assertIn("step 5%s" % WORKFLOW_STEP, body)

    def test_step_3_says_why_it_waits(self):
        body = steps()["3"]
        self.assertRegex(body, r"[Cc]laude's GitHub account[^.]*(doesn't exist yet|step 5)")

    def test_step_3_no_longer_holds_the_clicks(self):
        # The clicks live in one place, the step that does them.
        self.assertNotIn("Workflows →", steps()["3"])


class AccountIsBoardAdmin(unittest.TestCase):
    def test_board_grant_is_admin(self):
        body = substep("5", "b")
        self.assertIn("updateProjectV2Collaborators", body)
        self.assertIn("role: ADMIN", body)
        self.assertNotIn("role: WRITER", body)

    def test_admin_is_for_the_board_only(self):
        body = substep("5", "b")
        self.assertRegex(body, r"[Aa]dmin on the board only")
        # Oracle: the repo grant itself still asks for write (`push`), never admin.
        repo_grant = re.search(r"collaborators/<account> -f permission=(\w+)", body)
        self.assertEqual(repo_grant.group(1), "push")
        self.assertNotIn("permission=admin", body)

    def test_says_why_admin(self):
        body = substep("5", "b")
        self.assertRegex(body, r"read the board's workflows in step 5%s" % WORKFLOW_STEP)
        self.assertRegex(body, r"GitHub refuses them to an account that isn't on the board")
        self.assertNotIn("Workflows page", body)


class SetupReadsTheWorkflowThroughTheApi(unittest.TestCase):
    """#237: 5g reads "Item closed" through GraphQL; Chrome is gone, and clicks are asked only if off."""

    def body(self):
        return substep("5", WORKFLOW_STEP)

    def test_step_exists_after_the_account_works(self):
        _, order = substeps("5")
        self.assertIn(WORKFLOW_STEP, order)
        # After the grant (b) and the check that the account works (e).
        self.assertGreater(order.index(WORKFLOW_STEP), order.index("e"))
        self.assertGreater(order.index(WORKFLOW_STEP), order.index("b"))

    def test_reads_it_with_the_script(self):
        self.assertIn(READ_COMMAND, self.body())

    def test_no_chrome_anywhere_in_setup(self):
        self.assertNotIn("Chrome", read(SETUP))

    def test_on_means_one_line_and_go_on(self):
        body = self.body()
        self.assertRegex(body, r"If it's on[^.]*one line[^.]*go on")
        # Nothing is asked of the human on that path: the ask comes only in the "off" sentence.
        on = re.search(r"If it's on[^.]*\.", body).group(0)
        self.assertNotRegex(on, r"ask|tell the human|clicks")

    def test_off_means_the_link_and_the_clicks_once(self):
        body = self.body()
        off = body[body.index("If it's off"):]
        self.assertIn(CLICKS, off)
        self.assertRegex(off, r"board's link")
        self.assertRegex(off, r"\bonce\b")

    def test_off_reads_it_again_through_the_api(self):
        body = self.body()
        off = body[body.index("If it's off"):]
        self.assertRegex(off, r"(read|run)[^.]*again")
        self.assertLess(off.index(CLICKS), off.index("again"))

    def test_on_comes_before_off(self):
        body = self.body()
        self.assertLess(body.index("If it's on"), body.index("If it's off"))

    def test_notes_who_turned_it_on_or_that_it_was_already_on(self):
        self.assertRegex(self.body(), r"[Nn]ote[^.]*already on[^.]*step 7")

    def test_no_account_path_still_reads_it(self):
        body = steps()["5"]
        # #233: the account is an off-by-default add-on, so the path is "the account off", not "says no".
        self.assertRegex(body, r"account off[^.]*step 5%s" % WORKFLOW_STEP)


class CardsStepThreeReadsItToo(unittest.TestCase):
    def body(self):
        text = read(CARDS)
        start = text.index("\n3. ")
        return flat(text[start:text.index("\n4. ", start)])

    def test_reads_it_with_the_script(self):
        self.assertIn(READ_COMMAND, self.body())

    def test_no_browser_unless_off(self):
        body = self.body()
        self.assertNotIn("Chrome", body)
        self.assertNotRegex(body, r"[Tt]he orchestrator can do this itself")
        self.assertIn(CLICKS, body)
        self.assertLess(body.index("off"), body.index(CLICKS))


class ExampleNeedsNoChrome(unittest.TestCase):
    def test_example_does_not_list_chrome(self):
        self.assertNotIn("Chrome", read(EXAMPLE))

    def test_example_says_it_reads_the_workflow(self):
        # #262: the rewrite says it from the reader's side: the switch is theirs only if the workflow is off.
        self.assertRegex(flat(read(EXAMPLE)), r"\"Item closed\" workflow, if it's off")


class HandOffNamesTheAccount(unittest.TestCase):
    def last_step(self):
        s = steps()
        return s[max(s, key=lambda k: (int(re.match(r"\d+", k).group()), k))]

    def test_hand_off_names_the_account(self):
        body = self.last_step()
        self.assertRegex(body, r"hand-off[^.]*says whether \"Item closed\" was already on or who "
                               r"switched it on in step 5%s" % WORKFLOW_STEP)

    def test_hand_off_comes_after_the_deny_list_check(self):
        body = self.last_step()
        self.assertLess(body.index("`git push origin main`"), body.index("hand-off"))


class ClicksOnlyWhenOff(unittest.TestCase):
    def test_the_clicks_appear_only_in_5gs_off_part(self):
        text = flat(read(SETUP))
        self.assertEqual(text.count(CLICKS), 1)
        g = substep("5", WORKFLOW_STEP)
        off = g[g.index("If it's off"):]
        self.assertIn(CLICKS, off)
        self.assertNotIn(CLICKS, g[:g.index("If it's off")])

    def test_exit_2_points_to_the_admin_grant(self):
        g = substep("5", WORKFLOW_STEP)
        self.assertRegex(g, r"Exit 2[^-]*Admin on the board[^-]*step 5b")

    def test_general_words_not_a_login(self):
        text = read(SETUP).lower()
        self.assertNotIn("hornof", text)


if __name__ == "__main__":
    unittest.main()
