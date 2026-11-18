"""The one thing that must not be subtle: which paths the filter keeps out."""

import unittest

from flatcat.ignore import IgnoreRules


class IgnoreRuleTest(unittest.TestCase):

    def assertIgnored(self, path, *lines):
        rules = IgnoreRules.parse(lines)
        self.assertTrue(rules.matches(path), f"{path!r} should be dropped by {lines!r}")

    def assertKept(self, path, *lines):
        rules = IgnoreRules.parse(lines)
        self.assertFalse(rules.matches(path), f"{path!r} should survive {lines!r}")

    # -- the patterns a real .flatcatignore is made of --------------------

    def test_basename_matches_at_any_depth(self):
        self.assertIgnored("c.pyc", "*.pyc")
        self.assertIgnored("a/b/c.pyc", "*.pyc")
        self.assertKept("a/b/c.py", "*.pyc")

    def test_anchored_pattern_does_not_drift(self):
        self.assertIgnored("docs/x.md", "docs/*.md")
        self.assertKept("sub/docs/x.md", "docs/*.md")

    def test_leading_slash_anchors_at_the_root(self):
        self.assertIgnored("plan/x.md", "/plan/")
        self.assertKept("sub/plan/x.md", "/plan/")

    def test_directory_pattern_covers_its_whole_subtree(self):
        self.assertIgnored("plan/2025/notes.md", "plan/")

    def test_directory_pattern_does_not_match_a_file_of_that_name(self):
        self.assertKept("plan", "plan/")

    def test_negation_re_includes(self):
        self.assertKept("keep.md", "*.md", "!keep.md")

    def test_last_matching_rule_decides(self):
        self.assertIgnored("x.md", "!x.md", "*.md")

    def test_comments_and_blank_lines_carry_nothing(self):
        self.assertKept("x.md", "", "# *.md", "   ")

    def test_double_star_crosses_components(self):
        self.assertIgnored("a/b/c/d.py", "**/d.py")
        self.assertIgnored("docs/a/b.md", "docs/**")

    def test_single_star_does_not_cross_components(self):
        self.assertKept("a/b.md", "a*.md")

    def test_question_mark_is_one_character(self):
        self.assertIgnored("a/b1.txt", "b?.txt")
        self.assertKept("a/b12.txt", "b?.txt")

    def test_character_class_matches_one_listed_character(self):
        self.assertIgnored("mod.pyc", "*.py[cod]")
        self.assertIgnored("mod.pyo", "*.py[cod]")
        self.assertIgnored("mod.pyd", "*.py[cod]")
        self.assertIgnored("src/a/b/mod.pyc", "*.py[cod]")
        self.assertKept("mod.py", "*.py[cod]")
        self.assertKept("mod.pyx", "*.py[cod]")
        self.assertKept("mod.pycod", "*.py[cod]")      # one character, not a string
        self.assertKept("a/mod.pyc.txt", "*.py[cod]")  # a whole name, not a prefix

    def test_character_class_supports_ranges_and_negation(self):
        self.assertIgnored("mod.py3", "*.py[0-9]")
        self.assertKept("mod.pyx", "*.py[0-9]")
        self.assertIgnored("mod.pyx", "*.py[!cd]")
        self.assertKept("mod.pyc", "*.py[!cd]")

    def test_trailing_spaces_are_stripped_unless_escaped(self):
        self.assertIgnored("a.md", "*.md ")
        self.assertKept("a.md", "*.md\\ ")

    # -- the container ---------------------------------------------------

    def test_empty_rules_keep_everything(self):
        rules = IgnoreRules.parse([])
        self.assertFalse(rules)
        self.assertEqual(len(rules), 0)
        self.assertFalse(rules.matches("anything/at/all"))

    def test_partition_preserves_order_and_splits_cleanly(self):
        entries = [{"path": p} for p in ("a.md", "plan/x.md", "b.md", "plan/y.md")]
        kept, dropped = IgnoreRules.parse(["plan/"]).partition(entries)
        self.assertEqual([e["path"] for e in kept], ["a.md", "b.md"])
        self.assertEqual([e["path"] for e in dropped], ["plan/x.md", "plan/y.md"])


if __name__ == "__main__":
    unittest.main()
