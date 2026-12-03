"""Tests for scripts/board-workflow.py (#237). Run from the repo root:
python3 -m unittest discover -s scripts -t scripts -p test_board_workflow.py

Setup step 5g reads the board's "Item closed" workflow through GitHub's GraphQL API
(`ProjectV2.workflows`, each with `name` and `enabled`) instead of opening Chrome. On: one line, and
setup goes on. Off: the board's link and the clicks, for the human, once. The samples below
are the shape GitHub returned for real boards on Dec 2 (one with "Item closed" on, one with it off).
"""
import importlib.util
import itertools
import json
import os
import random
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "board-workflow.py")
CLICKS = "Workflows → Item closed → Edit → set Status to Done → Save and turn on"
URL = "https://github.com/users/someone/projects/7"
OTHERS = ["Auto-add sub-issues to project", "Auto-close issue", "Item added to project",
          "Pull request linked to issue", "Pull request merged"]


def load():
    spec = importlib.util.spec_from_file_location("board_workflow", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def answer(workflows, url=URL):
    """A GraphQL answer for one board, with the given {name: enabled} workflows."""
    nodes = [{"name": n, "enabled": e, "number": i + 1} for i, (n, e) in enumerate(workflows.items())]
    return {"data": {"repositoryOwner": {"projectV2": {"url": url, "workflows": {"nodes": nodes}}}}}


# The real answer for a board with "Item closed" off (Dec 2), word for word.
SAMPLE_OFF = {"data": {"repositoryOwner": {"projectV2": {"url": URL, "workflows": {"nodes": [
    {"name": "Auto-add sub-issues to project", "enabled": True, "number": 4},
    {"name": "Auto-close issue", "enabled": False, "number": 3},
    {"name": "Item added to project", "enabled": False, "number": 6},
    {"name": "Item closed", "enabled": False, "number": 1},
    {"name": "Pull request linked to issue", "enabled": False, "number": 5},
    {"name": "Pull request merged", "enabled": False, "number": 2}]}}}}}
SAMPLE_ON = json.loads(json.dumps(SAMPLE_OFF).replace(
    '{"name": "Item closed", "enabled": false', '{"name": "Item closed", "enabled": true'))


class Fake:
    """Stands in for `gh`: records each call and returns the given answer."""

    def __init__(self, out, code=0, err=""):
        self.out, self.code, self.err, self.calls = out, code, err, []

    def __call__(self, args, **kw):
        self.calls.append((args, kw))
        return subprocess.CompletedProcess(args, self.code, stdout=self.out, stderr=self.err)


class ReadsTheFlag(unittest.TestCase):
    def setUp(self):
        self.mod = load()

    def test_sample_on_and_off(self):
        self.assertIs(self.mod.item_closed(SAMPLE_ON), True)
        self.assertIs(self.mod.item_closed(SAMPLE_OFF), False)

    def test_only_item_closed_counts(self):
        # Every on/off mix of the other five workflows: the answer is always "Item closed"'s own flag.
        for mine in (True, False):
            for flags in itertools.product((True, False), repeat=len(OTHERS)):
                flows = dict(zip(OTHERS, flags))
                flows["Item closed"] = mine
                self.assertIs(self.mod.item_closed(answer(flows)), mine, flows)

    def test_order_does_not_matter(self):
        flows = {"Item closed": True, "Pull request merged": False}
        self.assertIs(self.mod.item_closed(answer(dict(reversed(list(flows.items()))))), True)

    def test_no_item_closed_workflow_is_an_error(self):
        with self.assertRaises(self.mod.Failed):
            self.mod.item_closed(answer({"Auto-close issue": True}))

    def test_no_board_is_an_error(self):
        with self.assertRaises(self.mod.Failed):
            self.mod.item_closed({"data": {"repositoryOwner": {"projectV2": None}}})
        with self.assertRaises(self.mod.Failed):
            self.mod.item_closed({"data": {"repositoryOwner": None}})

    def test_graphql_errors_are_an_error(self):
        with self.assertRaises(self.mod.Failed):
            self.mod.item_closed({"errors": [{"message": "Could not resolve"}], "data": None})


class RandomBoards(unittest.TestCase):
    def test_random_workflow_lists_in_random_order(self):
        # Oracle: the flag planted on "Item closed", or an error when it was left out.
        mod = load()
        rng = random.Random(237)
        for _ in range(500):
            planted = rng.choice([True, False, None])
            others = rng.sample(OTHERS, rng.randint(0, len(OTHERS)))
            nodes = [{"name": n, "enabled": rng.choice([True, False]), "number": rng.randint(1, 9)}
                     for n in others]
            if planted is not None:
                nodes.append({"name": "Item closed", "enabled": planted, "number": 1})
            rng.shuffle(nodes)
            ans = {"data": {"repositoryOwner": {"projectV2": {"url": URL, "workflows": {"nodes": nodes}}}}}
            if planted is None:
                with self.assertRaises(mod.Failed):
                    mod.item_closed(ans)
            else:
                self.assertIs(mod.item_closed(ans), planted, nodes)


class Main(unittest.TestCase):
    def setUp(self):
        self.mod = load()

    def run_main(self, fake, argv=("someone", "7")):
        lines = []
        code = self.mod.main(list(argv), run=fake, out=lines.append)
        return code, "\n".join(lines)

    def test_on_says_so_in_one_line_and_exits_0(self):
        code, text = self.run_main(Fake(json.dumps(SAMPLE_ON)))
        self.assertEqual(code, 0)
        self.assertEqual(text, '"Item closed" is on.')

    def test_off_gives_the_link_and_the_clicks_and_exits_1(self):
        code, text = self.run_main(Fake(json.dumps(SAMPLE_OFF)))
        self.assertEqual(code, 1)
        self.assertIn('"Item closed" is off.', text)
        self.assertIn(URL + ",", text)
        self.assertIn(CLICKS, text)

    def test_asks_for_the_board_it_was_given(self):
        fake = Fake(json.dumps(SAMPLE_ON))
        self.run_main(fake, ("other-owner", "12"))
        args = fake.calls[0][0]
        self.assertEqual(args[:3], ["gh", "api", "graphql"])
        self.assertIn("owner=other-owner", args)
        self.assertIn("number=12", args)
        self.assertIn("workflows", " ".join(args))

    def test_every_call_has_a_time_limit(self):
        fake = Fake(json.dumps(SAMPLE_ON))
        self.run_main(fake)
        self.assertTrue(all(kw.get("timeout") for _, kw in fake.calls))

    def test_gh_failure_exits_2(self):
        code, text = self.run_main(Fake("", code=1, err="HTTP 401"))
        self.assertEqual(code, 2)
        self.assertIn("HTTP 401", text)

    def test_no_permission_names_the_admin_grant(self):
        # GitHub's words when the account isn't on the board (checked live by the reviewer, #243).
        err = "gh: You do not have permission to access workflows"
        code, text = self.run_main(Fake("", code=1, err=err))
        self.assertEqual(code, 2)
        self.assertIn("Admin on the board", text)
        self.assertIn("step 5b", text)
        self.assertNotIn("gh failed", text)

    def test_gh_timeout_exits_2(self):
        def stuck(args, **kw):
            raise subprocess.TimeoutExpired(args, kw.get("timeout"))
        code, _ = self.run_main(stuck)
        self.assertEqual(code, 2)

    def test_no_such_board_exits_2(self):
        code, _ = self.run_main(Fake(json.dumps({"data": {"repositoryOwner": {"projectV2": None}}})))
        self.assertEqual(code, 2)

    def test_bad_arguments_exit_2(self):
        for argv in ((), ("someone",), ("someone", "seven")):
            code, _ = self.run_main(Fake(json.dumps(SAMPLE_ON)), argv)
            self.assertEqual(code, 2, argv)


class NeverSwitchesItOn(unittest.TestCase):
    def test_the_script_only_reads(self):
        # GitHub's API can't turn the workflow on; the script must not pretend to.
        with open(SCRIPT, encoding="utf-8") as f:
            self.assertNotIn("mutation", f.read())


if __name__ == "__main__":
    unittest.main()
