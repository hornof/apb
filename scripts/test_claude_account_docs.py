"""Tests for how the docs describe Claude's own GitHub account. Run from the repo root:
python3 -m unittest discover -s scripts -t scripts

The setup skill has one step that gives Claude Code its own GitHub account: what the human makes, how the
token is handed over and stored, how commits show the account, and how the account gets into every
repo and the board. The project CLAUDE.md template, the playbook, the map template and the README
agree with it, and no file in the repo holds a token.
"""
import os
import re
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def flat(text):
    return " ".join(text.replace("*", "").split())


def setup_step(text):
    """The setup skill's step about Claude's GitHub account: from its number to the next top-level step."""
    m = re.search(r"^(\d+)\. \*\*Claude's GitHub account\.\*\*(.*?)(?=^\d+[a-z]?\. |^Do NOT|\Z)", text, re.S | re.M)
    return (int(m.group(1)), m.group(2)) if m else (None, "")


class SetupStep(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = read("skills/setup/SKILL.md")
        cls.number, body = setup_step(cls.skill)
        cls.text = flat(body)

    def test_exists(self):
        self.assertIsNotNone(self.number, "the setup skill has no step called \"Claude's GitHub account.\"")

    def test_comes_after_the_repo_and_the_board(self):
        # With GH_TOKEN set, `gh repo create` would make the repo under Claude's account.
        self.assertGreater(self.number, 3)

    def test_says_what_the_human_makes(self):
        for words in ("machine account", "two-factor", "classic", "fine-grained", "user-owned"):
            self.assertIn(words, self.text, words)

    def test_names_the_four_scopes(self):
        for scope in ("`repo`", "`project`", "`read:org`", "`workflow`"):
            self.assertIn(scope, self.text, scope)

    def test_says_why_workflow(self):
        self.assertIn(".github/workflows/", self.text)

    def test_admin_settings_run_as_the_human(self):
        for words in ("admin rights", "branch protection", "Pages", "secrets"):
            self.assertIn(words, self.text, words)

    def test_renewal_reaches_every_copy(self):
        self.assertIn("every project folder that uses the account", self.text)

    def test_refuses_the_humans_own_token(self):
        self.assertIn("own token", self.text)

    def test_says_why_read_org(self):
        for words in ("unknown owner type", "gh project"):
            self.assertIn(words, self.text, words)

    def test_token_goes_in_a_file_never_the_chat(self):
        for words in ("text file", "never in the chat", "claude-account.py"):
            self.assertIn(words, self.text, words)

    def test_where_the_token_lives(self):
        for words in (".claude/settings.local.json", "git-ignored", "GH_TOKEN", "gh help environment"):
            self.assertIn(words, self.text, words)

    def test_git_author(self):
        for words in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL",
                      "users.noreply.github.com"):
            self.assertIn(words, self.text, words)

    def test_access_to_every_repo_and_the_board(self):
        for words in ("every repo", "env -u GH_TOKEN", "collaborators", "repository_invitations",
                      "updateProjectV2Collaborators", "ADMIN"):
            self.assertIn(words, self.text, words)

    def test_how_to_check(self):
        for words in ("gh auth status", "(GH_TOKEN)", "token's expiry"):
            self.assertIn(words, self.text, words)

    def test_one_account_for_all_roles(self):
        for words in ("orchestrator", "builder", "reviewer", "advisor", "signature"):
            self.assertIn(words, self.text, words)

    def test_reuse_and_renewal(self):
        for words in ("earlier project", "expires"):
            self.assertIn(words, self.text, words)

    def test_steps_are_numbered_in_order(self):
        numbers = [int(n) for n in re.findall(r"^(\d+)\. ", self.skill, re.M)]
        self.assertEqual(numbers, list(range(numbers[0], numbers[0] + len(numbers))))

    def test_description_names_it(self):
        front = self.skill.split("---")[1]
        self.assertIn("Claude's GitHub account", front)


class ReuseAnEarlierAccount(unittest.TestCase):
    """Issue #114: before asking about the account, setup looks for earlier apb projects that hold its
    token, and asks one question that recommends reusing it and names the oldest such project. The
    copy runs only after that answer."""

    @classmethod
    def setUpClass(cls):
        cls.skill = read("skills/setup/SKILL.md")
        cls.text = flat(setup_step(cls.skill)[1])

    def test_looks_before_asking(self):
        self.assertIn("claude-account-sources.py", self.text)
        self.assertLess(self.text.index("claude-account-sources.py"), self.text.index("Use <account>"))

    def test_one_question_naming_the_account_and_the_oldest_project(self):
        self.assertIn("Use <account>, copying its token from <project>?", self.text)
        self.assertIn("oldest", self.text)
        self.assertRegex(self.text, r"name a different one|names? another")

    def test_no_earlier_project_goes_on_with_a_new_account(self):
        # #233: the account is an off-by-default add-on, so setup no longer recommends one; a yes goes on.
        self.assertIn("If it finds none, a yes to the add-on goes on with step a, a new account.", self.text)
        # No pointer to the skill as it was before this change.
        self.assertNotIn("as before", self.text)
        self.assertNotIn("ask as below", self.text)

    def test_copy_runs_only_after_the_answer(self):
        self.assertIn("only after the human answers", self.text)
        self.assertIn("answer is the permission", self.text)
        # The copy is step c's command with the earlier project's settings file.
        self.assertIn("settings.local.json` to `claude-account.py`", self.text)

    def test_old_second_question_is_gone(self):
        self.assertNotIn("Ask the human for that project's folder", self.text)

    def test_no_project_or_account_names(self):
        for name in ("sketch-gallery", "tahoe-tracker", "hornof-claude", "apb-setup-test"):
            self.assertNotIn(name, self.skill, name)


class OtherDocs(unittest.TestCase):
    def test_claude_template_signature_rule(self):
        text = flat(read("templates/CLAUDE-template.md"))
        self.assertNotIn("Skip this once Claude has its own GitHub account", text)
        self.assertIn("— Claude (orchestrator)", text)
        self.assertIn("its own GitHub account", text)

    def test_playbook_says_who_github_shows(self):
        text = flat(read("docs/playbook.md"))
        self.assertIn("Claude's own GitHub account", text)
        self.assertNotIn("GitHub doesn't let you approve your own PR, so", text)

    def test_setup_card_points_to_the_human_for_admin_settings(self):
        # #215: the admin settings moved with the hosting setup from the tdd skill to the Tests and hosting card.
        text = flat(read("skills/cards/SKILL.md"))
        self.assertIn("env -u GH_TOKEN", text)
        self.assertIn("setup step 5", text)

    def test_script_docstrings_no_longer_say_claude_always_uses_the_humans_login(self):
        for rel in ("scripts/decision-check.py", "scripts/card-times.py"):
            text = flat(read(rel))
            self.assertNotIn("since Claude uses the human's login", text, rel)
            self.assertIn("Claude's own GitHub account (setup step 5), signed or not", text, rel)

    def test_readme_lists_the_script(self):
        self.assertIn("`scripts/claude-account.py`", read("docs/reference.md"))


class NoTokenInTheRepo(unittest.TestCase):
    def test_no_tracked_file_holds_a_token(self):
        files = subprocess.run(["git", "-C", ROOT, "ls-files"], capture_output=True, text=True,
                               timeout=30, check=True).stdout.split()
        pattern = re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{60,}")
        for rel in files:
            if rel == "scripts/test_claude_account.py":
                continue  # holds a made-up token on purpose
            try:
                text = read(rel)
            except (UnicodeDecodeError, FileNotFoundError):
                continue
            self.assertIsNone(pattern.search(text), rel)


if __name__ == "__main__":
    unittest.main()
