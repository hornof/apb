# apb: how it was built

The history of apb, one entry per stage, oldest first. The PRs hold the details; this file holds the turning points. It starts with the README round of Dec 2–3, 2026; earlier rounds are in the merged PRs and in `docs/playbook-archive.md`.

## 2026-12-03: Build (the README round)

Four cards: #254 (PR #255), #256 (PR #257), #258 (PR #259) and #260 (PR #261).

- **A short README for first-time readers.** Luke rewrote the README for someone who has never seen apb: what it is, a picture of how a project runs, the phases in one table, and how to try it. The reference sections ("How apb checks quality", "How the orchestrator and the agents talk", "What's in the box") moved, text unchanged, to `docs/reference.md` (#254).
- **Every fact checked where it now lives.** Many tests read facts from the old README's step list. Rather than delete them, each now checks the doc that says the fact, plus a check that the README doesn't contradict it (Decision 6 a on PR #255).
- **The picture is pinned, the prose is not.** The picture of how a project runs changed once more to show that the human gives the idea and the requirements (#256); its SVG files are pinned by hash and its alt text word for word. The opening then changed to match it (#258), and every rewording of a pinned sentence needed a test change. So #260 shortened the README again (a "software factory" opening, three key ideas, "Where a project lives" moved to `docs/reference.md`) and turned the README tests into structural checks: the shape of the opening, the line under the picture, the PRD row and the key ideas' bold labels.
