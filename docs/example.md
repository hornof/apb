<p align="center">
  <img src="img/example-page.png" width="560" alt="The finished page: one quote in large italic type, its author below it, and an Another quote button.">
</p>

# The start-to-finish example

Build a one-page website with apb, from an empty folder to a live page. The page shows a random quote from a short list, with an "Another quote" button. You type four commands and merge six pull requests (PRs); Claude does the rest. It costs nothing beyond your Claude subscription: the site is hosted on GitHub Pages, in a new public repo of your own.

| Step | You type | Your time | Elapsed |
|---|---|---|---|
| 1. Setup | `/apb:setup` | 10 min | 15 min |
| 2. PRD | `/apb:prd` | 5 min | 10 min |
| 3. TDD | `/apb:tdd` | 5 min | 5 min |
| 4. Cards | nothing | 1 min | 5 min |
| 5. Tests and hosting | `/apb:build` | 5 min | 10 min |
| 6. Card 1: the quote page, live | nothing | 10 min | 20 min |
| 7. Card 2: the "Another quote" button | nothing | 10 min | 15 min |
| Between steps | | | 25 min |
| **Total** | | **about 46 min** | **about 1 h 45 min** |

Times are from a real run.

## Before you start

- apb installed, as in the [README](../README.md#try-it).
- Claude Code on a Claude subscription. The desktop app and the terminal both work.
- A GitHub account, with `git` and `gh` installed. Setup checks both and walks you through logging `gh` in.
- Node.js, the LTS version from nodejs.org. The tests run on it, and Claude doesn't install it.

## How to read this page

Each step says what to type, what Claude does, and what you see when the step is done. Claude ends every message with one line that says whose turn it is:

- "1 thing for you to do right now: merge PR #N." It's your turn. On a Mac, Claude also sends a desktop alert with a sound.
- "Nothing for you to do right now. Waiting on <what>, ETA <time>." Claude or GitHub is working. Come back at that time, or when the alert sounds.

You approve by merging, with GitHub's green merge button. GitHub's **Approve** button doesn't work here, because Claude posts under your login and GitHub doesn't let you approve your own PR. Never merge with a git command; Claude never merges at all.

## What you'll use

| Place | What it's for |
|---|---|
| Claude Code | The chat with the agent. It says what's running and when it's your turn, and answers your questions |
| GitHub kanban board | Which cards are to do, in progress and done. Keep it open in a browser tab |
| GitHub PR | What changed, the review, and the green merge button |
| Live web page | The result, from step 6 on |

The project's README links the board and the live page, under "Where things live".

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="img/example-board-dark.svg">
    <img src="img/example-board-light.svg" width="544" alt="The project board during step 6. Todo holds the Another quote button card, In progress holds the page with a random quote card, and Done holds five cards: Tests and hosting, TDD, PRD, PRD input and Setup.">
  </picture>
</p>

The board during step 6, while card 1 is being built.

## Step 1: Setup, `/apb:setup`

Make an empty folder, for example `~/src/random-quote`, and open Claude Code in it. Paste this block as your first message. It starts setup and answers every question setup and the PRD would ask. Change an answer if you like; leave none out, or Claude asks it.

```text
/apb:setup

Answers up front, from apb's start-to-finish example. Don't ask these again.

Setup:
- The folder: this session's folder.
- The project: random-quote, a one-page site that shows a random quote, with a button for another.
- If <my login>/random-quote already exists, pick another name, such as random-quote-2, and use that name everywhere it appears in this block.
- Public or private? Public, so GitHub Pages hosting is free.
- Level: Prototype.
- Will anyone else work on it? No.
- Add "defaultMode": "auto" to my ~/.claude/settings.json if it isn't there: yes.
- Protect main: yes, require a pull request, with 0 required approvals.
- Claude's own GitHub account: no. Don't recommend one and don't look for an earlier one; post under my login.

PRD input, to post on the PRD input issue:
- What should it do? Show one quote at random, with its author, from a list of 20 kept in the repo. An "Another quote" button shows a different one, never the same quote twice in a row.
- Who is it for? Me, and anyone I send the link to. It isn't a trial run for someone else.
- What similar products do you like? None in particular.
- What's a must-have, and what's a nice-to-have? Must-have: a random quote on load; the "Another quote" button; readable on a 375 px phone screen. Nice-to-have: none.
- Where the quotes come from: Claude picks 20 short, well-known quotes old enough to be in the public domain, checks each one's wording and author on Wikiquote, and keeps them in one file in the repo.
- Public or private? Public.
- Where will people use it? A website, at my GitHub Pages address for random-quote.
- Anything you're not sure is technically possible, or that depends on another site or service cooperating? No.
- Any deadline? No.
- How to split the build: two cards after the Tests and hosting card. Card 1: the page with a random quote, live on GitHub Pages. Card 2: the "Another quote" button.

How the example ends, to keep in the project's CLAUDE.md:
- This project is apb's start-to-finish example. When card 2 merges and the live page works, say the example is done, link the live site, and say the rest is optional. Don't start grooming or a next round. If the plugin update runs at the end, give its first line, but still end with this ending, not the grooming message.
```

**You may be asked to:**

- Log `gh` in, if it isn't: run the command Claude gives you in your own terminal.
- Pick **Auto** in the mode picker for this folder, once (desktop app only). Auto mode keeps Claude from asking before every command.
- Switch on the board's "Item closed" workflow, if it's off. Claude gives you the link and the clicks.

**Claude:**

- Creates the repo `<your login>/random-quote` and its kanban board.
- Puts two cards on the board: "Setup", which lists setup's steps and checks them off, and "PRD input", which holds your answers.
- Opens a PR called "Setup".

**Your turn:** merge the "Setup" PR.

**Done when:** the Setup card is in "Done", and Claude says "1 thing for you to do right now: type `/apb:prd`."

## Step 2: PRD, `/apb:prd`

The PRD (product requirements document) says what to build and how to check it. Type `/apb:prd`. Claude reads your answers from the PRD input card.

**Claude:**

- Writes `docs/PRD.md`, one page: who it's for, what the page does, where the quotes come from, and requirements that each end with a check you can test.
- Draws a mockup of the page and links it from the PRD.
- Opens a PR and has a separate Claude, the reviewer, review it. You never type `/apb:review`; Claude runs it whenever a step needs it.

**What you see:** a short summary in chat, in three parts.

| Part | What it holds |
|---|---|
| What you need to know | What Claude found, one line each |
| What you need to decide | Only questions where a different answer would change what gets built. Expect "Nothing to decide." |
| Decided for you | Everything else Claude and the reviewer chose, numbered. To change one, say its number, at any time |

If there is something to decide, it is either a thread on the PR with lettered options (click **Resolve conversation** to accept the recommended one, or reply with another letter), or a question in chat ("ok" accepts the recommended answer).

**Your turn:** answer `yes` when Claude asks "say yes to PR #N, or what to change", then merge the PR. This is your first approval: what gets built.

**Done when:** Claude says "1 thing for you to do right now: type `/apb:tdd`."

## Step 3: TDD, `/apb:tdd`

The TDD (technical design document) says how the page is built and tested, and splits the work into cards. Type `/apb:tdd`.

**Claude:**

- Writes `docs/TDD.md`, one page. Expect plain HTML, CSS and JavaScript with no server, GitHub Pages as the host, unit tests for the quote picker, browser tests in one browser, and one test per PRD requirement.
- Splits the work into the two cards your block asked for.
- Has the reviewer review the PR.

**Your turn:** answer `yes`, then merge. This is your second approval: how it gets built.

## Step 4: Cards, `/apb:cards`

You type nothing. Right after the TDD merges, Claude turns it into three cards and puts them in "Todo" on the board, in build order:

1. "Tests and hosting": the tests and the hosting the TDD chose.
2. Card 1: the page with a random quote, live.
3. Card 2: the "Another quote" button.

Each card carries its acceptance criteria, the card it needs merged first, and what you'll look at on its PR.

**Done when:** Claude says "1 thing for you to do right now: type `/apb:build`."

## Step 5: Tests and hosting, `/apb:build`

Type `/apb:build`. Claude builds the cards in "Todo" one after another, top first, and stops at each merge for you. You don't type `/apb:build` again.

**Claude,** on the first card:

- Starts a builder, which opens a draft PR titled with the card, such as "Tests and hosting (Card #7)".
- Adds the test run: GitHub Actions runs the tests on every push.
- Turns on GitHub Pages, so every merge to `main` goes live at `https://<your login>.github.io/random-quote/`. If GitHub needs a click from you, Claude names it.

This card's own PR goes through every step once (tests, reviewer, your merge, the live check), so anything broken shows up now and not on card 1.

**Your turn:** merge the PR.

**Done when:** the card is in "Done" and there's a green check on `main`. The live address may show a placeholder or GitHub's 404 page until card 1 merges. Claude starts card 1 on its own.

## Step 6: Card 1, the quote page, live

**Claude:**

- Moves card 1 to "In progress" and starts a builder, a separate Claude working on its own copy of the repo.
- The builder opens a draft PR at once, so you can watch it on GitHub, and writes the tests first, then the code.
- The reviewer posts one review, and the builder fixes every item before you see the PR.

**Your turn:** merge the PR. If the reviewer raised a question for you, Claude links its thread first; answer it as in step 2. Each of these merges is an approval too: the code for one card.

**After the merge,** Claude checks the live page and starts card 2. You do the check from the PR's "What to look at" section: open the address, see a quote and its author, and reload a few times to see the quote change.

## Step 7: Card 2, the "Another quote" button

The same path again: builder, tests, code, reviewer, then "1 thing for you to do right now: merge PR #N."

**Your turn:** merge it, then press "Another quote" ten times on the live page and check you never see the same quote twice in a row.

**Done when:** Claude says the example is done and links the live site. It doesn't start a next round, as your block's last line asked.

## Testing

| When | Who | What happens |
|---|---|---|
| Card is "In progress" | Builder | Writes the card's tests first, then the code that makes them pass |
| Every push to the PR | GitHub Actions | Runs all the tests: unit tests and browser tests. A push that changes only docs skips the browser tests |
| Card is "In review" | Reviewer | Confirms GitHub's run passed, and reads the code against the PRD and TDD |
| Card is "Done", after your merge | You | Try the change on the live page, following the PR's "What to look at" section |

## What a real project adds

The example skips a lot to stay short. Here is what a real project can use.

**Production**, the other level setup offers, adds:

| Phase | Feature | What it does |
|---|---|---|
| Setup | Claude's own GitHub account | Claude posts from its own account, so GitHub shows who wrote what and the **Approve** button works. Optional |
| PRD, TDD | Full-length documents | A complete PRD and TDD, in place of one page each |
| Build | More testing | Property-based and mutation tests, in three browsers |
| Build | More checks | Speed, size and accessibility checks, a smoke test of the live site, and a trial rollback |

**At either level**, a project can also use:

| Phase | Feature | What it does |
|---|---|---|
| Setup | Interactive setup | Setup asks you its questions one at a time. The example answers them all up front, in the pasted block |
| Setup | Teammates | Setup invites them to the repo and gives each one the [collaborator guide](collaborator-guide.md) |
| Setup | A private repo | Needs another host, Cloudflare Pages. GitHub Pages is free only for public repos |
| PRD | Spikes | A short investigation that answers a technical question before the design depends on it |
| Build | Autobuild | `/apb:autobuild` builds several cards in a row while you're away |
| Review | PR previews | With Cloudflare Pages, every PR gets its own address, so you try a change before merging it |
| Between rounds | The Inbox | New ideas wait there and get ranked before the next round. See the [product guide](product-guide.md) |
| Any time | Updates | `/apb:update` moves the project to a newer version of apb |

## When you're done

The repo, the board and the live page are yours to keep. To remove them, delete the repo (its Settings → Danger zone) and the board (its Settings → Delete project) on GitHub.
