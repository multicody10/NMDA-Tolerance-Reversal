# Discord publishing

Research entries are written in Discord compatible Markdown under `research/`. Separate messages with a line containing `---`. The publisher sends new sections in order and attaches one PNG for each newly added or changed SVG; unchanged figures are skipped on pushes.

Use spaces in compound words, not hyphens, and do not use em dashes in original prose. Preserve scientific identifiers and URLs. Use descriptive masked source links with angle brackets around the destination, for example `[PMID 12345678](<https://pubmed.ncbi.nlm.nih.gov/12345678/>)` or `[Study title](<https://doi.org/10.1234/example>)`. The publisher automatically masks bare and angle bracketed HTTP(S) links using short source labels, preserves existing labels, and sets Discord's SUPPRESS_EMBEDS flag. Explicit source and reference lines are rendered as Discord subtext (`-# `), without a `Sources:` or `References:` prefix. Multiple links are separated by plain text commas outside the link markup, for example `-# [PMID 123](<https://pubmed.ncbi.nlm.nih.gov/123/>), [PMID 456](<https://pubmed.ncbi.nlm.nih.gov/456/>)`. Citation annotations and ordinary inline prose links are retained. Citation lines immediately follow their paragraph without an empty line above, and one empty line follows each citation group before ordinary prose, but not before a heading. Across separate Discord messages, a zero width space preserves the blank line when either message has room within the character limit. Use `#` for the report title and `##` for major sections such as Question, Human evidence, Interpretation and Next question, with body text on the next line. The publisher automatically promotes these structural bold labels to headings. Do not insert empty lines immediately before or after any Discord heading. A citation, the next heading and its body can occupy consecutive lines. Retain blank lines between ordinary paragraphs and after citation groups before ordinary prose. Keep minor bold lead-ins and the Search note inline. Message limits are checked after formatting. Existing research Markdown is not rewritten.

## Titles

Do not include dates in Discord post titles or headings. Write an undated title in the opening research heading, since the publisher uses it for Discord. Keep the archive date in the filename and use dates in the body only where they matter.

## Each new finding

Put the evidence and its citations first. Then add both of these headings below that finding:

- **Criticism:** Be blunt, sardonic and specific about what the evidence fails to show. Swear when it makes the point better, not just louder. Name the missing control, weak endpoint or unjustified leap. Criticize claims and methods, not people, and do not invent a flaw to meet the tone.
- **Wishful Thinking:** Say what might follow if the result holds up, how it could help explain or reverse established DXM or ketamine tolerance, and what observation would support or kill the idea. Label speculation as speculation. Do not frame it as personal treatment advice.

Use `### Criticism` and `### Wishful Thinking` under a finding, or `##` for a standalone section. Preserve these headings in Discord, use a message break if needed to stay under 2,000 characters, and do not replay prior posts just to retrofit the format.

## One time setup

1. Regenerate the Discord webhook token if it has been shared outside your private environment.
2. Open the repository's **Settings → Secrets and variables → Actions**.
3. Select **New repository secret**, name it `DISCORD_WEBHOOK_URL`, and paste the full webhook URL as its value.
4. Open **Actions → Publish research to Discord → Run workflow** only for an explicit replay. Supply the desired research file (for example `research/2026-12-06-initial.md`) or select the diagram checkbox to explicitly replay all figures. Leaving both blank sends nothing.

The workflow runs when research entries or diagrams change on the default branch. Push runs suppress exact sections already present at the previous commit and send only added or changed SVGs. Manual runs require explicit replay inputs. Rerunning an old push or manually replaying a file can duplicate messages. Semantic overlap must be prevented during research authoring; exact text comparison cannot detect paraphrases.

The webhook is never committed to source control. Keep public research entries free of private medical histories and other identifying details. The workflow does not autonomously conduct research; it publishes research that has been committed.

## Additional thread mirror

The existing feed stays unchanged. New incremental research and changed figures also publish to Discord thread [1587531795723722874](https://discord.com/channels/1064158617684680746/1587531795723722874) when the separate repository secret `DISCORD_MIRROR_WEBHOOK_URL` is configured. Create an incoming webhook in that thread's parent channel, not the thread itself, and store its plain URL in [repository Actions secrets](https://github.com/multicody10/NMDA-Tolerance-Reversal/settings/secrets/actions). Do not paste the credential into source, chat, or the existing webhook secret. The workflow adds the thread ID and requests a delivery confirmation; it rejects responses with an unexpected destination.

If the secret is absent, the mirror step explicitly says so and the original feed continues. Explicit replays and manual runs remain original-feed only; the mirror starts with new content, not the backlog. A failed mirror does not justify rerunning an entire push, which could duplicate already published sections.

## Local publishing

The same publisher can be executed with Python 3 and `rsvg-convert` installed:

```bash
export DISCORD_WEBHOOK_URL="your-private-webhook"
python scripts/publish_discord.py --diagrams research/2026-12-06-initial.md
```

No user mentions are enabled in the generated messages.

For a targeted replay via Git when manual dispatch is unavailable, a push that triggers this workflow may use the exact single line commit message `[replay discord] research/<filename>.md`. This explicitly republishes only that file, without diagrams or archive deduplication. Use only for requested replays.
