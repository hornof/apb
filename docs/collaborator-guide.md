# Collaborator guide: building with apb

For someone invited to join a project that already uses apb. Starting your own project? Follow the [README](https://github.com/hornof/apb#readme) instead.

You'll build a real project with Claude. Claude writes the plans and the code. You decide what to build, answer its questions, and approve. Claude proposes every change as a pull request (PR) on GitHub, and you approve one by merging it.

You approve at three points. Claude sometimes calls them gates 1, 2 and 3.

| Approval | What you approve | What it settles |
|---|---|---|
| First | The PRD (product requirements document) | What the product does, and for whom |
| Second | The TDD (technical design document) | How it's built and tested |
| Every card | The card's PR | The code for one card |

## The steps

1. **Accept the invite** to the repo, from GitHub's email or github.com/notifications.

2. **Set up Claude Code.**
   1. Install Claude Code ([quickstart](https://code.claude.com/docs/en/quickstart)) and clone the repo.
   2. In your terminal, not inside Claude, run `claude plugin marketplace add hornof/apb`, then `claude plugin install apb@apb`.
   3. Run `claude` inside the repo. If it says `gh` is missing or not logged in, let it fix that (one browser login).
   4. Turn on auto mode, so Claude doesn't ask before every command: tell Claude "set my default permission mode to auto" and approve that one change. In the desktop app, also pick **Auto** in the mode picker under the message box; in the terminal, restart `claude`.

   If permission prompts keep coming, tell Claude. That's a setup bug, not something to click through. The repo already blocks the dangerous actions: merging, force-pushing and pushing to main.

   From here on, you do everything by asking Claude in this repo, including "what do I do next?" and "what does X mean?".

3. **Give the PRD input.** The repo has a card called "PRD input". It is a GitHub issue, under the **Issues** tab. Answer its questions in a comment, and add anything else you want built. Then tell Claude: "I posted the PRD input; draft the PRD." Claude writes `docs/PRD.md`, makes clickable mockups if the product has screens, and opens a PR. If a technical question could change the design, Claude first runs a spike: a short investigation that answers it.

4. **Review the PRD.** Claude gives you a short summary in chat:

   | Part | What it holds |
   |---|---|
   | What you need to know | What Claude found |
   | What you need to decide | Only questions where a different answer would change what gets built. Each comes with a suggestion, so "ok" is a fine answer |
   | Decided for you | Everything else, numbered. To change one, say its number, at any time |

   The reviewer's questions are linked from chat: answer each on the PR, by a comment or **Resolve conversation**. To comment on a specific line, use the "Files changed" tab. When the PRD says what you mean, tell Claude so, then click **Merge** when it asks. That's your first approval. Nothing gets built before it.

5. **Approve the TDD.** Tell Claude: "PRD approved; draft the TDD." Claude writes `docs/TDD.md`: the parts of the system, where data is stored, and how each requirement is tested. You get the same three-part summary. Say yes, then merge. That's your second approval.

6. **Build.** Right after the TDD merges, Claude puts the work on the project's kanban board as cards, one per feature. The first card connects the hosting and the automatic tests. Tell Claude "build the next card." For each card:
   - Claude opens a draft PR at once, so you can watch it on GitHub.
   - It writes the tests first, then the code.
   - A separate Claude, the reviewer, checks it.
   - You merge it, which approves that card's code, then check the live product.

Lost track of what's where? The "Where things live" section at the top of the project's `README.md` links the repo, the board, the live site and the local folder.
