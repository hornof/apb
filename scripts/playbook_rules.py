"""What a test may pin in docs/playbook.md: a rule's name, not its sentences (#188).

A rule in the playbook is a bullet, numbered item or paragraph that starts with a bold name, for example
"- **Keep what works.** When a way of doing something ...". A doc test checks that the name is there
once. The sentences after the name can then be reworded, merged or cut without editing a test.

Words that are the product are still checked word for word, by the test that needs them: the four ask
lines, the gate hand-off line, the labels a human or a script reads ("Decided for you",
`Recommended: <letter>`), commands a reader runs, and paths and section names other files point to.
scripts/test_playbook_rules.py lists them, and fails when a test pins any other playbook sentence.
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAYBOOK = os.path.join(ROOT, "docs", "playbook.md")

# A bullet ("- ", "  - "), a numbered item ("3. ") or a paragraph whose text starts with a bold span.
_NAME = re.compile(r"^[ \t]*(?:(?:[-*]|\d+\.)[ \t]+)?\*\*([^*]+?)\*\*", re.M)


def read_playbook():
    with open(PLAYBOOK, encoding="utf-8") as f:
        return f.read()


def section_names(text=None):
    """Every `## ` heading in `text` (the playbook by default)."""
    if text is None:
        text = read_playbook()
    return re.findall(r"^## (.+?)\s*$", text, re.M)


def rule_names(text=None):
    """Every rule name in `text` (the playbook by default), in order, repeats included."""
    if text is None:
        text = read_playbook()
    return [" ".join(m.group(1).split()) for m in _NAME.finditer(text)]


def times_named(name, text=None):
    """How many rules in `text` (the playbook by default) carry the name `name`."""
    return rule_names(text).count(name)
