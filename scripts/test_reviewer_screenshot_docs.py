"""Tests for #235: screenshots the reviewer shows on a Claude artifact must show. Run from the repo root:
python3 -m unittest discover -s scripts -t scripts -p test_reviewer_screenshot_docs.py

In random-quote-2 (PR #11) the reviewer published its screenshots as a Claude artifact with the PNGs as
separate files, linked by relative path. The human saw broken-image icons: the artifact publishing rules
only promise images as `data:` and `blob:` URIs. Embedding each PNG as a `data:` URI fixed it. So the
reviewer's file says three things: screenshots on a Claude artifact are embedded as `data:` URIs, not linked as
separate files; before linking it, the reviewer reads the published HTML (`read_artifact`) and checks every
`<img src>` starts with `data:`, a check that doesn't depend on the viewer; and it then opens the published
page and checks it shows every image.
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REVIEWER = "agents/reviewer.md"


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def flat(text):
    return " ".join(text.replace("*", "").split())


def sentences(text):
    return re.split(r"(?<=[.;:])\s+", flat(text))


def sentence_with(text, *needles):
    """The first sentence holding every needle, case ignored; None if there is none."""
    for s in sentences(text):
        low = s.lower()
        if all(n.lower() in low for n in needles):
            return s
    return None


class ReviewerScreenshotRules(unittest.TestCase):
    def setUp(self):
        self.text = read(REVIEWER)

    def test_screenshots_on_a_claude_page_are_data_uris(self):
        s = sentence_with(self.text, "screenshot", "Claude artifact", "`data:`")
        self.assertIsNotNone(s, f"{REVIEWER} must say screenshots on a Claude artifact are `data:` URIs")
        self.assertIn("embed", s.lower(), s)

    def test_not_linked_as_separate_files(self):
        s = sentence_with(self.text, "screenshot", "Claude artifact", "`data:`")
        self.assertIsNotNone(s)
        self.assertRegex(s.lower(), r"not\b.*separate file", s)

    def test_checks_published_page_shows_every_image_before_linking(self):
        s = sentence_with(self.text, "published page", "every image", "before")
        self.assertIsNotNone(s, f"{REVIEWER} must say the reviewer checks the published page shows every image")
        self.assertIn("link", s.lower(), s)

    def test_checks_the_published_html_before_opening_the_page(self):
        # In #235 the same page showed its images in one browser and not another, so opening the page
        # in the reviewer's own viewer can't prove the human sees them. Reading the published HTML can.
        s = sentence_with(self.text, "`read_artifact`", "`<img src>`", "`data:`")
        self.assertIsNotNone(
            s, f"{REVIEWER} must say to read the published HTML and check every `<img src>` starts with `data:`")
        self.assertIn("every", s.lower(), s)
        self.assertIn("starts with", s.lower(), s)
        flat_text = flat(self.text)
        self.assertLess(flat_text.index("`read_artifact`"), flat_text.index("open the published page"),
                        "the HTML check comes before opening the page")

    def test_rules_sit_with_the_visual_review(self):
        # Both rules belong next to the screenshot step in the code checklist, not off on their own.
        checklist = self.text.split("**Docs checklist**")[0]
        self.assertIn("`data:`", checklist)
        self.assertIn("every image", checklist)


if __name__ == "__main__":
    unittest.main()
