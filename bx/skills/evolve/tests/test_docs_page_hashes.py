#!/usr/bin/env python3
"""Unit tests for docs-page-hashes.py's page normalization.

Run from the repo root:
    python -I -m unittest discover -s bx/skills/evolve/tests -p "test_*.py"
"""
import hashlib
import importlib.util
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = importlib.util.spec_from_file_location(
    "docs_page_hashes", os.path.join(HERE, "..", "scripts", "docs-page-hashes.py"))
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)

BODY = b"""# Hooks reference

> Reference for Claude Code hook events.

Body text with `code`.

> A note inside the page.
"""

FRONTMATTER_V1 = b"""---
agent:
  instructions: Use this search API.
  endpoint: https://code.claude.com/docs/.well-known/search?q={query}
---

"""

FRONTMATTER_V2 = FRONTMATTER_V1.replace(b"Use this search API.", b"Use the new search API. # not a title")

INDEX_V1 = b"""> ## Documentation Index
> Fetch the complete documentation index at: https://code.claude.com/docs/llms.txt
> Use this file to discover all available pages before exploring further.

"""

INDEX_V2 = INDEX_V1.replace(b"llms.txt", b"llms-full.txt")


def digest(data: bytes) -> str:
    return hashlib.sha1(probe.normalize(data)).hexdigest()


class StripPreamble(unittest.TestCase):
    def test_site_preamble_does_not_reach_the_hash(self):
        bare = digest(BODY)
        self.assertEqual(digest(INDEX_V1 + BODY), bare)
        self.assertEqual(digest(FRONTMATTER_V1 + INDEX_V1 + BODY), bare)

    def test_a_reworded_preamble_is_not_a_page_change(self):
        # S67: the Documentation Index header alone flagged 23 of 23 pages as changed.
        self.assertEqual(digest(FRONTMATTER_V1 + INDEX_V1 + BODY),
                         digest(FRONTMATTER_V2 + INDEX_V2 + BODY))

    def test_a_body_change_is_a_page_change(self):
        changed = BODY.replace(b"Body text", b"Body text, edited")
        self.assertNotEqual(digest(FRONTMATTER_V1 + INDEX_V1 + BODY),
                            digest(FRONTMATTER_V1 + INDEX_V1 + changed))

    def test_the_pages_own_blockquotes_are_kept(self):
        without_desc = BODY.replace(b"> Reference for Claude Code hook events.\n", b"")
        without_note = BODY.replace(b"> A note inside the page.\n", b"")
        self.assertNotEqual(digest(BODY), digest(without_desc))
        self.assertNotEqual(digest(BODY), digest(without_note))

    def test_crlf_and_bom_are_handled(self):
        crlf = (FRONTMATTER_V1 + INDEX_V1 + BODY).replace(b"\n", b"\r\n")
        self.assertEqual(digest(b"\xef\xbb\xbf" + crlf), digest(BODY))

    def test_unterminated_frontmatter_is_left_alone(self):
        odd = b"---\nagent:\n  x: y\n\n# Title\n\nText.\n"
        self.assertEqual(probe.strip_preamble(odd), odd)

    def test_a_page_without_a_preamble_is_unchanged(self):
        self.assertEqual(probe.strip_preamble(BODY), BODY)

    def test_a_page_that_is_only_preamble_hashes_as_empty(self):
        self.assertEqual(probe.normalize(FRONTMATTER_V1 + INDEX_V1), b"")


if __name__ == "__main__":
    unittest.main()
