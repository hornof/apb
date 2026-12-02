"""Tests for apb-update.py (#186): a project pulls apb's changes; apb keeps no list of projects.
Run from the repo root: python3 -m unittest discover -s scripts -t scripts

The card's proposal: each project records the apb version it last took (an `apb version:` line in its
CLAUDE.md); a project-side update step pulls in what changed since that version, as a PR in the project.
The script is that step's lookup. It reads the project's line and the installed plugin's version, finds
each version's commit on apb's main (the version bump commits, "Plugin 0.3.79 (#179)"), and prints:
- the apb PRs merged in between, one line each, with a link;
- each project file apb changed in between (templates/, and the setup steps in skills/setup/SKILL.md),
  with its diff;
- a last line, the verdict: nothing to take, or how many project files changed.
A project with no line gets a verdict that says to compare the templates directly and add the line.

A fake gh stands in (--gh): it answers each `gh api` endpoint from a routes file, fails, or hangs, and
records each call. Every run has a time limit. The oracle for "which PRs" and "which files" is computed
apart from the script, from the same fake history.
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
SCRIPT = os.path.join(HERE, "apb-update.py")
REPO = "hornof/apb"

FAKE_GH = r'''
import json, os, sys, time
here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "calls.log"), "a") as f:
    f.write(json.dumps(sys.argv[1:]) + "\n")
with open(os.path.join(here, "routes.json")) as f:
    routes = json.load(f)
endpoint = sys.argv[-1]
for key, answer in routes:
    if key in endpoint:
        if answer == "fail":
            sys.exit("gh: HTTP 500")
        if answer == "hang":
            time.sleep(60)
        sys.stdout.write(answer if isinstance(answer, str) else json.dumps(answer))
        sys.exit(0)
sys.exit("gh: HTTP 404 " + endpoint)
'''

CREATED = []


def tmp():
    d = tempfile.mkdtemp()
    CREATED.append(d)
    return d


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


update = load("apb_update_under_test", SCRIPT)


def sha(version):
    return "sha-" + version.replace(".", "-")


def history(n, start=60, rng=None, project_every=3):
    """A fake apb main: n version bumps from 0.3.<start>, newest first, as GitHub lists commits. Each
    version i came from PR #(100+i); every project_every-th PR touched a template, the others a hook.
    Returns (bumps, prs) where prs maps version -> (pr number, files it touched)."""
    rng = rng or random.Random(186)
    bumps, prs = [], {}
    for i in range(n):
        v = "0.3.%d" % (start + i)
        number = 100 + i
        if i % project_every == 0:
            files = [rng.choice(["templates/ci-template.yml", "templates/CLAUDE-template.md",
                                 "skills/setup/SKILL.md", "skills/cards/SKILL.md",
                                 "templates/gitignore-template"])]
        else:
            files = [rng.choice(["hooks/apb-stop.py", "docs/playbook.md", "agents/builder.md",
                                 "skills/build/SKILL.md", "README.md", "skills/tdd/SKILL.md"])]
        prs[v] = (number, files)
        bumps.append({"sha": sha(v), "commit": {"message": "Plugin %s (#%d)" % (v, number)}})
    bumps.reverse()
    return bumps, prs


def compare_answer(prs, frm, to):
    """GitHub's compare of frm...to: the merge commits and the changed files of each PR after frm."""
    commits, files = [], {}
    for v, (number, touched) in prs.items():
        if update.newer(v, frm) and not update.newer(v, to):
            commits.append({"commit": {"message": "Merge pull request #%d from hornof/b%d\n\nCard %d title"
                                                  % (number, number, number)}})
            commits.append({"commit": {"message": "Plugin %s (#%d)" % (v, number)}})
            for path in touched:
                files[path] = {"filename": path, "status": "modified", "patch": "@@ -1 +1 @@\n-old %s\n+new %s"
                               % (number, number)}
    return {"commits": commits, "files": list(files.values())}


def oracle(prs, frm, to):
    """(PR numbers, project files) changed after frm up to to, computed apart from the script."""
    numbers, paths = [], set()
    for v, (number, touched) in prs.items():
        parts = [int(x) for x in v.split(".")]
        if [int(x) for x in frm.split(".")] < parts <= [int(x) for x in to.split(".")]:
            numbers.append(number)
            for p in touched:
                if p.startswith("templates/") or p in ("skills/setup/SKILL.md", "skills/cards/SKILL.md"):
                    paths.add(p)
    return sorted(numbers), sorted(paths)


def fake_gh(routes):
    d = tmp()
    path = os.path.join(d, "gh")
    with open(path, "w") as f:
        f.write("#!%s\n%s" % (sys.executable, FAKE_GH))
    os.chmod(path, 0o755)
    with open(os.path.join(d, "routes.json"), "w") as f:
        json.dump(routes, f)
    return path


def gh_calls(gh):
    path = os.path.join(os.path.dirname(gh), "calls.log")
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [json.loads(line) for line in f.read().splitlines()]


def routes_for(bumps, prs, frm, to, page_size=100):
    pages = [bumps[i:i + page_size] for i in range(0, len(bumps), page_size)] or [[]]
    routes = [["compare/%s...%s" % (sha(frm), sha(to)), compare_answer(prs, frm, to)]]
    for i, page in enumerate(pages):
        routes.append(["&page=%d" % (i + 1), page])
    routes.append(["&page=", []])
    return routes


def plugin_root(installed):
    d = tmp()
    os.makedirs(os.path.join(d, ".claude-plugin"))
    with open(os.path.join(d, ".claude-plugin", "plugin.json"), "w") as f:
        json.dump({"name": "apb", "version": installed, "repository": "https://github.com/%s" % REPO}, f)
    return d


def project(line="- apb version: 0.3.62"):
    d = tmp()
    os.makedirs(os.path.join(d, "docs"))
    with open(os.path.join(d, "docs", "MAP.md"), "w") as f:
        f.write("# map\n")
    with open(os.path.join(d, "CLAUDE.md"), "w") as f:
        f.write("# Repo rules (apb)\n## Rules\n- coordination: #3\n%s\n- Tests first.\n" % (line or ""))
    return d


def run(folder, gh, installed, *extra, timeout_arg=None):
    cmd = [sys.executable, SCRIPT, "--project", folder, "--gh", gh, "--plugin-root", plugin_root(installed)]
    if timeout_arg is not None:
        cmd += ["--timeout", str(timeout_arg)]
    cmd += list(extra)
    return subprocess.run(cmd, capture_output=True, text=True, timeout=60, cwd=tempfile.gettempdir())


class Clean(unittest.TestCase):
    def tearDown(self):
        while CREATED:
            shutil.rmtree(CREATED.pop(), ignore_errors=True)


class VersionLine(Clean):
    """The project's `apb version:` line, read the same way the session-start check reads it."""

    def test_the_forms_it_reads(self):
        for text, want in [("- apb version: 0.3.62", "0.3.62"),
                           ("apb version: 0.3.62", "0.3.62"),
                           ("- **apb version:** 0.3.62", "0.3.62"),
                           ("- apb version: `0.3.62`", "0.3.62"),
                           ("* APB version: 1.0.0 (set up 2026-12-01)", "1.0.0"),
                           ("# rules\n- coordination: #3\n- apb version: 0.4.1\n- other", "0.4.1")]:
            self.assertEqual(update.recorded_version(text), want, text)

    def test_what_is_not_a_version_line(self):
        for text in ["", None, 7, "apb version:", "apb version: soon", "> apb version: 0.3.62",
                     "the apb version: 0.3.62 line comes later", "apb: 0.3.62", "- apb version: <version>"]:
            self.assertIsNone(update.recorded_version(text), text)

    def test_round_trip_for_random_versions(self):
        rng = random.Random(1861)
        for _ in range(300):
            v = ".".join(str(rng.randint(0, 99)) for _ in range(rng.choice([2, 3, 3, 4])))
            deco = rng.choice(["- apb version: %s", "- **apb version:** %s", "apb version: `%s`", "+ apb version: %s"])
            text = "intro\n" + deco % v + "\nmore\n"
            self.assertEqual(update.recorded_version(text), v)

    def test_the_session_start_check_reads_the_same_line(self):
        version = load("apb_version_for_update", os.path.join(ROOT, "hooks", "apb-version.py"))
        for text in ["- apb version: 0.3.62", "- **apb version:** `1.2.3`", "nothing", "> apb version: 0.3.1"]:
            self.assertEqual(version.recorded_version(text), update.recorded_version(text), text)


class BumpCommits(Clean):
    def test_reads_version_and_pr_from_each_bump_commit(self):
        commits = [{"sha": "a", "commit": {"message": "Plugin 0.3.79 (#179)"}},
                   {"sha": "b", "commit": {"message": "Plugin 0.3.78 (#178)\n\nbody"}},
                   {"sha": "c", "commit": {"message": "Raise the version by hand"}},
                   {"sha": "d", "commit": {"message": "Plugin 0.3.77"}},
                   "junk", {"sha": "e"}]
        self.assertEqual(update.bumps_of(commits), {"0.3.79": ("a", 179), "0.3.78": ("b", 178), "0.3.77": ("d", None)})

    def test_titles_come_from_merge_commits(self):
        commits = [{"commit": {"message": "Merge pull request #179 from hornof/x\n\nLoose follow-ups (Card #173)"}},
                   {"commit": {"message": "Plugin 0.3.79 (#179)"}},
                   {"commit": {"message": "A squashed change (#180)"}}]
        self.assertEqual(update.titles_of(commits), {179: "Loose follow-ups (Card #173)", 180: "A squashed change"})


class Report(Clean):
    def test_behind_lists_the_prs_and_the_project_files_with_their_diffs(self):
        bumps, prs = history(12)
        gh = fake_gh(routes_for(bumps, prs, "0.3.62", "0.3.71"))
        r = run(project("- apb version: 0.3.62"), gh, "0.3.71")
        self.assertEqual(r.returncode, 0, r.stderr)
        numbers, paths = oracle(prs, "0.3.62", "0.3.71")
        out = r.stdout
        self.assertIn("0.3.62", out.splitlines()[0])
        self.assertIn("0.3.71", out.splitlines()[0])
        for n in numbers:
            self.assertIn("https://github.com/%s/pull/%d" % (REPO, n), out)
            self.assertIn("Card %d title" % n, out)
        for n in range(100, 112):
            if n not in numbers:
                self.assertNotIn("/pull/%d" % n, out)
        for p in paths:
            self.assertIn("--- %s" % p, out)
        self.assertNotIn("--- hooks/", out)
        self.assertNotIn("--- docs/playbook.md", out)
        last = out.strip().splitlines()[-1]
        self.assertTrue(last.startswith("Verdict:"), last)
        self.assertIn("%d project file" % len(paths), last)
        self.assertIn("the update skill", last)

    def test_random_ranges_match_the_oracle(self):
        rng = random.Random(18602)
        for _ in range(8):
            n = rng.randint(3, 30)
            bumps, prs = history(n, rng=rng, project_every=rng.randint(1, 6))
            versions = sorted(prs, key=lambda v: int(v.split(".")[2]))
            a, b = sorted(rng.sample(range(n), 2))
            frm, to = versions[a], versions[b]
            gh = fake_gh(routes_for(bumps, prs, frm, to, page_size=rng.choice([5, 100])))
            r = run(project("- apb version: %s" % frm), gh, to)
            self.assertEqual(r.returncode, 0, r.stderr)
            numbers, paths = oracle(prs, frm, to)
            listed = sorted(int(x.split("/pull/")[1].split()[0]) for x in r.stdout.splitlines() if "/pull/" in x)
            self.assertEqual(listed, numbers, (frm, to))
            shown = sorted(l[4:].split(" (")[0] for l in r.stdout.splitlines() if l.startswith("--- "))
            self.assertEqual(shown, paths, (frm, to))
            last = r.stdout.strip().splitlines()[-1]
            if paths:
                self.assertIn("%d project file" % len(paths), last)
            else:
                self.assertIn("nothing", last.lower())

    def test_nothing_project_facing_says_so_and_needs_no_pr(self):
        bumps, prs = history(6, project_every=100)  # only PR #100, at 0.3.60, touched a template
        gh = fake_gh(routes_for(bumps, prs, "0.3.60", "0.3.65"))
        r = run(project("- apb version: 0.3.60"), gh, "0.3.65")
        self.assertEqual(r.returncode, 0, r.stderr)
        last = r.stdout.strip().splitlines()[-1]
        self.assertTrue(last.startswith("Verdict:"), last)
        self.assertIn("no project file", last)
        self.assertIn("no PR", last)

    def test_up_to_date_makes_no_github_call(self):
        for recorded, installed in [("0.3.79", "0.3.79"), ("0.3.80", "0.3.79")]:
            gh = fake_gh([])
            r = run(project("- apb version: %s" % recorded), gh, installed)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("nothing to take", r.stdout.strip().splitlines()[-1])
            self.assertEqual(gh_calls(gh), [])

    def test_no_line_says_to_compare_the_templates_and_add_it(self):
        gh = fake_gh([])
        r = run(project(line=None), gh, "0.3.79")
        self.assertEqual(r.returncode, 0, r.stderr)
        out = r.stdout
        self.assertIn("no `apb version:` line", out)
        self.assertIn("templates/", out)
        self.assertTrue(out.strip().splitlines()[-1].startswith("Verdict:"))
        self.assertEqual(gh_calls(gh), [])

    def test_no_line_also_does_the_setup_steps_for_a_project_already_set_up(self):
        # Review of #201, Fix 1: a project with no line (tahoe-tracker, sketch-gallery) takes this path,
        # and a board change such as #194's Backlog column lives in the setup skill, not in templates/.
        r = run(project(line=None), fake_gh([]), "0.3.79")
        verdict = r.stdout.strip().splitlines()[-1]
        self.assertIn("skills/setup/SKILL.md", verdict)
        self.assertIn("board-view.py", verdict)

    def test_a_version_missing_from_main_also_does_the_setup_steps(self):
        bumps, prs = history(6)
        r = run(project("- apb version: 0.2.9"), fake_gh(routes_for(bumps, prs, "0.2.9", "0.3.65")), "0.3.65")
        self.assertIn("skills/setup/SKILL.md", r.stdout)
        self.assertIn("board-view.py", r.stdout)

    def test_no_line_names_the_version_to_record(self):
        # The skill names its branch and the new line after the installed version (review of #199, Fix 3).
        for installed in ["0.3.79", "1.2.3"]:
            r = run(project(line=None), fake_gh([]), installed)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("the plugin is %s" % installed, r.stdout)
            self.assertIn("`- apb version: %s`" % installed, r.stdout.strip().splitlines()[-1])

    def test_from_overrides_the_line(self):
        bumps, prs = history(6)
        gh = fake_gh(routes_for(bumps, prs, "0.3.61", "0.3.65"))
        r = run(project(line=None), gh, "0.3.65", "--from", "0.3.61")
        self.assertEqual(r.returncode, 0, r.stderr)
        numbers, _ = oracle(prs, "0.3.61", "0.3.65")
        for n in numbers:
            self.assertIn("/pull/%d" % n, r.stdout)

    def test_a_version_missing_from_mains_history_says_so(self):
        bumps, prs = history(6)
        gh = fake_gh(routes_for(bumps, prs, "0.2.9", "0.3.65"))
        r = run(project("- apb version: 0.2.9"), gh, "0.3.65")
        self.assertEqual(r.returncode, 1)
        self.assertIn("0.2.9", r.stdout)
        self.assertIn("templates/", r.stdout)  # the fallback: compare the templates directly

    def test_the_installed_version_not_on_main_yet_compares_with_main(self):
        bumps, prs = history(6)
        routes = [["compare/%s...main" % sha("0.3.61"), compare_answer(prs, "0.3.61", "0.3.65")]] + \
            routes_for(bumps, prs, "0.3.61", "0.3.65")[1:]
        gh = fake_gh(routes)
        r = run(project("- apb version: 0.3.61"), gh, "0.3.99")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("main", r.stdout)

    def test_github_failing_or_hanging_says_so_within_the_limit(self):
        for answer in ["fail", "hang", "not json"]:
            gh = fake_gh([["", answer]])
            t = time.time()
            r = run(project("- apb version: 0.3.60"), gh, "0.3.65", timeout_arg=1)
            self.assertLess(time.time() - t, 20, answer)
            self.assertEqual(r.returncode, 1, answer)
            self.assertIn("GitHub", r.stdout, answer)

    def test_the_calls_it_makes(self):
        bumps, prs = history(6)
        gh = fake_gh(routes_for(bumps, prs, "0.3.60", "0.3.65"))
        run(project("- apb version: 0.3.60"), gh, "0.3.65")
        calls = [" ".join(c) for c in gh_calls(gh)]
        self.assertTrue(calls[0].startswith("api"), calls)
        self.assertIn("repos/%s/commits?sha=main&path=.claude-plugin/plugin.json&per_page=100&page=1" % REPO, calls[0])
        self.assertIn("repos/%s/compare/%s...%s" % (REPO, sha("0.3.60"), sha("0.3.65")), calls[-1])


class ProjectFiles(unittest.TestCase):
    """Which apb files a project holds a copy of or went through as a setup step (review of #199, Fix 5)."""

    def test_the_setup_skills_and_templates_count(self):
        for path in ["templates/ci-template.yml", "templates/CLAUDE-template.md", "skills/setup/SKILL.md",
                     "skills/cards/SKILL.md"]:
            self.assertTrue(update.PROJECT_FILE.fullmatch(path), path)

    def test_plugin_files_do_not(self):
        for path in ["hooks/apb-stop.py", "skills/build/SKILL.md", "docs/playbook.md", "agents/builder.md",
                     "README.md", "skills/tdd/notes.md", "xtemplates/a", "skills/tdd/SKILL.md"]:
            self.assertFalse(update.PROJECT_FILE.fullmatch(path), path)


class TimeLimits(unittest.TestCase):
    def test_every_child_process_has_a_time_limit(self):
        with open(SCRIPT, encoding="utf-8") as f:
            text = f.read()
        self.assertGreater(text.count("subprocess.run("), 0)
        self.assertEqual(text.count("subprocess.run("), text.count("timeout="))


if __name__ == "__main__":
    unittest.main()
