# Agentic Programming Blueprint (apb)

apb is a Claude Code plugin for building software with AI agents. You say what to build and approve each step. Claude writes the plans, the tests and the code; a separate Claude session reviews every change; only you merge.

It has been in use since July 2026: it built [hornof.org](https://hornof.org) and eclipse-sim. The [playbook](docs/playbook.md) says how it differs from [gstack](https://github.com/garrytan/gstack) and [Superpowers](https://github.com/obra/superpowers).

## What you need

- Claude Code ([quickstart](https://code.claude.com/docs/en/quickstart)) on a Claude subscription: all of apb's agents run on it.
- A GitHub account. Each project gets its own repo and a GitHub Projects board.
- `git` and `gh`, GitHub's command line tool. `/apb:setup` checks both and walks you through logging `gh` in to GitHub.

## Install

In your terminal:

```bash
claude plugin marketplace add hornof/apb
claude plugin install apb@apb
```

Or inside Claude Code (v2.1.275 or later): `/plugin install apb --marketplace hornof/apb`, then pick a scope. Older versions: `/plugin marketplace add hornof/apb` then `/plugin install apb@apb`.

Joining a project someone else already set up? Follow the [collaborator guide](docs/collaborator-guide.md) instead of the steps below.

## Your first project

Make an empty folder, open Claude Code in it, and run these commands in order. At each step Claude does the work, then tells you what to read, answer or merge. You approve by merging a PR at three gates: the PRD, the TDD and each feature.

1. `/apb:setup` creates the repo, its board and the permissions that keep Claude from asking about every command, and offers Claude a GitHub account of its own. It ends with a "Setup" PR for you to merge, a "PRD input" issue for you to answer (what to build, and for whom), and a coordination issue: the thread where you and Claude talk about anything that isn't one card.
2. `/apb:prd` turns your answers into `docs/PRD.md`, the product requirements, with mockups of the main screens. Merging its PR is gate 1.
3. `/apb:tdd` turns the PRD into `docs/TDD.md`, the technical design: the parts, how each requirement is tested, and the work split into PR-sized pieces. Merging it is gate 2.
4. `/apb:cards` puts those pieces on the board, one card each. You don't type it: Claude runs it on its own right after the TDD merges. The first card sets up the hosting and the automatic tests the TDD chose.
5. `/apb:build` builds the top card in one PR, tests first. A separate session reviews the PR with `/apb:review` before you see it. You check the preview and merge: gate 3. Run it again for the next card.

Later on:

- `/apb:autobuild` builds several cards in a row while you're away, for example overnight.
- `/apb:review` reviews any PR, or the live product, on its own.
- `/apb:update` brings the project up to date with a newer apb. Claude says when, at the start of a session.

Optional: a second reviewer can follow the project on its coordination issue, the GitHub issue named on the `coordination:` line of the project's `CLAUDE.md`.

## The start-to-finish example

One small project, run from `/apb:setup` through the PRD, the TDD, the cards, one build, one review and one merge, with every step written down so you can run it yourself after installing.

Follow [the example](docs/example.md): a one-page site that shows a random quote, in a new public repo of your own, hosted free on GitHub Pages. About an hour of your time, over about 3 hours.

## Core rules

Tests before code · one feature per flat PR · only humans merge · the reviewer is a separate session, read-only on what it audits · verify the **deployed** artifact, not just CI · every incident becomes a written rule in CLAUDE.md the same day. Testing tools: see [How apb checks quality](#how-apb-checks-quality).

The rest of this page is reference: the whole process, how apb checks quality, and the pieces in the plugin.

## The process

```
Idea → PRD → TDD → Split the TDD into cards → Build loop → PR → Review → Merge → Deploy → Verify
        ▲gate1  ▲gate2                                            ▲gate3              (live product)
```
Humans supply the idea, comment at the gates, review and merge PRs. Claude does the rest: drafting the docs, writing tests and code, reviewing, verifying the deployed result. Full detail: `docs/playbook.md`.

## How apb checks quality

Each project's TDD picks its exact tools. These are the defaults for web projects, all well known and widely used. A commercial grade project runs them all. A prototype, the level setup recommends, skips the random-input tests, Lighthouse, axe and mutation testing, and runs its browser tests in one browser at one width (playbook, "Prototype or commercial grade").

| Check | Tool | What it catches | When it runs |
|---|---|---|---|
| Unit tests | Vitest | A function that gives a wrong answer | The unit tests run every time: on every push to a PR and to main |
| Random-input tests | fast-check, inside the Vitest tests, trying a rule on many random inputs and checking each answer against a second, simpler implementation | The cases no one thought to write a test for | With the unit tests |
| Browser tests | Playwright, in Chromium, Firefox and WebKit, at the screen widths the TDD names | A page that breaks in a real browser, or at one screen width | The quick set on every other push to a PR: the whole browser suite in one browser at one width, plus the changed test files in every browser. The full set, every browser and every width for the tests that depend on width, once per PR, when the `full-tests` label is added just before the human sees it, then on every later push to that PR and on every push to main. A change to docs only skips the browser tests |
| Speed and accessibility | Lighthouse, and axe inside the Playwright tests | A slow page, or one that is hard to use with a keyboard or screen reader | Lighthouse on the PR's preview, as the TDD sets it up; axe with the browser tests |
| Mutation testing | Stryker | Tests that pass but would miss a real bug: it plants small bugs in the code and checks that a test fails each time | Automatically, as the TDD sets it up |
| Deliberate-bug check | The builder, by hand: it puts one real bug back in | Tests that look thorough but miss the bug that actually happened | Once per project, on the first build PR with real logic |
| Hand check | The reviewer and the human, on the Cloudflare Pages preview of each PR | What the tests couldn't check; the builder lists these in the PR | On every PR, before the merge |

GitHub Actions runs the tests. After every merge, the orchestrator checks the live product too, not just the tests.

apb's own code is checked the same way. Every script and hook has its own test file with random-input tests, several checked against a second, simpler implementation. One test checks that every child process they start has a time limit, and the PRs that change them report a mutation check.

## How the orchestrator and the agents talk

The orchestrator (the main Claude Code session, the one the human talks to) starts each builder and reviewer with a written brief. It can message one while it runs, gets each one's final report, and can read each one's full log. All of them run in Claude Code on the same laptop, so the orchestrator sees everything they do; an orchestrator in the cloud couldn't, and the human would have to copy chats across by hand. Where the logs are, and how to drill down when a step looks wrong: the playbook's "How the orchestrator and the agents talk".

## What's in the box

| Piece | What it does |
|---|---|
| `skills/setup` | Walks you through repo, board, Claude's own GitHub account, and (optional) @claude-bot setup — prompts you for the manual steps |
| `skills/prd` | Turns the PRD input into a one-page PRD with checkable acceptance criteria |
| `skills/tdd` | Turns an approved PRD into a TDD: architecture, test plan, PR-sized pieces |
| `skills/cards` | Turns an approved TDD into GitHub Issues on a Projects board, starting with the setup card: CI, deploys and the setup check |
| `skills/build` | The orchestrator (the main Claude Code session) takes the next card from the board and spawns the builder subagent on it |
| `skills/autobuild` | Runs the loop unattended over several cards — launch protocol, liveness by commit age, halt conditions |
| `skills/update` | Brings a project up to date with apb: takes what apb changed in `templates/` and the setup steps since the version in the project's `apb version:` line, in one PR in the project. apb keeps no list of its projects; each project pulls |
| `skills/review` | Runs one review round on every PR, code or docs, in a separate context that did not write it |
| `agents/builder`, `agents/reviewer` | The two subagents the orchestrator spawns; the separated roles |
| `hooks/` | Every hook acts in each apb project (a folder with `docs/MAP.md`) and in the apb repo itself; `hooks/apb_folder.py` holds that one rule. Writes `.apb/events.jsonl` there: one line per prompt (the human's messages, and the ones Claude Code sends itself, such as a background agent reporting back), agent start and stop, shell command, checklist item, turn end and notification, so the orchestrator can see and time each step. A Stop hook makes the orchestrator end its message with who holds the ball when its work runs out, and reminds the human once if they've held it for 30 minutes. It also sends back a message that gives a PR, issue or card `#N`, or a count of them, a state (open, merged, closed, done, in review, on the board, or in a column) without a lookup in the same turn: a `gh` or `git` command, or a run of the map or progress-page script. It sends back a turn with more than one ask line, prose after its ask, the same ask again with no word from the human, or a "Nothing for you to do" line while nothing runs, and, when a turn hands something over or starts an agent, runs the end-of-turn check, `scripts/consistency-check.py`. A brief check refuses a brief to a builder or reviewer that tells it how to format or post its work, and a report that says it "departed from" its file sends back every hand-off to the human, up to 3 times a turn, until the orchestrator runs `hooks/apb-brief.py resolve`. A watcher hook keeps `scripts/apb-watch.py` running for the orchestrator alone (not in a build or review session's git worktree; the newest session started in the main checkout takes it over; a reopened old one doesn't), on the project's repo and its coordination issue (with a second watcher when that issue is in another repo), and wakes it when a watcher finds something. A version check says, at session start and in a watcher's wake after a merge, when main's apb plugin is newer than the session's, with the update commands; at session start in the apb repo it also pulls a `main` that is only behind `origin/main` (clean, no local commits) itself, and says when the checkout is off `main`, or behind and can't be pulled as a fast-forward. When `gh pr ready` succeeds, in any session or agent, a hook moves each card the PR closes to the top of In review (and back to In progress after `gh pr ready --undo`); opening a draft moves nothing. A pop-up check refuses multiple-choice cards and the desktop app's end-of-turn question buttons, except while the setup skill runs, and tells Claude to ask in chat |
| `scripts/apb-watch.py` | Runs in the background while the orchestrator waits. It exits when something needs it: a PR merged, opened or commented on, checks finished, a command stuck with no CPU, an agent gone quiet, a check-in time, or the orchestrator's stated ETA passing. It reads GitHub every 2 minutes while the repo is active and every 15 minutes once it has been quiet for an hour, and all the watchers on a machine together stay under 1,000 of the account's 5,000 GraphQL points an hour. `--list` shows the running watchers and the budget left |
| `scripts/board-move.py` | Moves a card as part of the step that needs it: `start-build N` puts the card at the top of In progress before a build starts, `pr-ready M` puts each card that a PR ready for review closes at the top of In review (it refuses a draft; the plugin's hook runs it when `gh pr ready` succeeds), and `pr-draft M` puts each card a draft PR closes back at the top of In progress. It writes to the board |
| `scripts/claude-account.py` | Stores the token of Claude's own GitHub account in a project's git-ignored settings, after checking it with GitHub, and sets the git author, so GitHub shows Claude's work as the account's. It never shows the token |
| `scripts/claude-account-sources.py` | Lists the earlier apb projects on this computer that already hold the token of Claude's GitHub account, oldest first, so setup can offer to reuse the account and copy the token from the oldest. It never shows the token |
| `scripts/card-times.py` | When a card closes, posts one comment on its issue with the minutes spent in build, in review and with the human, how many times the PR was handed to the human, and how many of the human's messages were more than a routine reply. It reads the events file and GitHub; `--collect` lists every card's numbers for a retrospective |
| `scripts/comment-author.py` | Tells Claude's GitHub comments from the human's, for `card-times.py`, `decision-check.py` and `consistency-check.py`: by the author login when Claude has its own account, and by the role signature, which still counts for older comments and projects without the account |
| `scripts/consistency-check.py` | The end-of-turn check: compares the board with GitHub and with the builds on this computer (a card in Todo while it is built, a ready PR's card not In review, a card In review while its PR is a draft, Done against the issue's state, assignments, unconfirmed or interrupted Decisions, a merge asked while a request is unanswered) and names each problem with the incident that added its case. The Stop hook runs it. It reads GitHub |
| `scripts/decision-check.py` | Checks a PR's Decision threads: that each has the fixed shape before the hand-off, and whether each is answered (only the human's own replies count), so a builder implements a Decision only once the human has chosen. It reads GitHub |
| `scripts/human-turn.py` | Lists the cards and PRs assigned to the human (the "your turn" flag) and reports each stale one: nothing open on it any more, such as a merged PR or an answered question. It prints the command that clears it. It reads GitHub |
| `scripts/map-artifact.py` | Builds the map artifact, a Claude artifact, from a project's `docs/MAP.md`, so the two never disagree. It shows how many build cards are done, counted from GitHub |
| `scripts/progress-page.py` | Builds the progress page, a Claude artifact: who holds the ball, the stages, the board's cards by column, each running agent and its last step, each open PR and who it waits on, and how long recent agents took. It reads the events file and GitHub |
| `scripts/plugin-update.py` | The orchestrator's plugin update, once at the end of a round (#162, #195; the playbook's "Run the current apb plugin and checkout" says when): runs `claude plugin marketplace update apb` and `claude plugin update apb@apb`, checks the installed version against main's, and prints the hand-off: open a new session and send `Start #N.`, or the grooming message with Todo empty, or the two commands if the update failed |
| `scripts/apb-update.py` | The update skill's lookup (#186): from the project's `apb version:` line to the installed plugin's version, lists the apb PRs merged in between and the project files apb changed (`templates/`, `skills/setup/SKILL.md`, `skills/cards/SKILL.md`), with their diffs, and ends with a verdict: nothing to take, or how many files changed |
| `scripts/version-bump.py` | The apb repo's own version step: `.github/workflows/plugin-version.yml` runs it to raise the plugin version by one per merge into main, and to fail a PR that changes the version |
| `templates/` | PRD, TDD, repo-CLAUDE.md, README, LOG, LESSONS, MAP, HISTORY, reviewer-notes and .gitignore starters, and the CI workflow; the PRD, TDD and CI workflow each have a prototype form (`*-prototype-template.*`) |
| `docs/collaborator-guide.md` | Step-by-step onboarding for a teammate new to AI-assisted building |
| `docs/system-design-guide.md` | The design steps for the TDD, with common patterns and red flags |
| `docs/product-guide.md` | Product management for the human: whether a new idea belongs in the current work, the Inbox of ideas that don't, grooming them into the board's ranked Backlog column, and choosing the next round |
| `docs/playbook-archive.md` | The incidents behind the playbook's rules, kept out of the playbook so it holds only rules |
