"""Tests for #188: a test pins a playbook rule by its name, not its sentences. Run from the repo root:
python3 -m unittest discover -s scripts -t scripts -p test_playbook_rules.py

Before #188, about 60 tests checked the playbook's sentences word for word with no code behind them, so
the playbook could only grow: rewording, merging or cutting a rule meant editing a test. Now a doc test
checks a rule's bold name (scripts/playbook_rules.py), and the words that are the product. This file
tests the helper, and fails when a test pins any other playbook sentence, so the pinning doesn't creep
back.
"""
import ast
import os
import random
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playbook_rules import ROOT, read_playbook, rule_names, section_names, times_named  # noqa: E402

# The playbook's words a test may pin word for word, because they are the product: a human reads or
# sends them, or a script, a hook or a skill matches them (#224's list, Luke's go-ahead on #188).
KEPT = {
    # The four ask lines, and the gate hand-off line (the Stop hook and the skills match them).
    "Nothing for you to do right now. Waiting on <what>, ETA <time>.",
    "1 thing for you to do right now: <the thing>.",
    "N things for you to do right now:",
    "All clear: <boards> empty, no open PRs, as of <time>.",
    "1 thing for you to do right now: say yes to PR #N, or what to change.",
    # The labels the human reads: the summary's two headings, a Decision's default, the docs-only line.
    "What you need to know",
    "What you need to decide",
    "Resolve with no reply = <letter>",
    "no tests: docs only",
    # The name of Claude's GitHub account in every doc (test_claude_account_docs).
    "Claude's own GitHub account",
    # The ask test, in the same words in every file that asks the human something (test_decided_for_you).
    "a different answer would change what gets built and would be costly to change later",
    "Decision: a choice where a different answer would change what gets built and would be costly to "
    "change later",
    # Commands a reader runs, and the message the human sends to start a session.
    "python3 <apb plugin folder>/scripts/decision-check.py N",
    "scripts/version-bump.py bump --push origin main",
    "grep -rl docs/playbook.md scripts hooks",
    "gh issue view N --comments",
    "Groom the Inbox and Backlog and propose the next round.",
    # Luke's wording of the card rule (Dec 2, PR #219), kept on purpose (test_setup_card_docs).
    "No non-trivial work happens without a card",
    "anything important, or that takes more than a few minutes",
    "glue between cards needs no card",
    "every stretch of non-trivial work",
    # The setup card's title, which the cards skill gives the card.
    "Setup: CI, deploys and the setup check",
    # A rule's name without its final period, as other files quote it.
    "Run the current apb plugin and checkout",
}
# Section names (`## ` headings) and rule names (playbook_rules.rule_names) may always be pinned.
MIN_WORDS = 4  # "Keep what works." is a name; a pinned sentence is longer than three words


def flat(text):
    return " ".join(text.replace("*", "").split())


def test_files():
    """(path, source) of every test file but this one that mentions the playbook."""
    for folder in ("hooks", "scripts"):
        for fn in sorted(os.listdir(os.path.join(ROOT, folder))):
            if not (fn.startswith("test_") and fn.endswith(".py")) or fn == os.path.basename(__file__):
                continue
            with open(os.path.join(ROOT, folder, fn), encoding="utf-8") as f:
                src = f.read()
            if "playbook" in src:
                yield "%s/%s" % (folder, fn), src


def identifiers_and_strings(node):
    """The names, attributes and strings in `node`'s code. Comments aren't in it."""
    out = []
    for sub in ast.walk(node):
        if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
            out.append(sub.value)
        elif isinstance(sub, ast.Name):
            out.append(sub.id)
        elif isinstance(sub, ast.Attribute):
            out.append(sub.attr)
    return out


def string_values(body):
    """{name: [strings]} for each assignment in `body` whose value is a string, or a tuple, list or set
    of strings: a module's or a class's constants."""
    out = {}
    for n in body:
        if not isinstance(n, ast.Assign):
            continue
        v = n.value
        if isinstance(v, ast.Constant) and isinstance(v.value, str):
            strings = [v.value]
        elif isinstance(v, (ast.Tuple, ast.List, ast.Set)) and v.elts and all(
                isinstance(e, ast.Constant) and isinstance(e.value, str) for e in v.elts):
            strings = [e.value for e in v.elts]
        else:
            continue
        for t in n.targets:
            if isinstance(t, ast.Name):
                out[t.id] = strings
    return out


def what_a_test_uses(tree, cls, meth):
    """(words, strings) a test method reaches: its own code, its class's setUp, and the module functions
    and class helpers it calls, followed through. `words` holds the names it uses and `strings` the
    strings in that code; both also get the strings of the module's or the class's constants it names."""
    consts = string_values(tree.body)
    consts.update(string_values(cls.body))
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    funcs.update({n.name: n for n in cls.body if isinstance(n, ast.FunctionDef) and not n.name.startswith("test")})
    seen, words, strings = set(), [], []
    todo = [meth] + [funcs[n] for n in ("setUp", "setUpClass") if n in funcs]
    while todo:
        node = todo.pop()
        for sub in ast.walk(node):
            if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                strings.append(sub.value)
        for w in identifiers_and_strings(node):
            if w in consts:
                # A constant counts by what it holds, not its name: PLAYBOOK_SECTION = '"…"' reads nothing.
                words.extend(consts[w])
                strings.extend(consts[w])
            else:
                words.append(w)
            if w in funcs and w not in seen:
                seen.add(w)
                todo.append(funcs[w])
    return words, strings


def reads_the_playbook(tree, cls, meth):
    """Whether the test method reads the playbook: its code names it, or a constant, a module function, a
    class helper or the class's setUp it uses does."""
    words, _ = what_a_test_uses(tree, cls, meth)
    return any("playbook" in w.lower() for w in words)


def pinned_sentences(files=None):
    """(file, test, words) for each string a test that reads the playbook checks against it.

    The strings are the ones the test reaches (what_a_test_uses). A string counts when it has at least
    MIN_WORDS words, is in the playbook, isn't in KEPT and isn't a rule's name or a part of one."""
    playbook = flat(read_playbook())
    names = [flat(n) for n in rule_names() + section_names()]
    found = []
    for path, src in (test_files() if files is None else files):
        tree = ast.parse(src)
        for cls in [n for n in tree.body if isinstance(n, ast.ClassDef)]:
            for meth in [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test")]:
                if not reads_the_playbook(tree, cls, meth):
                    continue
                _, strings = what_a_test_uses(tree, cls, meth)
                for words in dict.fromkeys(flat(x).lstrip("-# ").strip('"') for x in strings):
                    if len(words.split()) < MIN_WORDS or words not in playbook or words in KEPT:
                        continue
                    if any(words in name for name in names):
                        continue
                    found.append((path, "%s.%s" % (cls.name, meth.name), words))
    return found


class RuleNames(unittest.TestCase):
    TEXT = ("# Title\n\n"
            "- **First rule.** Its sentence.\n"
            "  - **A sub-rule,** with a comma.\n"
            "  - A plain sub-bullet with **bold** in it.\n"
            "3. **A numbered step** (what and why).\n"
            "Prose with **Not a name.** in the middle.\n"
            "- **First rule.** Said again.\n")

    def test_a_bullet_or_numbered_item_that_starts_bold_is_a_rule(self):
        self.assertEqual(rule_names(self.TEXT),
                         ["First rule.", "A sub-rule,", "A numbered step", "First rule."])

    def test_bold_inside_a_sentence_is_not_a_name(self):
        self.assertEqual(times_named("bold", self.TEXT), 0)
        self.assertEqual(times_named("Not a name.", self.TEXT), 0)

    def test_a_name_said_twice_counts_twice(self):
        self.assertEqual(times_named("First rule.", self.TEXT), 2)
        self.assertEqual(times_named("A sub-rule,", self.TEXT), 1)

    def test_a_name_that_wraps_is_one_name(self):
        self.assertEqual(rule_names("- **A long\n  name.** Body.\n"), ["A long name."])

    def test_rewording_a_body_keeps_the_names_and_renaming_a_rule_does_not(self):
        # Both directions, on the real playbook: random new sentences after every name leave the names as
        # they were; a changed name is seen.
        text = read_playbook()
        names = rule_names(text)
        rng = random.Random(188)
        words = "the a rule card human says once when Claude PR thread merge check".split()

        def reword(m):
            return m.group(1) + " ".join(rng.choice(words) for _ in range(rng.randint(0, 30)))

        for _ in range(20):
            reworded = re.sub(r"^([ \t]*(?:[-*]|\d+\.)[ \t]+\*\*.+?\*\*)(.*)$", reword, text, flags=re.M)
            self.assertEqual(rule_names(reworded), names)
        name = rng.choice(names)
        renamed = text.replace("**%s**" % name, "**%s, renamed**" % name, 1)
        self.assertEqual(times_named(name, renamed), names.count(name) - 1)


class ThePlaybook(unittest.TestCase):
    def test_every_name_is_used_once(self):
        # A name used twice can't be told apart, and a test that counts it can't pass.
        names = rule_names()
        self.assertGreater(len(names), 100)
        repeats = sorted({n for n in names if names.count(n) > 1})
        self.assertEqual(repeats, [])


class NoTestPinsAPlaybookSentence(unittest.TestCase):
    def test_tests_pin_only_names_and_the_kept_words(self):
        found = pinned_sentences()
        self.assertEqual(found, [], "\n".join(
            "%s %s pins %r: check the rule's name with playbook_rules.times_named, or add it to KEPT if "
            "the words are the product" % f for f in found))

    def test_every_kept_string_is_in_the_playbook(self):
        # A kept string that left the playbook is stale; take it out of KEPT.
        playbook = flat(read_playbook())
        for words in KEPT:
            self.assertIn(words, playbook, words)

    def test_the_check_finds_a_pinned_sentence(self):
        # The guard against the guard being blind: a sentence that is in the playbook and isn't kept is
        # found when a test pins it.
        playbook = flat(read_playbook())
        sentence = "Only reading, checking and answering are not changes"
        self.assertIn(sentence, playbook)
        self.assertNotIn(sentence, KEPT)
        src = ("import unittest\n\n\nclass T(unittest.TestCase):\n"
               "    def test_it(self):\n"
               "        text = open('docs/playbook.md').read()\n"
               "        self.assertIn(%r, text)\n"
               "        self.assertIn('Keep what works.', text)\n" % sentence)
        self.assertEqual(pinned_sentences([("scripts/test_x.py", src)]),
                         [("scripts/test_x.py", "T.test_it", sentence)])
        # The other direction: the same test without the word "playbook" doesn't read it, so it pins nothing.
        self.assertEqual(pinned_sentences([("scripts/test_x.py", src.replace("docs/playbook.md", "x.md"))]), [])

    # Review Fix 1 on PR #229: a sentence pinned from outside the test method is found too.
    SENTENCE = "Only reading, checking and answering are not changes"
    HEAD = "import unittest\nPLAYBOOK = 'docs/playbook.md'\n\n"
    HELD_ELSEWHERE = {
        "a module tuple": HEAD + "PHRASES = (%r, 'x y')\n\n\nclass T(unittest.TestCase):\n"
                                 "    def test_it(self):\n"
                                 "        for p in PHRASES:\n"
                                 "            self.assertIn(p, open(PLAYBOOK).read())\n",
        "a module list": HEAD + "PHRASES = [%r]\n\n\nclass T(unittest.TestCase):\n"
                                "    def test_it(self):\n"
                                "        self.assertIn(PHRASES[0], open(PLAYBOOK).read())\n",
        "a class attribute": HEAD + "class T(unittest.TestCase):\n"
                                    "    WORDS = %r\n\n"
                                    "    def test_it(self):\n"
                                    "        self.assertIn(self.WORDS, open(PLAYBOOK).read())\n",
        "a module helper": HEAD + "def check(tc, text):\n    tc.assertIn(%r, text)\n\n\n"
                                  "class T(unittest.TestCase):\n"
                                  "    def test_it(self):\n"
                                  "        check(self, open(PLAYBOOK).read())\n",
        "a class helper": HEAD + "class T(unittest.TestCase):\n"
                                 "    def check(self, text):\n        self.assertIn(%r, text)\n\n"
                                 "    def test_it(self):\n"
                                 "        self.check(open(PLAYBOOK).read())\n",
    }

    def test_a_sentence_held_outside_the_method_is_found(self):
        for how, src in self.HELD_ELSEWHERE.items():
            found = pinned_sentences([("scripts/test_x.py", src % self.SENTENCE)])
            self.assertEqual(found, [("scripts/test_x.py", "T.test_it", self.SENTENCE)], how)

    def test_a_sentence_held_outside_the_method_in_a_test_that_skips_the_playbook_is_not(self):
        # The other direction: the same tests reading another file pin nothing in the playbook.
        for how, src in self.HELD_ELSEWHERE.items():
            other = (src % self.SENTENCE).replace("docs/playbook.md", "x.md")
            self.assertEqual(pinned_sentences([("scripts/test_x.py", other)]), [], how)


if __name__ == "__main__":
    unittest.main()
