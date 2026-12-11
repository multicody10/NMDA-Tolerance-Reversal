# Discord publishing

Research entries are written in Discord compatible Markdown under `research/`. Separate messages with a line containing `---`. The publisher sends new sections in order and attaches one PNG for each newly added or changed SVG; unchanged figures are skipped on pushes.

Use spaces in compound words, not hyphens, and do not use em dashes in original prose. Preserve scientific identifiers and URLs. Use angle brackets around study links to suppress previews.

## One time setup

1. Regenerate the Discord webhook token if it has been shared outside your private environment.
2. Open the repository's **Settings → Secrets and variables → Actions**.
3. Select **New repository secret**, name it `DISCORD_WEBHOOK_URL`, and paste the full webhook URL as its value.
4. Open **Actions → Publish research to Discord → Run workflow** only for an explicit replay. Supply the desired research file (for example `research/2026-12-06-initial.md`) or select the diagram checkbox to explicitly replay all figures. Leaving both blank sends nothing.

The workflow runs when research entries or diagrams change on the default branch. Push runs suppress exact sections already present at the previous commit and send only added or changed SVGs. Manual runs require explicit replay inputs. Rerunning an old push or manually replaying a file can duplicate messages. Semantic overlap must be prevented during research authoring; exact text comparison cannot detect paraphrases.

The webhook is never committed to source control. Keep public research entries free of private medical histories and other identifying details. The workflow does not autonomously conduct research; it publishes research that has been committed.

## Local publishing

The same publisher can be executed with Python 3 and `rsvg-convert` installed:

```bash
export DISCORD_WEBHOOK_URL="your-private-webhook"
python scripts/publish_discord.py --diagrams research/2026-12-06-initial.md
```

No user mentions are enabled in the generated messages.
