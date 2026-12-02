# Playbook archive: the stories behind the rules

`docs/playbook.md` keeps the rules. This file keeps the incidents that led to them, so the playbook stays short. Nothing here is a rule: each rule lives in the playbook, under the heading named below. Moved here by the gardening pass, #196.

## Session settings

- **Startup self-check.** Starting a new orchestrator session used to bring old problems back (no watcher, posting as the human, the Stop hook not running), and the human found each one later. The self-check was added so each comes up as a ❌ line at session start.

## Work that has to be spread out over time

- **A service limits how much you can do in a given time.** ChatGPT's image tool made a limited number of images in a row, then refused until a reset time it named, often an hour or more later. Near the limit it also got worse, putting several images into one picture. A batch of up to four images every 20 minutes stayed under the limit.

## What every watcher does

- **The advisor's watcher** broke on Nov 21, 2026: a new cloud chat replaces its machine after each reply, so the background job dies within minutes (anthropics/claude-code#111511).

## While Claude waits

- **The watchers share one GitHub budget.** Before the cheap first query, a single query read everything and cost 91 points.

## Rules a script can check

- **The flywheel rule.** The rule that was never broken on 2026-11-20 was the one enforced by code (the deny list on pushes to main); rules written only as prose were skipped whenever Code took a path the rule wasn't attached to.
- **build-in-todo:** 2026-11-20: #117 and #118 were built as separate sessions while their cards sat in Todo.
- **in-review-with-draft-pr:** 2026-11-21: #153 and #140 went to In review a minute after their draft PRs #154 and #155 opened (#156).
- **hand-off-not-assigned:** 2026-11-21 4:36 PM: #132 and PR #134 waited on the human with no assignee.
- **resolved-decision-unconfirmed:** 2026-11-20: Decision 6 on PR #119 was resolved, and nothing acted on it until the human asked.
- **reply-in-unanswered-decision:** 2026-11-20: the orchestrator's summary went inside Decision 7's thread on PR #120.
- **merge-with-open-request:** 2026-11-20: PR #120 was called ready while the advisor's playbook comment was still unapplied.
- **loose-follow-up:** 2026-11-22: PR #161 Note 2, PR #163 Note 6 and PR #164's advisor comment ("file one card") were left with no card until the human asked what was missing (#173).
- **one-ask:** 2026-11-21 ~7:15 PM and ~8:10 PM, the ask twice in one reply; 2026-11-22 ~5:08 AM in "apb orch 11", the ask in two text blocks of one turn.
- **repeated-ask:** 2026-11-21 ~8:14 PM in "apb orch 5", three replies in a row with the same ask.
- **nothing-running:** 2026-11-21 ~4:58 PM, "Nothing for you to do right now. Waiting on a new comment on #25" with nothing running.
- **malformed-ask:** 2026-11-22 8:22 and 8:23 AM in "apb orch 13" and ~10:32 AM in "apb orch 14", a bare "Nothing for you to do." with a builder running (#159).
