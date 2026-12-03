# The start-to-finish example

Build a one-page website with apb, from an empty folder to a live page: a page that shows a random quote from a short list, with an "Another quote" button. You type four of apb's five commands (`/apb:setup`, `/apb:prd`, `/apb:tdd` and `/apb:build`); Claude runs the fifth, `/apb:cards`, on its own. Three cards get built, one after another, and you merge each: the Tests and hosting card, which connects the tests and the hosting; card 1, which puts a working quote page live; and card 2, which adds the button. The example has two page cards on purpose, so you see a card go through build, review and deploy twice.

```mermaid
flowchart LR
  S["Setup<br/>/apb:setup"] --> P["PRD<br/>/apb:prd<br/>you approve: gate 1"]
  P --> T["TDD<br/>/apb:tdd<br/>you approve: gate 2"]
  T --> C["Cards<br/>Claude runs it"]
  C --> SC["Tests and hosting<br/>CI and GitHub Pages"]
  SC --> C1["Card 1<br/>the quote page, live"]
  C1 --> C2["Card 2<br/>the Another quote button"]
```

It runs at prototype level, apb's lighter one: one browser at one width, plain unit tests, and a one-page PRD and TDD. The site is hosted on GitHub Pages, in a new public repo of your own. GitHub Pages is free for a public repo, so the example costs nothing beyond your Claude subscription.

It takes about an hour of your time, spread over about 1 h 45 min elapsed: most of the elapsed time is Claude writing, building and reviewing while you do something else. You paste one block at the start that answers every question setup and the PRD would ask, so after that Claude asks you only to approve and to merge.

The example leaves out Claude's own GitHub account, an add-on that is off by default and that setup doesn't offer at prototype level. Here Claude posts under your GitHub login, and every post ends with its role, such as `— Claude (orchestrator)`, so you can still tell its posts from yours. [What a real project adds](#what-a-real-project-adds) lists the account and the other parts the example leaves out.

## How to read this page

Each step says what to type, what Claude does, and what you should see when the step is done.

Claude ends every message with one line that says whose turn it is, so you never have to ask whether something is done:

- "1 thing for you to do right now: merge PR #N." means it's your turn. On a Mac, Claude also sends a desktop alert with a sound.
- "Nothing for you to do right now. Waiting on <what>, ETA <time>." means Claude or GitHub is working. The ETA is a clock time: do something else and come back then, or when the alert sounds.

Steps marked [unconfirmed] describe output this page inferred from apb's instructions, not output seen on a run. If what you see differs from any step, marked or not, note it and post it on [#198](https://github.com/hornof/apb/issues/198) when you're done. That is how the example gets better.

| Step | Your time | Elapsed |
|---|---|---|
| 1. Setup | 10 min | 15 min |
| 2. PRD | 5 min | 10 min |
| 3. TDD | 5 min | 5 min |
| 4. Cards | 1 min | 5 min |
| 5. Tests and hosting | 5 min | 10 min |
| 6. Card 1: the quote page, live | 10 min | 20 min |
| 7. Card 2: the "Another quote" button | 10 min | 15 min |
| **Total** | **about an hour** | **about 1 h 45 min** |

"Elapsed" is Claude's working time on the step, from its start to its end, not your reading time: the time it takes to read this page as you go comes on top. The elapsed times are from a run of this example, rounded to 5 minutes. The steps add to 80 min; the other 25 min of the total fell between steps, such as Claude waiting on your merges. [unconfirmed] "Your time" is an estimate.

## Before you start

- apb installed, as in the [README](../README.md#try-it).
- Claude Code on a Claude subscription. Either the desktop app or the terminal works; where they differ, this page says so.
- A GitHub account, with `git` and `gh` installed. Setup checks both and walks you through logging `gh` in.
- Node.js. [unconfirmed] The TDD for a web page picks tests that run on Node (the [reference](reference.md#how-apb-checks-quality)'s defaults are Vitest and Playwright), and Claude installs those itself, but not Node. Install the LTS version from nodejs.org before you start.

## Step 1: Setup, `/apb:setup`

Make an empty folder, for example `~/src/random-quote`, and open Claude Code in it. Paste this block as your first message, as it is. It starts setup and answers, up front, every question setup and the PRD would ask, including where the quotes come from. Change an answer if you like; leave none out, or Claude asks it.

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

What you may still be asked to do, since Claude can't do these for you:

- If `gh` isn't logged in, or lacks the `project` scope: run the command Claude gives you in your own terminal, and log in in the browser.
- Desktop app only: pick **Auto** in the mode picker for this folder, once. Auto mode is what keeps Claude from asking before every command.

What Claude does on its own:

- Says in one line which answers it took from your block.
- Creates the repo `<your login>/random-quote` and a Projects board with the columns Backlog, Todo, In progress, In review and Done.
- Opens a "Setup" card on the board, In progress, from its first minutes. Its body lists setup's steps, and Claude checks off each step as it finishes, so the board shows how far setup has got.
- Publishes the progress page, a Claude artifact (a private page on claude.ai) that shows who holds the ball, the board and the running agents.
- Pushes the first commit to `main`: `CLAUDE.md`, `README.md`, `LOG.md`, `LESSONS.md`, `docs/HISTORY.md`, `docs/reviewer-notes.md` and `.gitignore`. The README's "Where things live" section links the repo, the board, the live site and your local folder, and a line at its top links back to this page. This is the only push to `main` the project ever gets; everything after it goes through a PR.
- Opens the "PRD input" issue, posts your PRD answers on it as a comment, and puts it In progress on the board, below the Setup card.
- Protects `main`, so every change needs a pull request, with no approvals required: Claude's PRs are under your login here, and GitHub doesn't let you approve your own PR. Your merge is the approval.
- Skips Claude's own GitHub account, as your block says, without asking.
- Checks through GitHub's API that the board's "Item closed" workflow, which moves a closed issue's card to Done, is on; it usually is already on, and then Claude just says so. If it's off, Claude gives you the board's link and the clicks: Workflows → Item closed → Edit → set Status to Done → Save and turn on.
- Opens the "Coordination" issue: the thread for anything that isn't about one card. It stays open and never goes on the board.
- Pushes a `setup` branch and opens a PR called "Setup" with the rest: the permission rules (`.claude/settings.json`), and the coordination issue's line and the example's ending in `CLAUDE.md`. The Setup card moves to In review when the PR opens, and the PR closes it.

Your turn: merge the "Setup" PR on GitHub, with the green merge button. Never merge with a git command; Claude never merges at all. The merge moves the Setup card to Done.

Then Claude checks its own permission rules by running `git push origin main`. Claude Code must refuse it, so a refusal here is the right result.

What you should see when setup is done:

- Setup's last message links the coordination issue, says whether "Item closed" was already on or you switched it on, lists any manual step left on the board or says there was none, and ends "1 thing for you to do right now: type `/apb:prd`."
- On GitHub: the repo with the Setup PR merged, two open issues ("PRD input", with your answers on it, and "Coordination"), and the board with the Setup card in Done, every step checked off, and the PRD input card In progress.

[unconfirmed] When you open a new Claude Code session in this folder from now on, its first message starts with a startup check, one line per check. The "GitHub account" line shows ✅ and says `gh` posts as your own account, as it should at prototype level, where Claude's own GitHub account isn't offered.

## Step 2: PRD, `/apb:prd`

The PRD (product requirements document) says what to build and how to check it. Type `/apb:prd`. Claude reads your answers on the PRD input issue; you have nothing more to give it.

What Claude does:

- Opens a "PRD" issue on the board, In progress, and closes the PRD input issue, whose card moves to Done.
- Writes `docs/PRD.md`, one page: who it's for, what the page does, where the quotes come from, and requirements that each end with a check you can test, such as "works on a 375 px phone screen".
- Lists technical uncertainties. With your "No" there should be none, so no spike (a short, time-boxed investigation) runs.
- [unconfirmed] Draws a mockup of the page and links it from the PRD.
- Opens a PR with all of it, and runs `/apb:review` on it: a separate Claude session, the reviewer, reads the PRD and posts one review on the PR. You never type `/apb:review` in this example; Claude runs it at every step that needs it.

What you should see: a short summary in chat, in three parts:

- **What you need to know**: what Claude found, one line each.
- **What you need to decide**: Claude asks only when a different answer would change what gets built and would be costly to change later. With your answers up front, expect "Nothing to decide."
- **Decided for you**: everything else Claude and the reviewer chose, one numbered line each. Nothing to do; to change one, say so by its number, at any time.

If there is something to decide after all, it comes in one of two forms. A reviewer's **Decision** is a thread on the PR, with lettered options and a recommended one: click **Resolve conversation** to accept the recommendation, or reply with another option's letter. A PRD **open question** is asked in chat: "ok" accepts the recommended answer.

Then Claude asks: "1 thing for you to do right now: say yes to PR #N, or what to change." Answer `yes`. Claude marks the PRD approved, saves the mockup as a picture in `docs/mockups/`, adds a line to `docs/HISTORY.md`, and asks you to merge.

Merge the PRD's PR: gate 1, the first time you approve the project's direction. The PRD issue's card moves to Done, and Claude says "1 thing for you to do right now: type `/apb:tdd`."

You can't use GitHub's **Approve** button on these PRs: Claude opened them under your login, and GitHub doesn't let you approve your own PR. The merge is your approval.

## Step 3: TDD, `/apb:tdd`

The TDD (technical design document) says how the page is built and tested, and splits the work into PR-sized pieces. Type `/apb:tdd`.

What Claude does:

- Opens a "TDD" issue, In progress on the board.
- Writes `docs/TDD.md`, one page. [unconfirmed] For this page expect plain HTML, CSS and JavaScript with no server; GitHub Pages as the host, since the PRD names it; unit tests for the quote picker, including that it never shows the same quote twice in a row; browser tests in one browser at one width; and a test plan with one test per PRD requirement.
- Splits the work into the two pieces your block asked for, each with what you'll look at on its PR.
- Runs `/apb:review` on the TDD's PR.

What you should see: the same short summary as in step 2, then "1 thing for you to do right now: say yes to PR #N, or what to change." Answer `yes`. Claude marks the TDD approved and asks you to merge. Merge it: gate 2. The TDD issue's card moves to Done.

Claude sets up nothing in this step. The tests and the hosting the TDD chose are the Tests and hosting card, built in step 5, so no work happens off the board.

GitHub Pages has no preview of each PR before it merges, so each card's PR names a check to try on the live page right after the merge, or a command to open the page from the branch. See [What a real project adds](#what-a-real-project-adds).

## Step 4: Cards, `/apb:cards`

You don't type anything here: right after the TDD merges, Claude runs `/apb:cards` on its own. Claude turns the TDD into GitHub issues, cards, and puts them in Todo on the board, in the order they'll be built, the Tests and hosting card on top:

1. "Tests and hosting": the tests and the hosting the TDD chose.
2. Card 1: the page with a random quote, live.
3. Card 2: the "Another quote" button.

Each issue is labelled `build`, with its acceptance criteria copied from the PRD and TDD, a "Needs #N merged first" line, and what you'll look at on its PR. Cards 1 and 2 need the Tests and hosting card merged first, and card 2 needs card 1.

What you should see: "1 thing for you to do right now: type `/apb:build`."

## Who tests what

From here on every card is tested three times before you merge it, by three different parties:

| Who | When | What |
|---|---|---|
| The builder | while it builds the card | Writes the tests from the card first, then the code, and runs the tests for its own change. |
| GitHub | on every push | Runs the tests on every push. A bigger project runs a quick set on every push and the full set once per PR; at prototype level the two are the same, one browser at one width, so every push runs them all. |
| The reviewer | when the PR is ready | Checks GitHub's run, tries the points the builder couldn't test, and reads the code against the PRD and TDD. |
| You | right after the merge | The one check in the PR's "What to look at" section, on the live page (GitHub Pages has no preview). A minute or two. |

## Step 5: Tests and hosting, `/apb:build`

Type `/apb:build`. Claude builds the cards in Todo one after another, top first, and stops at each merge for you; you don't type `/apb:build` again. The top card is the Tests and hosting card. Claude moves it to In progress and starts a builder, which opens a draft PR titled with the card at the end, such as "Tests and hosting (Card #7)". On that PR:

- **CI**: GitHub Actions runs the tests on every push. The PR adds `.github/workflows/ci.yml`, started from apb's prototype template. Claude also creates the `full-tests` label. At prototype level it starts nothing, since every push already runs every test.
- **Hosting**: Claude turns on GitHub Pages for the repo, so every merge to `main` goes live at `https://<your login>.github.io/random-quote/`. [unconfirmed] Claude does it from the command line. If GitHub asks for a click instead, Claude names it, likely Settings → Pages → Source: GitHub Actions.
- **The README**: Claude puts the live address on its "Live site" line and fills in its "Using it" section.
- **The go-live check**: the card's own PR goes through every step once: the automatic tests, the reviewer, your merge, and Claude checking that it went live. Anything broken shows up now, on the Tests and hosting card, not on card 1.

What you should see: "1 thing for you to do right now: merge PR #N." Merge it. The Tests and hosting card moves to Done, there's a green check from GitHub Actions on `main`, and the live address opens. [unconfirmed] With no page built yet, it may show a placeholder or GitHub's 404 page; that's fine.

Claude then starts card 1 on its own.

## Step 6: Card 1, the quote page, live

What Claude does, and what you see on GitHub as it happens:

- Moves card 1 to In progress, and starts a builder: a separate Claude that works on its own copy of the repo.
- The builder opens a draft PR at once, titled with the card at the end, such as "The page with a random quote (Card #8)". Its description starts with "Closes #8" and a "What to look at" section. You can watch it on GitHub from its first minute.
- The builder writes the tests first, from the card's acceptance criteria, then the code until the tests pass. On this first card with real logic, Claude also has it plant one real bug and check that a test catches it, to prove the tests aren't hollow.
- The builder marks the PR ready for review, and the card moves to In review.
- Claude runs `/apb:review`. The reviewer posts one review on the PR: an index at the top, one post listing the Fix items, and any Decisions. The builder fixes every Fix item before you see the PR.

What you should see: "1 thing for you to do right now: merge PR #N." If the reviewer raised a Decision, the line links its thread instead; answer it as in step 2 first.

Merge the PR. Then Claude:

- Sees the card close and move to Done, and puts it at the top of Done.
- Checks the live page at `https://<your login>.github.io/random-quote/`, since passing tests don't prove the live page works.
- Posts the card's times on its issue: minutes in build, in review and waiting on you.
- Starts card 2.

Now do the check from the PR's "What to look at" section on the live page: [unconfirmed] open the address, and check that a quote and its author show, then reload a few times, and check that the quote changes.

## Step 7: Card 2, the "Another quote" button

The same path again, shorter this time since you know it: Claude moves card 2 to In progress, the builder opens its draft PR, writes the tests and the button, the reviewer reviews it, and you get "1 thing for you to do right now: merge PR #N."

Merge it. Claude checks the live page again. Then do the PR's check on the live page: [unconfirmed] press "Another quote" ten times, and check you never see the same quote twice in a row.

That's the whole path, twice. Card 2 was the round's last card, so its PR also wrote the Build entry in `docs/HISTORY.md`; nothing is left for later.

What you should see: Claude's last message says the example is done, links the live site at `https://<your login>.github.io/random-quote/`, and says the rest is optional: [What a real project adds](#what-a-real-project-adds) and [When you're done](#when-youre-done). It doesn't start grooming or a next round, as your block's last line asked. If the apb plugin is already at the latest version, the round's plugin update runs nothing and says so in one line. If the plugin update ran, because apb put out a new version during your run, the message also says which version it installed, and still ends with the example's ending, not a message to send for grooming. [unconfirmed] With Todo empty and nothing open, the message ends with a line that starts "All clear".

## What a real project adds

- **Claude's own GitHub account** (setup step 5). GitHub then shows which PRs, comments, commits and board moves are Claude's and which are yours, and you can approve Claude's PRs with **Submit review → Approve**. It costs a second GitHub account with two-factor login, and a token for Claude with four scopes. It's an add-on, off by default: at commercial grade setup offers it, and walks you through it if you turn it on; at prototype level you can ask Claude to turn it on later.
- **Commercial grade**, the other level setup offers: every browser at two widths, mutation testing, the speed and accessibility checks, a full-length PRD and TDD, and the other add-ons the [playbook](playbook.md) lists.
- **A preview of each PR.** apb's default host for web projects is Cloudflare Pages, which builds every PR at its own address, so you and the reviewer try the change before it merges. GitHub Pages has no previews; the example uses it because it needs no account beyond GitHub.
- **A private repo**, when the code isn't for everyone. GitHub Pages on a private repo needs a paid GitHub plan; Cloudflare Pages doesn't.
- **Questions in the moment.** A real project usually starts from a PRD input you answer on its issue, not a pasted block, and setup asks its questions one at a time.
- **Teammates.** Setup invites them and copies in the [collaborator guide](collaborator-guide.md).
- **Spikes** for questions that could change the design, such as whether a site you depend on lets you embed its content (`/apb:prd` step 3).
- **Many cards.** `/apb:autobuild` builds several in a row while you're away, for example overnight.
- **New ideas** go to an Inbox of issues, and get ranked into the board's Backlog before you pick the next round ([product guide](product-guide.md)).
- **Updates.** `/apb:update` brings the project up to date with a newer apb; Claude says when, at the start of a session.

## When you're done

The repo, the board and the live page are yours to keep. To remove them, delete the repo (its Settings → Danger zone) and the board (its Settings → Delete project) on GitHub yourself.
