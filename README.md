# apb: Agentic Programming Blueprint

**A Claude Code plugin that builds software with a small team of AI agents.** You describe what you want to build, plus any technical requirements. The agents write the product spec, the design, the tests and the code, and a second agent reviews every change. You approve the plans and merge the code.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/how-apb-works-dark.svg">
    <img src="docs/img/how-apb-works-light.svg" width="720" alt="How an apb project runs. Claude runs six steps. Once per project: Setup, the PRD, which takes your idea and which you approve, and the TDD, which takes your requirements and which you approve. Then, for each card: Build, Review, which ends when you merge, and Deploy.">
  </picture>
</p>

apb has been in use since July 2026. It built [hornof.org](https://hornof.org), eclipse-sim and apb itself.

## How a project runs

| Phase | You type | Claude | You |
|---|---|---|---|
| **Setup** | `/apb:setup` | Creates the repo, the board and the permissions | Answer a few questions |
| **PRD** | `/apb:prd` | Writes the product spec, with clickable mock-ups | Approve by merging |
| **TDD** | `/apb:tdd` | Writes the technical design and test plan, then splits the work into cards | Approve by merging |
| **Build** | `/apb:build` | A builder agent takes the top card: tests first, then code, in one pull request | Nothing |
| **Review** | | A separate reviewer agent checks the pull request, and GitHub runs the tests | Answer its questions, then merge |
| **Deploy** | | The merge publishes the change, and Claude checks the live result | Nothing |

Build, Review and Deploy repeat for each card. `/apb:autobuild` runs them over several cards while you're away.

## Key ideas

- **Three roles, three agents.** An orchestrator runs the project, a builder writes the code, a reviewer checks it. The builder never reviews its own work.
- **You hold the gates.** You approve the PRD, the TDD and every merge.
- **GitHub is the memory.** Cards, pull requests and comments hold the state. Nothing important lives only in a chat.
- **Tests come first.** The builder writes tests before code, and GitHub's CI runs them.
- **Claude asks only when it's necessary.** It decides the small things and tells you what it decided (you can overturn any of them).
- **Thin by design.** apb adds a small layer on top of Claude Code and GitHub. It uses their features, benefits from their improvements, and doesn't require learning a new tool.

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
