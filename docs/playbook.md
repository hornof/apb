# apb playbook: building software with Claude

How a small team of humans and Claude builds software with apb. This file explains the process; links go to official docs for the tools. It ships with the plugin, so every project and every Claude session reads the same copy.

## The steps

```
Idea → PRD → TDD → Split the TDD into cards → Build → Review → Merge → Deploy → Check the live product
        gate 1  gate 2                                          gate 3
```

1. **PRD** (what and why). Claude writes it from the human's description: goals, user journeys, requirements that each end with a check ("loads in under 1 second", "works on a phone"), mockups, and the look. If a technical question could change the design, Claude first runs a spike: a short, time-boxed investigation whose findings go in `docs/spikes/`. The human reviews and approves: **gate 1**.
2. **TDD** (how it's built and tested). Architecture, where data lives, the test plan, risks, and the work split into PR-sized pieces. Use `docs/system-design-guide.md` for the design part. The human approves: **gate 2**.
3. **Split the TDD into cards.** Claude runs the cards skill on its own right after the TDD merges, before any setup work; the human doesn't type `/apb:cards`. No non-trivial work happens without a card: anything important, or that takes more than a few minutes. The glue between cards needs no card: merging, moving cards, hand-offs, grooming and the plugin update. From the TDD's merge to the last merge, every stretch of non-trivial work is on a card in In progress or In review. The first card is "Setup: CI, deploys and the setup check": the CI, the hosting and the README's "Using it" section the TDD chose, proved by the card's own PR going live. Every other card needs it merged first. Each piece of work becomes a GitHub issue on a Projects board (to do, in progress, in review, done). Merged PRs close their issues. The same board holds one issue each for the PRD input, the PRD and the TDD from setup on, so it always shows where the project stands.
4. **Build.** For each piece, one small PR: the builder opens a draft PR as soon as it starts, so the build shows on GitHub from its first minute, then writes the tests first, then the code until the tests pass, and marks the PR ready for review.
5. **Review and merge.** A second Claude reviews the PR. The human reads the review, checks the PR's preview site, and merges: **gate 3**. Tests must pass first.

   Every PR gets this review before the human sees it, whether it holds code or only docs. There is one review round. The reviewer sorts each item into one of four buckets:
   - **Fix**: the reviewer is sure. It is fixed straight away, and the orchestrator checks the fix.
   - **Note**: the reviewer isn't sure, and the human might act on it. The human skims it. A Note whose answer would be "no action" isn't posted.
   - **Decision**: a choice where a different answer would change what gets built and would be costly to change later, in plain English. It comes with a recommended answer. Nothing changes for it until the human answers. Resolving its thread with no comment accepts the recommendation. Its shape is fixed (see "How the human reviews").
   - **Decided for you**: taste or a trade-off that fails that test. The reviewer picks the answer, and it is applied straight away, like a Fix. The human can overturn any of them at any time.

   How the review looks on the PR is in "How the human reviews" below. The human's overrides and new rules go in the project's `docs/reviewer-notes.md`, which the reviewer reads before every review.
6. **Check the live product** after every merge: for example, the site's content, layout and links, or that the package installs and runs. Passing tests don't prove the product works.
7. **Turn mistakes into rules.** When something goes wrong, add one line to the project's `CLAUDE.md` the same day, so every later session follows it.

Each step does more or less checking depending on the project's level, prototype or commercial grade, chosen once at setup (see "Prototype or commercial grade" below).

A gate passes only when the human explicitly approves that document. After approval, its wording changes only if the human decides to change it.

## Who does what

| Who | Does | Never does |
|---|---|---|
| **The human** | Sets the goal, approves the three gates, merges every PR, judges how things look | — |
| **Orchestrator**: the main Claude Code session, the one the human talks to | Writes the PRD and TDD, keeps the board, starts the builder and reviewer | Merges |
| **Builder**: a separate Claude the orchestrator starts, from `agents/builder.md` | Writes tests, then code, for one issue; opens a draft PR when it starts and marks it ready for review when done | Merges |
| **Reviewer**: a separate Claude the orchestrator starts, from `agents/reviewer.md` | Reviews the PR and the live product | Writes code |
| **Advisor** (optional): Claude in Cowork, outside the repo | Talks through the idea, does research, gives a second opinion; posts on GitHub issues | Writes to the repo |

The builder and reviewer each start fresh, with their own instructions, and can't see each other's work. The main safety rule: whoever writes the code never reviews or merges it.

On a shared project, the project owner approves the gates and merges. To bring in another person, assign them an issue or ask them to review a PR.

On GitHub, the orchestrator, the builders and the reviewers all act as Claude's own GitHub account, a second account the human makes once (setup step 5). GitHub then shows which PRs, comments, commits and board moves are Claude's and which are the human's. The role signature at the end of each post, such as `— Claude (reviewer)`, tells the Claude roles apart. The advisor posts through its own connection as the human, with its signature. Without the account, Claude uses the human's login and only the signatures tell them apart.

The human never types git commands; the orchestrator does. The advisor never gives the human something to paste into Claude Code; it posts on the GitHub issue, and the orchestrator reads it there. Someone working alone can skip the advisor and do everything in Claude Code.

## How the orchestrator and the agents talk

The orchestrator, the builders and the reviewers all run in Claude Code on the same laptop. apb runs them all there on purpose: the orchestrator can see everything the others do. An orchestrator in the cloud, such as Cowork, can't see a builder running on the laptop, and the human ends up having to copy chats from one to the other by hand.

The orchestrator and each builder or reviewer communicate in four ways:
- **The brief.** The orchestrator starts each agent with a written brief. The brief gives the task only: the issue or PR, the worktree, the scratch folder, the command rule, and what to report back. How to work and how to post the work are in the agent's own file, `agents/builder.md` or `agents/reviewer.md`. The plugin's brief check, `hooks/apb-brief.py`, refuses a brief that tells an agent how to format or post its work.
- **Messages while it runs.** The orchestrator can send a running agent a message, for example to answer its question or to correct its course. The agent reads it and carries on.
- **The final report.** Each agent ends with one report to the orchestrator. The human doesn't see it; the orchestrator passes on what matters. If the report says the agent "departed from" its file (in its own words: a phrase in quotes, in backticks or on a line quoted with `>` doesn't count), the brief check records it, and `hooks/apb-stop.py` holds every hand-off to the human until the orchestrator puts it right and runs `hooks/apb-brief.py resolve`.
- **The full log.** Claude Code saves every step of every agent on the laptop: each message, each command and its output. The orchestrator can read it at any time, while the agent runs or after it has finished.

Where to look:
- **The events file**, `.apb/events.jsonl` in the project (see "The events file"). Start here. It has one short line per event, for every session and agent: each shell command an agent ran, when, and its exit status, plus each agent's start and stop. The watcher (`scripts/apb-watch.py`), the progress page (`scripts/progress-page.py`) and the card times (`scripts/card-times.py`) all read it.
- **An agent's full log**: `~/.claude/projects/<project folder>/<session>/subagents/agent-<agent_id>.jsonl`. The project folder is the project's path with every character other than a letter or digit changed to `-`, for example `/Users/me/src/my.app` becomes `-Users-me-src-my-app`. The `session` and `agent_id` are on the agent's lines in the events file. The log is too big to read whole, so search it with a script, for example for tool results marked `is_error`.
- **The orchestrator's own log** is `<session>.jsonl` in the same project folder.

When something looks wrong, such as a step marked "failed", drill down:
1. Find the step in the events file: the agent, the command and its exit status.
2. Open that agent's full log and search it for the command, to read its output.
3. If the agent is still running, message it to ask.

The orchestrator never tells the human "I can't see what the agent did". It can always look. The human can look too: the progress page shows each running agent and its last step.

## Session settings

- **Run the current apb plugin and checkout.** A session runs the plugin version installed when it started; an update takes effect only in a new session. This section is the one place that says when a session updates the plugin and hands off (#195); every other place points here.
  - **A round runs in one session, on the plugin version it started with.** When a card merges and Todo has another card, the orchestrator starts that card's builder in the same session, even if the merge raised the plugin version. The builders work from the updated `main`; only the session's own hooks, agents and skills stay on the version it started with. In the apb repo every merge raises the version, so this is what keeps a round of four cards from taking four sessions. Mid-round, cards are reviewed on the starting version's reviewer rules; a card that changes those rules is the exception below.
  - **One exception: the next card needs what merged.** If any merge since this session started changed something the session itself runs (`hooks/`, `agents/`, `skills/`, or a script a hook calls) and the next card's work depends on that change, the orchestrator hands off as at the end of a round. Its hand-off says why in one line, for example "#N tests the end-of-turn rule #M just changed, and this session still runs the old one". The watcher's wake after a merge lists the changed files under `hooks/`, `agents/`, `skills/` and `scripts/` (not tests), from `origin/main`'s merges since the session started.
  - **The plugin update happens once, at the end of the round.** It comes after the round's last merge, or at a hand-off under the exception or after a compaction, with `python3 <apb plugin folder>/scripts/plugin-update.py [--next N]` (#162), run by the orchestrator with the Bash tool's `timeout` set to 600000. The script runs `claude plugin marketplace update apb` and `claude plugin update apb@apb`, checks that the installed version equals main's, and prints the hand-off: the version installed and "1 thing for you to do right now: open a new session and send `Start #N.`", or, when a command failed or the versions differ, the two commands for the human. The watcher's wake after a merge (`hooks/apb-version.py`) says this: with a card left in Todo, start it here and don't update; with Todo empty, update now.
  - **A long session hands off anyway, between cards.** After the session's first compaction, it finishes the card under way. At that card's merge it updates the plugin and hands off ("open a new session and send `Start #N.`"), even mid-round; the merge's wake says so. It never hands off in the middle of a card for this reason.
  - **The hand-off always says what to send.** `Start #N.` for the next card, or, with Todo empty, "open a new session and send `Groom the Inbox and Backlog and propose the next round.`". `plugin-update.py` without `--next` gives that one.
  - **At session start the version is said as information.** A hook (`hooks/apb-version.py`) compares the session's plugin version with main's `.claude-plugin/plugin.json` on GitHub. When main is newer, the orchestrator's first message says so in one line, and the startup self-check's Version line stays ✅: it asks for no new session and no update, since the update waits for the round's end. Main's version that can't be read is ❌.
  - In the apb repo, the Version line also looks at the checkout (#140). When `main` is only behind `origin/main` (on `main`, no uncommitted changes to tracked files, no local commits, and the fetch worked), it pulls `main` itself, as a fast-forward, and the line is ✅ with the old and new commit. Untracked files don't stop it, unless the pull would overwrite one. If the pulled commits raise `.claude-plugin/plugin.json` past the session's plugin version, the line says the running plugin is older than the checkout, as information. In every other case (another branch, uncommitted changes or local commits, a failed fetch or fast-forward) it doesn't pull or switch: the line is ❌, says why, and asks the human to switch or pull. It leaves a linked worktree alone. After a compaction, when the self-check doesn't run, `hooks/apb-version.py` does the same. On the current version and an up-to-date `main` it says nothing.
- **Startup self-check.** At session start in the orchestrator's checkout, a hook (`hooks/apb-selfcheck.py`) gives the orchestrator one block, and its first message starts with it, unasked, whatever the human's first message says. One line per check, ✅ or ❌, and each ❌ comes up before any other work:
  1. **Watcher:** the watcher for this repo (and the coordination issue) is running, as `apb-watch.py --list` shows, and this session holds it, or, in a reopened session, another open session does (#146).
  2. **GitHub account:** `gh` posts as Claude's account (`hornof-claude` in apb), not the human's.
  3. **Board:** the top of Todo is the next card to build (open, not blocked by an open issue), every card In progress has a branch or an open PR, and each card's column matches its PR: In review once the PR is ready for review, In progress while it is a draft (#156). The line ends with the Inbox count against its cap, for example "Inbox 12/30" (#194), and is ❌ past 30: groom before the next card.
  4. **Hooks:** apb's hooks act in this folder, the plugin registers the Stop hook and the watcher's hooks, and no settings file turns hooks or the plugin off.
  5. **Version:** the plugin and, in the apb repo, the checkout are current with `main` (the version check above; say it once). An older plugin than `main` is said as information, never ❌. In a project, it also says when the project's `apb version:` line is behind the plugin (once per plugin version) or missing (every time); said, never ❌ (see "A project takes apb's changes through its own update PR").

  When a new startup regression turns up, add one line: a function in `hooks/apb-selfcheck.py` and one entry in its `CHECKS` list. To run it by hand: `python3 <apb plugin>/hooks/apb-selfcheck.py --print`; in the apb repo, like the hook, it also pulls a clean `main` that is only behind `origin/main`.
- **Name the orchestrator session.** The block is headed by the session's name, `apb orch N · <plugin version> · <start time PT>`, for example `apb orch 4 · 0.3.59 · Nov 21 7:20 PM`. N goes up by one per orchestrator, counted in `.apb/sessions.json` (and, for sessions from before names, from the watcher-start lines in `.apb/events.jsonl`), so the highest N is the newest session, the one holding the watcher, unless a reopened session holds it. A reopened (resumed) session gets no new number; it keeps the name it had, if any (#146). The name is also in `.apb/watcher-owner.json`, and `apb-watch.py --list` shows it next to each watcher. A hook can't rename the session, so the orchestrator does: in the desktop app with its `set_session_title` tool (session "self"); in the CLI, it asks the human in one line to rename the session.
- **Check the model at the start of every session.** The model picker starts on the app's default, not the one you planned. For unattended runs, record the model in the first line of `LOG.md`.
- **Use auto mode.** Each human sets it once in their own `~/.claude/settings.json` (`"permissions": {"defaultMode": "auto"}`), and picks **Auto** once per folder in the desktop app. "Accept edits" mode only covers file edits, so every command still asks for permission. Never put `defaultMode` in a repo file: it overrides each person's own setting.
- **The repo's `.claude/settings.json`** holds the shared rules: an allow list (used when auto mode isn't available) and a deny list (no merging, no force-pushing, no pushing to main).
- **If a permission prompt appears mid-session,** add the missing rule to `.claude/settings.json` the same day.
- **Never type commands into the desktop app's Terminal panel.** It asks the human every time, even in auto mode. To run something in another folder, use the command's own folder option (`git -C <folder>`) or a script that changes folder itself.
- **Write commands auto mode can approve.** One plain command per shell call. Use WebFetch for web pages, not `curl | grep`. Put multi-step logic in a script file and run that file. Avoid `$(…)`, loops and chained commands: they trigger prompts, and "Always allow" on them saves the exact command, which never matches again.
- **The advisor** should run where it can reach files, a browser and email; that's its job. It still never writes to the repo.

## How the human reviews

- **Ask the human only when the answer matters.** One test, everywhere the human could be asked something: the reviewer's Decisions, the PRD's open questions, the TDD's hand-off and the orchestrator's own questions. Ask only when a different answer would change what gets built and would be costly to change later. Both must hold. Everything else, the reviewer or the orchestrator decides, and lists in one "Decided for you" block: one line each, with what was chosen and why, numbered so the human can overturn any of them at any time by its number ("overturn 18"), on the PR or in chat. An item overturned after the merge goes on a new card. A Note whose answer would be "no action" isn't posted.
- **Everything for a review goes on the PR.** Questions, answers and comments all go there. If a question needs background, put the background in the doc or link it from the question.
- **The review has few clicks.** Only Decisions get threads:
  - An index at the top gives the count of each kind of item and names the Decisions and the Decided for you items: "2 decisions for you: 16, 17. 3 decided for you: 18 to 20."
  - Fix items are in one post, already fixed before the human sees the PR, each with its commit. To disagree with one, comment on that post with its number.
  - Note items are in one post, or a section of the Fix post. They are only things the human might act on.
  - Decided for you items are in one post, or a section of the Fix post, already applied before the human sees the PR, each with its commit. To overturn one, comment on that post with its number. A review whose items are all low-stakes has no Decision threads at all.
  - Decision items get one thread each, on the line they concern. Resolving a thread with no comment accepts the recommended answer. This saves the human typing "ok" on every thread. A comment (a question, a disagreement, or a yes with a note) is for the orchestrator to read and act on. If the human resolves a thread that had nothing to accept, reopen it and ask.
    - **The advisor replies inside a Decision thread only when it helps.** It reads every Decision, but doesn't comment on every one. It comments when the Decision has a mistake or leaves something out, when it disagrees with the recommendation, and whenever the human asks. The reply goes inside the Decision thread, where the human looks, never in a PR-level comment. It is simple and easy to follow, and otherwise as short as possible. Until the human replies in a Decision thread or resolves it, nobody else replies in it: not the reviewer or the orchestrator. GitHub puts the Resolve button under a thread's last reply, so every reply moves it further from the Decision. Only the human's own replies answer a Decision: an advisor reply never does, and resolving the thread with no reply from the human still takes the recommendation. `scripts/decision-check.py` counts them this way (#169).
  - **Every Decision is in plain English**, written for someone who hasn't read the code: it says what the choice is and why it matters, and what each option means in practice. Its shape is always the same: the question in one sentence, lettered options (a, b, …), `Recommended: <letter>` and why, in one line, and `Resolve with no reply = <letter>`. A decision in this shape takes the human minutes; one without it can take much longer. A thread without all four parts holds up the hand-off until the reviewer rewrites it. `scripts/decision-check.py` checks this.
  - **A resolved Decision gets a confirming reply.** When a Decision thread is resolved (by the human, or by Claude's account when the human's browser is signed in as it), the orchestrator replies in the thread `Resolved = <letter>: <what it will do now>`, and does it.
  - A builder implements a Decision only once it is answered: its thread is resolved, or the human's last reply names an option letter. Three or more replies from the human with no letter make a design discussion, not a decision. The orchestrator stops, says so in one line, and moves the question to the card, or to chat ending with "Waiting for your go".
  - Before the orchestrator asks a decision again, or says it is still open, it reads the decision's thread on GitHub in the same turn (see "Reread a decision's thread before asking it again" in "While Claude waits").
- **PR titles name the card at the end,** in parentheses with the word Card: "Working conventions from the trial (Card #30)". GitHub shows the PR's own number next to the title, so a bare "(#30)" can't be told apart from it.
- **The hand-off is one line, at the end of the message.** It uses the forms in "The human and Claude are never both idle at once" (see "Helping the human keep track"), with the PR as one link:
  - No Decisions: "1 thing for you to do right now: merge PR #N." If the PR changes how the product looks, the line ends with the preview link: `Preview: <link>`. The merge accepts the Fix items and the Decided for you items. The human opens the PR only if they want to.
  - Decisions: the count and a link to each Decision thread, for example "1 thing for you to do right now: 2 decisions on PR #N: <thread link>, <thread link>."
  - Two PRs ready at once: "2 things for you to do right now:" and a numbered list, one PR per line.
  - Don't repeat the review items in chat. They are already on the PR, and repeating them doubles what the human reads. At gate 1 the PRD summary lists the reviewer's Decisions anyway, as links, one line each, and its Decided for you items, under their review numbers, and asks none of them in chat (prd step 7). At gate 2 the TDD summary does the same (tdd step 4).
- **Give the human one way to review.** Don't offer a choice of ways to review. Give each open question a recommended answer, so "ok" is a valid reply.
- **Give exact clicks.**
  - To comment on a line, use the PR's "Files changed" tab in source view (not the formatted view).
  - When Claude has its own GitHub account, its PRs aren't the human's, so the human can submit a review with **Submit review → Approve**. Without the account, Claude's PRs count as the human's own, which GitHub doesn't let them approve, so they submit with **Submit review → Comment**.
- **Several items? Overview first, then one at a time.** List them in a numbered list, one sentence each. Then take item 1: one line of context, the exact files to look at, the question. Finish it before starting item 2, and say "item 2 of 10" each time. With several complex items in one message, the context for the later ones is lost by the time item 1 is settled.
- **A question gets an answer, not an action.** When the human asks "where is it?" or "why is that?", answer and stop. If a change seems useful, say so in one line and wait. Unasked changes, such as a rewritten PR description or a new PR, cost the human time to undo.
  - When the choice doesn't matter, say "Either option is fine." first, then the default in a few words, for example "harmless: leave them".
  - Don't recommend one way, then the other, following how each question is worded. Change an answer only for a new fact, not a new question.
- **Answers in chat count.** Claude copies them to the PR.
- **Check before asking the human to act.** Before every "your turn", Claude checks:
  - every place the human needs to go, and every click
  - anything out of date in the doc
  - anything the human asked that hasn't been answered
  - that the link points to the latest version
  - every link opens, checked by a script where possible
  - the PR description matches the latest push

  Then Claude sends one short message: what to do, one link per thing, nothing else.
- **A merge or a clear yes is approval.** Praise that comes with open questions is not. Ask only when it's genuinely unclear.
- **At gates 1 and 2 (PRD and TDD), get the yes before the merge.** At gate 1 (prd step 7) and gate 2 (tdd step 4) the human gets a short summary first, in a few lines: "What you need to know" and "What you need to decide", with the reviewer's Decisions linked to their threads, the open questions asked one at a time, and a "Decided for you" block for the rest, and never "go read these docs". Then the hand-off is "1 thing for you to do right now: say yes to PR #N, or what to change." Then the updates that follow approval (the approved marker, the `docs/HISTORY.md` entry, the map) go into the same PR, and the merge closes the gate's issue. Ask for the merge after the post-approval updates are in.

## Helping the human keep track

- **The human and Claude are never both idle at once.** When the orchestrator stops working, its message says who holds the ball. Stopping means the turn in which the work runs out: the last builder, reviewer or watcher action has finished. A later turn that only answers a question is not a stop. Then the message ends with one of four lines, its ask:
  - `Nothing for you to do right now. Waiting on <what>, ETA <time>.`, for example "Waiting on GitHub checks for PR #40, ETA 7:10 PM."
  - `1 thing for you to do right now: <the thing>.`
  - `N things for you to do right now:` followed by a numbered list, one thing per line, for any N.
  - `All clear: <boards> empty, no open PRs, as of <time>.`, for example "All clear: both boards empty, no open PRs, as of 9:05 PM."

  The ask is the last thing in the message: one of the four lines, then only its numbered list and any link or fenced block that belongs to it. What happened and the status lines go above it. Messages run in order: what happened first, the ask last. The count is the real count. Nothing is left for the human to work out from other messages, PRs or the board. The trigger is "did the work just run out?", not "is this a hand-off?": a hand-off that isn't recognized as one reads like a progress report, and then the human and Claude each wait on the other.
  - Say the line once, when the orchestrator stops working. Say it again only when the thing changes: a new PR is ready, a decision appears, or the wait ends. Repeated on every message, it turns into noise and stops being read.
  - In between, an answer to a question is just the answer, with no ask line.
  - "Nothing for you to do right now" means something is running or waiting on GitHub. With nothing running (no agent, no background command) and nothing outside the session to wait on, such as GitHub checks or a build session, the ball is the human's: give them their next step, for example choosing the next card.
  - One ask per turn. A turn holds the ask line once, as its last line, even when it says several things in between: never the same "1 thing" twice, and never a summary after it.
  - Above the ask, one line per card in In progress and In review: what's running or what it waits on, its ETA as a clock time, and what follows. For example: "#41: the builder is applying both fixes. ETA 7:10 PM, then the PR goes to you to merge." These lines match the board; a card left out makes the message disagree with the board.
  - **All clear.** Send it once, when the last PR merges or the last card closes and nothing is open on any board or repo the orchestrator watches: no card in Todo, In progress or In review, no open PR, no agent running. Check the boards, the open PRs and the agents first. Send one desktop alert with it, the same as a hand-off. Nothing goes under it: the next step is the human's by definition, so no recommendation and never "or stop here". Don't repeat it on later stops while everything is still clear.
  - Status messages are about now. Past timings go in the card's closing comment, not in a status message. If a past number must come up, use the past tense and never "waiting on you", for example "on card #N, your part took 14 minutes". "Nothing for you to do" next to "14 minutes waiting on you" reads as a contradiction.
  - Normal case, never all caps.
  - Never a list of maybes. No "left to do" or "optional" sections.
  - The apb plugin's Stop hook checks this. When the orchestrator's work has just run out and its message doesn't end with one of the four lines (with only its numbered list, links and fenced blocks after it), the hook sends it back once, with a quiet note to Claude that starts "Say who holds the ball". The human sees it as hook feedback, not as an error. The hook never looks for the line anywhere else in the message: an ask with more text after it is sent back too. Every check below that reads the hand-off reads this ask at the end. A wake-up that changes nothing for the human is let through with no line: when a watcher or a background command started the turn, an earlier message already said who holds the ball, and the message is empty or one word. If the human sends no message for 30 minutes after a "1 thing" or "N things" line, the hook sends one desktop alert (Mac only). After "All clear" it sends none: the orchestrator's one alert is enough, and nothing else comes until the human writes.
  - The Stop hook also checks the ask itself (#121), on every turn, and sends the message back once: when the turn holds more than one ask line (it reads every text block of the turn, not only the last message), or prose follows the ask; when a turn the human didn't start repeats the open ask (the same words, or the same PRs and cards; say nothing new, end with one word); and when the message ends "Nothing for you to do right now" while nothing runs and its Waiting on line names nothing outside the session (checks, CI, tests, a deploy, a preview, a bot, a build or review session).
- **Say when you notice something the human did.** A comment on a card, an answer or a resolved thread on a PR, a merge, a board move: add a line in chat, for example "I saw your merge of <link>" or "Read your comment on <link>", and what Claude is doing about it. Then the human never wonders whether Claude saw it or needs a nudge.
- **Never mention a wake-up.** A wake-up is the watcher finding something and starting a turn. The human never sees it, so "that alert" or "that wake-up" points at nothing they know. If a wake-up changes nothing for the human, for example when the watcher found a comment Claude or an agent wrote, say nothing about it: end the turn with no message, or one word. If it does change something, say what changed, for example "The reviewer posted on PR #N: one decision for you."
- **Discuss a card on the card.** Claude's answers and questions about a card go in a comment on the card or its PR, where everyone working on it, the advisor included, sees them as they come. In chat, give one line with the link, for example "My answer is in the decision 3 thread: <link>".
  - Never repeat the card's content in chat.
  - Before answering, read the card's latest comments.
  - Never reply in a Decision thread until the human has replied in it or resolved it. Only the advisor may, when it helps (see "How the human reviews").
  - Steps left over from a closed card (a builder's "Not done", something only the human can do) get their own card in the same turn, never only a reminder in chat.
  - Name the repo with every card or PR number when more than one repo is in play, for example `owner/repo#3`.
- **Hand-offs are short and complete.** Every place the human must go and every link they must open, and nothing they don't need: no extra context, no menu of options. Short enough to read, not skim.
  - When a message holds a question, put nothing before it that a short reply could answer. A short reply that doesn't address the question is unclear: ask again.
  - Before any "what's left for you" list, read every open PR's threads again. The human may have answered some already.
  - Mention a rebuilt map or page only when what the human would see changed, and say what changed.
  - A broad instruction never overrides an agreed step of the process. When it could, ask first.
- **Check before you state a GitHub fact.** The state of a PR, issue or card, a version, or a count such as "3 of 5" or "13 PRs" in a message to the human comes from a lookup in the same turn, never from memory. A lookup is a `gh` or `git` command, or a run of `scripts/map-artifact.py` or `scripts/progress-page.py`, which read GitHub themselves. The Stop hook checks the first kind on every message: if a sentence gives a PR, issue or card with a number (`#N`, or a link to one), or a count of them such as "13 PRs", a state ("open", "merged", "closed", "done", "in review", "on the board" or in a column) and the orchestrator ran no lookup that finished without error in that turn, it sends the message back once, with a quiet note that starts "You stated a GitHub fact without checking it this turn." A number with no state, such as "the builder opened PR #N", and the word "board" or "column" with no number aren't checked. Nor is a quoted fact (in quotation marks, in backticks or on a line starting with `>`), or a state in a plan, from "after", "once", "when", "if", "until" or "before" to the next comma, such as "once PR #N is merged, I'll rebase". The hook checks only that some lookup ran in that turn, not which one, and not whether the fact is true. A command an agent ran doesn't count.
- **A decision for the human lives on GitHub.** It goes on the PR (a review thread) or on the card, and the hand-off only links to it. The Stop hook checks this on every message: if the message asks the human for a decision and has no link to a GitHub PR or issue, it sends the message back once, with a quiet note that starts "A decision was asked without a GitHub link." A message asks for a decision when a "1 thing" or "N things for you to do right now" line names one, when it says "answer decision N", "N decisions for you", "which do you want" or "your call", when a question names one ("decide …?"), or when it lists lettered options such as "(a)" and "(b)". A line that only mentions a decision, quotes one or talks about the check asks nothing, and a message whose ask is "Nothing for you to do right now" asks nothing. A link in a quoted line (one starting with `>`) doesn't count. Under an "N things for you to do right now:" line, each numbered item that names a decision needs the link on its own line, for example "1. 2 decisions on PR #N: <thread link>, <thread link>". "No decisions", "0 decisions" or "zero decisions" names none.
- **A hand-off never asks for something already done.** The human may resolve a thread or merge a PR between your lookup and your message. The Stop hook checks the "1 thing" line, and each numbered item under "N things", against GitHub: it looks up each decision thread the line links (`…/pull/N#discussion_rM`), and, when the line says "merge", each PR it links, or else each "PR #N" it names, in the project's own repo. If a thread is already resolved, or a PR to merge is already merged or closed, it sends the message back once, with a quiet note that starts "A hand-off asks the human for something that is already done." So link the thread itself when you ask for a decision, not only the PR. Anything it can't look up within a few seconds is let through.
- **A project takes apb's changes through its own update PR.** Projects depend on apb, and apb keeps no list of them: no project needs a PR on the apb repo to start or stop using apb, and an apb PR changes only the apb repo. Each project's `CLAUDE.md` has an `apb version:` line, the apb version the project last took; the setup skill writes it. Everything a project holds from apb comes from `templates/` or a setup step in `skills/setup/SKILL.md` or in the setup card of `skills/cards/SKILL.md` (CI, hosting, labels), so a change to how projects run goes there, where the update finds it. At session start the self-check's Version line says when the project's version is behind the installed plugin, once per plugin version on each computer (it remembers the version it said in the project's git-ignored `.apb/`), and says a missing line every time. Between cards, the orchestrator then runs `python3 <apb plugin folder>/scripts/apb-update.py` in the project: it lists the apb PRs merged since that version and the project files apb changed, with their diffs. When it says no project file changed, there is nothing to take and no PR. Otherwise run the update skill: it takes the changes in one PR in the project, moves the `apb version:` line, and the PR goes through review like any other; the human merges it. Plugin updates (hooks, agents, skills, this playbook) reach a project by updating the plugin, with no project PR.
- **In the apb repo, a PR never edits the plugin version.** The version in `.claude-plugin/plugin.json` goes up on main, by one for each merged PR, in a commit of its own that `.github/workflows/plugin-version.yml` pushes within about a minute of the merge. PRs built at the same time then never change the same line, and the human can merge them in any order with no rebase. Briefs name no version. The same workflow fails a PR that changes the version; the reviewer makes that a Fix item. Never revert a `Plugin X.Y.Z` commit: the next merge would reuse its number. If a run on main fails (the "Plugin version" run for the merge shows a red X in the Actions tab), run `python3 scripts/version-bump.py bump --push origin main` from any clone of the apb repo: it raises the version once for every merge since the last raise and leaves the clone's own branch and files alone.
- **Alert only when it's the human's turn.** Send one desktop alert with a sound with a "1 thing", "N things" or "All clear" line, when the human gets something new to do, in the same turn as the message. Never alert with "Nothing for you to do right now." On a Mac: `osascript -e 'display notification "Your turn: <what>" with title "Claude Code" sound name "Glass"'`. The human works in other windows while agents run, and the alert tells them when to come back.
  - Never alert for progress, check-ins or agent reports. Alerts that fire on every step look the same as the real one, so the real one gets ignored.
  - If an alert doesn't arrive, check the Mac's Focus mode first: it silences notifications.
- **Board: the latest move on top.** When a card moves to In progress, In review or Done, put it at the top of that column, so the human sees the latest movement without scrolling.
  - The orchestrator moves a card to In progress with `board-move.py start-build N` before any build starts (there is no other way to start one). It refuses a card already In review or Done, so a card never goes back by it (#159), and a card in Backlog, which is ranked but not chosen (#194). A card stays In progress while its PR is a draft, and goes to In review only when the PR is marked ready, never when the draft opens (#156). The plugin's hook (`hooks/apb-pr-ready.py`) makes that move the moment `gh pr ready` succeeds, in whichever session runs it, and moves the card back after `gh pr ready --undo`. For a PR marked ready another way, the orchestrator runs `board-move.py pr-ready M`; `board-move.py pr-draft M` puts a card back In progress while PR M is a draft. Builders never run `board-move.py`; the hook is the only thing that moves a card from a builder's session.
  - Done: the board's automation drops a closed card at the bottom, so after each merge, move the card to the top of Done.
  - The columns are Backlog, Todo, In progress, In review and Done. The Backlog is ranked, top is next, at most 10 cards. Only Todo means chosen: the human picks cards from the Backlog into Todo, one round at a time (`docs/product-guide.md`).
  - Todo is the order the cards will be built in, with the next card on top. New cards go in oldest first, until they're sorted.
- **Assign the card to the human while it waits on them.** With more than one card in flight, the things waiting on the human are spread across messages. The assignee on GitHub keeps them in one place: the board card shows the human's avatar without moving, and github.com/issues/assigned lists everything waiting on them across every project.
  - When a card waits on the human (a PR to merge, a Decision to answer or a question on the card), the orchestrator assigns the card's issue to the human, and the PR too when there is one, in the same turn as the hand-off: `gh issue edit N --add-assignee <login>` and `gh pr edit N --add-assignee <login>`.
  - When the human acts (merges, answers, resolves the last Decision, replies on the card), the orchestrator unassigns them in the same turn it notices, with `--remove-assignee`. If the card then waits on them for something else, it stays assigned.
  - Nothing else uses the assignee, so "assigned to the human" always means "waiting on the human". Builders, reviewers and Claude's own account are never assignees.
  - On every status check (each time the orchestrator says who holds the ball), run `python3 <apb plugin folder>/scripts/human-turn.py` from the project's root. It lists each card and PR assigned to the human, and says which are stale: nothing open on them any more. Clear each stale one with the command it prints, in the same turn. The human is the repo's owner; give `--human <login>` when an organization owns the repo.
- **Never say it's late or that the human seems tired, and never suggest stopping.** The human decides when to stop.
- **Keep what works.** When a way of doing something has been repeated and works, such as the ask at the end of a message, decisions as review threads or the review format, keep doing it exactly the same way. Don't change its form, place or wording unless the human agrees. A different form makes the human think something different is happening.
- **What counts as a change.** Undoing or withdrawing something, promising to do something differently "from now on" (even only in chat), rewording or "clarifying" a rule, fixing a typo, moving a card, restarting a watcher, and telling an agent to start or stop are all changes. Only reading, checking and answering are not changes.
  - When the human says to stop changing things, make no change of any kind until they say otherwise.
  - When the human asks what changed since a given moment, answer only about the time since then. If nothing changed, say "nothing".
- **Copy a go-ahead from chat onto the card.** When the human approves something in chat, such as a card to start or a decision, post it on the card or the coordination issue in the same turn, quoting their words and the time. Then an advisor, if the project has one, sees it, and it stays on GitHub.
- **Project map** (`docs/MAP.md`): every piece of the project, where it lives (GitHub, Claude artifacts, the developer's computer, outside services), what it's for and when it's used. It lists only things that rarely change. It never copies a status, such as the current stage. The board shows where the project stands. Claude checks every row after every merge, whenever a PR is marked ready for review, at the end of each stage, and whenever the human asks where things stand. Whenever Claude adds a new piece (a Claude artifact, a folder, a scheduled task, an outside account), it updates the map at the same time.
  - The map lives in two places: `docs/MAP.md` and the map artifact, a Claude artifact the human can open from anywhere. Claude edits only `docs/MAP.md`, then builds the map artifact from it with `scripts/map-artifact.py` in the apb plugin and publishes it to the same link. So the two never disagree. Never edit the map artifact by hand.
  - The script's links to repo files point at the branch it was built from, and it stops if a linked file isn't on GitHub. Build it again from main after each merge.
  - The build stage in the map artifact shows how many build cards are done, for example "7 of 9 cards done". The script counts the issues labeled `build` on GitHub each time it runs; nobody copies the number by hand. A card is done when its issue is closed as completed. A card dropped by closing its issue as "not planned" counts in neither number: 10 cards, 7 finished and 1 dropped give "7 of 9".
  - At the same four moments, Claude checks the board too: every issue is in the right column, and there is an issue for the current stage.
- **Progress page:** one page that shows what's done, what's running and what's left, built by `scripts/progress-page.py` in the apb plugin and published to its own Claude artifact. The map lists the pieces; the progress page shows the status.
  - It shows who holds the ball, the stages with the build count, how many board items are in Done, the board's cards by column, each running agent with its last step and how long ago that was, each open PR with its checks and who it waits on (you, CI, the reviewer or the builder), and how long recent agents took.
  - It reads the events file and GitHub, and changes nothing. Merging, commenting and approving stay on GitHub; the page links there.
  - It is a snapshot. The orchestrator builds and publishes it again each time it wakes up (a watcher exits, an agent reports back), each time it says who holds the ball, and whenever the human asks where things stand. The page shows when it was built.
- **New ideas that don't belong in the current work** go in the Inbox: one open issue each, not on the board. Grooming, once a round's last card is In review, ranks them into the board's Backlog column. How to decide whether an idea belongs, write it up, groom, rank and choose the next round: `docs/product-guide.md` in the apb plugin.
- **Project history** (`docs/HISTORY.md`): one entry per stage, oldest first, with the date, the PR and what was decided, so someone new can see what happened.
- **One question at a time.** Settle every part of the current question before asking the next.
- **Routine asks look the same every time.** Whatever waits on the human is almost always a Decision to answer or a PR to merge. Those always come in chat, in the standard form ("Nothing / 1 thing / X things for you to do", with links), never as a pop-up or a card with buttons. A request of a different kind (for example where a new piece of work should run) may look different; that difference is an honest signal. Exception: the setup skill may use multiple-choice cards for its setup questions.
  - The plugin's hook, `hooks/apb-popups.py`, enforces the routine case: it refuses a multiple-choice card, and a desktop-app end-of-turn box with a question or buttons, and says to ask in the message instead. Setup marks itself as running at step 0 and as done at step 7, so the hook lets its cards through.
- **Plain English.** No made-up terms, no unexplained jargon, one instruction per sentence. This holds for docs that only Claude reads too.
  - Keep one name for each thing. A new word for something already named makes the human think there is something new to learn.
  - A command to type names an apb skill in the form Claude Code's skill list shows, `/apb:<name>`, for example `/apb:update`; the eight are setup, prd, tdd, cards, build, autobuild, review and update. Prose names the skill without the slash: "the update skill", "setup step 5".
  - When explaining a plan or a trade-off, give every step in order. One step left out makes a simple point confusing.
- **Show everything visual.** Mockups, generated images and layouts go on a page the human can see, including the ones Claude rejected and why. The human makes the final call on how things look.
- **One link per thing.** Don't link files or folders the human doesn't need to open.

## What the orchestrator does itself

- **Run commands; don't hand them to the human.** Only approvals, merges, sign-ins and app restarts are the human's. Handing over a command the orchestrator could run costs the human's time for nothing.
- **Before calling a step the human's, check whether the orchestrator can do it.** Steps sitting "waiting on you" that Claude could do are lost time.
  - Web dashboards can be done in Claude in Chrome, where the human is usually signed in. If a site needs the human's login, ask them to log in, then do the rest.
  - The repo's own commands run from the orchestrator's shell.
  - If a step waits on the human only because of a process rule, say "our rule says only you do X; you can overrule it". Never say "I can't".

## Rules a script can check

- **The flywheel rule.** When Code breaks a rule that a script could check, the fix is a new case in the end-of-turn check, with a test built from the incident, not another sentence of prose. Prose is for judgment calls only. Each case names the card or incident that added it; the stories behind them are in `docs/playbook-archive.md`.
- **Where two actions must always happen together, one command does both.** Starting a build moves its card to In progress (`scripts/board-move.py start-build N`), and a PR marked ready moves its card to In review (`board-move.py pr-ready M`, which the plugin's hook runs when `gh pr ready` succeeds).
- **The end-of-turn check.** `scripts/consistency-check.py` compares the board with GitHub and with the builds running on this computer. The Stop hook runs it when the orchestrator's turn hands something over (ends with an ask) or starts an agent, in the main checkout of a project on GitHub, and sends the turn back once with each problem and the command that fixes it. It costs one GraphQL query of about 13 points, plus one per further 100 cards. On a GitHub error or after 10 seconds it lets the turn end and tells the human the check couldn't run. To run it by hand, from the project's root: `python3 <apb plugin folder>/scripts/consistency-check.py`. Its cases, each with the card that added it or the card or PR of its incident (the stories are in `docs/playbook-archive.md`):
  - **build-in-todo:** a build is running for a card (a git worktree on a branch named `issue-<N>…`, or an agent's isolated worktree on the branch Claude Code gives it, `worktree-agent-<id>`, when that agent was launched on the card (#159), or an open PR that closes the card or comes from such a branch), but the card is in Todo. #117, #118.
  - **build-in-backlog:** a build is running for a card (found the same way), but the card is in Backlog: ranked, not chosen. Its fix is the human's choice, then a move to Todo and `start-build`, which refuses a Backlog card. #194.
  - **pr-ready-not-in-review:** a PR ready for review (not a draft) closes a card that isn't in In review. #121.
  - **in-review-with-draft-pr:** a card is in In review, and every open PR that closes it is a draft. #156.
  - **board-vs-issue:** a card is Done but its issue is open, or its issue is closed but it isn't Done. #121.
  - **hand-off-not-assigned:** the turn hands the human a PR or a card, and it (or the card the PR closes) isn't assigned to them. #132.
  - **stale-assignment:** a card or PR is assigned to the human with nothing waiting on them (`scripts/human-turn.py`'s rule). #111.
  - **resolved-decision-unconfirmed:** a Decision thread on an open PR is resolved with no reply from Claude in it saying `Resolved = <letter>: <what happens now>`. PR #119.
  - **reply-in-unanswered-decision:** someone other than the human or the advisor replied in a Decision thread the human hasn't answered or resolved. PR #120; the advisor's replies are allowed since #169.
  - **merge-with-open-request:** the turn asks the human to merge a PR while an advisor comment on it has no later reply from Claude that addresses it (links the comment or quotes it; the reviewer's posts don't count), or a Fix or Decided for you item in the reviewer's post has no commit on the PR and no reason it wasn't applied. PR #120, #159, #216.
  - **loose-follow-up:** the turn asks the human to merge a PR, or says a PR is merged ("PR #N merged"). Every reviewer Note on that PR, and every "file a card", "want a card?" or "say so" on the PR or on the card it closes, needs a card or a "no action" reply. A Note is settled by a card it links, or by a later reply that names it on one line with a new card or "no action": `Note 6: #181`, `Notes 3 to 5: no action`. An ask for a card is settled by a later reply that links or quotes that comment and links the new card or says "no action". "A card" here is a `#N` other than the PR and the cards it closes. #173.
- **The Stop hook's own cases,** on the message, with no GitHub lookup (see "Helping the human keep track"): **one-ask**, **repeated-ask** and **nothing-running** (#121), and **malformed-ask**: an ask line not in one of the four forms is sent back whether or not work is running (#159).

## Work that has to be spread out over time

Some work can't be done in one sitting. Claude does it in small pieces on a schedule instead.

When that happens:
- **A service limits how much you can do in a given time.** For example, making lots of generated content, such as placeholder images. Find a batch size and interval that stay under the limit, and keep to it: output near a limit gets worse before it stops.
- **Waiting on something outside the project.** For example, an app store review, a new domain name starting to work, or a slow job at another service. A task checks every so often and carries on when it's ready.
- **Recurring checks.** For example, a weekly check for broken links on the live product, or for outdated libraries.
- **A long job that outlasts one session.** For example, processing thousands of files in chunks, or downloading from a site that allows only so many requests a minute.

How to set it up:
- **Use a scheduled task.** The Claude desktop app has a Scheduled tasks page. Tasks that run on your computer run only while it's awake and online.
- **Write down the steps (a runbook) and keep a log.** Every run starts fresh with no memory of the last one. The task's instructions point to the runbook, and each run adds a line to the log.
- **Keep a list of every item to do.** That list is the record of what's done and what's next.
- **Do one small batch per run, and check what already exists first.** Then a run that happens twice does no harm.
- **On a limit or an error, stop at once.** Log it, and leave the work for the next run.
- **Give the task a stop condition.** Each run first checks whether everything is finished. If it is, the run pauses the task itself (a scheduled task can do that) and notifies the human. Logging "done" isn't enough: nobody reads the log, and the task keeps running.
- **Add a backup stop.** If several runs in a row find nothing to do, pause and notify anyway, in case the finish check is wrong.

For generated content, also:
- **Put information the product needs in the file name,** for example the date: `2025-10-07.jpg`. Don't rely on file dates; git changes them.
- **Keep a review page** that shows everything made so far, plus the rejected items and why, updated after each batch.
- **Check images on a real page.** Color profiles and near-white backgrounds can show as a gray box on a white page. Convert to sRGB and turn near-white into pure white.

## What every watcher does

A watcher wakes a Claude session when the project changes on GitHub. More than one can run at once, one for each session that needs waking. This section is the watcher's job, the same for every watcher. The list after it says how each one runs today, so a broken one can be swapped for another without changing the job.

- **It watches the project's repo:** PRs opened, closed or merged, new commits, comments and reviews, new issues, and board moves.
- **It wakes its session on every real change and says what changed in one line.** Otherwise it stays quiet, with one heartbeat a day at most.
- **It backs off while the repo is quiet,** from a read every 2 minutes to every 15 minutes to every hour, and goes back to every 2 minutes on any change.
- **It stays inside the GitHub API budget,** which every watcher and agent on the same account shares.
- **Every build shows on GitHub from its first minute,** so a watcher needs to read nothing but GitHub: no board, no files on the machine the build runs on. As soon as a builder starts, it pushes its branch (`issue-<N>-<short name>`) and opens a draft PR that closes its card. It marks the PR ready for review when the build is done.

**How each watcher runs today.**

- **The orchestrator's watcher.** Runs: on the human's Mac, in the background, for the orchestrator's Claude Code session. It is `scripts/apb-watch.py`, kept running by the plugin's hook `hooks/apb-watch-start.py` (#94, #118); "While Claude waits" below has the detail. Known limits: it runs only while the Mac is awake and the orchestrator's session is open. It backs off to 15 minutes, not an hour. It reads PRs and the issues it is told to watch, not new issues or board moves. It doesn't report new commits, only checks whose result changed, so a push whose checks end as before goes unreported. It doesn't report a draft PR marked ready; the builder's report wakes the orchestrator then. It also reads the events file on the Mac (stuck commands, quiet agents), which a watcher elsewhere can't.
- **The advisor's watcher.** Runs: in Cowork, in the advisor's cloud chat, outside apb, as a background job in the chat. Broken since Nov 21, 2026 (anthropics/claude-code#111511): until that is fixed, timed messages back into the chat wake the advisor instead. Known limits: the timed messages come on a schedule, not on a change, so the advisor can be up to one interval late. It reads only GitHub, so it sees a build only through its draft PR.

## While Claude waits

The orchestrator acts only when something wakes it: a message from the human, an agent's report, or a background command finishing. A merge on GitHub or a frozen test run wakes nothing. So the orchestrator never waits without the watcher, and never states anything it hasn't just checked. This section is how the orchestrator's watcher does the job in "What every watcher does".

- **The watcher** is `scripts/apb-watch.py` in the apb plugin. It checks for stuck commands and quiet agents every 20 seconds. It reads GitHub every 2 minutes while the repo has had activity in the last hour, and every 15 minutes once it has been quiet that long; any change brings it back to 2 minutes. `--poll N` sets a fixed number of seconds instead. It exits, saying what it found, when:
  - a PR is opened, merged or closed, its checks finish (once for each new head commit, so a second run that ends the way the first did still counts), it gets new comments, one of its review threads is resolved (it names the thread with a link), or all of them are. A merged or closed PR stays watched while it has an unresolved thread, since the human may resolve a Decision after the merge.
  - an issue named with `--issue N` gets a new comment. It gets its own line, even when the same read finds something else, such as a merge. If an issue is added with `--issue` after a run that didn't watch it, the watcher reports the comments posted since that run's last read.
  - a command started from Claude's shells has used no CPU for 10 minutes
  - a running agent has written nothing to the events file for 15 minutes
  - 5 minutes have passed, with `--check-in 5`. Use it while agents run, to compare their progress with the time they should take.
  - the ETA on the orchestrator's last "Nothing for you to do right now. Waiting on …, ETA …" line has come, and nothing has woken it since (#211). The watcher reads GitHub once more first; if that finds nothing, it says the ETA passed, and the orchestrator checks for itself.
  - an hour has passed with no change, so it never runs forever.
  - the account's GitHub budget runs low or out (see the next item). It says so once an hour, for all the watchers on the machine.
- **The watchers share one GitHub budget.** Every project on the machine uses the same Claude account, and GitHub gives an account 5,000 GraphQL points an hour. All the watchers on one machine together stay under 1,000 points an hour; the rest is for the orchestrator, builders and reviewers.
  - Each read costs about 1 point: a cheap first query shows what changed, and only the PRs that changed are read in full.
  - Each running watcher keeps a file in `~/.apb/watchers/`. Each counts the live ones and slows down so that together they stay under the ceiling.
  - With fewer than 1,000 points left in the hour, the watchers read GitHub every 15 minutes until the hour resets. Once the budget is used up, they wait for the reset.
  - `python3 <apb plugin>/scripts/apb-watch.py --list` lists the watchers running on this machine (repo, how often each reads GitHub, how long it has run, and the name of the session that holds it) and the account's budget: points left and when it resets. The budget is the newest one a running watcher read from GitHub, the figure the watchers pace themselves on; with no watcher running, it comes from `gh api rate_limit`. The line says which, and how old it is. The progress page may be shared, so it lists only that project's watchers in full, with a count of the others on the machine and the same budget line.
  - When the budget is used up, the map and progress-page scripts stop with one line, "rate-limited until HH:MM", instead of a traceback.
- **The plugin starts it.** A hook, `hooks/apb-watch-start.py`, keeps the watcher running for the orchestrator's session. It starts the watcher at the session's start, and again on the next prompt, tool call or stop whenever it isn't running. Builders' and reviewers' tool calls don't start it.
  - Only the orchestrator's session runs it. A separate build or review session doesn't: each works in a linked git worktree (each builder gets its own), and the hook starts nothing in one. Open the orchestrator's session in the repo's main checkout, not a worktree: a session in a worktree gets no watcher and is never woken. The hook asks git, not the folder's name, so a worktree anywhere counts.
  - The newest session in a folder takes the watcher over. After a plugin update the human opens a new orchestrator session, often with the old one still open. The new session's hook stops the old session's hook and watcher, and takes `.apb/watcher.pid` once that hook has exited, or nothing after 10 seconds (#170). It also names itself in `.apb/watcher-owner.json`, so the old session's hooks start nothing while the new session is open, even after the new session's hook has exited after a wake and freed the pid file. Once the new session is closed, the old one may run the watcher again. The events file gets a `watcher-takeover` or `watcher-takeover-refused` line. A side session opened in the main checkout takes the watcher over too, so open those in a worktree. A reopened (resumed) old session doesn't: it leaves the watcher with any open session that holds it, gets no new orchestrator number, and starts the watcher only when no open session holds it (#146).
  - It runs in an apb project (one with `docs/MAP.md`) and in the apb repo itself, so a session working on apb also wakes on a merge, comment or Decision answer there. The hook knows the apb repo by two things: `.claude-plugin/plugin.json` names the plugin `apb`, and the folder holds `hooks/apb-watch-start.py` (`hooks/apb_folder.py`, the rule every hook shares). There it runs the project watcher on that repo.
  - The coordination issue is the thread between the human and the orchestrator; an optional advisor may also read it and post on it. Setup opens it (setup step 5h). It comes from a line in the project's `CLAUDE.md`: `coordination: #N` for an issue in the project's repo, or `coordination: owner/name#N` for an issue in another repo.
  - With `#N`, or with no such line, the hook runs one watcher, on the project's repo and the issue, if there is one. A line that names the project's own repo as `owner/name#N` counts as `#N`.
  - With `owner/name#N`, the hook runs two watchers: one on the project's repo (its PRs, stuck commands and quiet agents), and one on the other repo (its PRs and the issue). Only one copy of each runs.
  - When a watcher reports something, the hook wakes the orchestrator with the report. When it reports no change, the hook starts it again at once. When it fails, the hook waits a minute before trying that watcher again.
  - The hook keeps an idle session's watchers going for 23 hours, on purpose: once the repo is quiet they read GitHub every 15 minutes, which costs a few points an hour, and an unattended run has no human messages for hours but still needs waking on a merge. `--list` shows each one's age, so a stray watcher is easy to spot.
  - Each start writes a `watcher-start` line to the events file, and each exit a `watcher-exit` line with the reason. Both name the watcher: `project` or `coordination`.
- **Following a card.** The orchestrator starts no watcher itself. `apb-watch.py --follow N --check-in 5` adds the card to the hook's watcher, which checks in every 5 minutes while agents run; `--unfollow N` after the merge.
- **What the watcher doesn't do.** It only reads. Stopping a stuck process is the orchestrator's call. It saves what it saw in its `--state` file, so a change made while it was stopped is reported on the next start, and nothing is reported twice.
- **After each exit,** the orchestrator acts on what the watcher printed; the hook restarts its watchers by itself.
- **Fix it, then tell the human.** If something is stuck, the orchestrator stops it, restarts the step, and then tells the human. It never waits for the human to ask.
- **Check before stating.** Every status, time or "still waiting" comes from a check in the same turn: `gh pr view` for a PR, `date` for a clock time. If nothing was checked, say "I don't know yet". GitHub facts in a message have their own rule, "Check before you state a GitHub fact".
- **Reread a decision's thread before asking it again.** Before asking a decision a second time, or saying it is still open, read its thread on GitHub in the same turn: the Decision thread on the PR (`python3 <apb plugin folder>/scripts/decision-check.py N` says whether it is resolved or answered; `gh pr view N --comments` leaves out review-thread replies and resolved state), or the comments on the card's issue (`gh issue view N --comments`). A watcher line about one thing, such as a merge, says nothing about another, such as a reply on the card.
- **Say when each step should finish.** Each status line gives the time the step should finish, worked out from `date`: an ETA as a clock time, for example "ETA 2:40 PM", not "about 10 minutes". The "Nothing for you to do right now" ask line gives its ETA the same way. GitHub shows no progress while checks run, so without it the human can't tell whether to wait 2 minutes or 20.
  - Base the guess on how long the same kind of step took last time. The events file has the times.
  - Run `date` in the same turn as any clock time you state. A time from an earlier turn is stale.
  - When the card closes, run `scripts/card-times.py` in the apb plugin, from the project's root: `card-times.py N --post --guessed "<the times you guessed>"`. It posts one comment on the issue with the card's build, review and human times, its hand-offs to the human, and the human's messages that were more than a routine reply, worked out from the events file and GitHub (the script's docstring defines each one). Later guesses improve from these, and `card-times.py --collect` lists every card's numbers in one table for a retrospective.
- **An honest task list.** If the app shows a task list, keep it current on every turn while any agent runs: what's done, what's running and what's next, with one step in progress. The human follows the work there. When the orchestrator stops, the task list shows no step running. Its last line says what it's waiting for, and since when.
- **Time limits in code.** Every child process the code or tests start has a time limit. Without one, a single stuck child stalls the whole run, and the test runner's own limit can't fire. The TDD's test plan says how each one gets its limit, and the reviewer checks it.
- **Deadlines for background runs.** Before a builder or reviewer starts a run in the background, it notes how long the run should take and a deadline, about twice that. Past the deadline, it checks the run's processes, stops what's stuck, and reports it.

## Unattended builds

The build can run with the human watching, or unattended, for example overnight. Unattended runs need these rules:

- **Saying "go" doesn't start anything.** The kickoff must actually start a background worker (Agent Teams, or a worktree per feature), and Claude names what it started.
- **A new commit every 30–60 minutes is the only sign the work is running.** Not a status message, not "the process is alive".
- **Write the stopping rules into the kickoff:** stop when every feature is accepted, or after N tries with no test improvement (write down why), or at a maximum number of tries.
- **A scheduled check watches the run:** it looks at how recent the last commit is and answers open questions on the issues. If it can restart a stuck worker, it uses the same commit-age rule.
- **Questions go on the issue.** A question for the human, or for the advisor if the project has one, is a comment on the card's GitHub issue. A question asked only in chat gets lost. Claude never passes messages through the human.
- **Only the worker writes to the build log** while it runs.

## The build record

Every project keeps a public record of how it was built:

- **`LOG.md`**: one line per build step (what changed, test results). Never edit old lines. The line goes in the same commit as the code: pushed on its own, it starts GitHub's checks again.
- **`LESSONS.md`**: what the debugging and testing taught, written as it happens.
- **A final writeup**: how long it took, what it cost, number of PRs and tests, what worked and what didn't.

## The events file

The apb plugin keeps a log of what every Claude session and agent does in the project: `.apb/events.jsonl`. It writes it in an apb project, which is a project with `docs/MAP.md`, and in the apb repo itself. Git ignores the folder.

- **Where the hooks act.** Every hook in `hooks/hooks.json` acts in an apb project and in the apb repo itself, so a session working on apb gets the same checks as one on a project: the Stop hook, the brief check, the pop-up check, the events file and the watcher (the watcher only in the main checkout; see "The plugin starts it"). One rule, `hooks/apb_folder.py`, says where: a folder with `docs/MAP.md`, or the apb repo, known by two things: `.claude-plugin/plugin.json` names the plugin `apb`, and the folder holds `hooks/apb-watch-start.py`. Anywhere else the hooks do nothing, with one exception: the brief check refuses a brief that tells a builder or reviewer how to format or post its work in every folder, since the brief is wrong wherever it is sent. The apb repo has no `LOG.md`, no board of its own and, until a hook writes one, no events file; a hook that finds no events file reads it as empty.

- **What it holds:** one line each time a prompt starts a turn: a message from the human, or one Claude Code sends itself, such as a background agent reporting back; an agent starts or stops; a shell command finishes, a checklist item is created or done, a turn ends, or Claude Code shows a notification, such as a permission prompt. The watcher hook adds a line each time a watcher starts or exits (`watcher-start`, `watcher-exit`).
- **What each line holds:** the time, the event, the session, and the agent's id and type. For a shell command, also the command and its exit status, but not its output. For an agent launched with the Agent tool, an `AgentLaunch` line: the agent's id and type, and the cards its description names (else the first line of its brief), but not the brief, so the end-of-turn check knows which card an isolated worktree on `worktree-agent-<id>` builds (#159). For a prompt, not its text: only whether Claude Code sent it itself, such as a notice or an agent's report (`automatic`), or, for the human's, whether it is a routine reply (`routine`): "go", a decision letter, "resolved" or "merged". For a turn's end, who holds the ball, if the ask said so, with the ask's numbered items (`items`) and link lines (`links`), so card times find each PR a hand-off names. When the Stop hook sent the message back, the line says why: the unchecked facts (`unchecked`), `decision-without-link`, what was already done (`already-done`), `one-ask`, `repeated-ask`, `nothing-running`, `malformed-ask` or `consistency`. When the end-of-turn check couldn't run, it says why (`consistency-error`). Count those lines to see how often stale facts, unlinked decisions or stale hand-offs nearly reached the human.
- **Who reads it:** the orchestrator, the watcher, the progress page and the card times (`scripts/card-times.py`). The orchestrator reads the file to see what the builder and reviewer are doing, to notice a step that has gone quiet, and to time each step. Agents' own time estimates are often wrong; the file's times are not.

## Prototype or commercial grade

Every project is built to one of two levels. Both are one process: every phase, agent, skill and gate stays, and no phase, agent or skill is dropped. Only how much checking each step does changes.

- **Prototype** is the base: one browser at one width, plain unit tests, and one page each for the PRD and TDD. It suits a first project, an example, or a trial of an idea.
- **Commercial grade** is the base plus these add-ons:
  - three browsers at two widths
  - mutation testing
  - property-based tests
  - the Lighthouse speed check and size limit
  - accessibility and contrast checks
  - the live smoke test: an automated test, run by CI against the live site after each deploy to main (random-quote's `npm run smoke`). Claude's own check of the live product after every merge (step 6) stays at both levels.
  - the rollback trial, one rollback tried before launch
  - the README setup check: following the README's setup steps from a clean checkout
  - a full-length PRD and TDD

Setup asks the level once, at setup step 1, as a multiple-choice question; prototype is the default. It writes the answer into the project's `CLAUDE.md` as `- level: prototype` or `- level: commercial`. Every later step reads that line. A project with no level line is commercial grade, so existing projects, set up before levels, don't change. Only the human changes the level later, by asking; Claude then edits the line in a PR.

In a prototype, "every browser" and "every width" in this playbook mean its one browser and one width, so the quick set and the full set of tests are the same. Everything else in the playbook applies at both levels, including the setup card, the reviewer and the check of the live product after every merge.

## Testing and models

- **For logic-heavy code, go beyond example tests** (commercial grade; a prototype keeps plain unit tests and the deliberate-bug check):
  - property-based tests checked against an independent second implementation
  - mutation testing to measure how good the tests are. It runs automatically, as the TDD sets it up.
  - a deliberate-bug check: by hand, separate from mutation testing, put one real bug back in, to prove the tests catch it. Do it once per project, on the first build PR with real logic. It shows early whether the tests catch real bugs, while there is still time to fix them.
- **Run each test only where it's needed.** Most of a build's time goes to running tests.
  - While building, the builder runs only the tests for the code it's changing, in one browser at one screen width.
  - Before pushing, it runs the test files it changed in every browser, at one width.
  - On each push to a PR, GitHub runs the quick set: the whole browser suite in one browser at one width, plus the changed test files in every browser at one width.
  - GitHub runs the full set (every browser, every width for the width-specific tests) once per PR: the orchestrator adds the `full-tests` label just before the human sees the PR. It runs again on every push to main.
  - The reviewer doesn't run the tests again; it checks the builder's untested points on the preview.
  - Tests that depend on screen width run at every width. The rest run at one width.
  - A PR that changes only docs needs no test run on anyone's computer, the builder's or the orchestrator's. GitHub's checks still run as usual: in a project, the CI template skips the browser tests on a push that changes only docs; in apb, `.github/workflows/tests.yml` runs every test file on every PR. The PR description, the builder's report and the hand-off say "no tests: docs only". Docs are `*.md` files people read that no code or test in the same repo reads: a README, `docs/`, `LOG.md`, and a project's `CLAUDE.md`, which only apb's hooks read, from the plugin. These are the files the CI template counts as docs. A `.md` file the model runs as instructions is code, not docs: a skill's `SKILL.md`, an agent's file in `agents/`, and, in the apb repo, any `.md` a hook or script reads. So is a doc that a test file reads, such as this playbook. A PR that changes one of those runs the test files that read it. To find the test files that read a file, search them for its path, for example `grep -rl docs/playbook.md scripts hooks` in apb.
  - Never start a test suite while another one is running.
- **Strongest model for thinking, faster model for typing.** Planning, the PRD and TDD, and reviews run on the strongest model available. Writing lots of code runs fine on a faster model. Claude Code usually picks well by default.

## One-time setup

1. **Claude Code:** [quickstart](https://code.claude.com/docs/en/quickstart). Worth reading once: [Claude Code best practices](https://www.anthropic.com/engineering/claude-code-best-practices).
2. **GitHub:** [Hello World guide](https://docs.github.com/en/get-started/start-your-journey/hello-world) for repos, commits, PRs and merges. In apb, Claude does all of these when asked.
3. **Hosting:** chosen in the TDD and connected by the setup card, the first card after it. [Cloudflare Pages](https://developers.cloudflare.com/pages/) is the usual choice: free, deploys `main` automatically, and gives every PR a preview site.

## Related approaches

apb's PRD and TDD are a written spec, the same idea as "spec-driven development" and [GitHub Spec Kit](https://github.com/github/spec-kit). apb writes the spec as plain prose with checkable requirements instead of using Spec Kit's templates.

Claude Code features apb can use but doesn't depend on: Agent Teams, hooks that run lint and tests automatically, and plugins.
