<p align="center"><img src="docs/img/apb-banner.jpg" width="600" alt="apb: a lightweight AI software factory. A person approves the plan and merges, while three AI agents plan, build and review cards on a GitHub board, turning an idea into working software."></p>

# apb: Agentic Programming Blueprint

**A software factory packaged as a Claude Code plugin.** You describe what you want to build plus any technical requirements. A small team of AI agents writes the product spec (PRD), the technical design (TDD), the tests and the code, and an independent agent reviews every change. You approve the plans and merge the code.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/how-apb-works-dark.svg">
    <img src="docs/img/how-apb-works-light.svg" width="720" alt="How an apb project runs. Claude runs six steps. Once per project: Setup, the PRD, which takes your idea and which you approve, and the TDD, which takes your requirements and which you approve. Then, for each card: Build, Review, which ends when you merge, and Deploy.">
  </picture>
</p>

The architecture is simple and robust, leveraging existing technologies. Key concepts:

- **Lightweight.** apb adds a small layer on top of Claude Code and GitHub. It uses their existing features, benefits when they're improved, and doesn't require learning new tools.
- **Three roles, three agents.** An orchestrator runs the project, a builder writes the code, a reviewer checks it.
- **GitHub is the memory.** Cards, a kanban board, pull requests and comments hold the state. Nothing important lives only in a chat.

apb has been in use since July 2026. It built [hornof.org](https://hornof.org), eclipse-sim and apb itself.

## How a project runs

| Phase | You type | Claude | You |
|---|---|---|---|
| **Setup** | `/apb:setup` | Creates the repo, the board and the permissions | Answer a few questions |
| **PRD** | `/apb:prd` | Writes the product spec, with clickable mockups | Approve by merging |
| **TDD** | `/apb:tdd` | Writes the technical design and test plan, then splits the work into cards | Approve by merging |
| **Build** | `/apb:build` | A builder agent takes the top card: tests first, then code, in one pull request | Nothing |
| **Review** | | A separate reviewer agent checks the pull request, and GitHub runs the tests | Answer its questions, then merge |
| **Deploy** | | The merge publishes the change, and Claude checks the live result | Nothing |

Build, Review and Deploy repeat for each card. `/apb:autobuild` runs them over several cards while you're away.

## Two levels

Setup asks once which level you want. The process is the same at both. Prototype is the fast path to working code. Production takes longer: it adds full-length documents and more thorough testing, and Claude can have its own GitHub account.

| | Prototype (the default) | Production |
|---|---|---|
| Documents | One page each for the PRD and TDD | Full-length PRD and TDD |
| Tests | Plain unit tests, in one browser | Adds property-based and mutation testing, in three browsers |
| Other checks | None | Speed, size, accessibility, a live smoke test, a rollback trial |
| Claude's GitHub account | Claude posts under your login | Optional: Claude gets its own account, [like this one](https://github.com/hornof-claude) |

## Try it

You need Claude Code on a Claude subscription, a GitHub account, `git`, `gh` (GitHub's command line tool) and, for a web project, Node.js.

```bash
claude plugin marketplace add hornof/apb
claude plugin install apb@apb
```

Then follow [the start-to-finish example](docs/example.md). It builds a one-page site that shows a random quote, from an empty folder to a live page on GitHub Pages. It takes about 46 minutes of your time, over about 1 h 45 min, and costs nothing beyond your Claude subscription.

## Learn more

| Doc | Read it when |
|---|---|
| [The example](docs/example.md) | You're running apb for the first time |
| [Collaborator guide](docs/collaborator-guide.md) | You're joining a project someone else set up |
| [Product guide](docs/product-guide.md) | You have more ideas than time and need to choose what's next |
| [Playbook](docs/playbook.md) | You want the rules Claude follows. It's written for Claude, and you don't need it to use apb |
| [Reference: every check, script and hook](docs/reference.md) | You want the details of a check, a script or a hook |

MIT license.
