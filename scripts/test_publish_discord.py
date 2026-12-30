import unittest

from publish_discord import editorial_style, chunks, discord_format, send, space_discord_messages, webhook_request_url
from unittest.mock import patch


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


    def test_source_links(self):
        text = "Sources: <https://pubmed.ncbi.nlm.nih.gov/123/> https://pmc.ncbi.nlm.nih.gov/articles/PMC456/."
        expected = "-# [PMID 123](<https://pubmed.ncbi.nlm.nih.gov/123/>), [PMC456](<https://pmc.ncbi.nlm.nih.gov/articles/PMC456/>)."
        self.assertEqual(discord_format(text), expected)
        self.assertEqual(discord_format(expected), expected)
        self.assertEqual(list(chunks(text)), [expected])

    def test_existing_labels_and_code(self):
        text = "[Study](https://doi.org/10.1234/a(b)) [report](research/test.md) " + "\x60<https://example.org>\x60"
        expected = "[Study](<https://doi.org/10.1234/a(b)>) [report](research/test.md) " + "\x60<https://example.org>\x60"
        self.assertEqual(discord_format(text), expected)
        self.assertEqual(discord_format(expected), expected)

    def test_link_normalized_deduplication(self):
        self.assertEqual(discord_format("https://pubmed.ncbi.nlm.nih.gov/123/"),
                         discord_format("<https://pubmed.ncbi.nlm.nih.gov/123/>"))

    def test_message_limit_includes_link_markup(self):
        url = "https://doi.org/10.1234/example"
        with self.assertRaises(ValueError):
            list(chunks("a" * (2000 - len(url) - 1) + " " + url))

    @patch("publish_discord.urllib.request.urlopen")
    @patch("publish_discord.URL", "https://discord.com/api/webhooks/123/example")
    def test_webhook_suppresses_embeds(self, mock_open):
        import json
        mock_open.return_value.__enter__.return_value.status = 204
        send("https://doi.org/10.1234/example")
        payload = json.loads(mock_open.call_args.args[0].data)
        self.assertEqual(payload["flags"], 4)
        self.assertEqual(payload["content"], "-# [DOI](<https://doi.org/10.1234/example>)")



    @patch("publish_discord.urllib.request.urlopen")
    @patch("publish_discord.URL", "https://discord.com/api/webhooks/123/example")
    @patch("publish_discord.THREAD_ID", "1587531795723722874")
    def test_thread_webhook_confirms_destination(self, mock_open):
        response = mock_open.return_value.__enter__.return_value
        response.status = 200
        response.read.return_value = b'{"id":"123456789","channel_id":"1587531795723722874"}'
        send("Research update")
        request = mock_open.call_args.args[0]
        self.assertEqual(request.full_url, "https://discord.com/api/webhooks/123/example?thread_id=1587531795723722874&wait=true")

    @patch("publish_discord.urllib.request.urlopen")
    @patch("publish_discord.URL", "https://discord.com/api/webhooks/123/example")
    @patch("publish_discord.THREAD_ID", "1587531795723722874")
    def test_thread_does_not_accept_wrong_channel_or_unconfirmed_send(self, mock_open):
        response = mock_open.return_value.__enter__.return_value
        response.status = 200
        response.read.return_value = b'{"id":"123456789","channel_id":"wrong"}'
        with self.assertRaises(RuntimeError):
            send("Research update")
        response.status = 204
        with self.assertRaises(RuntimeError):
            send("Research update")

    @patch("publish_discord.URL", "https://discord.com/api/webhooks/123/example")
    @patch("publish_discord.THREAD_ID", "123&wait=false")
    def test_invalid_thread_rejected(self):
        with self.assertRaises(ValueError):
            webhook_request_url()

    @patch("publish_discord.URL", "https://discord.com/api/webhooks/123/example?thread_id=another")
    @patch("publish_discord.THREAD_ID", "1587531795723722874")
    def test_thread_webhook_does_not_accept_conflicting_query(self):
        with self.assertRaises(ValueError):
            webhook_request_url()

    def test_subtext_annotations_and_commas(self):
        raw = "Sources: <https://pubmed.ncbi.nlm.nih.gov/123/> <https://pmc.ncbi.nlm.nih.gov/articles/PMC456/> (abstract 096) and <https://pubmed.ncbi.nlm.nih.gov/789/>"
        expected = "-# [PMID 123](<https://pubmed.ncbi.nlm.nih.gov/123/>), [PMC456](<https://pmc.ncbi.nlm.nih.gov/articles/PMC456/>) (abstract 096), [PMID 789](<https://pubmed.ncbi.nlm.nih.gov/789/>)"
        self.assertEqual(discord_format(raw), expected)
        self.assertEqual(discord_format(expected), expected)

    def test_bibliography_and_inline_source(self):
        raw = "Sources:\nInulin: <https://pubmed.ncbi.nlm.nih.gov/123/>\n\nClaim. Source: <https://doi.org/10.1234/example>."
        expected = "-# Inulin: [PMID 123](<https://pubmed.ncbi.nlm.nih.gov/123/>)\n\nClaim.\n-# [DOI](<https://doi.org/10.1234/example>)."
        self.assertEqual(discord_format(raw), expected)
        self.assertEqual(discord_format(expected), expected)

    def test_existing_inline_link_and_code(self):
        raw = "Read [this paper](<https://doi.org/10.1234/example>) for context.\n\x60\x60\x60\nSources: <https://example.org>\n\x60\x60\x60"
        self.assertEqual(discord_format(raw), raw)



    def test_source_spacing(self):
        raw = "First paragraph.\n\n\nSources: <https://pubmed.ncbi.nlm.nih.gov/123/>\nSecond paragraph.\n\nSources: <https://pubmed.ncbi.nlm.nih.gov/456/>\n\n\nThird paragraph."
        expected = "First paragraph.\n-# [PMID 123](<https://pubmed.ncbi.nlm.nih.gov/123/>)\n\nSecond paragraph.\n-# [PMID 456](<https://pubmed.ncbi.nlm.nih.gov/456/>)\n\nThird paragraph."
        self.assertEqual(discord_format(raw), expected)
        self.assertEqual(discord_format(expected), expected)

    def test_source_group_and_code_spacing(self):
        raw = "Paragraph.\n\nSources:\n<https://pubmed.ncbi.nlm.nih.gov/123/>\n<https://pubmed.ncbi.nlm.nih.gov/456/>\n\n\x60\x60\x60\n-# [Example](<https://example.org>)\ncode\n\x60\x60\x60"
        expected = "Paragraph.\n-# [PMID 123](<https://pubmed.ncbi.nlm.nih.gov/123/>)\n-# [PMID 456](<https://pubmed.ncbi.nlm.nih.gov/456/>)\n\n\x60\x60\x60\n-# [Example](<https://example.org>)\ncode\n\x60\x60\x60"
        self.assertEqual(discord_format(raw), expected)
        self.assertEqual(discord_format(expected), expected)

    def test_source_spacing_across_messages(self):
        first = discord_format("Paragraph.\n\nSources: <https://pubmed.ncbi.nlm.nih.gov/123/>")
        sections = [first, "Next paragraph."]
        self.assertEqual(space_discord_messages(sections), [first + "\n\u200b", "Next paragraph."])
        self.assertEqual(discord_format(first + "\n\u200b"), first + "\n\u200b")
        full = "a" * (1999 - len(first)) + "\n" + first
        self.assertEqual(len(full), 2000)
        self.assertEqual(space_discord_messages([full, "Next paragraph."]), [full, "\u200b\nNext paragraph."])
        self.assertEqual(space_discord_messages([first]), [first])



    def test_major_headings_and_citation_spacing(self):
        raw = "# Report\n\n**Question:** What changed?\n\n**Human evidence:** Evidence.\n\nSources: <https://pubmed.ncbi.nlm.nih.gov/123/>\n\n**Different effects.** More evidence.\n\n**Interpretation:** Results.\n\n**Next question:** What next?\n\n**Search:** Methods."
        expected = "# Report\n## Question\nWhat changed?\n## Human evidence\nEvidence.\n-# [PMID 123](<https://pubmed.ncbi.nlm.nih.gov/123/>)\n\n**Different effects.** More evidence.\n## Interpretation\nResults.\n## Next question\nWhat next?\n\n**Search:** Methods."
        self.assertEqual(discord_format(raw), expected)
        self.assertEqual(discord_format(expected), expected)

    def test_heading_after_sources(self):
        raw = "Evidence.\n\nSources: <https://pubmed.ncbi.nlm.nih.gov/123/>\n\n**Interpretation:** Results."
        expected = "Evidence.\n-# [PMID 123](<https://pubmed.ncbi.nlm.nih.gov/123/>)\n## Interpretation\nResults."
        self.assertEqual(discord_format(raw), expected)
        self.assertEqual(discord_format(expected), expected)
        sections = expected.split("\n## ")
        sections[1] = "## " + sections[1]
        self.assertEqual(space_discord_messages(sections), sections)

    def test_headings_inside_code_untouched(self):
        raw = "\x60\x60\x60\n**Question:** example\n\n## Example\n\x60\x60\x60"
        self.assertEqual(discord_format(raw), raw)


if __name__ == "__main__":
    unittest.main()
