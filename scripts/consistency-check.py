"""The end-of-turn consistency check (#121): rules a script can check get enforced, not just written.

This script compares the board with GitHub, and with the builds running on this computer, and names
everything that disagrees. The Stop hook (hooks/apb-stop.py) runs it when the orchestrator ends a turn
that hands something over or starts an agent, and sends the turn back once with what to fix. A GitHub
error never blocks: the hook lets the turn end and says the check couldn't run.

A case belongs here only when it checks a fact (where a card is, whether a PR is a draft, whether a commit
is on the PR), never the wording of a comment (#188). Each case in CASES names the incident that added it.

The cases:
- build-in-todo: a build is running for a card (a git worktree on a branch named issue-<N>, or on the
  branch Claude Code gives an agent's isolated worktree, worktree-agent-<id>, when the events file says
  that agent was launched on the card (#159); or an open PR, draft or not, that closes the card or comes
  from such a branch), but the card is in Todo.
- build-in-backlog: a build is running for a card (found the same way), but the card is in Backlog
  (#194: ranked but not chosen; only Todo means chosen).
- pr-ready-not-in-review: a PR ready for review (not a draft) closes an open card that isn't in In review.
- in-review-with-draft-pr: a card is in In review, and every open PR that closes it is a draft (#156: a
  card moves to In review only when its PR is marked ready).
- board-vs-issue: a card is Done but its issue is open, or its issue is closed but it isn't Done.
- merge-with-open-request: the turn asks the human to merge a PR while an advisor comment on it has no
  later reply from Claude that addresses it (links it or quotes it; the reviewer's posts don't count),
  or an item in the reviewer's Fix or "Decided for you" section (#216) has nothing said about it: no
  commit on the PR, and no status in any words, such as "done", "fixed", "no commit" or "not fixed"
  (#159, #188).

Claude's comments are told from the human's by comment-author.py.

Usage, from the project's repo root:
    python3 <apb plugin folder>/scripts/consistency-check.py [--repo owner/name] [--claude-login login]
        [--project folder]

It prints one line per problem, or that everything is consistent, and exits with 1 if it found a
problem, 2 if it couldn't run (gh failed or timed out). It reads GitHub and changes nothing.
It uses one GraphQL query, plus one per further 100 board cards.
"""
import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, filename))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


authors = _load("comment_author", "comment-author.py")

TIME_LIMIT = 20  # seconds for one gh call when run by hand
PAGES = 5  # board pages read, 100 cards each

CASES = [
    {"id": "build-in-todo",
     "incident": "2026-11-20: #117 and #118 were built as separate sessions while their cards sat in Todo (#121)"},
    {"id": "build-in-backlog",
     "incident": "#194: only Todo means chosen, so a build on a Backlog card started without the human's choice"},
    {"id": "pr-ready-not-in-review",
     "incident": "#121: a PR ready for review closes a card that isn't In review"},
    {"id": "in-review-with-draft-pr",
     "incident": "2026-11-21: #153 and #140 went to In review while their PRs #154 and #155 were drafts (#156)"},
    {"id": "board-vs-issue",
     "incident": "#121: a card Done with its issue open, or an issue closed with its card not Done"},
    {"id": "merge-with-open-request",
     "incident": "2026-11-20: PR #120 was called ready while the advisor's playbook comment was unapplied (#121)"},
]
INCIDENT = {c["id"]: c["incident"] for c in CASES}

BRANCH = re.compile(r"(?:^|/)issue-(\d+)(?:-|$)")
# The branch Claude Code gives the worktree of an agent launched with isolation: "worktree" (#142, #159).
AGENT_BRANCH = re.compile(r"(?:^|/)worktree-agent-([0-9a-z]+)$")
ADVISOR = re.compile(r"[—-]\s*Claude \(advisor\)")
REVIEWER = re.compile(r"[—-]\s*Claude \(reviewer\)")
SIGNATURE = re.compile(r"[—-]\s*Claude \([\w ]+\)\s*$")
QUOTE_MIN = 15  # characters a quoted line needs to say which comment it answers
# A word that may be a commit: 7 to 40 hex characters. It counts only if a commit on the PR starts with it.
SHA = re.compile(r"(?i)(?<![0-9a-z])[0-9a-f]{7,40}(?![0-9a-z])")
# Something said about what happened to an applied item, in any of the usual words (#188: "Done, no commit"
# and "fixed with no commit" were sent back while "no change" passed). A status word counts only where it
# starts a sentence or a line (after an item number, a closing quote or bold marks), so the words of the
# problem itself ("the hook skipped the check") report nothing (review Fix 3 on #224). "Kept as it is", which
# ends a Decided-for-you item that keeps the PR as it is (#216), counts anywhere. Whether a status is true is
# the reviewer's call, not this script's.
STATUS = re.compile(r"(?im)(?:(?:^\s*(?:\d+[.)]\s*)?|[.!?][\"'”’)\]]*\s+)[*_]*\s*"
                    r"(?:done|fixed|applied|no commit|no change|not fixed|won'?t fix|wontfix|why not|not doing|"
                    r"declined|left as is|not changed|unchanged|skipped)\b"
                    r"|\bkept as (?:it )?is\b)")
ITEM = re.compile(r"\s*(\d+)[.)]\s+\S")
# The label of the reviewer's "Decided for you" section (#216): its items are applied like Fix items.
# Only the whole label counts, maybe with "items" and a "(…)" count after it.
DECIDED_HEADING = re.compile(r"(?i)decided\s+for\s+you(?:\s+items?)?\b(?:\s*\([^)]*\))?\W*$")
# A label that ends a Fix or Decided-for-you section, after heading or bold marks.
OTHER_HEADING = re.compile(r"(?i)(?:notes?|decisions?)\b(?:\s*\([^)]*\))?\W*$")


# ---------------------------------------------------------------- reading comments

def own_text(body):
    """The comment without its quoted lines."""
    return "\n".join(l for l in (body or "").splitlines() if not l.lstrip().startswith(">"))


def is_advisor(c):
    return bool(ADVISOR.search(own_text(c.get("body"))))


def is_reviewer(c):
    return bool(REVIEWER.search(own_text(c.get("body"))))


def anchor(c):
    """The comment's own anchor in its URL (issuecomment-123, pullrequestreview-45), or None."""
    m = re.search(r"#((?:issuecomment|pullrequestreview|discussion_r)-?\d+)$", c.get("url") or "")
    return m.group(1) if m else None


def flat(text):
    return " ".join((text or "").split())


def addresses(reply, c):
    """True if the reply addresses comment c: it links c (its anchor, not a longer number), or it quotes a
    line of c's own text of at least QUOTE_MIN characters that isn't only c's signature."""
    body = reply.get("body") or ""
    a = anchor(c)
    if a and re.search(re.escape(a) + r"(?!\d)", body):
        return True
    asked = flat(own_text(c.get("body")))
    for line in body.splitlines():
        if not line.lstrip().startswith(">"):
            continue
        quoted = flat(line.lstrip().lstrip(">").strip())
        if len(quoted) >= QUOTE_MIN and not SIGNATURE.fullmatch(quoted) and quoted in asked:
            return True
    return False


def on_pr(text, commits):
    """True if the text names a commit on the PR: a hex word of 7 to 40 characters that one starts with."""
    oids = [o.lower() for o in commits or [] if isinstance(o, str)]
    return any(o.startswith(w.lower()) for w in SHA.findall(text or "") for o in oids)


def is_claude(c, claude_login):
    return authors.is_claude(c.get("body"), c.get("author"), claude_login)


def applied_items(body):
    """{item number: (its section, its text)} for the items applied before the human sees the PR: the Fix
    section of a reviewer's post ("Fix") and its "Decided for you" section (#216). A section starts at a
    line that begins with "Fix", or is only "Decided for you" (after heading or bold marks), and ends at
    the next heading line or a "Notes" or "Decisions" line."""
    found, current, inside = {}, None, None
    for line in own_text(body).splitlines():
        bare = line.strip().lstrip("#").strip().strip("*_").strip()
        heading = line.strip().startswith("#") or (line.strip().startswith("**") and line.strip().endswith("**"))
        if not ITEM.match(line) and (re.match(r"(?i)fix\b", bare) or DECIDED_HEADING.match(bare)):
            inside, current = ("Fix" if re.match(r"(?i)fix\b", bare) else "Decided for you"), None
            continue
        if inside and (heading or OTHER_HEADING.match(bare)):
            inside, current = None, None
            continue
        if not inside:
            continue
        m = ITEM.match(line)
        if m:
            current = int(m.group(1))
            found[current] = (inside, line)
        elif current is not None and line.strip():
            found[current] = (found[current][0], found[current][1] + "\n" + line)
    return found


def fix_items(body):
    """{item number: its text} for the Fix and "Decided for you" items of a reviewer's post, or {} if it
    has none (see applied_items)."""
    return {k: text for k, (_, text) in applied_items(body).items()}


# ---------------------------------------------------------------- the cases

def _problem(case, problem, card=None):
    out = {"case": case, "incident": INCIDENT[case], "problem": problem}
    if card is not None:
        out["card"] = card
    return out


def _named_for(n, name):
    m = BRANCH.search(name or "")
    return bool(m) and int(m.group(1)) == n


def _agent_of(branch):
    m = AGENT_BRANCH.search(branch or "")
    return m.group(1) if m else None


def board_cases(s):
    out = []
    prs = s.get("prs") or []
    for c in s.get("board") or []:
        n, status, state = c["number"], c.get("status") or "", c.get("state")
        if state == "CLOSED":
            if status != "done":
                out.append(_problem("board-vs-issue", "card #%d is closed but its card is in %s, not Done. Find out "
                                    "why the board's \"Item closed\" automation didn't move it, then move it to Done."
                                    % (n, status.title() or "no column"), n))
            continue
        if status == "done":
            out.append(_problem("board-vs-issue", "card #%d is in Done but its issue is open. Close the issue or "
                                "move the card back." % n, n))
            continue
        ready = [p for p in prs if n in p.get("closes", []) and not p.get("draft")]
        if ready and status != "in review":
            out.append(_problem("pr-ready-not-in-review", "PR #%d is ready for review and closes card #%d, but the "
                                "card is in %s. Move it: python3 <apb plugin folder>/scripts/board-move.py pr-ready %d"
                                % (ready[0]["number"], n, status.title() or "no column", ready[0]["number"]), n))
            continue
        drafts = [p for p in prs if n in p.get("closes", []) and p.get("draft")]
        if not ready and drafts and status == "in review":
            out.append(_problem("in-review-with-draft-pr", "card #%d is in In review, but its PR #%d is still a "
                                "draft. A card goes to In review only when its PR is marked ready (gh pr ready); "
                                "until then it stays In progress. Move it back: python3 <apb plugin folder>/"
                                "scripts/board-move.py pr-draft %d" % (n, drafts[0]["number"], drafts[0]["number"]), n))
            continue
        if status in ("todo", "backlog"):
            agents = s.get("agents") or {}
            builds = ["worktree on %s" % w for w in s.get("worktrees") or []
                      if _named_for(n, w) or n in agents.get(_agent_of(w), [])]
            builds += ["PR #%d" % p["number"] for p in prs
                       if n in p.get("closes", []) or _named_for(n, p.get("head"))]
            if builds and status == "backlog":
                out.append(_problem("build-in-backlog", "card #%d is in Backlog, but its build is running (%s). A "
                                    "Backlog card is ranked, not chosen: ask the human. Once they choose it, move it "
                                    "to Todo on the board, then run python3 <apb plugin folder>/scripts/board-move.py "
                                    "start-build %d" % (n, ", ".join(builds), n), n))
            elif builds:
                out.append(_problem("build-in-todo", "card #%d is in Todo, but its build is running (%s). Move it: "
                                    "python3 <apb plugin folder>/scripts/board-move.py start-build %d"
                                    % (n, ", ".join(builds), n), n))
    return out


def _later(a, b):
    return (a.get("createdAt") or "") > (b.get("createdAt") or "")


def merge_cases(s, hand_off):
    login = s.get("claude_login")
    prs = {p["number"]: p for p in s.get("prs") or []}
    out = []
    for n in hand_off.get("merge") or []:
        p = prs.get(n)
        if not p:
            continue
        posts = list(p.get("comments") or []) + list(p.get("reviews") or [])
        for c in posts:
            if is_advisor(c):
                # Only a reply that addresses it, from Claude but not the advisor or the reviewer (#159).
                answered = any(_later(r, c) and is_claude(r, login) and not is_advisor(r) and not is_reviewer(r)
                               and addresses(r, c) for r in posts)
                if not answered:
                    out.append(_problem("merge-with-open-request", "this turn asks for the merge of PR #%d, but the "
                                        "advisor's comment %s has no reply that links it or quotes it and says it's "
                                        "done or why not. Act on it and reply first." % (n, c.get("url") or "on it")))
            if is_claude(c, login) and not is_advisor(c):
                for k, (kind, text) in sorted(applied_items(c.get("body")).items()):
                    if not on_pr(text, p.get("commits")) and not STATUS.search(text):
                        out.append(_problem("merge-with-open-request", "this turn asks for the merge of PR #%d, but "
                                            "%s item %d in %s has no commit on the PR and nothing says what "
                                            "happened to it. Add the commit to the post, or say there what happened."
                                            % (n, kind, k, c.get("url") or "the %s post" % kind)))
    return out



def check(s, hand_off=None):
    """Every problem in the snapshot s (see from_answers), each {"case", "incident", "problem"} and, for a
    board case, "card". hand_off: what this turn hands the human, {"merge": the PRs it asks to merge}."""
    hand_off = hand_off or {}
    return board_cases(s) + merge_cases(s, hand_off)


# ---------------------------------------------------------------- reading GitHub

COMMENT = "body author { login } createdAt url"
# A card: what the board cases read.
CARD = "number state"
# A PR: what the cases read.
PR = """number isDraft headRefName
      commits(last: 100) { nodes { commit { oid } } }
      closingIssuesReferences(first: 10) { nodes { number } }
      comments(last: 30) { nodes { %(c)s } }
      reviews(last: 10) { nodes { %(c)s } }""" % {"c": COMMENT}
QUERY = """query($owner: String!, $name: String!) {
  repository(owner: $owner, name: $name) {
    projectsV2(first: 1) { nodes { items(first: 100, orderBy: {field: POSITION, direction: ASC}) {
      pageInfo { hasNextPage endCursor }
      nodes { fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name } }
        content { ... on Issue { %(card)s } } } } } }
    pullRequests(states: OPEN, first: 20, orderBy: {field: UPDATED_AT, direction: DESC}) { nodes { %(pr)s } } } }""" % {
    "card": CARD, "pr": PR}
PAGE = """query($owner: String!, $name: String!, $after: String!) {
  repository(owner: $owner, name: $name) {
    projectsV2(first: 1) { nodes { items(first: 100, after: $after, orderBy: {field: POSITION, direction: ASC}) {
      pageInfo { hasNextPage endCursor }
      nodes { fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name } }
        content { ... on Issue { %s } } } } } } } }""" % CARD


def _nodes(x):
    return ((x or {}).get("nodes")) or []


def _comments(x):
    return [{"body": c.get("body"), "author": (c.get("author") or {}).get("login"), "createdAt": c.get("createdAt"),
             "url": c.get("url")} for c in _nodes(x) if c]


def _items(page):
    projects = _nodes(((page.get("data") or {}).get("repository") or {}).get("projectsV2"))
    return projects[0]["items"] if projects else None


def from_answers(answers, repo, claude_login, worktrees, agents=None):
    """The snapshot check() reads, from GitHub's answers: the answer to QUERY first, then one answer to
    PAGE per further board page. agents: {agent id: the cards it was launched on} (agent_cards)."""
    first = answers[0]["data"]
    board = []
    for answer in answers:
        items = _items(answer)
        for item in (items or {}).get("nodes") or []:
            content = (item or {}).get("content") or {}
            if "number" not in content:
                continue
            board.append({"number": content["number"], "state": content.get("state"),
                          "status": (((item.get("fieldValueByName") or {}).get("name")) or "").lower()})
    return {"repo": repo, "claude_login": claude_login, "board": board,
            "prs": [_pr(p) for p in _nodes(first["repository"].get("pullRequests")) if p],
            "worktrees": list(worktrees), "agents": dict(agents or {})}


def _pr(p):
    """A PR from GitHub's answer, in the shape the cases read."""
    closing = [c for c in _nodes(p.get("closingIssuesReferences")) if c]
    return {"number": p["number"], "draft": bool(p.get("isDraft")), "head": p.get("headRefName") or "",
            "closes": [c["number"] for c in closing],
            "comments": _comments(p.get("comments")), "reviews": _comments(p.get("reviews")),
            "commits": [((c or {}).get("commit") or {}).get("oid") for c in _nodes(p.get("commits"))
                        if ((c or {}).get("commit") or {}).get("oid")]}


class OutOfTime(Exception):
    """The time for the check's gh calls is used up."""


def worktree_branches(project, time_limit=5):
    """The branch of each git worktree of the project's repo ([] if git can't tell)."""
    try:
        out = subprocess.run(["git", "-C", project, "worktree", "list", "--porcelain"], stdin=subprocess.DEVNULL,
                             capture_output=True, text=True, timeout=time_limit)
    except (OSError, subprocess.SubprocessError):
        return []
    if out.returncode != 0:
        return []
    return [l.split(" ", 1)[1].replace("refs/heads/", "", 1) for l in out.stdout.splitlines() if l.startswith("branch ")]


def agent_cards(project):
    """{agent id: the cards it was launched on}, from the AgentLaunch lines hooks/apb-events.py writes to
    the project's events file ({} without one)."""
    found = {}
    try:
        with open(os.path.join(project, ".apb", "events.jsonl"), "rb") as f:
            raw = f.read().decode("utf-8", "replace")
    except OSError:
        return found
    for line in raw.splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if isinstance(e, dict) and e.get("event") == "AgentLaunch" and isinstance(e.get("launched"), str):
            cards = e.get("cards") if isinstance(e.get("cards"), list) else []
            found[e["launched"]] = [c for c in cards if isinstance(c, int) and not isinstance(c, bool)]
    return found


def fetch(repo, project, claude_login=None, gh="gh", budget=TIME_LIMIT * 3, time_limit=TIME_LIMIT):
    """The snapshot of the repo, from gh, within budget seconds in all. Raises OSError, ValueError,
    subprocess.SubprocessError or OutOfTime when it can't get one."""
    end = time.time() + budget

    def ask(query, **fields):
        left = end - time.time()
        if left <= 0:
            raise OutOfTime("no time left for gh")
        args = [gh, "api", "graphql", "-f", "query=" + query]
        for k, v in fields.items():
            args += ["-F" if isinstance(v, int) else "-f", "%s=%s" % (k, v)]
        out = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True,
                             timeout=min(time_limit, left))
        answer = json.loads(out.stdout)
        if not isinstance(answer, dict) or answer.get("errors") or not answer.get("data"):
            raise ValueError("GitHub answered with errors: %s" % str(answer.get("errors") if isinstance(answer, dict) else answer)[:200])
        return answer

    owner, name = repo.split("/", 1)
    answers = [ask(QUERY, owner=owner, name=name)]
    for _ in range(PAGES - 1):
        items = _items(answers[-1])
        if not items or not items["pageInfo"].get("hasNextPage"):
            break
        answers.append(ask(PAGE, owner=owner, name=name, after=items["pageInfo"]["endCursor"]))
    # The worktrees come out of the same budget, so the check's whole run fits in it (review fix 2 on #157).
    left = end - time.time()
    if left <= 0:
        raise OutOfTime("no time left for git")
    s = from_answers(answers, repo, claude_login, worktree_branches(project, min(time_limit, left)),
                     agent_cards(project))
    return s


def run(args):
    return subprocess.run(args, check=True, capture_output=True, text=True, timeout=TIME_LIMIT).stdout


def main(argv):
    parser = argparse.ArgumentParser(description="Compare the board with GitHub and name what disagrees.")
    parser.add_argument("--repo", help="owner/name; by default, this folder's repo")
    parser.add_argument("--claude-login", help="Claude's own GitHub login; by default, from the project's settings")
    parser.add_argument("--project", default=".", help="the project's folder (its worktrees, its CLAUDE.md)")
    args = parser.parse_args(argv)
    try:
        repo = args.repo or json.loads(run(["gh", "repo", "view", "--json", "nameWithOwner"]))["nameWithOwner"]
        s = fetch(repo, args.project, authors.claude_login(args.claude_login))
    except subprocess.CalledProcessError as e:
        print("The check couldn't run: gh failed: " + (e.stderr or e.stdout or "").strip(), file=sys.stderr)
        return 2
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError, OutOfTime) as e:
        print("The check couldn't run: %s" % (e or type(e).__name__), file=sys.stderr)
        return 2
    found = check(s)
    if not found:
        print("All consistent: the board and the PRs agree.")
        return 0
    for p in found:
        print("%s: %s (case added for: %s)" % (p["case"], p["problem"], p["incident"]))
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
