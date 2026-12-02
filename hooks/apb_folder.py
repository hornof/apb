"""Where apb's hooks act: an apb project, or the apb repo itself. Every hook in hooks/hooks.json uses
this one rule, so none skips the apb repo (issue #132; #118 fixed the watcher alone).

- An apb project's CLAUDE.md has the "# Repo rules (apb)" heading: a line that is exactly that, give or
  take spaces at its ends. Setup writes it from templates/CLAUDE-template.md, whose first line it has
  been since apb 0.1.0, so every project has it. Until #217 the marker was a docs file that #217 removed.
- The apb repo (or a fork or worktree of it) has no such heading. It is the folder whose
  .claude-plugin/plugin.json names the plugin "apb" and that holds hooks/apb-watch-start.py. Claude
  Code's plugin names are the plugin's identity, so another plugin's repo has another name; and a repo
  that only borrowed the name has no hooks/apb-watch-start.py. Both must hold.

The apb repo has no board of its own, no LOG.md and, until a hook writes one, no .apb/events.jsonl.
Each hook copes: the events file is created on the first write, and a hook that reads it treats a
missing file as no events.

Nothing here raises: a folder that can't be read is no apb folder.
"""
import json
import os

HOOK = os.path.join("hooks", "apb-watch-start.py")  # the file that marks the apb repo
MANIFEST = os.path.join(".claude-plugin", "plugin.json")
RULES = "CLAUDE.md"  # an apb project's rules, from templates/CLAUDE-template.md
HEADING = "# Repo rules (apb)"  # that file's first line
READ_MAX = 1 << 20  # bytes of CLAUDE.md read; a project's is a few KB


def is_apb_repo(folder):
    """True if folder is the apb repo itself (or a fork or worktree of it): its plugin manifest gives
    the name "apb", and it holds hooks/apb-watch-start.py."""
    if not isinstance(folder, str) or not folder or not os.path.isfile(os.path.join(folder, HOOK)):
        return False
    try:
        with open(os.path.join(folder, MANIFEST), encoding="utf-8") as f:
            manifest = json.load(f)
    except (OSError, ValueError):
        return False
    return isinstance(manifest, dict) and manifest.get("name") == "apb"


def is_apb_project(folder):
    """True if folder is an apb project: its CLAUDE.md has the "# Repo rules (apb)" heading."""
    if not isinstance(folder, str) or not folder:
        return False
    try:
        with open(os.path.join(folder, RULES), encoding="utf-8", errors="replace") as f:
            text = f.read(READ_MAX)
    except OSError:
        return False
    return any(line.strip() == HEADING for line in text.splitlines())


def is_apb_folder(folder):
    """True if apb's hooks act in folder: an apb project (see is_apb_project) or the apb repo."""
    if not isinstance(folder, str) or not folder:
        return False
    return is_apb_project(folder) or is_apb_repo(folder)


def project_dir(p):
    """The folder a hook acts in for event payload p, or None: CLAUDE_PROJECT_DIR, else the event's
    cwd, when that is an apb project or the apb repo."""
    folder = os.environ.get("CLAUDE_PROJECT_DIR") or (p.get("cwd") if isinstance(p, dict) else None)
    return folder if is_apb_folder(folder) else None
