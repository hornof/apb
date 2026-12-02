"""Tests for consistency-check.py, the end-of-turn check (#121). Run from the repo root:
python3 -m unittest scripts/test_consistency_check.py

Each case of the check has a test built from the incident that added it (CASES names the incident).
The board cases are also checked with random boards against a second, simpler rule (an oracle that
works out each card's one right column from its issue, its PRs and its worktrees), in both directions:
a card in the right column is never named, a card in a wrong one always is. The whole script is then
run for real, with a fake `gh` on the PATH, to check what it asks GitHub, what it prints and how it exits,
and that a GitHub error never counts as a problem.

The cases #188 dropped (the assignee, Decision-thread replies, loose follow-ups) are tested as gone in
hooks/test_end_of_turn_misfires.py, each from the message or the GitHub state it sent back.
"""
import importlib.util
import json
import os
import random
import stat
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "consistency-check.py")

spec = importlib.util.spec_from_file_location("consistency_check", SCRIPT)
cc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cc)

HUMAN, CLAUDE = "hum", "claude-bot"
REPO = "hum/proj"
ADVISOR = "\n\n— Claude (advisor)"
DECISION = ("Decision 6: should the button say Save or Done?\n(a) Save\n(b) Done\n"
            "Recommended: a\nResolve with no reply = a")


def card(n, status="todo", state="OPEN", assignees=()):
    return {"number": n, "status": status, "state": state, "assignees": list(assignees)}


def comment(body, author=CLAUDE, at="2026-11-20T10:00:00Z", url=None):
    return {"body": body, "author": author, "createdAt": at, "url": url or "https://github.com/%s/pull/1#c" % REPO}


def thread(*comments, resolved=False):
    return {"isResolved": resolved, "comments": list(comments)}


def pr(n, closes=(), draft=False, head=None, assignees=(), threads=(), comments=(), reviews=(), commits=()):
    return {"number": n, "draft": draft, "head": head or "issue-%d-x" % (closes[0] if closes else n),
            "assignees": list(assignees), "closes": list(closes), "threads": list(threads),
            "comments": list(comments), "reviews": list(reviews), "commits": list(commits)}


def snap(board=(), prs=(), worktrees=(), assigned=(), human=HUMAN, agents=None):
    return {"repo": REPO, "human": human, "claude_login": CLAUDE, "board": list(board), "prs": list(prs),
            "worktrees": list(worktrees), "assigned": list(assigned), "agents": agents or {}}


# A full commit id on the PR; a Fix post gives its short form, abc1234.
OID = "abc1234" + "5" * 33


def cases(found):
    return sorted({p["case"] for p in found})


class Cases(unittest.TestCase):
    def test_every_case_names_its_incident(self):
        self.assertGreaterEqual(len(cc.CASES), 6)
        for case in cc.CASES:
            self.assertTrue(case["id"] and case["incident"], case)
            self.assertRegex(case["incident"], r"#\d+|20\d\d-\d\d-\d\d", case["id"])

    def test_case_ids_are_unique(self):
        ids = [c["id"] for c in cc.CASES]
        self.assertEqual(len(ids), len(set(ids)))

    def test_a_consistent_project_has_no_problem(self):
        s = snap(board=[card(1, "todo"), card(2, "in progress"), card(3, "in review", assignees=[HUMAN]),
                        card(4, "done", "CLOSED")],
                 prs=[pr(10, closes=[2], draft=True), pr(11, closes=[3], assignees=[HUMAN])],
                 worktrees=["issue-2-thing", "main"],
                 assigned=[{"kind": "issue", "number": 3, "state": "OPEN", "last_comment": None,
                            "prs": [{"kind": "pr", "number": 11, "state": "OPEN", "draft": False}]},
                           {"kind": "pr", "number": 11, "state": "OPEN", "draft": False}])
        self.assertEqual(cc.check(s, {"prs": [11], "merge": [11], "issues": [], "decisions": []}), [])


class BuildInTodo(unittest.TestCase):
    """2026-11-20: #117 and #118 were built as separate sessions while their cards sat in Todo."""

    def test_a_worktree_for_a_todo_card_is_named(self):
        found = cc.check(snap(board=[card(117), card(118)], worktrees=["issue-117-popups", "issue-118"]))
        self.assertEqual(cases(found), ["build-in-todo"])
        text = " ".join(p["problem"] for p in found)
        self.assertIn("#117", text)
        self.assertIn("#118", text)
        self.assertIn("start-build 117", text)

    def test_moving_the_card_clears_it(self):
        self.assertEqual(cc.check(snap(board=[card(117, "in progress")], worktrees=["issue-117-popups"])), [])

    def test_a_draft_pr_for_a_todo_card_is_a_build(self):
        found = cc.check(snap(board=[card(5)], prs=[pr(9, closes=[5], draft=True, head="feature")]))
        self.assertEqual(cases(found), ["build-in-todo"])

    def test_a_branch_named_for_the_card_counts_even_without_closes(self):
        found = cc.check(snap(board=[card(5)], prs=[pr(9, closes=[], draft=True, head="issue-5-x")]))
        self.assertEqual(cases(found), ["build-in-todo"])

    def test_a_number_inside_another_number_is_not_the_card(self):
        self.assertEqual(cc.check(snap(board=[card(5)], worktrees=["issue-51-x", "issue-15", "fix-5"])), [])

    def test_a_closed_card_is_not_a_build(self):
        found = cc.check(snap(board=[card(5, "done", "CLOSED")], worktrees=["issue-5-old"]))
        self.assertEqual(found, [])


class BuildInBacklog(unittest.TestCase):
    """#194: only Todo means chosen. A Backlog card is ranked but not chosen, so a build running on it
    started without the human's choice. Its fix is the human's choice, not start-build (which refuses a
    Backlog card)."""

    def test_a_worktree_for_a_backlog_card_is_named(self):
        found = cc.check(snap(board=[card(193, "backlog"), card(195, "backlog")], worktrees=["issue-193-park-it"]))
        self.assertEqual(cases(found), ["build-in-backlog"])
        self.assertEqual([p["card"] for p in found], [193])
        text = found[0]["problem"]
        self.assertIn("#193", text)
        self.assertIn("Backlog", text)
        self.assertIn("issue-193-park-it", text)
        self.assertIn("the human", text)
        self.assertIn("move it to Todo", text)

    def test_a_pr_for_a_backlog_card_is_a_build(self):
        found = cc.check(snap(board=[card(5, "backlog")], prs=[pr(9, closes=[5], draft=True, head="feature")]))
        self.assertEqual(cases(found), ["build-in-backlog"])

    def test_a_backlog_card_with_no_build_is_fine(self):
        self.assertEqual(cc.check(snap(board=[card(5, "backlog"), card(6, "todo")], worktrees=["issue-51-x"])), [])

    def test_a_ready_pr_on_a_backlog_card_says_in_review_first(self):
        # The column its PR says comes first, as for any card: pr-ready-not-in-review, once.
        found = cc.check(snap(board=[card(5, "backlog")], prs=[pr(9, closes=[5])]))
        self.assertEqual(cases(found), ["pr-ready-not-in-review"])
        self.assertIn("Backlog", found[0]["problem"])


class BuildInIsolatedWorktree(unittest.TestCase):
    """#159: a builder launched with the Agent tool's worktree isolation (#142) works on the branch Claude
    Code gives its worktree, worktree-agent-<agent id>, until it makes its own. The events file says which
    card each agent was launched on (hooks/apb-events.py, an AgentLaunch line)."""

    # The branch Claude Code gave this card's own builder, 2026-11-22, and the agent id it logged.
    BRANCH, AGENT = "worktree-agent-aa4609599f80f78b1", "aa4609599f80f78b1"

    def test_an_isolated_worktree_for_a_todo_card_is_named(self):
        found = cc.check(snap(board=[card(159), card(160)], worktrees=["main", self.BRANCH],
                              agents={self.AGENT: [159]}))
        self.assertEqual(cases(found), ["build-in-todo"])
        self.assertEqual([p["card"] for p in found], [159])
        self.assertIn(self.BRANCH, found[0]["problem"])
        self.assertIn("start-build 159", found[0]["problem"])

    def test_moving_the_card_clears_it(self):
        self.assertEqual(cc.check(snap(board=[card(159, "in progress")], worktrees=[self.BRANCH],
                                       agents={self.AGENT: [159]})), [])

    def test_an_agent_with_no_launch_line_names_no_card(self):
        self.assertEqual(cc.check(snap(board=[card(159)], worktrees=[self.BRANCH])), [])
        self.assertEqual(cc.check(snap(board=[card(159)], worktrees=[self.BRANCH], agents={"a0": [159]})), [])

    def test_only_the_card_the_agent_was_launched_on(self):
        found = cc.check(snap(board=[card(159), card(15)], worktrees=[self.BRANCH], agents={self.AGENT: [15]}))
        self.assertEqual([p["card"] for p in found], [15])

    def test_a_branch_that_only_contains_the_id_is_not_the_agents(self):
        s = snap(board=[card(159)], worktrees=["my-worktree-agent-aa4609599f80f78b1-x", "x" + self.AGENT],
                 agents={self.AGENT: [159]})
        self.assertEqual(cc.check(s), [])

    def test_agent_cards_from_the_events_file(self):
        project = tempfile.mkdtemp()
        os.makedirs(os.path.join(project, ".apb"))
        with open(os.path.join(project, ".apb", "events.jsonl"), "w") as f:
            for line in [{"event": "SubagentStart", "agent_id": self.AGENT},
                         {"event": "AgentLaunch", "launched": self.AGENT, "cards": [159]},
                         {"event": "AgentLaunch", "launched": "b2", "cards": []},
                         {"event": "AgentLaunch", "launched": 7, "cards": [3]},
                         {"event": "AgentLaunch", "launched": "c3", "cards": ["x", 4, True]}]:
                f.write(json.dumps(line) + "\n")
            f.write("not json\n")
        self.assertEqual(cc.agent_cards(project), {self.AGENT: [159], "b2": [], "c3": [4]})
        self.assertEqual(cc.agent_cards(os.path.join(project, "missing")), {})

    def test_a_real_isolated_worktree_end_to_end(self):
        # git's own answer for a worktree on Claude Code's branch name, through to the check.
        folder = tempfile.mkdtemp()
        subprocess.run(["git", "init", "-q", "-b", "main", folder], check=True, timeout=30)
        subprocess.run(["git", "-C", folder, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q",
                        "--allow-empty", "-m", "x"], check=True, timeout=30)
        wt = os.path.join(folder, ".claude", "worktrees", "agent-" + self.AGENT)
        subprocess.run(["git", "-C", folder, "worktree", "add", "-q", "-b", self.BRANCH, wt], check=True, timeout=30)
        os.makedirs(os.path.join(folder, ".apb"))
        with open(os.path.join(folder, ".apb", "events.jsonl"), "w") as f:
            f.write(json.dumps({"event": "AgentLaunch", "launched": self.AGENT, "cards": [159]}) + "\n")
        s = snap(board=[card(159)], worktrees=cc.worktree_branches(folder), agents=cc.agent_cards(folder))
        self.assertEqual(cases(cc.check(s)), ["build-in-todo"])


class ReadyPrNotInReview(unittest.TestCase):
    """Card #121's second case: a PR ready for review closes the card, but the card isn't In review."""

    def test_a_ready_pr_needs_in_review(self):
        for status in ("todo", "in progress"):
            found = cc.check(snap(board=[card(7, status)], prs=[pr(20, closes=[7])]))
            self.assertIn("pr-ready-not-in-review", cases(found), status)
            self.assertIn("pr-ready 20", " ".join(p["problem"] for p in found))

    def test_in_review_is_right(self):
        self.assertEqual(cc.check(snap(board=[card(7, "in review")], prs=[pr(20, closes=[7])])), [])

    def test_a_draft_does_not_need_in_review(self):
        # #156: a card goes to In review only when its PR is marked ready.
        self.assertEqual(cc.check(snap(board=[card(7, "in progress")], prs=[pr(20, closes=[7], draft=True)])), [])


class InReviewWithDraftPr(unittest.TestCase):
    """2026-11-21: #153 and #140 went to In review a minute after their draft PRs (#154, #155) opened (#156)."""

    def test_a_card_in_review_with_only_a_draft_pr_is_named(self):
        found = cc.check(snap(board=[card(153, "in review")], prs=[pr(154, closes=[153], draft=True)]))
        self.assertEqual(cases(found), ["in-review-with-draft-pr"])
        self.assertEqual(found[0]["card"], 153)
        text = found[0]["problem"]
        self.assertIn("#153", text)
        self.assertIn("#154", text)
        self.assertIn("draft", text)
        self.assertIn("pr-draft 154", text)  # says how to put it right

    def test_both_incident_cards_are_named(self):
        found = cc.check(snap(board=[card(153, "in review"), card(140, "in review")],
                              prs=[pr(154, closes=[153], draft=True), pr(155, closes=[140], draft=True)]))
        self.assertEqual(sorted(p["card"] for p in found if p["case"] == "in-review-with-draft-pr"), [140, 153])

    def test_moving_it_back_to_in_progress_clears_it(self):
        self.assertEqual(cc.check(snap(board=[card(153, "in progress")], prs=[pr(154, closes=[153], draft=True)])), [])

    def test_marking_the_pr_ready_clears_it(self):
        self.assertEqual(cc.check(snap(board=[card(153, "in review")], prs=[pr(154, closes=[153])])), [])

    def test_a_ready_pr_beside_a_draft_one_keeps_it_in_review(self):
        s = snap(board=[card(153, "in review")], prs=[pr(154, closes=[153], draft=True), pr(157, closes=[153])])
        self.assertEqual(cc.check(s), [])

    def test_a_branch_named_for_the_card_without_closes_is_not_its_pr(self):
        # Only a PR that closes the card says which column it belongs in.
        s = snap(board=[card(153, "in review")], prs=[pr(154, closes=[], draft=True, head="issue-153-x")])
        self.assertEqual(cc.check(s), [])

    def test_in_review_with_no_open_pr_is_left_alone(self):
        self.assertEqual(cc.check(snap(board=[card(153, "in review")])), [])


class BoardAndIssue(unittest.TestCase):
    """Card #121's fourth case: a card is Done but its issue is open, or the other way round."""

    def test_done_but_open(self):
        found = cc.check(snap(board=[card(3, "done", "OPEN")]))
        self.assertEqual(cases(found), ["board-vs-issue"])

    def test_closed_but_not_done(self):
        for status in ("todo", "in progress", "in review", ""):
            found = cc.check(snap(board=[card(3, status, "CLOSED")]))
            self.assertEqual(cases(found), ["board-vs-issue"], status)

    def test_matching_is_fine(self):
        self.assertEqual(cc.check(snap(board=[card(3, "done", "CLOSED"), card(4, "todo", "OPEN")])), [])


class MergeWithOpenRequest(unittest.TestCase):
    """2026-11-20: PR #120 was called ready while the advisor's playbook comment was still unapplied."""

    def hand_off(self, n):
        return {"prs": [n], "merge": [n], "issues": [], "decisions": []}

    def test_an_unanswered_advisor_comment_holds_the_merge(self):
        p = pr(120, assignees=[HUMAN], comments=[comment("Please add the rule to the playbook." + ADVISOR,
                                                         author=HUMAN, at="2026-11-20T10:00:00Z")])
        found = cc.check(snap(board=[], prs=[p]), self.hand_off(120))
        self.assertEqual(cases(found), ["merge-with-open-request"])

    ASK_URL = "https://github.com/hum/proj/pull/120#issuecomment-901"

    def advisor_ask(self):
        return comment("Please add the rule to the playbook." + ADVISOR, author=HUMAN, at="2026-11-20T10:00:00Z",
                       url=self.ASK_URL)

    def test_a_later_reply_that_links_it_answers_it(self):
        p = pr(120, assignees=[HUMAN], comments=[
            self.advisor_ask(),
            comment("Done in abc1234, for %s.\n\n— Claude (orchestrator)" % self.ASK_URL, at="2026-11-20T10:05:00Z")])
        self.assertEqual(cc.check(snap(prs=[p]), self.hand_off(120)), [])

    def test_a_later_reply_that_quotes_it_answers_it(self):
        p = pr(120, assignees=[HUMAN], comments=[
            self.advisor_ask(),
            comment("> Please add the rule to the playbook.\n\nNot doing it: the rule is in the skill.\n\n"
                    "— Claude (orchestrator)", at="2026-11-20T10:05:00Z")])
        self.assertEqual(cc.check(snap(prs=[p]), self.hand_off(120)), [])

    def test_a_reply_that_doesnt_address_it_doesnt_answer_it(self):
        # #159: any later Claude comment counted, the reviewer's index post included.
        others = [
            "Index: 0 Fix, 2 Notes.\n\n## Notes\n1. fine, filed #9\n2. fine, filed #10\n\n— Claude (reviewer)",
            "Rebased on main.\n\n— Claude (orchestrator)",
            "> — Claude (advisor)\n\nSeen.\n\n— Claude (orchestrator)",  # quotes only the signature
            "> the\n\nSeen.\n\n— Claude (orchestrator)",  # a quote too short to say which comment
            "See https://github.com/hum/proj/pull/120#issuecomment-9012.\n\n— Claude (orchestrator)",
        ]
        for body in others:
            p = pr(120, assignees=[HUMAN], comments=[self.advisor_ask(), comment(body, at="2026-11-20T10:05:00Z")])
            self.assertEqual(cases(cc.check(snap(prs=[p]), self.hand_off(120))), ["merge-with-open-request"], body)

    def test_the_reviewer_linking_it_doesnt_answer_it(self):
        index = "Index: the advisor asked %s.\n\n— Claude (reviewer)" % self.ASK_URL
        p = pr(120, assignees=[HUMAN], comments=[self.advisor_ask(), comment(index, at="2026-11-20T10:05:00Z")])
        self.assertEqual(cases(cc.check(snap(prs=[p]), self.hand_off(120))), ["merge-with-open-request"])

    def test_a_reply_before_it_doesnt_answer_it(self):
        p = pr(120, assignees=[HUMAN], comments=[
            comment("> Please add the rule to the playbook.\n\nDone.\n\n— Claude (orchestrator)", at="2026-11-20T09:05:00Z"),
            self.advisor_ask()])
        self.assertEqual(cases(cc.check(snap(prs=[p]), self.hand_off(120))), ["merge-with-open-request"])

    def test_a_review_of_the_advisor_is_answered_by_its_link(self):
        url = "https://github.com/hum/proj/pull/120#pullrequestreview-77"
        p = pr(120, assignees=[HUMAN], reviews=[comment("Please rename it." + ADVISOR, author=HUMAN, url=url)],
               comments=[comment("Renamed, for %s.\n\n— Claude (orchestrator)" % url, at="2026-11-20T10:05:00Z")])
        self.assertEqual(cc.check(snap(prs=[p]), self.hand_off(120)), [])

    def test_an_advisor_comment_that_links_a_decision_is_a_request_like_any_other(self):
        # #169 removes #97's PR-level plain-words summary, so a link to a thread no longer excuses a comment.
        p = pr(120, assignees=[HUMAN], comments=[comment(
            "Decision 7 needs a third option: https://github.com/hum/proj/pull/120#discussion_r7" + ADVISOR,
            author=HUMAN)])
        self.assertEqual(cases(cc.check(snap(prs=[p]), self.hand_off(120))), ["merge-with-open-request"])

    def test_a_fix_item_with_no_commit_holds_the_merge(self):
        review = "Index: 2 Fix.\n\n## Fix\n1. Rename the flag. abc1234\n2. Add the test.\n\n## Notes\n1. fine, filed #9\n\n— Claude (reviewer)"
        p = pr(120, assignees=[HUMAN], comments=[comment(review)], commits=[OID])
        found = cc.check(snap(prs=[p]), self.hand_off(120))
        self.assertEqual(cases(found), ["merge-with-open-request"])
        self.assertIn("Fix item 2", found[0]["problem"])

    def test_every_fix_item_answered_is_fine(self):
        review = ("**Fix**\n1. Rename the flag. Fixed in abc1234.\n2. Add the test: not fixed, because the "
                  "hook has none.\n\n**Notes**\n1. fine, filed #9\n\n— Claude (reviewer)")
        p = pr(120, assignees=[HUMAN], reviews=[comment(review)], commits=[OID])
        self.assertEqual(cc.check(snap(prs=[p]), self.hand_off(120)), [])

    def fix_post(self, item):
        return "## Fix\n1. %s\n\n## Notes\n1. fine, filed #9\n\n— Claude (reviewer)" % item

    def test_a_fix_item_sha_must_be_a_commit_on_the_pr(self):
        # #159: any hex or digit word of 7 or more characters passed as the commit.
        for item in ["Rename the flag. See 1234567.", "Rename the flag, issue 20261122.",
                     "Rename the flag. See abc1235.", "See https://github.com/hum/proj/commit/fff0000"]:
            p = pr(120, assignees=[HUMAN], comments=[comment(self.fix_post(item))], commits=[OID])
            found = cc.check(snap(prs=[p]), self.hand_off(120))
            self.assertEqual(cases(found), ["merge-with-open-request"], item)
            self.assertIn("Fix item 1", found[0]["problem"])

    def test_a_commit_on_the_pr_in_any_form_answers_the_item(self):
        # "See", not "Fixed": a status word at the start of a sentence settles the item on its own (#188).
        for item in ["See abc1234.", "See `%s`." % OID, "See: %s" % OID[:12],
                     "See ABC1234.", "See https://github.com/hum/proj/commit/%s" % OID,
                     "See https://github.com/hum/proj/pull/120/commits/abc12345"]:
            p = pr(120, assignees=[HUMAN], comments=[comment(self.fix_post(item))], commits=["0" * 40, OID])
            self.assertEqual(cc.check(snap(prs=[p]), self.hand_off(120)), [], item)

    def test_a_reason_still_answers_the_item_with_no_commit(self):
        p = pr(120, assignees=[HUMAN], comments=[comment(self.fix_post("Add the test. Won't fix: no hook."))])
        self.assertEqual(cc.check(snap(prs=[p]), self.hand_off(120)), [])

    def test_only_a_merge_hand_off_is_checked(self):
        p = pr(120, assignees=[HUMAN], comments=[comment("Please add it." + ADVISOR, author=HUMAN)])
        self.assertEqual(cc.check(snap(prs=[p])), [])


class PlaybookListsEveryCase(unittest.TestCase):
    def test_every_case_is_in_the_playbook(self):
        with open(os.path.join(os.path.dirname(HERE), "docs", "playbook.md"), encoding="utf-8") as f:
            playbook = f.read()
        for case in cc.CASES:
            self.assertIn("**%s:**" % case["id"], playbook, case["id"])


class NoAdvisorSummaryCase(unittest.TestCase):
    """#169 removes #97's rule: the advisor no longer posts a PR-level plain-words comment for each
    Decision, so nothing checks for one."""

    def test_the_case_is_gone(self):
        self.assertNotIn("decision-without-advisor-comment", [c["id"] for c in cc.CASES])

    def test_a_decision_hand_off_needs_no_advisor_comment(self):
        p = pr(120, assignees=[HUMAN], threads=[thread(comment(DECISION, at="2026-11-21T10:00:00Z"))],
               comments=[comment("notes" + ADVISOR, author=HUMAN, at="2026-11-21T09:00:00Z")])
        hand_off = {"prs": [120], "merge": [], "issues": [], "decisions": [120]}
        self.assertEqual(cc.check(snap(prs=[p]), hand_off), [])


def oracle_column(c, prs, worktrees):
    """The one column a card belongs in, or a set of columns that are all fine, worked out separately."""
    if c["state"] == "CLOSED":
        return {"done"}
    mine = [p for p in prs if c["number"] in p["closes"] or p["head"].split("-")[:2] == ["issue", str(c["number"])]]
    if any(c["number"] in p["closes"] and not p["draft"] for p in mine):
        return {"in review"}
    if any(c["number"] in p["closes"] for p in mine):
        return {"in progress"}  # its PRs are all drafts (#156)
    if mine or any(w.split("-")[:2] == ["issue", str(c["number"])] for w in worktrees):
        return {"in progress", "in review"}
    return {"todo", "in progress", "in review"}


class BoardProperties(unittest.TestCase):
    """Random boards: a card is named by a board case exactly when the oracle says its column is wrong."""

    def test_against_the_oracle(self):
        rng = random.Random(121)
        statuses = ["todo", "in progress", "in review", "done"]
        for _ in range(400):
            numbers = rng.sample(range(1, 60), rng.randint(1, 8))
            board = [card(n, rng.choice(statuses), rng.choice(["OPEN", "CLOSED"])) for n in numbers]
            prs, worktrees = [], []
            for k, n in enumerate(numbers):
                roll = rng.random()
                if roll < 0.3:
                    prs.append(pr(100 + k, closes=[n], draft=rng.random() < 0.5,
                                  head=rng.choice(["issue-%d-x" % n, "other-%d" % k])))
                elif roll < 0.45:
                    worktrees.append(rng.choice(["issue-%d-y" % n, "issue-%d" % n, "issue-%d9-z" % n]))
            found = cc.check(snap(board=board, prs=prs, worktrees=worktrees))
            named = {p["card"] for p in found if p["case"] in ("build-in-todo", "pr-ready-not-in-review",
                                                               "in-review-with-draft-pr", "board-vs-issue")}
            expected = {c["number"] for c in board if c["status"] not in oracle_column(c, prs, worktrees)}
            self.assertEqual(named, expected, (board, prs, worktrees, found))


# ---------------------------------------------------------------- from GitHub's answer

def graphql_answer(items, prs, has_next=False, cursor=None):
    return {"data": {
        "repository": {
            "projectsV2": {"nodes": [{"items": {"pageInfo": {"hasNextPage": has_next, "endCursor": cursor},
                                                "nodes": items}}]},
            "pullRequests": {"nodes": prs}}}}


def gql_item(n, status, state="OPEN"):
    return {"fieldValueByName": {"name": status}, "content": {"number": n, "state": state}}


def gql_pr(n, closes=(), draft=False, head="issue-1-x", commits=(), comments=()):
    return {"number": n, "isDraft": draft, "headRefName": head,
            "commits": {"nodes": [{"commit": {"oid": c}} for c in commits]},
            "closingIssuesReferences": {"nodes": [{"number": c} for c in closes]},
            "comments": {"nodes": [{"body": b, "author": {"login": CLAUDE}, "createdAt": "2026-11-20T10:00:00Z",
                                    "url": "https://github.com/hum/proj/pull/%d#issuecomment-1" % n}
                                   for b in comments]},
            "reviews": {"nodes": []}}


class FromGitHub(unittest.TestCase):
    def test_the_answer_becomes_a_snapshot(self):
        answer = graphql_answer([gql_item(1, "Todo"), gql_item(2, "In progress"), {"content": {}}],
                                [gql_pr(5, closes=[2], draft=True, head="issue-2-x",
                                        comments=["## Fix\n1. Rename the flag.\n\n— Claude (reviewer)"])])
        s = cc.from_answers([answer], REPO, CLAUDE, ["issue-2-x"])
        self.assertEqual([(c["number"], c["status"]) for c in s["board"]], [(1, "todo"), (2, "in progress")])
        self.assertEqual(s["prs"][0]["closes"], [2])
        self.assertTrue(s["prs"][0]["draft"])
        self.assertEqual(s["prs"][0]["comments"][0]["author"], CLAUDE)
        self.assertEqual(s["prs"][0]["commits"], [])
        self.assertEqual(s["agents"], {})
        self.assertEqual(cc.check(s), [])
        # The Fix item nobody reported on is found from GitHub's answer too, when the turn asks for the merge.
        self.assertEqual(cases(cc.check(s, {"merge": [5]})), ["merge-with-open-request"])

    def test_commits_and_agents(self):
        answer = graphql_answer([], [gql_pr(5, commits=[OID])])
        s = cc.from_answers([answer], REPO, CLAUDE, [], agents={"a1": [3]})
        self.assertEqual(s["prs"][0]["commits"], [OID])
        self.assertEqual(s["agents"], {"a1": [3]})

    def test_the_query_asks_for_each_prs_commits(self):
        self.assertIn("commits(", cc.QUERY)
        self.assertIn("oid", cc.QUERY)

    def test_the_query_reads_only_what_the_cases_need(self):
        # #188: no assignees, review threads, merged PRs or card comments; no case reads them any more.
        for gone in ("assignees", "reviewThreads", "MERGED", "search(", "owner {"):
            self.assertNotIn(gone, cc.QUERY + cc.PAGE, gone)

    def test_no_board(self):
        answer = graphql_answer([], [])
        answer["data"]["repository"]["projectsV2"]["nodes"] = []
        self.assertEqual(cc.from_answers([answer], REPO, CLAUDE, [])["board"], [])

    def test_worktree_branches(self):
        folder = tempfile.mkdtemp()
        subprocess.run(["git", "init", "-q", "-b", "main", folder], check=True, timeout=30)
        subprocess.run(["git", "-C", folder, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q",
                        "--allow-empty", "-m", "x"], check=True, timeout=30)
        wt = os.path.join(tempfile.mkdtemp(), "wt")
        subprocess.run(["git", "-C", folder, "worktree", "add", "-q", "-b", "issue-7-thing", wt], check=True, timeout=30)
        self.assertEqual(sorted(cc.worktree_branches(folder)), ["issue-7-thing", "main"])
        self.assertEqual(cc.worktree_branches(os.path.join(folder, "missing")), [])


# ---------------------------------------------------------------- the script, run for real

def fake_gh(folder, pages, fail=False):
    """A gh that answers each `gh api graphql` with the next page in pages, or fails."""
    for i, page in enumerate(pages):
        with open(os.path.join(folder, "page-%d.json" % i), "w") as f:
            json.dump(page, f)
    calls = os.path.join(folder, "calls.txt")
    count = os.path.join(folder, "count")
    with open(count, "w") as f:
        f.write("0")
    gh = os.path.join(folder, "gh")
    with open(gh, "w") as f:
        f.write("#!/bin/sh\nprintf '%%s\\n' \"$*\" >> '%s'\n" % calls)
        if fail:
            f.write("echo 'HTTP 502' >&2\nexit 1\n")
        else:
            f.write("n=$(cat '%s'); echo $((n+1)) > '%s'\ncat '%s'/page-$n.json\n" % (count, count, folder))
    os.chmod(gh, os.stat(gh).st_mode | stat.S_IEXEC)
    return calls


class Script(unittest.TestCase):
    def run_script(self, pages, fail=False, extra=()):
        folder = tempfile.mkdtemp()
        calls = fake_gh(folder, pages, fail)
        env = dict(os.environ, PATH=folder + os.pathsep + os.environ["PATH"])
        r = subprocess.run([sys.executable, SCRIPT, "--repo", REPO, "--claude-login", CLAUDE,
                            "--project", folder] + list(extra),
                           capture_output=True, text=True, env=env, timeout=60)
        with open(calls) as f:
            return r, f.read()

    def test_problems_exit_1_and_name_the_case(self):
        r, calls = self.run_script([graphql_answer([gql_item(3, "Done", "OPEN")], [])])
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("board-vs-issue", r.stdout)
        self.assertIn("#3", r.stdout)
        self.assertIn("api graphql", calls)

    def test_all_consistent_exits_0(self):
        r, _ = self.run_script([graphql_answer([gql_item(3, "Done", "CLOSED")], [])])
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("consistent", r.stdout.lower())

    def test_reads_every_page_of_the_board(self):
        first = graphql_answer([gql_item(1, "Todo")], [], has_next=True, cursor="C1")
        second = graphql_answer([gql_item(2, "Done", "OPEN")], [])
        r, calls = self.run_script([first, second])
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("#2", r.stdout)
        self.assertIn("after=C1", calls)

    def test_a_github_error_is_no_problem(self):
        r, _ = self.run_script([], fail=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("couldn't run", r.stderr)


class Budget(unittest.TestCase):
    """Review fix 2 on #157: the git worktree list comes out of the check's budget, never on top of it."""

    def fetch_with_slow_gh(self, budget, delay):
        folder = tempfile.mkdtemp()
        with open(os.path.join(folder, "page.json"), "w") as f:
            json.dump(graphql_answer([], []), f)
        gh = os.path.join(folder, "gh")
        with open(gh, "w") as f:
            f.write("#!/bin/sh\nsleep %s\ncat '%s/page.json'\n" % (delay, folder))
        os.chmod(gh, os.stat(gh).st_mode | stat.S_IEXEC)
        seen = []
        real = cc.worktree_branches
        cc.worktree_branches = lambda project, time_limit=5: seen.append(time_limit) or []
        try:
            return cc.fetch(REPO, folder, CLAUDE, gh=gh, budget=budget, time_limit=budget), seen
        finally:
            cc.worktree_branches = real

    def test_the_worktree_call_gets_only_what_is_left(self):
        _, seen = self.fetch_with_slow_gh(budget=3, delay=1)
        self.assertEqual(len(seen), 1)
        self.assertLessEqual(seen[0], 2.05)
        self.assertGreater(seen[0], 0)

    def test_no_time_left_is_an_error_not_an_overrun(self):
        with self.assertRaises((cc.OutOfTime, subprocess.TimeoutExpired)):
            self.fetch_with_slow_gh(budget=0.5, delay=1)


class TimeLimits(unittest.TestCase):
    def test_every_child_has_a_time_limit(self):
        with open(SCRIPT, encoding="utf-8") as f:
            source = f.read()
        calls = source.count("subprocess.run(")
        self.assertGreater(calls, 0)
        self.assertEqual(calls, source.count("timeout="))


if __name__ == "__main__":
    unittest.main()
