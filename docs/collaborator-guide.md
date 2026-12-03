# Collaborator guide — building with apb

This guide is for someone invited to join a project that already uses apb. Starting your own project? Install apb and follow its [README](https://github.com/hornof/apb#readme) instead.

You'll build a real project with Claude. Claude writes the plans and the code. You decide what to build, answer its questions, and approve each step. The process is called [apb](https://github.com/hornof/apb/blob/main/docs/playbook.md); you don't need to read about it now. Go through the steps below in order.

Claude proposes every change as a pull request (PR) on GitHub. You approve a PR by merging it. At three points, called **gates**, Claude stops and waits for your approval before going on:
- **Gate 1, the PRD** (product requirements document): what the product does and for whom.
- **Gate 2, the TDD** (technical design document): how it's built and tested.
- **Gate 3, each feature's PR**: the code for one feature.

1. **Accept the invite** to the repo (email from GitHub, or github.com/notifications).

2. **Set up Claude Code.**
   1. Install Claude Code ([quickstart](https://code.claude.com/docs/en/quickstart)).
   2. Clone the repo.
   3. In your terminal (not inside Claude), run `claude plugin marketplace add hornof/apb`.
   4. Then run `claude plugin install apb@apb`.
   5. Run `claude` inside the repo.
   6. If it says `gh` is missing or not logged in, let it fix that (one browser login).
   7. Turn on auto mode, so Claude doesn't stop to ask permission for every command. Tell Claude "set my default permission mode to auto", and approve that one change to your `~/.claude/settings.json`.
   8. In the desktop app, also pick **Auto** in the mode picker under the message box. In the terminal, restart `claude` instead.
   9. If permission prompts keep coming, tell Claude. That's a bug in the setup, not something to click through. The repo's `.claude/settings.json` already blocks the dangerous actions (merging, force-pushing, pushing to main).

   From here on, you do everything by asking Claude in this repo. That includes questions like "what do I do next?", "this isn't working" or "what does X mean?" Claude can see the repo and GitHub, so it can answer them.

3. **PRD input.** The repo has an issue called "PRD input" (on GitHub, under the repo's **Issues** tab). It lists questions to answer. Write your answers, and anything else you want built, as a comment on it. Then tell Claude: "I posted the PRD input; draft the PRD." Claude writes `docs/PRD.md`, makes clickable mockups of the main screens if the product has screens, and opens a PR. If a technical question could change the design, such as whether something is possible at all, Claude first runs a spike: a short, time-boxed investigation that answers it, saved in `docs/spikes/`. The PR waits until each question is answered, or until you accept the risk.

4. **Review the PRD.** Claude gives you a short summary in chat: what you need to know, what you need to decide, and what it decided for you. It asks you only when a different answer would change what gets built and would be costly to change later; the rest is listed under "Decided for you", and you can overturn any of it at any time by its number. It asks the PRD's open questions one at a time, each with its suggestion, so "ok" is a fine answer. The reviewer's decisions are linked instead: answer each on the PR, by a comment or "Resolve conversation".
   - Answer the open questions in chat or on the PR. Each one has Claude's suggestion, so "ok" is a fine answer.
   - To comment on a specific line, use the PR's "Files changed" tab.
   - When the PRD says what you mean, tell Claude so in plain words, such as "yes, that's it". Claude makes its last updates to the PR and asks you to merge. Click **Merge**. That's gate 1. Nothing gets built before it.
   - Lost track of what's where? The "Where things live" section at the top of `README.md` links the repo, the board, the live site and the local folder.

5. **TDD.** Tell Claude: "PRD approved; draft the TDD." Claude writes `docs/TDD.md`: the parts of the system, where data is stored, and how each requirement is tested. It opens a PR. As with the PRD, Claude gives you a short summary in chat: what you need to know, what you need to decide, and what it decided for you. Then it asks you to say yes, or what to change. Saying yes and then merging is gate 2.

6. **Build.** Right after the TDD merges, Claude puts the work on the repo's project board on its own; you don't ask for it. The board lists the work as items, one per feature. The first item is the Tests and hosting card: it connects where the product runs and the automatic tests the TDD chose, and its own PR proves they work. Tell Claude "build the next item." Claude takes the top item and opens a draft PR for it right away, so you can watch it on GitHub. It writes the tests first, then the code, and marks the PR ready for review when it's done. A separate Claude reviewer that didn't write the code checks it. You merge it (gate 3), then check the live product.
