#!/usr/bin/env python3
"""Read whether a project board's "Item closed" workflow is on, through GitHub's GraphQL API
(`ProjectV2.workflows`, each with `name` and `enabled`). Setup step 5g and cards step 3 run it:

    python3 board-workflow.py <owner> <board number>

GitHub's API can read the workflow but can't turn it on; only the board's Workflows page in a
browser can. So the script only reads. On a board where it's off, it prints the board's link and the
clicks, for the human.

It ends with one of:
- '"Item closed" is on.'                                         exit 0
- '"Item closed" is off. ...' with the board's link and clicks    exit 1
- what went wrong (bad arguments, no such board, gh failed)       exit 2
  (an account that isn't on the board is told it needs Admin on it, setup step 5b)
"""
import json
import subprocess
import sys

TIMEOUT = 60
WORKFLOW = "Item closed"
NO_ACCESS = "permission to access workflows"
CLICKS = "Workflows → Item closed → Edit → set Status to Done → Save and turn on"

READ = """query($owner: String!, $number: Int!) {
  repositoryOwner(login: $owner) {
    ... on ProjectV2Owner {
      projectV2(number: $number) { url workflows(first: 50) { nodes { name enabled } } }
    }
  }
}"""


class Failed(Exception):
    pass


def board(answer):
    if answer.get("errors"):
        raise Failed("GitHub said: %s" % json.dumps(answer["errors"])[:300])
    project = ((answer.get("data") or {}).get("repositoryOwner") or {}).get("projectV2")
    if not project:
        raise Failed("No such board.")
    return project


def item_closed(answer):
    """True or False: the "Item closed" workflow's `enabled`, from a GraphQL answer for one board."""
    for node in board(answer)["workflows"]["nodes"]:
        if node.get("name") == WORKFLOW:
            return bool(node["enabled"])
    raise Failed('The board has no "%s" workflow.' % WORKFLOW)


def main(argv, run=subprocess.run, out=print):
    if len(argv) != 2 or not argv[1].isdigit():
        out("Usage: board-workflow.py <owner> <board number>")
        return 2
    owner, number = argv
    args = ["gh", "api", "graphql", "-f", "query=" + READ, "-f", "owner=" + owner, "-F", "number=" + number]
    try:
        done = run(args, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=TIMEOUT)
        if done.returncode != 0 and NO_ACCESS in (done.stderr + done.stdout).lower():
            raise Failed("The account `gh` runs as can't read the board's workflows: it needs Admin on the "
                         "board (setup step 5b).")
        if done.returncode != 0:
            raise Failed("gh failed: %s" % (done.stderr or done.stdout).strip()[:300])
        answer = json.loads(done.stdout)
        on = item_closed(answer)
    except subprocess.TimeoutExpired:
        out("gh took more than %d seconds; nothing read." % TIMEOUT)
        return 2
    except (Failed, ValueError, KeyError, TypeError) as e:
        out(str(e))
        return 2
    if on:
        out('"%s" is on.' % WORKFLOW)
        return 0
    out('"%s" is off. GitHub\'s API can\'t turn it on. In a browser signed in as the board\'s owner, '
        "open the board, %s, and click: %s." % (WORKFLOW, board(answer)["url"], CLICKS))
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
