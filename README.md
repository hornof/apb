# apb: Agentic Programming Blueprint

**A Claude Code plugin that runs a software project like a small engineering team.** You bring the idea and approve each step. Claude writes the requirements, the design, the tests and the code. A second Claude reviews every change. Nothing merges without you.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/how-apb-works-dark.svg">
    <img src="docs/img/how-apb-works-light.svg" width="720" alt="How an apb project runs. Claude runs six steps. Once per project: Setup, the PRD, which takes your idea and which you approve, and the TDD, which takes your requirements and which you approve. Then, for each card: Build, Review, which ends when you merge, and Deploy.">
  </picture>
</p>

## Who it's for

- You use Claude Code and want more than generated code: requirements, a design, tests, code review and automated checks.
- You want to stay in charge without typing the code. You decide what gets built, and you merge.
- Your project lives on GitHub. apb is built on GitHub's issues, boards, pull requests and Actions.

apb has been in use since July 2026. It built [hornof.org](https://hornof.org), eclipse-sim and apb itself.

## How a project runs

| Phase | You type | Claude | You |
|---|---|---|---|
| **Setup** | `/apb:setup` | Creates the repo, the board and the permissions | Answer a few questions |
| **PRD** | `/apb:prd` | Writes the product requirements, with clickable mock-ups | Approve by merging |
| **TDD** | `/apb:tdd` | Writes the technical design and test plan, then splits the work into cards | Approve by merging |
| **Build** | `/apb:build` | A builder agent takes the top card: tests first, then code, in one pull request | Nothing |
| **Review** | | A separate reviewer agent checks the pull request, and GitHub runs the tests | Answer its questions, then merge |
| **Deploy** | | The merge publishes the change, and Claude checks the live result | Nothing |

Build, Review and Deploy repeat for each card. `/apb:autobuild` runs them over several cards while you're away.

## Key ideas

- **Three roles, kept apart.** An orchestrator runs the project, a builder writes the code, a reviewer checks it. The builder never reviews its own work.
- **You hold the gates.** You approve the PRD, the TDD and every merge. Claude never merges.
- **GitHub is the memory.** Cards, pull requests and comments hold the state. Nothing important lives only in a chat.
- **Tests come first, and machines run them.** The builder writes tests before code, and GitHub does the checking.
- **Claude asks only when it matters.** It decides the small things and tells you what it decided. You can overturn any of them.
- **Thin by design.** No new platform: Claude Code's skills, agents and hooks, plus GitHub's issues, boards and Actions.

## Where a project lives

| Place | What's there |
|---|---|
| GitHub repo | Code, PRD, TDD, pull requests and reviews |
| GitHub Projects board | Every card and where it stands |
| Your computer | The project folder Claude Code works in |
| Claude artifacts | Clickable mock-ups |
| Live site | What the last merge published |

## Two levels

Setup asks once which level you want. The process is the same at both; only the amount of checking changes.

| | Prototype (the default) | Commercial grade |
|---|---|---|
| Tests | Plain unit tests, in one browser | Adds property-based and mutation testing, in three browsers |
| Other checks | None | Speed, size, accessibility, a live smoke test, a rollback trial |
| Documents | One page each for the PRD and TDD | Full-length PRD and TDD |
| Claude's GitHub account | Claude posts under your login | Optional: Claude gets its own account |

## Try it

You need Claude Code on a Claude subscription, a GitHub account, `git`, `gh` (GitHub's command line tool) and, for a web project, Node.js.

```bash
claude plugin marketplace add hornof/apb
claude plugin install apb@apb
```

Then follow [the start-to-finish example](docs/example.md). It builds a one-page site that shows a random quote, from an empty folder to a live page on GitHub Pages. It takes about an hour of your time, over about 1 h 45 min, and costs nothing beyond your Claude subscription.

## Learn more

| Doc | Read it when |
|---|---|
| [The example](docs/example.md) | You're running apb for the first time |
| [Collaborator guide](docs/collaborator-guide.md) | You're joining a project someone else set up |
| [Product guide](docs/product-guide.md) | You have more ideas than time and need to choose what's next |
| [Playbook](docs/playbook.md) | You want the rules Claude follows. You don't need it to use apb |
| [Reference: every check, script and hook](docs/reference.md) | You want the details of a check, a script or a hook |

MIT license.
