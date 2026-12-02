# PRD — `<project>`   (status: DRAFT, revision `<n>` | APPROVED by `<name>`, `<date>`, revision `<n>`)

Source: `<PRD input issue and review PRs, with dates>`.
Supporting files: [mockups](mockups/README.md) · `<other docs/ files this PRD links to>`

## 1. What & why
`<What it is in one sentence. Why it exists. Who the real stakeholder is, and whether this build is a trial run or stand-in for someone else. Name no third party in a public repo: "a friend of the owner", not a name.>`

## 2. Goals and how we'll know
| Goal | Measure |
|---|---|
| `<goal>` | `<something a person or a test can check>` |

## 3. Who it's for
`<Each kind of user (visitors, owner/admin, ...) and what they come to do.>`

## 4. User journeys
`<Short numbered steps for each main journey, written as using the product, e.g. "A visitor browses", "The owner adds an item". Include the owner's/admin's journeys: their tools are product too.>`

## 5. Requirements
Each requirement ends with the check that proves it.
### `<user group>`
1. **`<requirement>`:** `<what it does>`. *Check: `<checkable criterion: "loads under 1 s", "works at 375 px"; never "works well">`.*

## 6. Design and UX
**Mockups:** `<link to the clickable canvas>`; screenshots in [`mockups/`](mockups/README.md). `<inline table of the main screens>`
**Look:** `<colors, type, layout rules the mockups set, in words>`.
**Motion:** `<animations and their limits; reduced motion>`.
**Accessibility:** `<keyboard, alt text, contrast, target size>`.
**Things a user never sees:** `<empty states, errors, logins that don't exist>`.

## 7. Content
`<What is shown and where it comes from. Long lists and process detail go in a supporting file in docs/, linked from here.>`

## 8. Hosting and sharing
`<Address, public/private, cost, link preview. Options considered, one line each.>`

## 9. Not in this build
**Non-goals:** `<what it deliberately doesn't do>`.
**Future work:** `<ideas for later, each with why it waits and roughly how big it is>`.

## 10. Risks and assumptions
`<What could go wrong, and what we assume is true.>`

## 11. Technical uncertainties
`<Numbered. Each is a technical question whose answer would change the design, the requirements, or how long the build takes, for example "Can the provider's video player be embedded on another site?". Each gets a spike before the review: link its findings file in docs/spikes/<name>.md and give the answer in one line. If the human accepts the risk instead, move the question to Open questions. If there are none, write "None"; never leave the section empty.>`

## 12. Decisions so far
| Question | Decision |
|---|---|
| `<question raised in review>` | `<answer, and where in the doc it now lives; for a decision a spike drove, a link to its docs/spikes/ file; "Decided for you" for one Claude decided because it failed the ask test, which the human can overturn at any time>` |

## 13. Open questions
`<Numbered. Only questions where a different answer would change what gets built and would be costly to change later (the playbook's ask test); Claude decides the rest and lists them in section 12. Each has Claude's recommended answer, so "ok" is a valid reply. "None" once all are answered.>`
