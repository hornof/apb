"""Tests for apb-version.py (issue #128): say when the apb plugin or the apb checkout is older than main.
Run from the repo root: python3 -m unittest discover -s hooks -t hooks

The card's "Done when":
- a session started on an older plugin than main says so in its first message: the SessionStart hook
  gives Claude a note with the two versions. Since #195 the note is information: it asks for no new
  session and hands over no commands; the plugin update waits for the round's end (PluginAtStart);
- and again after the next merge to main: when a watcher wakes the orchestrator with a merge, the wake
  carries a note with the two versions; since #162 the orchestrator updates the plugin itself with
  scripts/plugin-update.py, never handing the human the update commands (AtAWake, WatcherWake). Since
  #195 the wake asks for that update only when Todo is empty or for an exception: otherwise the next
  card starts in the same session. It lists the files this session runs (hooks/, agents/, skills/,
  scripts/, not their tests) that merges since the session started changed, for the exception
  "the next card needs what just merged", and after a compaction it says to hand off at this merge
  (Round);
- a session in an apb checkout that is off main or behind it says so in its first message, with the
  branch name and the commands to switch and pull; the hook never switches;
- #140: a clean main that is only behind origin/main is pulled (a fast-forward); a dirty, ahead,
  diverged, off-main or offline one is not, and still gets the ask (SelfPull);
- a session on the current version and an up-to-date main says nothing.

Each hook test runs the script the way Claude Code does: a JSON payload on stdin, the folder in
CLAUDE_PROJECT_DIR. A fake gh stands in for GitHub (--gh): it prints main's manifest from a file,
fails, or hangs, and records each call. The checkout tests use real git repos with a bare origin.
"""
import importlib.util
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(HERE, "apb-version.py")
WATCH_START = os.path.join(HERE, "apb-watch-start.py")
HOOKS_JSON = os.path.join(HERE, "hooks.json")

UPDATE = "claude plugin marketplace update apb"
UPDATE_PLUGIN = "claude plugin update apb@apb"
UPDATE_SCRIPT = "scripts/plugin-update.py"
PLAYBOOK_SECTION = '"Run the current apb plugin and checkout"'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


version = load("apb_version_under_test", SCRIPT)

CREATED = []


def tmp():
    d = tempfile.mkdtemp()
    CREATED.append(d)
    return d


FAKE_GH = r'''
import json, os, sys, time
here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "calls.log"), "a") as f:
    f.write(json.dumps(sys.argv[1:]) + "\n")
with open(os.path.join(here, "mode")) as f:
    mode = f.read()
if mode == "fail":
    sys.exit("gh: HTTP 404")
if mode == "hang":
    time.sleep(60)
sys.stdout.write(mode)
'''


def fake_gh(main_version):
    """A fake gh that prints a manifest with main_version, or fails ("fail"), or hangs ("hang"), or
    prints the given text as is (a string starting with "raw:")."""
    d = tmp()
    path = os.path.join(d, "gh")
    with open(path, "w") as f:
        f.write("#!%s\n%s" % (sys.executable, FAKE_GH))
    os.chmod(path, 0o755)
    set_gh(path, main_version)
    return path


def set_gh(gh, main_version):
    if main_version in ("fail", "hang"):
        text = main_version
    elif main_version.startswith("raw:"):
        text = main_version[4:]
    else:
        text = json.dumps({"name": "apb", "version": main_version, "repository": "https://github.com/hornof/apb"})
    with open(os.path.join(os.path.dirname(gh), "mode"), "w") as f:
        f.write(text)


def gh_calls(gh):
    path = os.path.join(os.path.dirname(gh), "calls.log")
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [json.loads(line) for line in f.read().splitlines()]


def plugin_root(installed):
    """A folder standing in for the installed plugin: its .claude-plugin/plugin.json gives the version."""
    d = tmp()
    os.makedirs(os.path.join(d, ".claude-plugin"))
    with open(os.path.join(d, ".claude-plugin", "plugin.json"), "w") as f:
        json.dump({"name": "apb", "version": installed, "repository": "https://github.com/hornof/apb"}, f)
    return d


def apb_project():
    d = tmp()
    os.makedirs(os.path.join(d, "docs"))
    with open(os.path.join(d, "docs", "MAP.md"), "w") as f:
        f.write("# map\n")
    return d


def git(cwd, *args):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=30,
                       env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
    if r.returncode:
        raise AssertionError("git %s: %s" % (" ".join(args), r.stderr))
    return r.stdout.strip()


def commit(cwd, name, text="x\n"):
    path = os.path.join(cwd, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    git(cwd, "add", name)
    git(cwd, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", name)


def apb_checkout(project=False):
    """A clone of a bare origin whose main looks like the apb repo (or, with project, an apb project).
    Returns (clone, origin)."""
    origin = os.path.join(tmp(), "origin.git")
    git(tmp(), "init", "-q", "--bare", "-b", "main", origin)
    seed = os.path.join(tmp(), "seed")
    git(tmp(), "clone", "-q", origin, seed)
    git(seed, "symbolic-ref", "HEAD", "refs/heads/main")
    if project:
        commit(seed, "docs/MAP.md", "# map\n")
    else:
        commit(seed, ".claude-plugin/plugin.json", json.dumps({"name": "apb", "version": "0.3.2"}))
        commit(seed, "hooks/apb-watch-start.py", "# the hook\n")
    git(seed, "push", "-q", "origin", "main")
    clone = os.path.join(tmp(), "apb")
    git(tmp(), "clone", "-q", origin, clone)
    return clone, origin


def push_to_origin(origin, n):
    """n new commits on origin's main, from another clone."""
    other = os.path.join(tmp(), "other")
    git(tmp(), "clone", "-q", origin, other)
    for i in range(n):
        commit(other, "later-%d.txt" % i)
    git(other, "push", "-q", "origin", "main")


def payload(event="SessionStart", **extra):
    p = {"session_id": "s1", "transcript_path": "/x.jsonl", "cwd": "/somewhere", "hook_event_name": event,
         "source": "startup"}
    p.update(extra)
    return p


def run(project, gh, installed="0.3.50", p=None, raw=None, timeout_arg=None):
    env = dict(os.environ)
    env.pop("CLAUDE_PROJECT_DIR", None)
    if project is not None:
        env["CLAUDE_PROJECT_DIR"] = project
    cmd = [sys.executable, SCRIPT, "--gh", gh, "--plugin-root", plugin_root(installed)]
    if timeout_arg is not None:
        cmd += ["--timeout", str(timeout_arg)]
    data = raw if raw is not None else json.dumps(p or payload()).encode()
    return subprocess.run(cmd, input=data, capture_output=True, env=env, cwd=tempfile.gettempdir(), timeout=60)


def run_compact(project, gh, **kw):
    """The hook at a session start after a compaction: in the apb repo, the one start where this hook,
    not the self-check, checks the checkout (#140)."""
    return run(project, gh, p=payload(source="compact"), **kw)


def origin_main(origin):
    """main on the bare origin: the oracle for where a pull must land."""
    return git(origin, "rev-parse", "main")


def note_of(r):
    """The note the hook gives Claude at session start, or None if it said nothing."""
    out = r.stdout.decode().strip()
    if not out:
        return None
    data = json.loads(out)
    hso = data["hookSpecificOutput"]
    assert hso["hookEventName"] == "SessionStart", hso
    return hso["additionalContext"]


class Clean(unittest.TestCase):
    def tearDown(self):
        while CREATED:
            shutil.rmtree(CREATED.pop(), ignore_errors=True)


# ---------------------------------------------------------------- comparing versions

def oracle_newer(a, b):
    """True if version a is newer than b, written apart from the hook: compare the dotted numbers
    one by one, a missing part counting as 0."""
    pa, pb = [int(x) for x in a.split(".")], [int(x) for x in b.split(".")]
    n = max(len(pa), len(pb))
    pa, pb = pa + [0] * (n - len(pa)), pb + [0] * (n - len(pb))
    for x, y in zip(pa, pb):
        if x != y:
            return x > y
    return False


class Versions(Clean):
    def test_newer_matches_the_oracle_both_ways(self):
        rng = random.Random(128)
        for _ in range(2000):
            a = ".".join(str(rng.randint(0, 12)) for _ in range(rng.choice([1, 2, 3, 3, 3])))
            b = ".".join(str(rng.randint(0, 12)) for _ in range(rng.choice([1, 2, 3, 3, 3])))
            self.assertEqual(version.newer(a, b), oracle_newer(a, b), (a, b))
            self.assertFalse(version.newer(a, b) and version.newer(b, a), (a, b))

    def test_numbers_not_text(self):
        self.assertTrue(version.newer("0.3.10", "0.3.9"))
        self.assertFalse(version.newer("0.3.9", "0.3.10"))
        self.assertFalse(version.newer("0.3.57", "0.3.57"))

    def test_unreadable_versions_are_never_newer(self):
        for bad in [None, "", "abc", "1.x.3", 5, ["0.3.57"]]:
            self.assertFalse(version.newer(bad, "0.3.50"), bad)
            self.assertFalse(version.newer("0.3.50", bad), bad)

    def test_the_repo_comes_from_the_manifest(self):
        self.assertEqual(version.repo_of_manifest({"repository": "https://github.com/hornof/apb"}), "hornof/apb")
        self.assertEqual(version.repo_of_manifest({"repository": "git@github.com:o/r.git"}), "o/r")
        self.assertEqual(version.repo_of_manifest({"repository": {"url": "https://github.com/o/r"}}), "o/r")
        self.assertEqual(version.repo_of_manifest({}), "hornof/apb")


# ---------------------------------------------------------------- the plugin at session start

class PluginAtStart(Clean):
    def test_an_older_plugin_says_so_as_information(self):
        # #195: a round runs on the version it started with, so the note says so and asks for nothing.
        project, gh = apb_project(), fake_gh("0.3.55")
        r = run(project, gh, installed="0.3.50")
        self.assertEqual(r.returncode, 0, r.stderr)
        note = note_of(r)
        self.assertIsNotNone(note)
        for part in ["0.3.50", "0.3.55", PLAYBOOK_SECTION, UPDATE_SCRIPT]:
            self.assertIn(part, note)
        for part in ["new session", UPDATE, UPDATE_PLUGIN]:
            self.assertNotIn(part, note)
        # It asked GitHub for main's manifest, in the repo the installed manifest names.
        calls = gh_calls(gh)
        self.assertEqual(len(calls), 1)
        self.assertIn("repos/hornof/apb/contents/.claude-plugin/plugin.json?ref=main", " ".join(calls[0]))

    def test_the_current_plugin_says_nothing(self):
        for installed, main in [("0.3.57", "0.3.57"), ("0.3.58", "0.3.57"), ("1.0.0", "0.9.99")]:
            r = run(apb_project(), fake_gh(main), installed=installed)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIsNone(note_of(r), (installed, main))
            self.assertEqual(r.stderr, b"")

    def test_random_versions_say_something_exactly_when_main_is_newer(self):
        rng = random.Random(1281)
        gh = fake_gh("0.0.0")
        for i in range(12):
            installed = "0.%d.%d" % (rng.randint(2, 4), rng.randint(0, 60))
            main = "0.%d.%d" % (rng.randint(2, 4), rng.randint(0, 60))
            set_gh(gh, main)
            note = note_of(run(apb_project(), gh, installed=installed))
            self.assertEqual(note is not None, oracle_newer(main, installed), (installed, main, note))

    def test_github_unreadable_says_nothing_and_never_gets_in_the_way(self):
        for mode in ["fail", "raw:not json", "raw:[]", 'raw:{"name": "apb"}', 'raw:{"version": "x.y"}']:
            r = run(apb_project(), fake_gh(mode))
            self.assertEqual(r.returncode, 0, (mode, r.stderr))
            self.assertIsNone(note_of(r), mode)

    def test_a_hanging_gh_is_stopped(self):
        t = time.time()
        r = run(apb_project(), fake_gh("hang"), timeout_arg=1)
        self.assertLess(time.time() - t, 15)
        self.assertEqual(r.returncode, 0)
        self.assertIsNone(note_of(r))

    def test_no_gh_at_all_says_nothing(self):
        r = run(apb_project(), "/no/such/gh")
        self.assertEqual(r.returncode, 0)
        self.assertIsNone(note_of(r))

    def test_works_in_the_apb_repo_too(self):
        clone, _ = apb_checkout()
        note = note_of(run(clone, fake_gh("0.3.55"), installed="0.3.50"))
        self.assertIn("0.3.55", note)

    def test_does_nothing_outside_an_apb_folder(self):
        d, gh = tmp(), fake_gh("9.9.9")
        r = run(d, gh)
        self.assertEqual(r.returncode, 0)
        self.assertIsNone(note_of(r))
        self.assertEqual(gh_calls(gh), [])  # not even a call to GitHub
        self.assertFalse(os.path.exists(os.path.join(d, ".apb")))

    def test_does_nothing_for_an_agent(self):
        gh = fake_gh("9.9.9")
        r = run(apb_project(), gh, p=payload(agent_id="a1", agent_type="apb:builder"))
        self.assertIsNone(note_of(r))
        self.assertEqual(gh_calls(gh), [])

    def test_bad_input_exits_0_quietly(self):
        for raw in [b"", b"not json", b"[]", b"{}"]:
            r = run(apb_project(), fake_gh("9.9.9"), raw=raw)
            self.assertEqual(r.returncode, 0, (raw, r.stderr))
        r = run(apb_project(), fake_gh("9.9.9"), raw=b"{}")
        self.assertIsNotNone(note_of(r))  # an empty payload is still the main session


# ---------------------------------------------------------------- the apb checkout at session start

class CheckoutAtStart(Clean):
    """In the apb repo this hook checks the checkout only after a compaction: at any other session
    start the self-check (apb-selfcheck.py) does, on its Version line (#140). So these run the hook
    with source "compact"."""

    def test_an_up_to_date_main_and_current_plugin_say_nothing(self):
        clone, _ = apb_checkout()
        r = run_compact(clone, fake_gh("0.3.57"), installed="0.3.57")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIsNone(note_of(r))

    def test_off_main_says_the_branch_and_how_to_switch_and_never_switches(self):
        clone, _ = apb_checkout()
        git(clone, "checkout", "-q", "-b", "map-stays-current")
        with open(os.path.join(clone, "work.txt"), "w") as f:
            f.write("uncommitted\n")
        note = note_of(run_compact(clone, fake_gh("0.3.57"), installed="0.3.57"))
        self.assertIsNotNone(note)
        for part in ["map-stays-current", "git switch main", "git pull"]:
            self.assertIn(part, note)
        self.assertLess(note.index("git switch main"), note.index("git pull"))
        self.assertEqual(git(clone, "branch", "--show-current"), "map-stays-current")
        with open(os.path.join(clone, "work.txt")) as f:
            self.assertEqual(f.read(), "uncommitted\n")

    def test_a_dirty_main_behind_origin_says_so_and_never_pulls(self):
        # Was "main behind origin says so and never pulls" (#128). Since #140 a clean, behind main is
        # pulled (SelfPull below); a checkout with uncommitted changes still gets the note and the ask.
        clone, origin = apb_checkout()
        before = git(clone, "rev-parse", "main")
        push_to_origin(origin, 2)  # the clone hasn't fetched: the hook must look for itself
        with open(os.path.join(clone, "hooks", "apb-watch-start.py"), "a") as f:
            f.write("# work in progress\n")
        note = note_of(run_compact(clone, fake_gh("0.3.57"), installed="0.3.57"))
        self.assertIsNotNone(note)
        self.assertIn("behind", note)
        self.assertIn("2 commits", note)
        self.assertIn("uncommitted", note)
        self.assertIn("git pull", note)
        self.assertNotIn("git switch", note)
        self.assertEqual(git(clone, "rev-parse", "main"), before)
        self.assertEqual(git(clone, "branch", "--show-current"), "main")

    def test_a_clean_main_behind_origin_is_pulled_after_a_compaction(self):
        # After a compaction the self-check doesn't run, so this hook pulls (#140).
        clone, origin = apb_checkout()
        before = git(clone, "rev-parse", "main")
        push_to_origin(origin, 2)
        note = note_of(run_compact(clone, fake_gh("0.3.57"), installed="0.3.57"))
        self.assertEqual(git(clone, "rev-parse", "main"), origin_main(origin))
        self.assertIn("pulled", note)
        self.assertIn(before[:7], note)
        self.assertIn(origin_main(origin)[:7], note)
        self.assertNotIn("To update", note)

    def test_at_startup_the_checkout_is_left_to_the_self_check(self):
        # The self-check runs at the same session start and owns the checkout's Version line, so this
        # hook neither says it nor pulls: two hooks fetching and pulling at once would race (#140).
        clone, origin = apb_checkout()
        before = git(clone, "rev-parse", "main")
        push_to_origin(origin, 2)
        for source in ["startup", "resume", "clear"]:
            self.assertIsNone(note_of(run(clone, fake_gh("0.3.57"), installed="0.3.57",
                                          p=payload(source=source))), source)
        self.assertEqual(git(clone, "rev-parse", "main"), before)
        self.assertEqual(git(clone, "rev-parse", "refs/remotes/origin/main"), before, "not even a fetch")

    def test_ahead_of_origin_is_not_behind(self):
        clone, _ = apb_checkout()
        commit(clone, "local.txt")
        self.assertIsNone(note_of(run_compact(clone, fake_gh("0.3.57"), installed="0.3.57")))

    def test_off_main_with_main_behind_says_switch_then_pull(self):
        clone, origin = apb_checkout()
        git(clone, "checkout", "-q", "-b", "old")
        push_to_origin(origin, 1)
        note = note_of(run_compact(clone, fake_gh("0.3.57"), installed="0.3.57"))
        self.assertIn("`old`", note)
        self.assertIn("git switch main", note)
        self.assertIn("git pull", note)

    def test_a_detached_head_is_off_main(self):
        clone, _ = apb_checkout()
        git(clone, "checkout", "-q", "--detach")
        note = note_of(run_compact(clone, fake_gh("0.3.57"), installed="0.3.57"))
        self.assertIn("git switch main", note)

    def test_plugin_and_checkout_both_said_in_one_note(self):
        clone, _ = apb_checkout()
        git(clone, "checkout", "-q", "-b", "map-stays-current")
        note = note_of(run_compact(clone, fake_gh("0.3.55"), installed="0.3.50"))
        for part in ["0.3.50", "0.3.55", UPDATE_SCRIPT, "map-stays-current", "git switch main"]:
            self.assertIn(part, note)

    def test_a_linked_worktree_is_left_alone(self):
        # Claude Code makes worktrees on their own branches on purpose; "git switch main" fails there.
        clone, _ = apb_checkout()
        wt = os.path.join(tmp(), "wt")
        git(clone, "worktree", "add", "-q", "-b", "worktree-agent-1", wt)
        self.assertIsNone(note_of(run_compact(wt, fake_gh("0.3.57"), installed="0.3.57")))

    def test_an_apb_project_on_a_branch_is_not_checked(self):
        # The checkout check is for the apb repo only; a project's branches are its own business.
        clone, _ = apb_checkout(project=True)
        git(clone, "checkout", "-q", "-b", "feature")
        self.assertIsNone(note_of(run_compact(clone, fake_gh("0.3.57"), installed="0.3.57")))

    def test_no_origin_says_nothing_about_the_checkout(self):
        clone, _ = apb_checkout()
        git(clone, "remote", "remove", "origin")
        self.assertIsNone(note_of(run_compact(clone, fake_gh("0.3.57"), installed="0.3.57")))


def old_branch(clone, name="map-stays-current", manifest=None):
    """Check out a branch made before hooks/ existed: only an old plugin.json, no hooks/ folder."""
    git(clone, "checkout", "-q", "--orphan", name)
    git(clone, "rm", "-rq", "--cached", ".")
    shutil.rmtree(os.path.join(clone, "hooks"))
    os.remove(os.path.join(clone, ".claude-plugin", "plugin.json"))
    commit(clone, ".claude-plugin/plugin.json",
           manifest if manifest is not None else json.dumps({"name": "apb", "version": "0.3.2"}))


class OldBranchAtStart(Clean):
    """The card's own case (review of #137): the checkout is on a branch from before hooks/ existed, so
    the folder rule other hooks use doesn't see the apb repo. main still says it is the apb repo."""

    def test_the_cards_case_says_the_branch_and_the_plugin(self):
        clone, _ = apb_checkout()
        old_branch(clone)
        self.assertFalse(os.path.exists(os.path.join(clone, "hooks")))
        note = note_of(run(clone, fake_gh("0.3.55"), installed="0.3.50"))
        self.assertIsNotNone(note)
        for part in ["map-stays-current", "git switch main", "git pull", "0.3.50", "0.3.55", UPDATE_SCRIPT]:
            self.assertIn(part, note)
        self.assertEqual(git(clone, "branch", "--show-current"), "map-stays-current")

    def test_the_cards_case_on_the_current_plugin_still_says_the_branch(self):
        clone, _ = apb_checkout()
        old_branch(clone)
        note = note_of(run(clone, fake_gh("0.3.57"), installed="0.3.57"))
        self.assertIn("map-stays-current", note)
        self.assertNotIn(UPDATE, note)

    def test_a_repo_whose_main_is_not_apb_says_nothing(self):
        # Another plugin's repo: main has the hook file but names another plugin.
        clone, _ = apb_checkout()
        with open(os.path.join(clone, ".claude-plugin", "plugin.json"), "w") as f:
            json.dump({"name": "other"}, f)
        git(clone, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "other")
        git(clone, "push", "-q", "origin", "main")
        old_branch(clone, "feature", manifest=json.dumps({"name": "other"}))
        gh = fake_gh("9.9.9")
        self.assertIsNone(note_of(run(clone, gh)))
        self.assertEqual(gh_calls(gh), [])

    def test_a_repo_whose_main_has_no_hook_file_says_nothing(self):
        clone, _ = apb_checkout()
        git(clone, "rm", "-rq", "hooks")
        git(clone, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "no hooks")
        git(clone, "push", "-q", "origin", "main")
        git(clone, "checkout", "-q", "-b", "feature")
        gh = fake_gh("9.9.9")
        self.assertIsNone(note_of(run(clone, gh)))
        self.assertEqual(gh_calls(gh), [])


# ---------------------------------------------------------------- pulling a clean, behind main (#140)

class Scenario:
    """An apb checkout in one state. The bare origin is the independent oracle: after the check, local
    main must be origin's main (a pull) or exactly what it was (no pull), whatever the check said.

    behind: commits on origin's main the clone doesn't have; ahead: local commits on main;
    dirty: None, "unstaged" (a change to a tracked file) or "staged" (a new file added);
    untracked: None, "harmless" (a file the pull doesn't touch) or "conflict" (a file the pulled
    commits also create); branch: "main", "other" or "detached"; online: False makes origin
    unreachable after a fetch, so origin/main is known but the hook's own fetch fails."""

    def __init__(self, behind=0, ahead=0, dirty=None, untracked=None, branch="main", online=True):
        self.clone, self.origin = apb_checkout()
        for i in range(ahead):
            commit(self.clone, "local-%d.txt" % i)
        if behind:
            push_to_origin(self.origin, behind)
        if not online:
            git(self.clone, "fetch", "-q", "origin")
            git(self.clone, "remote", "set-url", "origin", os.path.join(tmp(), "gone.git"))
        if branch == "other":
            git(self.clone, "checkout", "-q", "-b", "other")
        elif branch == "detached":
            git(self.clone, "checkout", "-q", "--detach")
        self.files = {}
        if dirty == "unstaged":
            self.write("hooks/apb-watch-start.py", "# the hook, being edited\n")
        elif dirty == "staged":
            self.write("staged.txt", "staged\n")
            git(self.clone, "add", "staged.txt")
        if untracked == "harmless":
            self.write("notes.txt", "my notes\n")
        elif untracked == "conflict":
            self.write("later-0.txt", "mine, not origin's\n")
        self.state = dict(behind=behind, ahead=ahead, dirty=dirty, untracked=untracked, branch=branch,
                          online=online)
        self.main_before = git(self.clone, "rev-parse", "main")
        self.head_before = self.head()
        self.status_before = git(self.clone, "status", "--porcelain")

    def write(self, name, text):
        with open(os.path.join(self.clone, name), "w") as f:
            f.write(text)
        self.files[name] = text

    def head(self):
        r = subprocess.run(["git", "symbolic-ref", "-q", "HEAD"], cwd=self.clone, capture_output=True, text=True,
                           timeout=30)
        return r.stdout.strip() or git(self.clone, "rev-parse", "HEAD")

    def should_pull(self):
        """The rule, written apart from the hook: pull only a plain fast-forward of a clean main."""
        s = self.state
        return (s["branch"] == "main" and s["online"] and s["behind"] > 0 and s["ahead"] == 0
                and s["dirty"] is None and s["untracked"] != "conflict")

    def should_ask(self):
        s = self.state
        return s["branch"] != "main" or (s["behind"] > 0 and not self.should_pull())

    def check(self, installed="0.3.2", timeout=10):
        return version.checkout_check(self.clone, timeout, installed)


def push_to_origin_bumping(origin, n, bump):
    other = os.path.join(tmp(), "other")
    git(tmp(), "clone", "-q", origin, other)
    for i in range(n):
        commit(other, "later-%d.txt" % i)
    commit(other, ".claude-plugin/plugin.json", json.dumps({"name": "apb", "version": bump}))
    git(other, "push", "-q", "origin", "main")


class SelfPull(Clean):
    """The card's "Done when": a clean, behind checkout pulls (both the hook's message and the repo
    say so); a dirty, ahead, diverged, off-main or offline one doesn't, and gets the ask."""

    def assert_outcome(self, sc, ask, done):
        s = sc.state
        main_after = git(sc.clone, "rev-parse", "main")
        if sc.should_pull():
            self.assertEqual(main_after, origin_main(sc.origin), s)
            self.assertIsNone(ask, s)
            self.assertIsNotNone(done, s)
            self.assertIn(sc.main_before[:7], done)
            self.assertIn(main_after[:7], done)
        else:
            self.assertEqual(main_after, sc.main_before, s)
            self.assertIsNone(done, s)
            self.assertEqual(ask is not None, sc.should_ask(), (s, ask))
        # Uncommitted work is never touched, pull or not.
        self.assertEqual(sc.head(), sc.head_before, s)
        for name, text in sc.files.items():
            with open(os.path.join(sc.clone, name)) as f:
                self.assertEqual(f.read(), text, (s, name))
        if not sc.should_pull():
            self.assertEqual(git(sc.clone, "status", "--porcelain"), sc.status_before, s)

    def test_a_clean_behind_main_is_pulled(self):
        sc = Scenario(behind=3)
        ask, done = sc.check()
        self.assert_outcome(sc, ask, done)
        self.assertEqual(git(sc.clone, "rev-parse", "main"), origin_main(sc.origin))
        self.assertIn("3 commits", done)

    def test_a_harmless_untracked_file_does_not_stop_the_pull(self):
        # Untracked files don't count as uncommitted work: a fast-forward never changes or removes one.
        sc = Scenario(behind=1, untracked="harmless")
        self.assert_outcome(sc, *sc.check())
        self.assertEqual(git(sc.clone, "rev-parse", "main"), origin_main(sc.origin))

    def test_an_untracked_file_the_pull_would_overwrite_stops_it(self):
        sc = Scenario(behind=1, untracked="conflict")
        ask, done = sc.check()
        self.assert_outcome(sc, ask, done)
        self.assertIn("git pull", ask)

    def test_uncommitted_changes_stop_the_pull(self):
        for dirty in ["unstaged", "staged"]:
            sc = Scenario(behind=2, dirty=dirty)
            ask, done = sc.check()
            self.assert_outcome(sc, ask, done)
            self.assertIn("uncommitted", ask)
            self.assertIn("git pull", ask)

    def test_local_commits_stop_the_pull(self):
        sc = Scenario(behind=2, ahead=1)  # diverged
        ask, done = sc.check()
        self.assert_outcome(sc, ask, done)
        self.assertIn("1 local commit", ask)
        self.assertIn("git pull", ask)

    def test_ahead_only_has_nothing_to_pull(self):
        sc = Scenario(ahead=2)
        self.assertEqual(sc.check(), (None, None))
        self.assert_outcome(sc, None, None)

    def test_off_main_is_never_pulled_or_switched(self):
        for branch in ["other", "detached"]:
            sc = Scenario(behind=2, branch=branch)
            ask, done = sc.check()
            self.assert_outcome(sc, ask, done)
            self.assertIn("git switch main", ask)

    def test_offline_does_not_pull_and_asks(self):
        sc = Scenario(behind=2, online=False)
        ask, done = sc.check()
        self.assert_outcome(sc, ask, done)
        self.assertIn("fetch", ask)
        self.assertIn("git pull", ask)

    def test_a_hanging_origin_is_stopped_and_asks(self):
        # A remote that never answers (no network, an ssh prompt): the fetch's time limit stops it.
        sc = Scenario(behind=1, online=False)
        hang = os.path.join(tmp(), "hang-ssh")
        with open(hang, "w") as f:
            f.write("#!/bin/sh\nexec sleep 30\n")
        os.chmod(hang, 0o755)
        git(sc.clone, "remote", "set-url", "origin", "ssh://example.invalid/apb.git")
        old = os.environ.get("GIT_SSH_COMMAND")
        os.environ["GIT_SSH_COMMAND"] = hang
        try:
            t = time.time()
            ask, done = sc.check(timeout=1)
            self.assertLess(time.time() - t, 10)
        finally:
            if old is None:
                os.environ.pop("GIT_SSH_COMMAND", None)
            else:
                os.environ["GIT_SSH_COMMAND"] = old
        self.assert_outcome(sc, ask, done)
        self.assertIn("git pull", ask)

    def test_a_linked_worktree_is_never_pulled(self):
        # The pull runs only in the checkout the hook reads, and never in a builder's worktree.
        sc = Scenario(behind=2)
        wt = os.path.join(tmp(), "wt")
        git(sc.clone, "worktree", "add", "-q", "-b", "worktree-agent-1", wt)
        wt_head = git(wt, "rev-parse", "HEAD")
        self.assertEqual(version.checkout_check(wt, 10, "0.3.2"), (None, None))
        self.assertEqual(git(sc.clone, "rev-parse", "main"), sc.main_before)
        self.assertEqual(git(wt, "rev-parse", "HEAD"), wt_head)

    def test_a_pull_that_brings_a_newer_plugin_says_so_as_information(self):
        # #195: the running plugin is older than the checkout; that is said, but nothing is asked.
        clone, origin = apb_checkout()
        before = git(clone, "rev-parse", "main")
        push_to_origin_bumping(origin, 1, "0.3.70")
        ask, done = version.checkout_check(clone, 10, "0.3.66")
        self.assertEqual(git(clone, "rev-parse", "main"), origin_main(origin))
        self.assertIn(before[:7], done)
        self.assertIsNone(ask)
        for part in ["0.3.70", "0.3.66", PLAYBOOK_SECTION]:
            self.assertIn(part, done)
        for part in ["new session", UPDATE]:
            self.assertNotIn(part, done)

    def test_a_pull_that_brings_a_newer_plugin_leaves_the_update_to_the_plugin_note(self):
        # Review of #155: GitHub's main and the pulled checkout name the same version, so when the
        # plugin note already says to update, the checkout's line doesn't say it again.
        clone, origin = apb_checkout()
        push_to_origin_bumping(origin, 1, "0.3.70")
        ask, done = version.checkout_check(clone, 10, "0.3.66", "0.3.70")
        self.assertIsNone(ask)
        self.assertIsNotNone(done)

    def test_after_a_compaction_the_note_says_the_versions_once_as_information(self):
        # #195: no new session and no update commands, even after a compaction; the hand-off a compaction
        # brings comes at the next merge's wake (Round), never mid-card.
        clone, origin = apb_checkout()
        push_to_origin_bumping(origin, 2, "0.3.70")
        note = note_of(run_compact(clone, fake_gh("0.3.70"), installed="0.3.66"))
        self.assertEqual(git(clone, "rev-parse", "main"), origin_main(origin))
        self.assertIn("pulled", note)
        self.assertEqual(note.count("0.3.66"), 1, note)
        self.assertNotIn(UPDATE, note)
        self.assertNotIn("new session", note)

    def test_a_pull_that_keeps_the_plugin_version_says_nothing_about_it(self):
        clone, origin = apb_checkout()
        push_to_origin_bumping(origin, 1, "0.3.66")
        ask, done = version.checkout_check(clone, 10, "0.3.66")
        self.assertIsNone(ask)
        self.assertIsNotNone(done)

    def test_random_states_pull_exactly_when_it_is_a_clean_fast_forward(self):
        # Property: over random combinations of the states, main moves to origin's main exactly when
        # the oracle's rule says so, and uncommitted work is never touched either way.
        rng = random.Random(140)
        # The pulls are rare in a uniform sample, so both kinds of pull start the set.
        cases = {(1, 0, None, None, "main", True), (3, 0, None, "harmless", "main", True)}
        while len(cases) < 26:
            behind = rng.choice([0, 1, 3])
            cases.add((behind, rng.choice([0, 0, 1]), rng.choice([None, None, "unstaged", "staged"]),
                       rng.choice([None, "harmless", "conflict"]) if behind else rng.choice([None, "harmless"]),
                       rng.choice(["main", "main", "main", "other", "detached"]), rng.choice([True, True, False])))
        pulled = 0
        for behind, ahead, dirty, untracked, branch, online in sorted(cases, key=repr):
            sc = Scenario(behind, ahead, dirty, untracked, branch, online)
            self.assert_outcome(sc, *sc.check())
            pulled += sc.should_pull()
            shutil.rmtree(sc.clone, ignore_errors=True)
        self.assertGreater(pulled, 0, "the sample must hold some pulls")

    def test_the_selfcheck_and_this_hook_never_both_check_the_checkout(self):
        # Two hooks fetching and pulling at once would race. For each session start, exactly one of
        # them checks the apb checkout. "theirs" comes from running apb-selfcheck.py the way Claude Code
        # does, with that payload: it checked the checkout if its block has a Version line.
        clone, _ = apb_checkout()
        for source in ["startup", "resume", "clear", "compact"]:
            p = payload(source=source, cwd=clone)
            ours = version.checks_checkout(p, clone)
            theirs = "Version:" in (selfcheck_context(clone, p) or "")
            self.assertNotEqual(ours, theirs, source)


def selfcheck_context(project, p):
    """What apb-selfcheck.py gives Claude for payload p in project, or None. GitHub is a gh that isn't
    there and no watcher waits, so the checks are quick (and red); only whether it ran matters."""
    env = dict(os.environ, CLAUDE_PROJECT_DIR=project, APB_WATCHERS_DIR=tmp())
    r = subprocess.run([sys.executable, os.path.join(HERE, "apb-selfcheck.py"), "--gh", "/no/such/gh",
                        "--plugin-root", plugin_root("0.3.57"), "--home", tmp(), "--root-pid", str(os.getpid()),
                        "--wait", "0", "--timeout", "5"], input=json.dumps(p).encode(), capture_output=True,
                       env=env, cwd=tempfile.gettempdir(), timeout=120)
    out = r.stdout.decode().strip()
    return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out else None


# ---------------------------------------------------------------- after a merge to main

def report(merge=True):
    lines = ["12:00:00 apb-watch (o/r):"]
    lines.append("GitHub: PR #3 merged: x" if merge else "GitHub: Issue #25: 1 new comment (Coordination)")
    return "\n".join(lines)


class AtAWake(Clean):
    def wake(self, project, gh, out, session="s1", installed="0.3.50"):
        # One plugin folder per version: the note names the update script inside it (#162).
        roots = self.__dict__.setdefault("roots", {})
        root = roots.setdefault(installed, plugin_root(installed))
        return version.wake_note(project, session, out, gh=gh, root=root, timeout=10)

    def test_a_merge_with_an_older_plugin_says_so_again(self):
        project, gh = apb_project(), fake_gh("0.3.55")
        run(project, gh, installed="0.3.50")  # said at session start
        note = self.wake(project, gh, report(merge=True))
        for part in ["0.3.50", "0.3.55", UPDATE_SCRIPT]:
            self.assertIn(part, note)
        self.assertIn(note, self.wake(project, gh, report(merge=True)))  # every merge, while it's older

    def test_with_a_card_in_todo_the_next_card_starts_in_this_session(self):
        # #195 (change 1, 3): the wake doesn't ask for the update while Todo has a card.
        project, gh = apb_project(), fake_gh("0.3.55")
        run(project, gh, installed="0.3.50")
        note = self.wake(project, gh, report(merge=True))
        todo_card = note[note.index("Todo has another card"):note.index("Todo is empty")]
        self.assertIn("start its builder now, in this session", todo_card)
        self.assertIn("don't update the plugin", todo_card)
        self.assertNotIn("new session", note)
        self.assertIn(PLAYBOOK_SECTION, note)

    def test_with_todo_empty_the_update_runs_once_and_names_the_grooming_message(self):
        # #195 (change 3, 5): after the round's last merge, the update, with no --next.
        project, gh = apb_project(), fake_gh("0.3.55")
        root = plugin_root("0.3.50")
        note = version.wake_note(project, "s1", report(merge=True), gh=gh, root=root, timeout=10)
        empty = note[note.index("Todo is empty"):]
        self.assertIn("`python3 %s`" % os.path.join(root, "scripts", "plugin-update.py"), empty)
        self.assertIn("grooming message", empty)

    def test_the_wake_has_the_orchestrator_update_the_plugin_itself(self):
        # #162: the orchestrator runs the update; the human only opens the new session.
        project, gh = apb_project(), fake_gh("0.3.55")
        root = plugin_root("0.3.50")
        note = version.wake_note(project, "s1", report(merge=True), gh=gh, root=root, timeout=10)
        self.assertIn("python3 %s" % os.path.join(root, "scripts", "plugin-update.py"), note)
        self.assertIn("yourself", note)
        # Review fix 1 on #163: the Bash tool's default 2 minutes would stop a slow update.
        self.assertIn("`timeout` set to 600000", note)
        self.assertIn("last line", note)
        # The human isn't handed the commands: the script hands them over only when the update fails.
        self.assertNotIn(UPDATE, note)
        self.assertNotIn(UPDATE_PLUGIN, note)
        self.assertNotIn("1 thing for you to do", note)

    def test_a_merge_on_the_current_plugin_says_nothing(self):
        project, gh = apb_project(), fake_gh("0.3.57")
        self.assertEqual(self.wake(project, gh, report(merge=True), installed="0.3.57"), "")

    def test_a_wake_without_a_merge_does_not_repeat_what_was_said(self):
        project, gh = apb_project(), fake_gh("0.3.55")
        run(project, gh, installed="0.3.50")
        self.assertEqual(self.wake(project, gh, report(merge=False)), "")

    def test_a_wake_without_a_merge_says_a_version_not_yet_said(self):
        # main moved on since the session last heard (the version bump lands just after a merge).
        project, gh = apb_project(), fake_gh("0.3.55")
        run(project, gh, installed="0.3.50")
        set_gh(gh, "0.3.56")
        note = self.wake(project, gh, report(merge=False))
        self.assertIn("0.3.56", note)
        self.assertEqual(self.wake(project, gh, report(merge=False)), "")  # said once

    def test_another_session_has_its_own_record(self):
        project, gh = apb_project(), fake_gh("0.3.55")
        run(project, gh, installed="0.3.50")
        self.assertIn("0.3.55", self.wake(project, gh, report(merge=False), session="s2"))

    def test_github_unreadable_at_a_wake_says_nothing(self):
        project = apb_project()
        self.assertEqual(self.wake(project, fake_gh("fail"), report(merge=True)), "")


def commit_at(cwd, name, when, text="x\n"):
    """A commit of name on the checked-out branch, its committer date set to epoch seconds when."""
    path = os.path.join(cwd, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    git(cwd, "add", name)
    env = dict(os.environ, GIT_COMMITTER_DATE="@%d +0000" % when, GIT_AUTHOR_DATE="@%d +0000" % when)
    r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", name],
                       cwd=cwd, capture_output=True, text=True, timeout=30, env=env)
    if r.returncode:
        raise AssertionError(r.stderr)


class Round(Clean):
    """#195: a round runs in one session. The wake after a merge names the files this session runs that
    merges since it started changed (change 2's check), and after a compaction it hands off (change 4)."""

    def setUp(self):
        self.clone, self.origin = apb_checkout()
        self.other = os.path.join(tmp(), "other")
        git(tmp(), "clone", "-q", self.origin, self.other)
        self.started = int(time.time()) + 1000  # after the seed commits apb_checkout made
        version.record_round(self.clone, "s1", "startup", now=self.started)
        self.gh, self.root = fake_gh("0.3.55"), plugin_root("0.3.50")

    def wake(self, merge=True, session="s1"):
        return version.wake_note(self.clone, session, report(merge=merge), gh=self.gh, root=self.root, timeout=10)

    def push(self):
        git(self.other, "push", "-q", "origin", "main")

    def test_session_run_files_merged_since_the_start_are_listed(self):
        commit_at(self.other, "hooks/apb-stop.py", self.started - 500)  # before the session: not listed
        commit_at(self.other, "agents/reviewer.md", self.started + 10)
        commit_at(self.other, "skills/apb-build/SKILL.md", self.started + 20)
        commit_at(self.other, "scripts/apb-watch.py", self.started + 30)
        commit_at(self.other, "hooks/test_apb_stop.py", self.started + 40)  # a test: not run by the session
        commit_at(self.other, "docs/playbook.md", self.started + 50)  # read, not run
        self.push()
        self.assertEqual(version.session_run_changes(self.clone, self.started, 10),
                         ["agents/reviewer.md", "scripts/apb-watch.py", "skills/apb-build/SKILL.md"])
        note = self.wake()
        for part in ["agents/reviewer.md", "scripts/apb-watch.py", "skills/apb-build/SKILL.md", "--next",
                     "one line", "hand off"]:
            self.assertIn(part, note)
        for part in ["hooks/apb-stop.py", "test_apb_stop", "playbook.md"]:
            self.assertNotIn(part, note)

    def test_a_merged_branch_counts_by_its_merge_time(self):
        # The branch's commit is older than the session; the merge into main is not (change 2: every merge
        # since the session started).
        git(self.other, "checkout", "-q", "-b", "issue-1-x")
        commit_at(self.other, "hooks/apb-stop.py", self.started - 500)
        git(self.other, "checkout", "-q", "main")
        env = dict(os.environ, GIT_COMMITTER_DATE="@%d +0000" % (self.started + 60),
                   GIT_AUTHOR_DATE="@%d +0000" % (self.started + 60))
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "merge", "-q", "--no-ff", "-m", "Merge",
                        "issue-1-x"], cwd=self.other, check=True, capture_output=True, timeout=30, env=env)
        self.push()
        self.assertEqual(version.session_run_changes(self.clone, self.started, 10), ["hooks/apb-stop.py"])

    def test_no_session_run_change_says_the_exception_does_not_apply(self):
        commit_at(self.other, "docs/playbook.md", self.started + 50)
        self.push()
        self.assertEqual(version.session_run_changes(self.clone, self.started, 10), [])
        note = self.wake()
        self.assertIn("No merge since this session started changed", note)
        self.assertNotIn("--next <", note)  # no hand-off for the exception

    def test_property_listed_exactly_when_run_by_the_session_and_merged_after_the_start(self):
        # Random files and times against an oracle written apart: a path is listed when it is under
        # hooks/, agents/, skills/ or scripts/, its name doesn't start with test_, and a commit on main
        # dated after the session started changed it.
        rng = random.Random(195)
        folders = ["hooks", "agents", "skills/apb-build", "scripts", "docs", "templates", ""]
        expected = set()
        for i in range(14):
            folder = rng.choice(folders)
            name = rng.choice(["test_x%d.py" % i, "f%d.py" % i, "g%d.md" % i])
            path = "/".join(p for p in (folder, name) if p)
            after = rng.random() < 0.6
            commit_at(self.other, path, self.started + (10 + i if after else -100 - i))
            if after and folder.split("/")[0] in ("hooks", "agents", "skills", "scripts") \
                    and not name.startswith("test_"):
                expected.add(path)
        self.push()
        self.assertEqual(version.session_run_changes(self.clone, self.started, 10), sorted(expected))

    def test_an_unknown_start_gives_none(self):
        self.assertIsNone(version.session_run_changes(self.clone, None, 10))
        self.assertIsNone(version.session_run_changes(tmp(), self.started, 10))  # not a git checkout

    def test_the_start_is_recorded_once_and_a_compaction_is_remembered(self):
        version.record_round(self.clone, "s1", "resume", now=self.started + 99)
        self.assertEqual(version.read_round(self.clone)["s1"]["started"], self.started)
        self.assertFalse(version.read_round(self.clone)["s1"].get("compacted"))
        version.record_round(self.clone, "s1", "compact", now=self.started + 200)
        state = version.read_round(self.clone)["s1"]
        self.assertEqual(state["started"], self.started)
        self.assertTrue(state["compacted"])

    def test_the_session_start_hook_records_the_round(self):
        project = apb_project()
        run(project, fake_gh("0.3.50"), installed="0.3.50", p=payload(session_id="s9"))
        self.assertIn("started", version.read_round(project)["s9"])
        run(project, fake_gh("0.3.50"), installed="0.3.50", p=payload(session_id="s9", source="compact"))
        self.assertTrue(version.read_round(project)["s9"]["compacted"])

    def test_after_a_compaction_the_merge_wake_hands_off(self):
        version.record_round(self.clone, "s1", "compact", now=self.started + 300)
        note = self.wake()
        for part in ["compacted", "hand off", "--next", "Todo is empty", PLAYBOOK_SECTION]:
            self.assertIn(part, note)
        self.assertNotIn("start its builder now", note)

    def test_after_a_compaction_the_merge_wake_hands_off_on_the_current_plugin_too(self):
        version.record_round(self.clone, "s1", "compact", now=self.started + 300)
        set_gh(self.gh, "0.3.50")
        note = self.wake()
        self.assertIn("compacted", note)
        self.assertIn(UPDATE_SCRIPT, note)

    def test_after_a_compaction_a_wake_without_a_merge_says_nothing_new(self):
        version.record_round(self.clone, "s1", "compact", now=self.started + 300)
        set_gh(self.gh, "0.3.50")
        self.assertEqual(self.wake(merge=False), "")

    def test_after_a_compaction_the_bump_wake_never_says_start_here(self):
        # Review fix 2 on #203: in the apb repo the Plugin X.Y.Z commit lands about a minute after the
        # merge. The merge wake says hand off; the next wake, without a merge, on main's new version, must
        # not then say "start its builder now, in this session".
        version.record_round(self.clone, "s1", "compact", now=self.started + 300)
        set_gh(self.gh, "0.3.50")  # the Plugin X.Y.Z commit hasn't landed yet: main equals this session
        merge_wake = self.wake(merge=True)
        self.assertIn("hand off at this merge", merge_wake)
        set_gh(self.gh, "0.3.51")  # the Plugin X.Y.Z commit lands
        bump_wake = self.wake(merge=False)
        self.assertNotIn("start its builder now", bump_wake)
        self.assertNotIn("Todo has another card", bump_wake)
        self.assertIn("compacted", bump_wake)
        self.assertIn("0.3.51", bump_wake)
        self.assertEqual(self.wake(merge=False), "")  # said once

    def test_a_session_that_has_not_compacted_never_hands_off_for_it(self):
        set_gh(self.gh, "0.3.50")
        self.assertEqual(self.wake(), "")  # the current plugin, no compaction: nothing to say


class WatcherWake(Clean):
    """End to end: the watcher hook wakes the orchestrator with a merge and the version note."""

    FAKE_WATCH = ('import sys\nprint("12:00:00 apb-watch (o/r):\\nGitHub: PR #3 merged: x", flush=True)\n')

    def wake(self, main_version):
        project = apb_project()
        watch = os.path.join(tmp(), "fake-watch.py")
        with open(watch, "w") as f:
            f.write(self.FAKE_WATCH)
        env = dict(os.environ, CLAUDE_PROJECT_DIR=project)
        p = {"session_id": "s1", "cwd": project, "hook_event_name": "PreToolUse", "tool_name": "Bash",
             "tool_input": {"command": "ls"}}
        return subprocess.run([sys.executable, WATCH_START, "--watch-script", watch, "--budget", "20",
                               "--grace", "2", "--backoff", "0", "--gh", fake_gh(main_version)],
                              input=json.dumps(p).encode(), capture_output=True, env=env,
                              cwd=tempfile.gettempdir(), timeout=60)

    def installed(self):
        with open(os.path.join(ROOT, ".claude-plugin", "plugin.json")) as f:
            return json.load(f)["version"]

    def test_the_wake_carries_the_note_when_main_is_newer(self):
        r = self.wake("999.0.0")
        self.assertEqual(r.returncode, 2, r.stderr)
        err = r.stderr.decode()
        self.assertIn("PR #3 merged", err)
        for part in ["999.0.0", self.installed(), UPDATE_SCRIPT]:
            self.assertIn(part, err)

    def test_the_wake_has_no_note_on_the_current_version(self):
        r = self.wake(self.installed())
        self.assertEqual(r.returncode, 2, r.stderr)
        err = r.stderr.decode()
        self.assertIn("PR #3 merged", err)
        self.assertNotIn(UPDATE, err)
        self.assertNotIn(UPDATE_SCRIPT, err)

    def test_the_wake_still_comes_when_github_fails(self):
        r = self.wake("fail")
        self.assertEqual(r.returncode, 2)
        self.assertIn("PR #3 merged", r.stderr.decode())


# ---------------------------------------------------------------- wiring

class Wiring(Clean):
    def test_session_start_runs_the_check_and_waits_for_it(self):
        with open(HOOKS_JSON, encoding="utf-8") as f:
            config = json.load(f)
        found = [h for g in config["hooks"]["SessionStart"] for h in g["hooks"]
                 if any(a.endswith("/hooks/apb-version.py") for a in h.get("args", []))]
        self.assertEqual(len(found), 1)
        hook = found[0]
        # Not async: its note must be in the context before Claude's first message.
        self.assertFalse(hook.get("async") or hook.get("asyncRewake"))
        self.assertGreaterEqual(hook["timeout"], 2 * version.TIMEOUT + 5)
        self.assertEqual(hook["args"][0], "${CLAUDE_PLUGIN_ROOT}/hooks/apb-version.py")

    def test_only_at_session_start(self):
        with open(HOOKS_JSON, encoding="utf-8") as f:
            config = json.load(f)
        for event, groups in config["hooks"].items():
            if event == "SessionStart":
                continue
            for g in groups:
                for h in g["hooks"]:
                    self.assertFalse(any("apb-version.py" in a for a in h.get("args", [])), event)

    def test_uses_the_shared_folder_rule(self):
        with open(SCRIPT, encoding="utf-8") as f:
            self.assertIn("from apb_folder import", f.read())


if __name__ == "__main__":
    unittest.main()
