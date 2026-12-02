"""Each misfire of the end-of-turn rules that #188 lists, as a test that it no longer fires.

Run from the repo root: python3 -m unittest hooks/test_end_of_turn_misfires.py

Each test is built from the message or the GitHub state that was sent back, taken from the session
transcripts and the events files of tahoe-tracker (Nov 22-24) and random-quote (Dec 1-2), and from #188's
comments. Each misfire comes with its other direction: what the rule it belonged to still catches, if
the rule was kept.
"""
import importlib.util
import json
import os
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


stop = load("apb_stop_188", os.path.join(HERE, "apb-stop.py"))
cc = load("consistency_check_188", os.path.join(SCRIPTS, "consistency-check.py"))
decisions = load("decision_check_188", os.path.join(SCRIPTS, "decision-check.py"))

HUMAN, CLAUDE, REPO = "hum", "claude-bot", "hum/proj"
OID = "abc1234" + "5" * 33


def project_with(events):
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "docs"))
    with open(os.path.join(d, "docs", "MAP.md"), "w") as f:
        f.write("# map\n")
    os.makedirs(os.path.join(d, ".apb"))
    with open(os.path.join(d, ".apb", "events.jsonl"), "w") as f:
        for e in events:
            e = dict(e, session="s1", time=time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()))
            f.write(json.dumps(e) + "\n")
    return d


# The human asked something, and the orchestrator looked GitHub up in the same turn.
ANSWER = [{"event": "UserPromptSubmit"}, {"event": "PostToolUse", "command": "gh pr view 4", "exit": 0}]
# A builder finished in this turn: the work ran out, so the message must end with the ask.
RAN_OUT = [{"event": "UserPromptSubmit"},
           {"event": "SubagentStart", "agent_id": "b1", "agent_type": "apb:builder"},
           {"event": "SubagentStop", "agent_id": "b1", "agent_type": "apb:builder"},
           {"event": "PostToolUse", "command": "gh pr view 19", "exit": 0}]
# A builder still running: work is in flight.
RUNNING = [{"event": "UserPromptSubmit"},
           {"event": "SubagentStart", "agent_id": "b2", "agent_type": "apb:builder"},
           {"event": "PostToolUse", "command": "gh pr view 19", "exit": 0}]


def decide(message, events):
    p = {"session_id": "s1", "transcript_path": "/none.jsonl", "stop_hook_active": False,
         "last_assistant_message": message}

    def fail(*a):
        raise OSError("no GitHub in tests")
    return stop.handle(p, project_with(events), time.time(), pr_lookup=fail, thread_lookup=fail)


class AQuestionInChatNeedsNoGitHubLink(unittest.TestCase):
    """tahoe-tracker, Nov 22 and 24: "A decision was asked without a GitHub link" fired on ordinary
    questions in conversation, and Claude added "(for reference, this is part of #22)" to get past it."""

    def test_fresh_session_or_keep_going(self):
        r = decide("This session has run very long, so starting setup in a fresh session would give it a "
                   "clean start, with everything recorded in the repo. Or I can keep going here. Which do you "
                   "prefer?", ANSWER)
        self.assertFalse(r["send_back"], r.get("note"))

    def test_which_do_you_want_to_react_to_first(self):
        r = decide("For 5, I'd draw it as a clickable mockup first.\n\nWhich do you want to react to first? "
                   "Or say go on the easy ones (2, and 4 as recommended) while we work on 1, 3 and 5.", ANSWER)
        self.assertFalse(r["send_back"], r.get("note"))

    def test_lettered_options_in_chat(self):
        r = decide("Two fixes to compare:\n- **(a)** spread the columns;\n- **(b)** narrow the panel.\n\n"
                   "Want me to fix the explorer to measure the panel's real height?", ANSWER)
        self.assertFalse(r["send_back"], r.get("note"))

    def test_a_decision_in_the_hand_off_without_a_link(self):
        # random-quote, Dec 2, 00:17: the a/b choice, asked in the hand-off itself.
        r = decide("1 thing for you to do right now: choose a) move the rollback trial to piece 3 "
                   "(recommended), or b) revert #9 now and add the line back.", ANSWER)
        self.assertFalse(r["send_back"], r.get("note"))


class TheAskSaysWhoHoldsTheBall(unittest.TestCase):
    """The ask is read for who holds the ball, not for its exact words."""

    def test_eta_unknown_during_an_outage(self):
        # random-quote, Dec 2, 9:08 AM and 9:19 AM, GitHub Actions down: sent back twice for "ETA unknown".
        for line in ["Nothing for you to do right now. Waiting on the reviewer for PR #19 and on GitHub "
                     "Actions to recover, ETA unknown.",
                     "Nothing for you to do right now. Waiting on GitHub Actions to run CI on PR #19, ETA "
                     "unknown, next check 09:26."]:
            for events in (RUNNING, RAN_OUT):
                r = decide("Actions is still in a major outage.\n\n" + line, events)
                self.assertFalse(r["send_back"], (line, r.get("note")))

    def test_waiting_with_no_eta(self):
        r = decide("Nothing for you to do right now. Waiting on the reviewer for PR #19.", RUNNING)
        self.assertFalse(r["send_back"], r.get("note"))

    def test_all_clear_in_other_words(self):
        # tahoe-tracker, Nov 23, 8:45 AM.
        r = decide("All clear: tahoe-tracker board empty except Done, no open PRs, as of 08:45.", RAN_OUT)
        self.assertFalse(r["send_back"], r.get("note"))

    def test_the_waiting_line_still_feeds_the_watchers_eta_wake(self):
        line = "Nothing for you to do right now. Waiting on CI for PR #17, ETA 9:00 AM."
        r = decide(line, RUNNING)
        self.assertFalse(r["send_back"])
        self.assertEqual(stop.ask_block(line)["holder"], "claude")

    def test_still_sent_back_when_no_one_holds_the_ball(self):
        # The other direction: the principle still holds. Work ran out and nothing says who's next.
        r = decide("PR #19 is ready. The reviewer found nothing.", RAN_OUT)
        self.assertTrue(r["send_back"])
        self.assertIn("Say who holds the ball", r["note"])

    def test_a_bare_nothing_for_you_to_do_is_still_sent_back(self):
        # #159: "Nothing for you to do." with a builder running says neither what nor until when.
        r = decide("The builder is on it.\n\nNothing for you to do.", RUNNING)
        self.assertTrue(r["send_back"])


def comment(body, author=CLAUDE, at="2026-11-24T10:00:00Z", url="https://github.com/hum/proj/pull/23#c"):
    return {"body": body, "author": author, "createdAt": at, "url": url}


def pr(n, closes=(), draft=False, assignees=(), threads=(), comments=(), reviews=(), commits=()):
    return {"number": n, "draft": draft, "head": "issue-%d-x" % (closes[0] if closes else n),
            "assignees": list(assignees), "closes": list(closes), "threads": list(threads),
            "comments": list(comments), "reviews": list(reviews), "commits": list(commits)}


def card(n, status="in review", state="OPEN", assignees=(), last_comment=None):
    return {"number": n, "status": status, "state": state, "assignees": list(assignees),
            "last_comment": last_comment}


def snap(board=(), prs=(), merged=(), assigned=()):
    return {"repo": REPO, "human": HUMAN, "claude_login": CLAUDE, "board": list(board), "prs": list(prs),
            "merged": list(merged), "worktrees": [], "assigned": list(assigned), "agents": {}}


def cases(found):
    return sorted({p["case"] for p in found})


DECISION = ("**Decision 4.** Should the panel be 360 px or 400 px wide?\n(a) 360 px\n(b) 400 px\n"
            "Recommended: a\nResolve with no reply = a")


class TheRecordOfTheHumansDecisionStays(unittest.TestCase):
    """tahoe-tracker, Nov 23 and 24: "Delete that reply" asked Claude to delete the note that recorded the
    human's chat answer in the Decision thread, 8 times; auto mode blocked the delete, so it fired again."""

    def test_claudes_note_in_an_unanswered_thread_is_no_problem(self):
        t = {"isResolved": False, "comments": [
            comment(DECISION),
            comment("Your answer in chat: (b). Recorded here.\n\n— Claude (orchestrator)",
                    at="2026-11-24T11:00:00Z")]}
        found = cc.check(snap(board=[card(22)], prs=[pr(23, closes=[22], threads=[t])]), {"merge": [23]})
        self.assertEqual(found, [])


class AResolvedDecisionNeedsNoConfirmingReply(unittest.TestCase):
    """random-quote, Dec 1 and 2: resolved Decisions on PRs #5 and #17 sent the hand-off back until Claude
    replied "Resolved = a" in each, after it had already acted on them."""

    def test_a_resolved_decision_with_no_reply(self):
        t = {"isResolved": True, "comments": [comment(DECISION)]}
        found = cc.check(snap(board=[card(4)], prs=[pr(5, closes=[4], threads=[t])]), {"merge": [5]})
        self.assertEqual(found, [])


NOTES_POST = ("## Notes\n\n7. Column width: the TDD should name it.\n8. The 18-25 quote count is a one-time "
              "check.\n9. The duplicate check could ignore case.\n\n— Claude (reviewer)")


class NoNoActionReplyPerNote(unittest.TestCase):
    """tahoe-tracker and random-quote: before each merge hand-off, every reviewer Note needed its own
    "no action" reply or a card, even when it was handled or minor (8 send-backs)."""

    def test_a_merge_with_unreplied_notes(self):
        p = pr(5, closes=[4], comments=[comment(NOTES_POST)])
        found = cc.check(snap(board=[card(4)], prs=[p]), {"merge": [5]})
        self.assertEqual(found, [])

    def test_a_merge_noticed_with_unreplied_notes(self):
        p = pr(26, closes=[25], comments=[comment(NOTES_POST)])
        found = cc.check(snap(merged=[p]), {"merge": [], "merged": [26]})
        self.assertEqual(found, [])

    def test_an_ask_for_a_card(self):
        p = pr(164, comments=[comment("Worth a follow-up: want a card for the docs? Say so.\n\n"
                                      "— Claude (reviewer)")])
        found = cc.check(snap(prs=[p]), {"merge": [164]})
        self.assertEqual(found, [])


def fix_post(status):
    return ("## Fix\n\n1. The PR description says \"both oracles\"; it should say \"the R2 oracle\". %s\n\n"
            "— Claude (reviewer)" % status)


class AFixItemsStatusIsReadForItsMeaning(unittest.TestCase):
    """tahoe-tracker PR #4 and random-quote PR #15: "Done, no commit" was rejected and "no change"
    accepted, so Claude reworded a true status only to pass."""

    def check(self, status):
        p = pr(15, closes=[10], comments=[comment(fix_post(status))], commits=[OID])
        return cc.check(snap(board=[card(10)], prs=[p]), {"merge": [15]})

    def test_statuses_that_were_sent_back(self):
        for status in ["**Done, no commit:** it was the PR description.",
                       "Fixed with no commit: the change is in the PR description.",
                       "Applied in the PR description; nothing to commit.",
                       "**Done in #3, no change to this PR.**"]:
            self.assertEqual(self.check(status), [], status)

    def test_a_commit_still_settles_it(self):
        self.assertEqual(self.check("See abc1234."), [])

    def test_a_status_word_in_the_problem_itself_reports_nothing(self):
        # Review Fix 3 on #224: the reviewer's own words ("skipped", "done", "unchanged") are no report.
        for item in ["The hook skipped the check when the PR is a draft; make it run on drafts too.",
                     "The page is done loading before the quote shows; wait for it.",
                     "The flag stays unchanged after a merge; reset it."]:
            p = pr(15, closes=[10], comments=[comment("## Fix\n\n1. %s\n\n— Claude (reviewer)" % item)],
                   commits=[OID])
            found = cc.check(snap(board=[card(10)], prs=[p]), {"merge": [15]})
            self.assertEqual(cases(found), ["merge-with-open-request"], item)
            # The same item with a report after it is settled.
            p["comments"][0]["body"] = p["comments"][0]["body"].replace(item, item + " Done, no commit.")
            self.assertEqual(cc.check(snap(board=[card(10)], prs=[p]), {"merge": [15]}), [], item)

    def test_an_item_with_nothing_said_about_it_still_holds_the_merge(self):
        # The other direction: the rule is kept. An item nobody reported on holds the merge.
        found = self.check("")
        self.assertEqual(cases(found), ["merge-with-open-request"])


class TheAssigneeIsNotChecked(unittest.TestCase):
    """tahoe-tracker and random-quote: assign and unassign the human on every hand-off and merge (13
    send-backs), which the human never used; on #98 and #198 it asked to unassign the human while
    Claude's question was open on the card."""

    def test_a_hand_off_with_nothing_assigned(self):
        p = pr(3, closes=[2])
        found = cc.check(snap(board=[card(2)], prs=[p]), {"prs": [3], "merge": [3], "issues": [2]})
        self.assertEqual(found, [])

    def test_an_assignment_with_nothing_waiting(self):
        # #98, Dec 1: the question was in the card's last comment, but its "?" wasn't at a line's end.
        question = ("1. **Drop the repeated `apb-`?** Every command reads `apb:apb-...` today.\n"
                    "   - **Recommended: b.**\n\n— Claude (orchestrator)")
        found = cc.check(snap(board=[card(98, status="todo", assignees=[HUMAN],
                                          last_comment={"body": question, "author": CLAUDE})],
                              assigned=[{"kind": "issue", "number": 98, "state": "OPEN",
                                         "last_comment": {"body": question, "author": CLAUDE}, "prs": []},
                                        {"kind": "pr", "number": 2, "state": "MERGED", "draft": False}]))
        self.assertEqual(found, [])

    def test_no_case_is_about_the_assignee(self):
        ids = [c["id"] for c in cc.CASES]
        self.assertNotIn("hand-off-not-assigned", ids)
        self.assertNotIn("stale-assignment", ids)


class ADecisionLabelMayEndInAPeriod(unittest.TestCase):
    """PR #199, Dec 1: decision-check.py said three Decisions were "missing the question in one
    sentence" because they started "**Decision 10.**" rather than "**Decision 10:**"."""

    def test_period_or_colon(self):
        for label in ["**Decision 10.**", "**Decision 10:**", "Decision 10.", "10."]:
            body = "%s Should the hand-off name the card?\n(a) yes\n(b) no\nRecommended: a\n" \
                   "Resolve with no reply = a" % label
            self.assertTrue(decisions.has_question(body), label)

    def test_two_sentences_are_still_two(self):
        body = "**Decision 10.** The card is long. Should we split it?\n(a) yes\n(b) no"
        self.assertFalse(decisions.has_question(body))


if __name__ == "__main__":
    unittest.main()
