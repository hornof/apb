# The start-to-finish example

Build a one-page website with apb, from an empty folder to a live page: a page that shows a random quote from a short list, with a button for another. You type four of apb's five commands (`/apb:setup`, `/apb:prd`, `/apb:tdd` and `/apb:build`); Claude runs the fifth, `/apb:cards`, on its own. You merge two cards: the setup card, which connects the tests and the hosting, and one card of the page itself. The site is hosted on GitHub Pages, in a new public repo of your own. GitHub Pages is free for a public repo, so the example costs nothing beyond your Claude subscription.

It takes about an hour of your time, spread over about 3 hours elapsed: most of the elapsed time is Claude writing, building and reviewing while you do something else. On a Mac, Claude sends a desktop alert each time it's your turn.

The example skips one part of a real project: Claude's own GitHub account. Here Claude posts under your GitHub login, and every post ends with its role, such as `— Claude (orchestrator)`, so you can still tell its posts from yours. [What a real project adds](#what-a-real-project-adds) lists the account and the other parts the example leaves out.

## How to read this page

Each step says what to type, what Claude asks and what to answer, and what you should see when the step is done. Claude ends every message with one line that says whose turn it is, for example "1 thing for you to do right now: merge PR #N." When it says "Nothing for you to do right now", Claude is working; wait for the alert.

Steps marked [unconfirmed] describe output this page inferred from apb's instructions, not output seen on a run. If what you see differs from any step, marked or not, note it and post it on [#198](https://github.com/hornof/apb/issues/198) when you're done. That is how the example gets better.

| Step | Your time | Elapsed |
|---|---|---|
| 1. Setup | 15 min | 25 min |
| 2. PRD | 10 min | 40 min |
| 3. TDD | 10 min | 30 min |
| 4. Cards | 2 min | 5 min |
| 5. The setup card: CI and hosting | 10 min | 35 min |
| 6. One card: build, review, merge | 15 min | 50 min |
| **Total** | **about an hour** | **about 3 hours** |

[unconfirmed] The times are estimates. The first run of this page will replace them with measured ones.

## Before you start

- apb installed, as in the [README](../README.md#install).
- Claude Code on a Claude subscription. Either the desktop app or the terminal works; where they differ, this page says so.
- A GitHub account, with `git` and `gh` installed. Setup checks both and walks you through logging `gh` in.
- Node.js. [unconfirmed] The TDD for a web page picks tests that run on Node (the README's defaults are Vitest and Playwright), and Claude installs those itself, but not Node. Install the LTS version from nodejs.org before you start.
- Claude in Chrome, if you have it. Setup uses it for one click on the board's settings; without it, Claude gives you the clicks instead.

## Step 1: Setup, `/apb:setup`

Make an empty folder, for example `~/src/random-quote`, open Claude Code in it, and type `/apb:setup`. Setup is the one step where Claude asks multiple-choice questions; after it, every question comes in chat.

What Claude asks, and what to answer:

| Claude asks | You answer |
|---|---|
| "Setting up in **~/src/random-quote** — is that right?" | Yes. |
| If `gh` isn't logged in, or lacks the `project` scope: a command to run | Run it in your own terminal and log in in the browser. Claude can't do this part. |
| "What's the project called, and what does it do in one sentence?" | `random-quote: a one-page site that shows a random quote from a short list, with a button for another.` |
| Public or private? | **Public.** GitHub Pages is free only for a public repo on a free GitHub plan. |
| Prototype or commercial grade? | **Prototype**, the default. The example is built as a prototype: one browser at one width, plain unit tests, a one-page PRD and TDD. |
| Will anyone else work on the project? | No. |
| Whether to add `"defaultMode": "auto"` to your `~/.claude/settings.json` (only if it isn't there) | Yes. Auto mode is what keeps Claude from asking before every command. |
| Desktop app only: pick **Auto** in the mode picker for this folder | Do it once. |
| Whether to protect `main`, so every change needs a pull request | Yes. [unconfirmed] Tell Claude to require 0 approvals: Claude's PRs are under your login here, and GitHub doesn't let you approve your own PR. |
| Whether to give Claude its own GitHub account | **No.** This is the step the example skips. If you have used apb before, Claude may first offer to reuse an earlier project's account: answer no to that as well, and no when it then recommends a new one. |

What Claude does on its own along the way:

- Creates the repo `<your login>/random-quote` and a Projects board with the columns Backlog, Todo, In progress, In review and Done.
- Publishes the progress page, a Claude artifact (a private page on claude.ai) that shows who holds the ball, the board and the running agents.
- Pushes the first commit to `main`: `CLAUDE.md`, `README.md` (its "Where things live" section links the repo, the board, the live site and your local folder), `LOG.md`, `LESSONS.md`, `docs/HISTORY.md`, `docs/reviewer-notes.md` and `.gitignore`. This is the only push to `main` the project ever gets; everything after it goes through a PR.
- Opens the "PRD input" issue, with the questions you answer in step 2, and puts it In progress on the board.
- Switches on the board's "Item closed" workflow, which moves a closed issue's card to Done. It does this in Chrome signed in as you. Without Claude in Chrome, it gives you the board's link and the clicks: Workflows → Item closed → Edit → set Status to Done → Save and turn on.
- Opens the "Coordination" issue: the thread for anything that isn't about one card. It stays open and never goes on the board.
- Pushes a `setup` branch and opens a PR called "Setup" with the rest: the permission rules (`.claude/settings.json`), and the coordination issue's line in `CLAUDE.md`.

Your turn: merge the "Setup" PR on GitHub, with the green merge button. Never merge with a git command; Claude never merges at all.

Then Claude checks its own permission rules by running `git push origin main`. Claude Code must refuse it, so a refusal here is the right result.

What you should see when setup is done:

- Setup's last message links the coordination issue, says which GitHub account (yours) switched on "Item closed", and lists any manual step left on the board, or says there was none.
- On GitHub: the repo with the Setup PR merged, two open issues ("PRD input" and "Coordination"), and the board with the PRD input card In progress.

[unconfirmed] When you open a new Claude Code session in this folder from now on, its first message starts with a startup check, one line per check. The "GitHub account" line shows ❌, saying `gh` posts as your own account. That's expected in this example, since you said no to Claude's account: tell Claude to carry on. Until you run `/apb:prd`, the Board line may also show ❌ for the PRD input card. That's expected too.

## Step 2: PRD, `/apb:prd`

The PRD (product requirements document) says what to build and how to check it. First give Claude your answers. Open the "PRD input" issue on GitHub and post a comment with these answers, changing anything you like:

```text
What should it do? Show one quote, picked at random from a list of about 20 kept in the repo, with its author. An "Another quote" button shows a different one, never the same quote twice in a row.
Who is it for? Me, and anyone I send the link to.
What similar products do you like? None in particular.
Must-have: a random quote on load; the button; readable on a 375 px phone screen. Nice-to-have: dark colors when the device is in dark mode.
Public or private? Public.
Where will people use it? A website, on GitHub Pages at https://<your login>.github.io/random-quote/
Anything you're not sure is technically possible? No.
Any deadline? No.
```

Then type `/apb:prd` in Claude Code.

What Claude does:

- Opens a "PRD" issue on the board, In progress, and closes the PRD input issue, whose card moves to Done.
- Writes `docs/PRD.md`: who it's for, what the page does, and requirements that each end with a check you can test, such as "works on a 375 px phone screen".
- Lists technical uncertainties. With your "No" above there should be none, so no spike (a short, time-boxed investigation) runs. [unconfirmed] If Claude finds one of its own, it runs the spike first and tells you what it found.
- [unconfirmed] Draws a mockup of the page and links it from the PRD.
- Opens a PR with all of it, and runs `/apb:review` on it: a separate Claude session, the reviewer, reads the PRD and posts one review on the PR. You never type `/apb:review` in this example; Claude runs it at every step that needs it.

What you should see: a short summary in chat, in three parts:

- **What you need to know**: what Claude found, one line each.
- **What you need to decide**: each decision, one line each, with a recommended answer and a link to where it lives. Claude asks only when a different answer would change what gets built and would be costly to change later, so for a page this small there may be none.
- **Decided for you**: everything else Claude and the reviewer chose, one numbered line each. Nothing to do; to change one, say so by its number, at any time.

There are two kinds of decision, and you answer them in different places:

- The reviewer's **Decisions** are threads on the PR. Open each link. Each thread asks one question, with lettered options and a recommended one. To accept the recommendation, click **Resolve conversation** without writing anything. To choose another option, reply with its letter.
- The PRD's **open questions** are asked in chat, one at a time. Answer each in chat. "ok" accepts the recommended answer.

Once everything is settled, Claude asks: "1 thing for you to do right now: say yes to PR #N, or what to change." Answer `yes`. Claude then marks the PRD approved, saves the mockup as a picture in `docs/mockups/`, adds a line to `docs/HISTORY.md`, and asks you to merge.

Merge the PRD's PR. That is gate 1, the first of the three times you approve the project's direction. The PRD issue's card moves to Done.

You can't use GitHub's **Approve** button on these PRs: Claude opened them under your login, and GitHub doesn't let you approve your own PR. The merge is your approval.

## Step 3: TDD, `/apb:tdd`

The TDD (technical design document) says how the page is built and tested, and splits the work into PR-sized pieces. Type `/apb:tdd`.

What Claude does:

- Opens a "TDD" issue, In progress on the board.
- Writes `docs/TDD.md`. [unconfirmed] For this page expect a plain HTML, CSS and JavaScript page with no server; GitHub Pages as the host, since the PRD names it; unit tests for the quote picker, including random-input tests that check it never shows the same quote twice in a row; browser tests in Chromium, Firefox and WebKit; and a test plan with one test per PRD requirement.
- Splits the work into pieces, each with the pieces it needs merged first and what you'll look at on its PR. [unconfirmed] Expect two or three pieces, such as "the page with a random quote" and "the button".
- Runs `/apb:review` on the TDD's PR.

What you should see: the same short summary as in step 2, then "1 thing for you to do right now: say yes to PR #N, or what to change." If there are Decision threads, answer them as in step 2. Then answer `yes`. Claude marks the TDD approved and asks you to merge. Merge it: gate 2. The TDD issue's card moves to Done.

Claude sets up nothing in this step. The tests and the hosting the TDD chose are the first card, built in step 5, so no work happens off the board.

GitHub Pages has no preview of each PR before it merges, so the TDD names a command to try for each piece instead of a preview link, for example opening the page from your own copy of the branch. If you don't know how, ask Claude in chat to open the branch's page for you. See [What a real project adds](#what-a-real-project-adds).

## Step 4: Cards, `/apb:cards`

You don't type anything here: right after the TDD merges, Claude runs `/apb:cards` on its own. Claude turns the TDD into GitHub issues, cards, and puts them in Todo on the board, in the order they'll be built. The first card, on top, is "Setup: CI, deploys and the setup check": the tests and the hosting the TDD chose. Then comes one card per piece of the TDD.

What you should see: one issue per card, each labelled `build`, with its acceptance criteria copied from the PRD and TDD, a "Needs #N merged first" or "Needs nothing" line, and what you'll look at on its PR. Every card after the setup card needs it merged first. No PR to merge in this step. [unconfirmed] Claude may offer to start the first build right away; that is step 5.

## Step 5: The setup card, CI and hosting, `/apb:build`

Type `/apb:build`, and add one sentence: `Build only the top card, then stop.` Without it, Claude goes on to the next card after each merge. The top card is the setup card. Claude moves it to In progress and starts a builder, which opens a draft PR titled with the card at the end, such as "Setup: CI, deploys and the setup check (Card #7)". On that PR:

- **CI**: GitHub Actions runs the tests on every push. The PR adds `.github/workflows/ci.yml`, started from apb's template, and Claude creates the `full-tests` label, which starts the full test run (every browser) once per PR just before it comes to you.
- **Hosting**: Claude turns on GitHub Pages for the repo, so every merge to `main` goes live at `https://<your login>.github.io/random-quote/`. [unconfirmed] Claude does it from the command line. If GitHub asks for a click instead, Claude names it, likely Settings → Pages → Source: GitHub Actions.
- **The README**: Claude fills in its "Using it" section with the live address.
- **The setup check**: the card's own PR goes through every step once: the automatic tests, the reviewer, your merge, and Claude checking that it went live. Anything broken shows up now, on the setup card, not on the first real card.

What you should see: "1 thing for you to do right now: merge PR #N." Merge it. The setup card moves to Done, there's a green check from GitHub Actions on `main`, and the live address opens. [unconfirmed] With no page built yet, the address may show a placeholder or GitHub's 404 page; that's fine.

## Step 6: One card built, reviewed and merged, `/apb:build`

Type `/apb:build` again, with the same sentence: `Build only the top card, then stop.` The top card is now the first piece of the page.

What Claude does, and what you see on GitHub as it happens:

- Moves the top card to In progress, and starts a builder: a separate Claude that works on its own copy of the repo.
- The builder opens a draft PR at once, titled with the card at the end, such as "The page with a random quote (Card #8)". Its description starts with "Closes #8" and a "What to look at" section. You can watch it on GitHub from its first minute.
- The builder writes the tests first, from the card's acceptance criteria, then the code until the tests pass. On this first card with real logic, Claude also has it plant one real bug and check that a test catches it, to prove the tests aren't hollow.
- The builder marks the PR ready for review, and the card moves to In review.
- Claude runs `/apb:review`. The reviewer posts one review on the PR: an index at the top, one post listing the Fix items, any Notes, and one thread per Decision. The builder fixes every Fix item before you see the PR.
- Claude adds the `full-tests` label, and GitHub runs every test in every browser.

What you should see: "1 thing for you to do right now: merge PR #N." Or, if the reviewer raised Decisions, a line with a link to each thread; answer them as in step 2 first.

Before you merge, do the check in the PR's "What to look at" section. [unconfirmed] It is a command rather than a preview link, since GitHub Pages has no previews, for example: open the page from the branch, check a quote and its author show, and press "Another quote" ten times without seeing the same quote twice in a row. If you don't know how, ask Claude in chat to open the branch's page for you.

Merge the PR: gate 3. Then Claude:

- Sees the card close and move to Done, and puts it at the top of Done.
- Checks the live page at `https://<your login>.github.io/random-quote/`, since passing tests don't prove the live page works.
- Posts the card's times on its issue: minutes in build, in review and waiting on you.

Open the live address yourself. The quote and the button are there. That's the whole path, once.

The other cards stay in Todo. Run `/apb:build` again to build the next one, or stop here.

## What a real project adds

- **Claude's own GitHub account** (setup step 5). GitHub then shows which PRs, comments, commits and board moves are Claude's and which are yours, and you can approve Claude's PRs with **Submit review → Approve**. It costs a second GitHub account with two-factor login, and a token for Claude with four scopes; setup walks you through it. The startup check's "GitHub account" line turns green.
- **A preview of each PR.** apb's default host for web projects is Cloudflare Pages, which builds every PR at its own address, so you and the reviewer try the change before it merges. GitHub Pages has no previews; the example uses it because it needs no account beyond GitHub.
- **A private repo**, when the code isn't for everyone. GitHub Pages on a private repo needs a paid GitHub plan; Cloudflare Pages doesn't.
- **Teammates.** Setup invites them and copies in the [collaborator guide](collaborator-guide.md).
- **Spikes** for questions that could change the design, such as whether a site you depend on lets you embed its content (`/apb:prd` step 3).
- **Every card built.** `/apb:autobuild` builds several in a row while you're away, for example overnight.
- **New ideas** go to an Inbox of issues, and get ranked into the board's Backlog before you pick the next round ([product guide](product-guide.md)).
- **Updates.** `/apb:update` brings the project up to date with a newer apb; Claude says when, at the start of a session.

## When you're done

The repo, the board and the live page are yours to keep. To remove them, delete the repo (its Settings → Danger zone) and the board (its Settings → Delete project) on GitHub yourself.
