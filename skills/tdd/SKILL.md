---
name: tdd
description: Turn an approved PRD into a technical design doc (TDD) — architecture, test plan, PR-sized work pieces. Use only after PRD gate 1 is approved.
---
Input: the approved PRD. Output: `docs/TDD.md` from the template the project's level picks, below.

The project's `level:` line in CLAUDE.md sets how much the TDD holds (playbook, "Prototype or production"). A prototype's TDD is one page, from `templates/TDD-prototype-template.md`, and its test plan is one browser at one width with plain unit tests. At prototype level, the test plan and the work pieces leave out the production add-ons, such as the rollback trial, the live smoke test, the Lighthouse speed check, the size limit, accessibility and contrast checks, mutation testing and property-based tests, unless the human asks for one. Production, and a project with no level line or with the old name `commercial` on it, gets the full-length TDD, from `templates/TDD-template.md`, and its test plan covers every check in the playbook's add-on list.

Before step 1: open an issue called "TDD" and add it to the project's board in In progress. Move the card to the top of In progress (see build step 1). The TDD's PR description says "Closes #N" for the TDD issue, so the merge at gate 2 moves it to Done.

1. Design the system with `docs/system-design-guide.md`. Choose the simplest stack that meets the PRD. Name the real hosting, CI and the store for each kind of data. Don't default to local files or in-memory data: hosts often wipe both on every deploy.
2. Test plan maps 1:1 to the PRD's acceptance criteria. Mark the tests that depend on screen width. Those run at every width; the rest run at one width. A prototype has one width, so it marks none. Every child process the code or tests start has a time limit (for example `timeout` on `spawnSync`, `execSync` or `subprocess.run`), so one stuck child can't stall a whole run.
3. Break work into PR-sized pieces (each shippable alone, ordered by dependency). Leave out the CI and hosting setup: the cards skill adds it as the Tests and hosting card, which every piece needs merged first. If the PRD input issue or the PRD names how to split the build, use that split.
   - For each piece, name the pieces that must be merged before it starts.
   - Say which pieces can be built at the same time. They must touch different code.
   - Mark the pieces whose result is mostly a matter of taste, such as the look or how something feels, with "Early look". The human looks at these during the build.
   - For each piece, say what the human will look at on its PR: usually the preview link and one check that takes a minute or two. If there is no preview, name a command to try instead.
4. Get it reviewed, the same way as the PRD:
   - First, run `/apb:review`: the reviewer checks the TDD against the PRD.
   - Then hand the human a short summary, not the TDD, as prd step 7 does: a few lines in chat, in three parts, and never "go read the TDD".
     - **What you need to know:** the choices that shape the build, one line each, for example "Hosting: GitHub Pages: free, but no preview of each PR."
     - **What you need to decide:** only what passes the playbook's ask test ("Ask the human only when the answer matters"): a different answer would change what gets built and would be costly to change later. The reviewer's Decisions, each linked to its thread with its recommendation and not asked in chat, and the TDD's own open questions, asked in chat one at a time, each with a recommended answer. If there are none, say "Nothing to decide."
     - **"Decided for you":** one block, one line each: every other choice, yours and the reviewer's Decided for you items, with what was chosen and why. Number them as prd step 7 does: the reviewer's items keep their review numbers, and yours go on from the review's last item. Record each in the TDD's "Decided for you" section. The human can overturn any of them at any time by its number.
   - Get the human's yes before the merge. A clear yes is approval; praise that comes with open questions is not. Ask only when it's genuinely unclear.
   - At gate 2, the hand-off is "1 thing for you to do right now: say yes to PR #N, or what to change." Ask for the merge after the post-approval updates are in.
   - After the yes, in the same PR: mark the TDD approved at the top, add a line to `docs/HISTORY.md`, and ask the human to merge. Merging is gate 2.
   - If the human merges first, the merge is the approval: don't ask again, and make these updates in the Tests and hosting card's PR (cards step 1), not in a PR of their own, so they are on a card.
5. Right after the TDD merges, run the cards skill (`/apb:cards`) on your own, before any other work: don't wait for the human to type it. The tdd skill sets up nothing itself: CI, hosting and the go-live check are the first build card, "Tests and hosting", which the cards skill makes from the TDD. So from the TDD's merge on, every stretch of non-trivial work is on a card (playbook, step 3).
