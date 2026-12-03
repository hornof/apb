"""What apb changed for this project since the version it last took (issue #186).

Projects depend on apb; apb keeps no list of them. Each project's CLAUDE.md records the apb version it
last took, in an `apb version:` line. The update skill brings a project up to date in a PR in that
project, and this script is its lookup:

  python3 <apb plugin folder>/scripts/apb-update.py [--project <folder>] [--from <version>]

It reads the project's line (or --from) and the installed plugin's version, and finds each version's
commit on apb's main: the version bump commits that .github/workflows/plugin-version.yml pushes,
"Plugin 0.3.79 (#179)". Then one GitHub compare of the two commits gives:
- the apb PRs merged in between, one line each, with a link and its title;
- each project file apb changed in between, with its diff: anything under templates/ (what a project's
  files start from), skills/setup/SKILL.md (the setup steps a project went through) and
  skills/cards/SKILL.md (its step 1, the Tests and hosting card, sets up CI, hosting and labels in a project);
- a last line, starting "Verdict:": nothing to take, or how many project files changed.
With no line and no --from, it makes no call: the verdict says to compare each template with the
project's own file and add the line. When the installed version isn't on main yet, it compares with
main. The project's version is never newer than the plugin's for long: a newer or equal one has nothing
to take.

Exit 0 when it printed a verdict; 1 when it couldn't (GitHub unreadable, a version not on main).
Every gh call has a time limit (--timeout).
"""
import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)  # the installed plugin
TIMEOUT = 15  # seconds for each gh call
PAGES = 10  # pages of version bump commits read, 100 each
BUMP = re.compile(r"Plugin (\d+(?:\.\d+)+)(?: \(#(\d+)\))?\s*$")
MERGE = re.compile(r"Merge pull request #(\d+) from \S+\s*\n\s*\n\s*(.+)")
SQUASH = re.compile(r"(.+?) \(#(\d+)\)\s*$")
# A file apb changed that a project holds a copy of, or a setup step the project went through: the setup skill's,
# or the cards skill's step 1, the Tests and hosting card (CI, hosting, labels).
PROJECT_FILE = re.compile(r"templates/.+|skills/(?:setup|cards)/SKILL\.md")
SKILL = "the update skill"
# With no diff to read, a project still takes the setup steps that apply once it is set up (review of #201,
# Fix 1): a board change, such as #194's Backlog column, lives in the setup skill, not in templates/.
SETUP_STEPS = ("then read skills/setup/SKILL.md and do each step that applies to a project already set up, "
               "at least running board-view.py again on the project's board")


def _load_version():
    path = os.path.join(ROOT, "hooks", "apb-version.py")
    spec = importlib.util.spec_from_file_location("apb_version_for_update", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_version = _load_version()
newer = _version.newer
recorded_version = _version.recorded_version
read_manifest = _version.read_manifest
repo_of_manifest = _version.repo_of_manifest


class GitHubError(Exception):
    pass


def gh_api(gh, endpoint, timeout):
    """The JSON gh api gives for endpoint; GitHubError if gh fails, hangs or answers with no JSON."""
    try:
        out = subprocess.run([gh, "api", endpoint], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                             timeout=timeout)
    except subprocess.TimeoutExpired:
        raise GitHubError("gh took more than %g seconds for %s" % (timeout, endpoint))
    except OSError as e:
        raise GitHubError("couldn't run gh: %s" % e)
    if out.returncode != 0:
        lines = [l for l in (out.stderr or out.stdout).splitlines() if l.strip()]
        raise GitHubError("gh api %s failed: %s" % (endpoint, lines[0] if lines else "exit %d" % out.returncode))
    try:
        return json.loads(out.stdout)
    except ValueError:
        raise GitHubError("gh api %s gave no JSON" % endpoint)


def bumps_of(commits):
    """{version: (sha, PR number or None)} from a list of version bump commits."""
    found = {}
    for c in commits if isinstance(commits, list) else []:
        if not isinstance(c, dict) or not isinstance(c.get("commit"), dict):
            continue
        first = str(c["commit"].get("message") or "").split("\n")[0].strip()
        m = BUMP.fullmatch(first)
        if m and isinstance(c.get("sha"), str):
            found.setdefault(m.group(1), (c["sha"], int(m.group(2)) if m.group(2) else None))
    return found


def titles_of(commits):
    """{PR number: title} from the commits of a compare: merge commits and squashed ones."""
    titles = {}
    for c in commits if isinstance(commits, list) else []:
        msg = str(((c or {}).get("commit") or {}).get("message") or "") if isinstance(c, dict) else ""
        m = MERGE.match(msg)
        if m:
            titles[int(m.group(1))] = m.group(2).strip()
            continue
        first = msg.split("\n")[0].strip()
        if BUMP.fullmatch(first):
            continue
        m = SQUASH.fullmatch(first)
        if m:
            titles.setdefault(int(m.group(2)), m.group(1).strip())
    return titles


def find_bumps(repo, gh, timeout, wanted):
    """{version: (sha, PR)} for every bump commit read, paging until each wanted version is found."""
    found = {}
    for page in range(1, PAGES + 1):
        commits = gh_api(gh, "repos/%s/commits?sha=main&path=.claude-plugin/plugin.json&per_page=100&page=%d"
                         % (repo, page), timeout)
        if not isinstance(commits, list):
            raise GitHubError("GitHub's list of version commits isn't a list")
        for v, hit in bumps_of(commits).items():
            found.setdefault(v, hit)
        if not commits or all(v in found for v in wanted):
            break
    return found


def no_line_text(folder, to):
    return ("apb update: this project's CLAUDE.md (%s) has no `apb version:` line, so there is no version to "
            "compare from; the plugin is %s.\n"
            "Verdict: no recorded version: compare each file apb's templates/ made for this project with that "
            "template now, take what the project lacks, %s, and add the line `- apb version: %s`, all in one PR "
            "(%s)." % (os.path.join(folder, "CLAUDE.md"), to, SETUP_STEPS, to, SKILL))


def report(folder, root, gh, timeout, frm=None):
    """(exit code, text) for the project in folder."""
    manifest = read_manifest(root)
    to = manifest.get("version")
    if not _version.parse(to):
        return 1, "Couldn't read the installed plugin's version from %s." % os.path.join(root, ".claude-plugin", "plugin.json")
    if frm is None:
        try:
            with open(os.path.join(folder, "CLAUDE.md"), encoding="utf-8") as f:
                frm = recorded_version(f.read())
        except OSError:
            frm = None
        if frm is None:
            return 0, no_line_text(folder, to)
    if not newer(to, frm):
        return 0, ("apb update: this project took apb %s; the plugin is %s.\nVerdict: nothing to take." % (frm, to))
    repo = repo_of_manifest(manifest)
    try:
        bumps = find_bumps(repo, gh, timeout, [frm, to])
        if frm not in bumps:
            return 1, ("apb update: this project took apb %s; the plugin is %s.\nCouldn't find apb %s's version "
                       "commit on %s's main, so there is no diff to read. Compare each file apb's templates/ made "
                       "for this project with that template now instead, %s (%s, no recorded version)."
                       % (frm, to, frm, repo, SETUP_STEPS, SKILL))
        head = bumps[to][0] if to in bumps else "main"
        diff = gh_api(gh, "repos/%s/compare/%s...%s" % (repo, bumps[frm][0], head), timeout)
        if not isinstance(diff, dict):
            raise GitHubError("GitHub's compare isn't an object")
    except GitHubError as e:
        return 1, "apb update: couldn't read apb's history from GitHub: %s." % e
    titles = titles_of(diff.get("commits"))
    prs = sorted({pr for v, (_, pr) in bumps.items() if pr and newer(v, frm) and not newer(v, to)})
    if head == "main":
        prs = sorted(set(prs) | {pr for pr in titles})
    files = [f for f in diff.get("files") or [] if isinstance(f, dict)
             and PROJECT_FILE.fullmatch(str(f.get("filename") or ""))]
    lines = ["apb update: this project took apb %s; the plugin is %s%s." % (
        frm, to, "" if head != "main" else " (not on main's history yet, so this compares with main)")]
    lines.append("apb PRs merged since %s: %d" % (frm, len(prs)))
    for pr in prs:
        title = titles.get(pr)
        lines.append("- #%d %shttps://github.com/%s/pull/%d" % (pr, title + " " if title else "", repo, pr))
    lines.append("Project files apb changed since %s: %d" % (frm, len(files)))
    for f in files:
        lines.append("--- %s (%s)" % (f.get("filename"), f.get("status") or "changed"))
        lines.append(f.get("patch") or "(no diff from GitHub: read the file on apb's main)")
    if files:
        one = len(files) == 1
        lines.append("Verdict: %d project file%s changed since apb %s: take %s with %s, in a PR in this project "
                     "that also sets the `apb version:` line to %s."
                     % (len(files), "" if one else "s", frm, "it" if one else "them", SKILL, to))
    else:
        lines.append("Verdict: no project file changed since apb %s, so nothing to take and no PR: the `apb "
                     "version:` line stays at %s until a change that a project holds." % (frm, frm))
    return 0, "\n".join(lines)


def parse_args(argv):
    a = argparse.ArgumentParser(description="What apb changed for this project since the version it last took.")
    a.add_argument("--project", default=".", help="the project's folder (default: here)")
    a.add_argument("--from", dest="frm", help="the version to compare from, instead of the CLAUDE.md line")
    a.add_argument("--gh", default="gh", help="the gh command (tests use a fake)")
    a.add_argument("--plugin-root", default=ROOT, help="the installed plugin's folder")
    a.add_argument("--timeout", type=float, default=TIMEOUT, help="seconds for each gh call")
    return a.parse_args(argv)


def main(argv):
    opts = parse_args(argv)
    code, text = report(os.path.abspath(opts.project), opts.plugin_root, opts.gh, opts.timeout, opts.frm)
    print(text)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
