# TDD — `<project>`   (status: DRAFT | APPROVED `<date>`)
<!-- Design with the apb system design guide (docs/system-design-guide.md in the apb plugin): 11 steps, scaled to the project's size. -->
## Stack & architecture
`<components, APIs, data/stores, hosting, and why — simplest that meets the PRD>`
## Test plan
`<per PRD acceptance criterion: how it's tested>`

`<which tests depend on screen width: they run at every width; the rest run at one width>`

`<every child process the code or tests start has a time limit: how each one gets it>`
## Work pieces
`<numbered, PR-sized, dependency-ordered>`

`<For each piece: which pieces must be merged before it starts, and which pieces can be built at the same time because they touch different code. Mark the pieces whose result is mostly a matter of taste (the look, how something feels) with "Early look".>`

`<For each piece: what the human looks at on its PR, usually the preview link and one check that takes a minute or two.>`
## Risks
`<what could sink this, and the check that catches it early>`
## Decided for you
| # | Choice | What was chosen, and why |
|---|---|---|
| `<the number it has in the gate 2 summary>` | `<a choice that failed the ask test: a different answer wouldn't change what gets built, or would be cheap to change later>` | `<the answer, and where in the doc it lives>` |

`<The human can overturn any of these at any time by its number.>`
