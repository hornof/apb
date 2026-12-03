---
name: prd
description: Turn a stakeholder's PRD input into a PRD with checkable requirements, mockups and supporting docs. Use when starting a new project or feature set.
---
Input: the PRD input issue. Output: one PR with `docs/PRD.md` (from the template the project's level picks, below), mockups, a findings file in `docs/spikes/` for each technical uncertainty, and any supporting docs in `docs/`.

Read the project's `level:` line in CLAUDE.md first (playbook, "Prototype or production"). At prototype level, start from `templates/PRD-prototype-template.md`, the one-page form, and write no requirement for a production add-on, such as the rollback trial, a live smoke test, the Lighthouse speed check, a size limit, or accessibility and contrast checks, unless the human asks for one. Production, and a project with no level line or with the old name `commercial` on it, gets the full-length PRD, from `templates/PRD-template.md`, with every section in full.

Before step 1: open an issue called "PRD" and add it to the project's board in In progress. Move the card to the top of In progress (see build step 1). Close the PRD input issue; the board moves it to Done. The PRD's PR description says "Closes #N" for the PRD issue, so the merge at gate 1 moves it to Done.

1. **Find out who it's for.** Who is the real stakeholder? Is this a trial run for someone else? If the PRD input doesn't say, ask before writing anything. Never name someone who isn't on the repo in a public repo.
2. **Fill in every section of the template.**
   - Every requirement ends with a check you can test or see: "loads in under 1 second", "works on a 375 px phone screen". Never "works well".
   - Include the owner's journeys too. The owner's tools and commands are part of the product.
   - If the PRD input doesn't answer something, don't guess silently. Apply the playbook's ask test ("Ask the human only when the answer matters"): when a different answer would change what gets built and would be costly to change later, make it an open question in section 13 (Open questions), with your recommended answer. Otherwise decide it yourself: put the answer where it belongs in the PRD, add it to section 12 (Decisions so far) marked "Decided for you", and list it in the summary's "Decided for you" block (step 7).
3. **Run a spike for each technical uncertainty.** A spike is a time-boxed investigation whose output is an answer, not product code. List the uncertainties in section 11 (Technical uncertainties): each is a question whose answer would change the design, the requirements, or how long the build takes. Start the list from the human's answer in the PRD input to "Anything you're not sure is technically possible, or that depends on another site or service cooperating?" (setup step 1b), then add your own. If there are none, write "None" there and go on to step 4.
   - Time-boxed: one builder agent, one session, with the question written in the hand-off.
   - The result is `docs/spikes/<name>.md`: the question; what was tried, with the facts observed (URLs, headers, errors); the options, each with how well it matches the request and roughly how much work it is; then a recommendation. Where one option is clearly the best value for the effort, say so.
   - Spike code never merges: it stays in the agent's scratch folder. The findings file merges with the PRD, in the PRD PR. The orchestrator commits the findings file to the PRD branch.
   - The PRD cites the spike next to each decision it drove, in section 12 (Decisions so far).
   - The PRD PR is not ready for review until every uncertainty is answered, or the human has explicitly accepted the risk and the question is in section 13 (Open questions).
4. **Make mockups before the review.** Draw the main screens on a Claude Design canvas, clickable where it matters, and link it from the PRD. Without pictures, a build can match the words but not what the human imagined.
5. **Keep the PRD short.** Its length follows the project's `level:` line in CLAUDE.md (playbook, "Prototype or production"): a prototype's PRD is one page, with one line for a section that doesn't apply; production, and a project with no level line or with the old name `commercial` on it, gets the full-length PRD. Long lists, research and comparisons go in separate files in `docs/`, linked from the PRD. Make and keep them as reference for Claude: they are not reading for the human, who gets the short summary in step 7 instead. Private links (Claude artifacts, chats) can't be the only record, because other people can't open them.
6. **Check how GitHub displays it** before showing it to the human: `gh api markdown -F mode=gfm -F text=@docs/PRD.md -F context=<owner>/<repo>`. Look for broken numbered lists and for `#5`-style links pointing to the wrong repo.
7. **Run `/apb:review` on the PR, then hand the human a short summary, not the docs.** The summary is a few lines in chat, in three parts:
   - **What you need to know:** what the research found, including the answer to each technical uncertainty, one line each, for example "Can the site show the live camera feeds? Yes: each camera page offers an embed link."
   - **What you need to decide:** the reviewer's Decision items and the PRD's own open questions, one line each, each with a recommended answer. Each decision line links where it lives: its Decision thread, or its line in the PRD's section 13 (Open questions). If there are none, say "Nothing to decide."
   - **"Decided for you":** one block, one line each: what was chosen and why, for every choice that failed the ask test, yours and the reviewer's Decided for you items. The reviewer's items keep their review numbers; number yours on from the review's last item, so each number points at one item. The human can overturn any of them at any time by its number. The block only lists them: don't ask about them.

   Never "go read these docs", and never a list of files to open. The PRD links the research docs and findings files for anyone who wants them.

   The reviewer's Decisions stay as conversations on the PRD PR: the summary lists each one with its thread link and recommendation, but doesn't ask it in chat. The human answers them on the PR, by a comment or "Resolve conversation". Only the open questions in section 13 (Open questions), which have no thread, are asked in chat: one at a time, as in the TDD stage, following the playbook's "Several items? Overview first, then one at a time." rule. The summary's list is the overview; settle open question 1 before open question 2, and give each one line of context and the link to its line, instead of files to look at.
8. **Update the PRD as answers come in.** If the human answers in chat, copy the answer to the PR. Put each decision where it belongs in the PRD, and add a one-line entry to section 12 (Decisions so far).
9. **Get the human's yes before the merge.** Once the decisions are settled, the hand-off is "1 thing for you to do right now: say yes to PR #N, or what to change." Ask for the merge after the post-approval updates are in. A clear yes is approval; praise that comes with open questions is not. Ask only when it's genuinely unclear. After the yes, make these updates in the same PR. If the human merges first, the merge is the approval: don't ask again, and make these updates in a follow-up PR.
   - Export each mockup screen as a PNG into `docs/mockups/`, with a short README.
   - Change the status line at the top to APPROVED, with the name and date.
   - Add a line to `docs/HISTORY.md`.
   - Ask the human to merge. Merging is gate 1. No TDD work before that.
10. **After the merge, name the next step,** so the human never has to ask whether the PRD stage is done: "1 thing for you to do right now: type `/apb:tdd`."
