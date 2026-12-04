# apb: how it was built

The history of apb, one entry per stage, oldest first. The PRs hold the details; this file holds the turning points. It starts with the README round of Dec 2–3, 2026; earlier rounds are in the merged PRs.

## 2026-12-03: Build (the README round)

Four cards: #254 (PR #255), #256 (PR #257), #258 (PR #259) and #260 (PR #261).

- **A short README for first-time readers.** Luke rewrote the README for someone who has never seen apb: what it is, a picture of how a project runs, the phases in one table, and how to try it. The reference sections ("How apb checks quality", "How the orchestrator and the agents talk", "What's in the box") moved, text unchanged, to `docs/reference.md` (#254).
- **Every fact checked where it now lives.** Many tests read facts from the old README's step list. Rather than delete them, each now checks the doc that says the fact, plus a check that the README doesn't contradict it (Decision 6 a on PR #255).
- **The picture is pinned, the prose is not.** The picture of how a project runs changed once more to show that the human gives the idea and the requirements (#256); its SVG files are pinned by hash and its alt text word for word. The opening then changed to match it (#258), and every rewording of a pinned sentence needed a test change. So #260 shortened the README again (a "software factory" opening, three key ideas, "Where a project lives" moved to `docs/reference.md`) and turned the README tests into structural checks: the shape of the opening, the line under the picture, the PRD row and the key ideas' bold labels.

## 2026-12-03: Build (the docs pass)

Two cards: #262 (PR #263) and #264 (PR #265).

- **The first-time docs were written outside the repo.** Luke and the advisor rewrote the README, the example, the collaborator guide and the reference in a working copy, with no card, build or test run in between, and one PR copied them in word for word. The playbook and the system design guide each got one first line saying they are written for Claude.
- **"Commercial grade" became "production".** It says what the level is for. Setup now writes `- level: production`; a project set up earlier, with `commercial` on its level line or no level line, is still read as production, and a test checks each place that reads the line.
- **The playbook archive went.** Nothing read `docs/playbook-archive.md`, so it was deleted.
- **Tests follow the docs, not their sentences.** Tests that pinned sentences in the four rewritten docs now check structure: sections, links, pictures, commands and tables. The example's paste block, unchanged, stays pinned word for word. Where the rewrite dropped a fact a test read, the test checks what is left, and the PR lists each such case.
- **The copied docs were then checked against the code.** In four places they disagreed with it, and the example's times table didn't add up in either column (Decision 4 on PR #263). #264 fixed them: a "Between steps" row makes Elapsed add up, the "Your time" total became the sum of its rows, a push that changes only docs skips the browser tests, the reference names the full set's later pushes and says "laptop" again, and the board picture got larger text in a narrower shape so it can be read on a phone. A test now adds up the table's columns itself, so the totals can't drift again.

## 2026-12-03: Build (the solid pill)

One card: #267 (PR #268).

- **The Requirements pill lost its dashed outline.** In the README picture, a dashed outline on one of five pills suggested that step was optional or different in kind, which it isn't. Both SVG files changed by exactly one attribute, and the test's pinned hashes moved with them.

## 2026-12-04: Build (the original board picture)

One card: #269 (PR #270).

- **The example's board picture is back to the original.** #264 redrew it as two rows (3 + 2) so its text would be bigger on a phone, but the layout change was never shown to Luke as a picture. His rule: on a laptop the picture is the original, one row of five columns; on a phone, a shrunken picture is fine. Both SVG files are again byte for byte the ones from #263, the page shows them 720 px wide again, and a test pins their hashes, so a redraw fails it, as the README picture's test does.
