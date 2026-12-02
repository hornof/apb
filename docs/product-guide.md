# Product guide: the Inbox, the Backlog, grooming and the next round

New ideas come up all the time while a project is being built: in a review, while reading the PRD, while checking the live product. Most of them don't belong in the work under way. This guide helps the human decide which ones do, keep the rest without losing them, rank them, and choose what to build next. The human makes every product decision here; Claude proposes, with a recommended answer, and does the writing and the GitHub steps.

## Terms

- **Inbox: open issues that aren't on the board.** Every new idea starts here. An Inbox issue is written up but not ranked.
- **Backlog: a board column, left of Todo.** It holds the groomed issues, ranked: top is next.
- **Round: from the human picking cards into Todo until those cards are Done.** Only Todo means chosen. A card in the Backlog is ranked, not chosen, and no build starts on it.
- **Grooming:** going over the Inbox and the Backlog once the round's last card is In review, so both stay true and the next round is ready when that card merges (see "Grooming").

## Out of scope or not

Test each new idea against the approved PRD, not against how good the idea is. Ask, in this order:
1. **Can the current card meet its acceptance criteria without it?** If not, it is part of the current card. Do it in the current PR.
2. **Does a requirement in the approved PRD need it?** If yes, but the current card can pass without it, it is a separate piece of work. It becomes its own issue in the Inbox, and grooming ranks it like any other.
3. **Neither?** It is out of scope. Write it up in the Inbox and carry on with the current card.

An idea that changes the approved PRD or TDD is out of scope until the human decides to change them. Their approved wording changes only by the human's explicit choice, so a good idea doesn't slip in through a PR.

The builder doesn't decide this alone. When it finds an idea outside its issue, it leaves it out of the PR and names it in its final report (`agents/builder.md` says so). The orchestrator raises these ideas only in the card's hand-off to the human, never in the middle of a card: the hand-off is the one place a card's new ideas come up. There it asks about each idea in one line with a recommended answer, and writes the idea up in the Inbox if the human agrees it is out of scope. Writing it up takes a minute and loses nothing; arguing about it in the middle of a card costs the card its focus.

## The Inbox

The Inbox is every open issue that is not on the board. A new idea goes in as one GitHub issue, not on the board, and without the `build` label (a label that says where it came from may stay): write it up in a file and create it with `gh issue create --title "<the result>" --body-file <file>`.

An Inbox issue is written so that someone who wasn't there can act on it months later:
- **Title:** the result someone gets, for example "Visitors can filter the gallery by month", not "filter idea".
- **The idea:** one or two sentences on what would change.
- **Where it came from:** a link to the comment, PR, review item or issue where it came up, so nothing depends on a chat that is gone.
- **Why it matters:** who gains what. If nobody gains much, say so; it helps the ranking later.
- **Size:** small (one card), medium (a few cards) or large (a PRD of its own). Compare it with closed cards of the same kind (see "Priorities").
- **Open questions:** what isn't known yet, if anything.

One idea per issue. Two ideas in one issue can't be ranked or closed separately.

To see the Inbox, open the repo's issue list filtered to issues on no board: `https://github.com/<owner>/<repo>/issues?q=is:open+is:issue+no:project`. The coordination issue shows there too; it is never a card, and grooming leaves it alone. Link that filtered list from the project's `docs/MAP.md`, as a live list rather than a copy.

**Cap: past 30, groom before the next card.** The startup self-check's Board line shows the Inbox count against the cap, for example "Inbox 12/30", and turns ❌ past 30. Then grooming comes before the next card starts.

## The Backlog

The Backlog is a column on the board, left of Todo. Its cards are groomed and ranked: top is next. The column's order is the ranking, so there is no separate ranking list to keep.

**Cap: at most 10 cards.** When grooming ranks an eleventh, the card it bumps off the bottom goes back to the Inbox: take it off the board with `gh project item-delete`. It isn't closed; the next grooming looks at it again.

A Backlog card has no `build` label yet. It gets one when the human picks it into Todo (see "A round").

## Grooming

Grooming means going over the Inbox and the Backlog and keeping them true. It happens once the round's last card is In review, without waiting for it to merge, and whenever the Inbox is past its cap. Claude does the reading and proposes each change; the human says yes or no in one reply.

1. **List the Inbox:** `gh issue list --search "no:project" --state open`.
2. For each Inbox issue and each Backlog card, propose one of:
   - **Rank** it: its place in the Backlog, by "Priorities".
   - **Merge** two issues that describe the same idea: keep the clearer one, with anything missing copied into it, and close the other as "not planned" with a comment linking the one kept.
   - **Update** it when something has changed: a closed card now does part of it, the size looks different, or an open question has an answer. The issue body is edited, with a comment saying what changed.
   - **Close** an idea nobody needs any more as "not planned", with one line saying why. A closed issue keeps the record of what was decided, so the same idea isn't argued again.
   - Or leave it in the Inbox, unranked, for now.
3. **Post a short "what changed" note on the coordination issue:** what would be ranked and where, merged, updated or closed, and the Backlog's new order. The human approves in one reply. Once the human approves, Claude makes the changes.

How Claude ranks a card in its place: `gh project item-add` puts the issue on the board, and `gh project item-edit` sets its column to Backlog in the same step, so no card is left in "No Status". `gh` has no command that sets a card's place in a column. Claude sets it with GitHub's GraphQL mutation `updateProjectV2ItemPosition`, giving `afterId` the card it goes under (with no `afterId` the card goes to the top, as `scripts/board-move.py` does), or the human drags the card on the board.
4. **Count the issues opened and closed since the last grooming,** and put both numbers in the note. If more were opened than closed two groomings in a row, the filing bar is too low: say so in the note, and file fewer, larger ideas.

Rules grooming keeps:
- An issue left unranked in the Inbox for three groomings and at least 30 days closes as "not planned", with the reason. A closed issue that shows up again in real work is reopened with the new evidence.
- Parked ideas close as "not planned" with their reason, unless the human is driving them themselves.
- A project that still has the `backlog` label from before the Backlog column: at its first grooming, take the label off each issue (each one is then in the Inbox), then delete the label with `gh label delete backlog --yes`.

## Priorities

Rank by value first. For each idea, ask:
- Who gains, and how much? An idea that every user meets beats one that a few users meet once.
- Does it remove a risk, such as data loss, a slow page or a broken step?
- Does other work wait on it?

Then check the size. Find closed cards like it and look at what they took: `python3 <apb plugin folder>/scripts/card-times.py --collect`, run from the project's root, lists the build, review and human minutes of every card whose times were posted. "How long did cards like this take" is then a lookup, not a guess. Between two ideas of about the same value, the smaller one goes first.

The ranking is the Backlog column's order, top first. The grooming note shows the new order as a numbered list, one line per card: the link, the value in a few words, the size. The human sets the final order. For example:

```
1. #41 Visitors can filter the gallery by month: every visitor, small
2. #38 Pages load in under a second on a phone: every visitor on a phone, medium
3. #45 The owner can upload several images at once: the owner only, small
```

## A round

A round runs from the human picking cards into Todo until those cards are Done. Groom when the round's last card is In review, so the next round is ready when it merges and no builder waits. Then:
1. Groom (see "Grooming") and propose the next round: the top of the Backlog, as many cards as the human wants in one round.
2. Check each card is still wanted and that nothing it needs is missing.
3. Check its size. A small idea is one build card. A medium one is split into cards, one PR each. A large one starts its own PRD, then a TDD, with their gates (see the playbook's "The steps").
4. If it changes the approved PRD or TDD, the human approves that change first.
5. The orchestrator proposes the round to the human in one line with a recommended answer, and waits for the yes.
6. Move each chosen card into Todo, each in its place in build order: `gh project item-edit` sets its column, `updateProjectV2ItemPosition` puts it in its place (see "Grooming"), and `gh issue edit N --add-label build` labels it. Add the acceptance criteria, and the Needs and "Can be built at the same time as" lines, as `skills/apb-board/SKILL.md` describes for every build card.

Mid-round adds are the human's call. A card the human adds in the middle of a round goes straight to Todo, labeled `build`, without waiting in the Backlog.

An issue in the Inbox or the Backlog never carries `build`. The map artifact counts the issues labeled `build` as the build stage's cards, so an idea must not count until it is chosen.

## The board's columns

The board's columns are Backlog, Todo, In progress, In review and Done. There is no "No Status" lane: every card gets its column in the same step that adds it to the board. There is no auto-add either: keep the board's "Auto-add to project" workflow off, because an issue goes onto the board only when grooming ranks it or the human adds it to a round. The board shows the ranked and chosen work; the Inbox holds the rest. A board with every idea on it no longer shows where the project stands.
