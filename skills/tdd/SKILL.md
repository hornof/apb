---
name: tdd
description: Turn an approved PRD into a technical design doc (TDD) — architecture, test plan, PR-sized work pieces. Use only after PRD gate 1 is approved.
---
Input: the approved PRD. Output: `docs/TDD.md` from `templates/TDD-template.md`.

Before step 1: open an issue called "TDD" and add it to the project's board in In progress. Move the card to the top of In progress (see build step 1). The TDD's PR description says "Closes #N" for the TDD issue, so the merge at gate 2 moves it to Done.

1. Design the system with `docs/system-design-guide.md`. Choose the simplest stack that meets the PRD. Name the real hosting, CI and the store for each kind of data. Don't default to local files or in-memory data: hosts often wipe both on every deploy.
2. Test plan maps 1:1 to the PRD's acceptance criteria. Mark the tests that depend on screen width. Those run at every width; the rest run at one width. Every child process the code or tests start has a time limit (for example `timeout` on `spawnSync`, `execSync` or `subprocess.run`), so one stuck child can't stall a whole run.
3. Break work into PR-sized pieces (each shippable alone, ordered by dependency).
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
   - After the yes, in the same PR: mark the TDD approved at the top, add a line to `docs/HISTORY.md`, update `docs/MAP.md`, and ask the human to merge. Merging is gate 2.
   - If the human merges first, the merge is the approval: don't ask again, and make these updates in a follow-up PR.
5. Once the TDD is approved, set up what it named, before any build card starts: (a) CI — start from `templates/ci-template.yml` and change its commands and test names to the TDD's own. Open it as a PR for the human to merge, and create the `full-tests` label (`gh label create full-tests`). The workflow runs the full set (every browser, and every width for the width-specific tests) once per PR, when the `full-tests` label is added before the hand-off (review step 4), and on every push to main. Every other push to a PR runs the quick set: the whole browser suite in one browser at one width, plus the changed browser test files in every browser at one width. The unit tests run every time. A push that changes only docs (`LOG.md`, `README.md`, `CLAUDE.md`, `docs/`) skips the browser tests; (b) hosting — connect the repo to the host the TDD chose so main deploys and PRs get preview URLs. Do the parts that have a command line yourself; if the host needs a dashboard step a human must click, say exactly which step and why, and stop there. When Claude has its own GitHub account (setup step 5), repo settings that need admin rights, such as Pages, secrets and branch protection, run as the human: prefix the command with `env -u GH_TOKEN`.
6. Fill in the "Using it" section of README.md: how to install, run or reach the product (for example, the live address, an install command, or where to download the app). Keep it current after every merge that changes how the product is used.
7. Prove the setup works before any build item starts. Send one tiny change through every step: open a PR, let the automatic tests run, have the reviewer check it, ask the human to merge it, then check that it went live (deployed or published). The README change from step 6 can be this change. If any step fails, fix it now: it's far cheaper to find a broken deploy or a permission prompt on a one-line change than on the first real feature.
