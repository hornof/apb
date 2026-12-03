# apb reference: every check, script and hook

For looking things up. You don't need any of this to use apb.

## How apb checks quality

Each project's TDD picks its exact tools. These are the defaults for a web project, all well known and widely used. A production project runs them all; the last column says what a prototype does.

| Check | Tool | What it catches | When it runs | In a prototype |
|---|---|---|---|---|
| Unit tests | Vitest | A function that gives a wrong answer | On every push to a PR and to main | Yes |
| Random-input tests | fast-check, inside the unit tests. It tries a rule on many random inputs and checks each answer against a second, simpler implementation | The cases no one thought to write a test for | With the unit tests | No |
| Browser tests | Playwright, in Chromium, Firefox and WebKit, at the screen widths the TDD names | A page that breaks in a real browser, or at one screen width | A quick set on each push to a PR until the `full-tests` label is added; then the full set, again on every later push to that PR, and on every push to main (see below) | One browser, one width, on every push except one that changes only docs |
| Speed and accessibility | Lighthouse, and axe inside the browser tests | A slow page, or one that is hard to use with a keyboard or screen reader | Lighthouse on the PR's preview; axe with the browser tests | No |
| Mutation testing | Stryker. It plants small bugs in the code and checks that a test fails each time | Tests that pass but would miss a real bug | Automatically, as the TDD sets it up | No |
| Deliberate-bug check | The builder, by hand: it puts one real bug back in | Tests that look thorough but miss the bug that actually happened | Once per project, on the first build PR with real logic | Yes |
| Hand check | The reviewer and the human, on the PR's preview | What the tests couldn't check. The builder lists these in the PR | On every PR, before the merge | Yes, on the live page after the merge |

**The two sets of browser tests.** The quick set is the whole suite in one browser at one width, plus the changed test files in every browser. The full set is every browser, and every width for the tests that depend on width. The full set starts when the `full-tests` label is added, once per PR, just before the human sees the PR. A change to docs only skips the browser tests.

GitHub Actions runs the tests. After every merge, the orchestrator also checks the live product.

apb's own code is checked the same way: every script and hook has a test file with random-input tests, one test checks that every child process has a time limit, and the PRs that change them report a mutation check.

## How the orchestrator and the agents talk

The orchestrator is the main Claude Code session, the one the human talks to. It starts each builder and reviewer with a written brief, can message one while it runs, gets each one's final report, and can read each one's full log. They all run in Claude Code on the same laptop, so the orchestrator sees everything they do. The playbook's "How the orchestrator and the agents talk" says where the logs are and how to dig in when a step looks wrong.

## Where a project lives

| Place | What's there |
|---|---|
| GitHub repo | Code, PRD, TDD, pull requests and reviews |
| GitHub Projects board | Every card and where it stands |
| Your computer | The project folder Claude Code works in |
| Claude artifacts | Clickable mockups |
| Live site | What the last merge published |

## What's in the box

### Skills

Each skill is a command you type, or one Claude runs for you.

| Piece | What it does |
|---|---|
| `skills/setup` | Walks you through the repo, the board and the permissions, and prompts you for the manual steps. At production level it also offers Claude its own GitHub account, which is optional and off by default |
| `skills/prd` | Turns the PRD input into a PRD with checkable acceptance criteria |
| `skills/tdd` | Turns an approved PRD into a TDD: architecture, test plan, and the work split into PR-sized pieces |
| `skills/cards` | Turns an approved TDD into cards on the board, starting with the Tests and hosting card |
| `skills/build` | The orchestrator takes the next card from the board and starts a builder on it |
| `skills/autobuild` | Runs build over several cards unattended, with rules for when to halt |
| `skills/review` | Runs one review on every PR, code or docs, in a separate session that did not write it |
| `skills/update` | Brings a project up to date with a newer apb, in one PR in the project. apb keeps no list of its projects; each project pulls |

### Agents

| Piece | What it does |
|---|---|
| `agents/builder`, `agents/reviewer` | The two agents the orchestrator starts. One writes, the other reviews, and they are kept apart |

### Hooks

Hooks are checks Claude Code runs on its own at set moments. Every hook acts in each apb project and in the apb repo itself.

| Piece | What it does |
|---|---|
| `hooks/apb-selfcheck.py` | Prints the startup check at the start of an orchestrator session: watcher, GitHub account, board, hooks and version, with a ✅ or ❌ each |
| `hooks/apb-events.py` | Logs each step to `.apb/events.jsonl`: every prompt, agent start and stop, shell command, turn end and notification. The orchestrator uses it to see and time each step |
| `hooks/apb-stop.py` | Runs at the end of each turn. It makes the orchestrator end with whose turn it is, and reminds the human once after 30 minutes. It sends a turn back if it states the state of a PR or card without having looked it up, has more than one ask, or says nothing is needed while nothing is running. When a turn hands something over or starts an agent, it runs `scripts/consistency-check.py` |
| `hooks/apb-brief.py` | Refuses a brief that tells a builder or reviewer how to format or post its work. If an agent reports that it departed from its instructions, it holds every hand-off to the human until the orchestrator has dealt with it |
| `hooks/apb-watch-start.py` | Keeps `scripts/apb-watch.py` running for the orchestrator, and only for it: the newest session in the main checkout holds the watcher. Wakes the orchestrator when the watcher finds something |
| `hooks/apb-version.py` | Says, at session start and after a merge, when a newer apb plugin is out, with the update commands |
| `hooks/apb-pr-ready.py` | When a PR is marked ready for review, moves each card it closes to the top of In review, and back to In progress if that is undone |
| `hooks/apb-popups.py` | Stops Claude from asking through multiple-choice cards and question buttons, except during setup, so questions come in chat |
| `hooks/apb_folder.py`, `hooks/apb_session.py` | Shared by the hooks: which folders count as an apb project, and each orchestrator session's name, such as "apb orch 4" |

### Scripts

| Piece | What it does |
|---|---|
| `scripts/apb-watch.py` | Waits in the background and wakes the orchestrator when something needs it: a PR merged, opened or commented on, checks finished, a stuck command, a quiet agent, or a stated ETA passing. It reads GitHub every 2 minutes while the repo is active and every 15 minutes after a quiet hour. `--list` shows the running watchers |
| `scripts/board-move.py` | Moves a card at the step that needs it: to In progress when its build starts, to In review when its PR is ready, and back if the PR returns to draft |
| `scripts/board-view.py` | Gives a new board apb's kanban view, with the columns Backlog, Todo, In progress, In review and Done. Setup runs it |
| `scripts/board-workflow.py` | Reads whether the board's "Item closed" workflow is on. GitHub lets a script read it but not switch it on, so when it's off the script prints the clicks for the human |
| `scripts/consistency-check.py` | The end-of-turn check. Compares the board with GitHub and with the builds on this computer, and names each mismatch, such as a ready PR whose card is not In review |
| `scripts/decision-check.py` | Checks a PR's Decision threads: that each has the fixed shape, and whether the human has answered it. Only the human's own replies count |
| `scripts/card-times.py` | When a card closes, posts its times on the issue: minutes in build, in review and with the human. `--collect` lists every card's numbers for a retrospective |
| `scripts/progress-page.py` | Builds the progress page, a Claude artifact: whose turn it is, the board, each running agent, and each open PR |
| `scripts/comment-author.py` | Tells Claude's GitHub comments from the human's, by the account when Claude has its own and by the role signature otherwise |
| `scripts/claude-account.py` | Stores the token of Claude's own GitHub account in a project's git-ignored settings, after checking it with GitHub. It never shows the token |
| `scripts/claude-account-sources.py` | Lists earlier apb projects on this computer that already hold that token, so setup can offer to reuse the account. It never shows the token |
| `scripts/plugin-update.py` | Updates the apb plugin once at the end of a round, checks the installed version, and prints the hand-off for the next session |
| `scripts/apb-update.py` | The update skill's lookup: lists what apb changed between the project's version and the installed one |
| `scripts/version-bump.py` | The apb repo's own version step: raises the plugin version by one per merge into main |
| `scripts/playbook_rules.py` | A helper for apb's own tests: it lets a test check that a playbook rule is there by its name, so the rule's sentences can be reworded without editing a test |

### Templates and docs

| Piece | What it does |
|---|---|
| `templates/` | Starters for the PRD, TDD, project CLAUDE.md, README, LOG, LESSONS, HISTORY, reviewer notes and .gitignore, and the CI workflow. The PRD, TDD and CI workflow each have a prototype form |
| `docs/collaborator-guide.md` | The steps for a teammate joining a project |
| `docs/product-guide.md` | For the human: whether a new idea belongs in the current work, the Inbox for the ones that don't, and choosing the next round |
| `docs/system-design-guide.md` | The design steps for the TDD, with common patterns and red flags |
