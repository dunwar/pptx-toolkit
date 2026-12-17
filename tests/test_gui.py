"""Headless tests for the desktop GUI helpers (no tkinter, no display).

The GUI reuses merge_presentations / compress_presentation; these tests
cover the validation + summary layer the window calls, plus an
end-to-end merge/compress through that layer on generated decks.
"""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from pptx import Presentation  # noqa: E402

from pptx_toolkit import gui  # noqa: E402


def make_deck(path, title):
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = title
    prs.save(path)


class TestGuiHelpers(unittest.TestCase):
    def test_human_size(self):
        self.assertEqual(gui.human_size(512), "512 B")
        self.assertEqual(gui.human_size(2048), "2.0 KB")

    def test_parse_compress_options(self):
        self.assertEqual(gui.parse_compress_options("1600", "75"), (1600, 75))
        with self.assertRaises(ValueError):
            gui.parse_compress_options("big", "75")
        with self.assertRaises(ValueError):
            gui.parse_compress_options("1600", "100")

    def test_validate_paths(self):
        with self.assertRaises(ValueError):
            gui.validate_pptx_paths([], minimum=2)
        with self.assertRaises(ValueError):
            gui.validate_pptx_paths(["a.txt", "b.pptx"], minimum=2)
        with self.assertRaises(ValueError):
            gui.validate_pptx_paths(["/nope/a.pptx", "/nope/b.pptx"], minimum=2)

    def test_output_must_differ_from_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            deck = os.path.join(tmp, "a.pptx")
            make_deck(deck, "A")
            with self.assertRaises(ValueError):
                gui.validate_output_path(deck, [deck])
            self.assertTrue(
                gui.validate_output_path(os.path.join(tmp, "out"), [deck])
                .endswith("out.pptx")
            )

    def test_merge_and_compress_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = os.path.join(tmp, "a.pptx"), os.path.join(tmp, "b.pptx")
            make_deck(a, "Deck A")
            make_deck(b, "Deck B")
            merged = os.path.join(tmp, "merged.pptx")
            summary = gui.run_merge([a, b], merged)
            self.assertIn("Merged 2 files (2 slides)", summary)
            self.assertTrue(os.path.isfile(merged))

            compressed = os.path.join(tmp, "a-small.pptx")
            summary = gui.run_compress(a, compressed, "1920", "80")
            self.assertIn("Re-encoded", summary)
            self.assertTrue(os.path.isfile(compressed))
            # Compressed deck still opens.
            self.assertEqual(len(Presentation(compressed).slides._sldIdLst), 1)

    def test_self_test_and_disclosure_links(self):
        self.assertIn("self-test OK", gui.self_test())
        self.assertEqual(gui.MERGE_URL, "https://aippt.org/merge-ppt")
        self.assertEqual(gui.COMPRESS_URL, "https://aippt.org/compress-ppt")
        self.assertIn("AIPPT.org", gui.DISCLOSURE)


if __name__ == "__main__":
    unittest.main()
