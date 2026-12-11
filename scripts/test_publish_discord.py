import unittest

from publish_discord import editorial_style, chunks


class EditorialStyleTests(unittest.TestCase):
    def test_prose(self):
        self.assertEqual(editorial_style("Cross-tolerance — long-term post-exposure follow-up"),
                         "Cross tolerance: long term post exposure follow up")

    def test_scientific_identifiers(self):
        text = "MK-801 GLT-1 c-Fos N-acetylcysteine Kerdsan-Phusan 2026-12-11 30–60 5-HT1A"
        self.assertEqual(editorial_style(text), text)
        self.assertEqual(editorial_style("S-ketamine-treated"), "S-ketamine treated")

    def test_links_code_and_markdown(self):
        text = "<https://doi.org/10.1007/s40429-026-00818-z> [report](research/2026-12-11-test.md)\n\x60\x60\x60\nx-y\n\x60\x60\x60\n---\n- item"
        self.assertEqual(editorial_style(text), text)

    def test_normalized_deduplication(self):
        old = "Evidence-based review — cross-tolerance"
        new = "Evidence based review: cross tolerance"
        self.assertEqual(editorial_style(old), editorial_style(new))
        self.assertEqual(list(chunks(old + "\n---\n" + new)), [new, new])

    def test_message_limit_after_formatting(self):
        with self.assertRaises(ValueError):
            list(chunks("a" * 2001))


if __name__ == "__main__":
    unittest.main()
