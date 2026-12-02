# TDD — `<project>`   (status: DRAFT | APPROVED `<date>`)
<!-- The one-page prototype form (playbook, "Prototype or commercial grade"). Design with the apb system design guide (docs/system-design-guide.md in the apb plugin), scaled down to a prototype. -->
## Stack & architecture
`<components, data and where it is stored, hosting, CI, and why: the simplest that meets the PRD>`
## Test plan
`<per PRD acceptance criterion: the plain unit test or browser test that checks it>`

Browser tests run in one browser at one width; the logic gets plain unit tests. No mutation testing, property-based tests, Lighthouse speed check, size limit, accessibility or contrast checks, live smoke test or rollback trial unless the human asks for one.

`<every child process the code or tests start has a time limit: how each one gets it>`
## Work pieces
`<numbered, PR-sized, dependency-ordered; for each: what must be merged first, what can be built at the same time, "Early look" where the result is a matter of taste, and what the human looks at on its PR>`
## Risks
`<what could sink this, and the check that catches it early>`
## Decided for you
| # | Choice | What was chosen, and why |
|---|---|---|
| `<its number in the gate 2 summary>` | `<a choice that failed the ask test>` | `<the answer, and where in the doc it lives>` |

`<The human can overturn any of these at any time by its number.>`
