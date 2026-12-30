import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
URL = os.environ.get("DISCORD_WEBHOOK_URL", "")
THREAD_ID = os.environ.get("DISCORD_THREAD_ID", "")
MAX_CONTENT = 2000

# Apply editorial style only to prose; keep links, identifiers and code intact.
STYLE_EXCEPTIONS = set("""F1FO-ATPase GLT-1 IL-10 IL-1β IL-6 Kerdsan-Phusan L-carnitine MK-801 NF-κB PSD-95 Sánchez-Vidaña WAIS-R c-Fos 4-HNE D-cycloserine D-serine DL-TBOA Hai-Quyen Hyoung-Chun IFN-γ N-acetylcysteine S-ketamine TNF-α The-Vinh alpha-1 3-kinase 5-HT1A Bao-Chemg Chi-Hsiang Chia-Yuan Ching-Chun Hsin-Chien ICP-MS J-STAGE Kopes-Kerr Lei-Chen Melick-Shield N-methyl-d-aspartate-NR1 Nudmamud-Thanoi P2-G19 Shin-Hung Tatard-Leitman Ti-Fei Tung-Po Tzen-Wen Wen-Ling Wu-Chien Yao-Min Yee-Yung phospho-CaMKII dopamine-D1""".split())
STYLE_PROTECTED = re.compile(r"\x60\x60\x60[\s\S]*?\x60\x60\x60|\x60[^\x60\n]+\x60|https?://[^\s<>]+|(?<=\]\()[^)\n]+|\b10\.\d{4,9}/[^\s<>\]|]+|(?:[\w.-]+/)+[\w.-]+\.(?:md|svg|py|yml|pdf)(?:#[\w.-]+)?")
STYLE_WORD = re.compile(r"[^\W_]+(?:[-\u2010\u2011\u2013][^\W_]+)+")

def editorial_style(text):
    def word(match):
        token = match.group()
        if (token in STYLE_EXCEPTIONS
                or re.fullmatch(r"[A-Z0-9]+(?:-[A-Z0-9]+)+", token)
                or re.fullmatch(r"\d+(?:[-–]\d+)+", token)
                or re.fullmatch(r"s\d+(?:-\d+)+-[a-zA-Z0-9]+", token)):
            return token
        for identifier in STYLE_EXCEPTIONS:
            if token.startswith(identifier + "-"):
                return identifier + re.sub(r"[-\u2010\u2011\u2013]", " ", token[len(identifier):])
        return re.sub(r"[-\u2010\u2011\u2013]", " ", token)

    def prose(value):
        return re.sub(r"[ \t]*\u2014[ \t]*", ": ", STYLE_WORD.sub(word, value))

    pieces = []
    start = 0
    for match in STYLE_PROTECTED.finditer(text):
        pieces.extend((prose(text[start:match.start()]), match.group()))
        start = match.end()
    pieces.append(prose(text[start:]))
    return "".join(pieces)



# Preserve code, existing link labels and relative Markdown destinations.
LINK_URL = r"https?://(?:[^\s<>()\[\]]|\([^\s<>()]*\))+"
LINK_TOKEN = re.compile(
    r"\x60\x60\x60[\s\S]*?\x60\x60\x60|\x60[^\x60\n]+\x60"
    r"|\[(?P<label>[^\]\n]+)\]\((?:<(?P<masked_angle>https?://[^\s<>]+)>|(?P<masked_bare>" + LINK_URL + r"))\)"
    r"|\[[^\]\n]+\]\([^\n)]*\)"
    r"|<(?P<angle>https?://[^\s<>]+)>|(?P<bare>" + LINK_URL + r")"
)

def source_label(url):
    parsed = urllib.parse.urlsplit(url)
    host = (parsed.hostname or "").lower()
    path = parsed.path.strip("/")
    if host == "pubmed.ncbi.nlm.nih.gov" and path.isdigit():
        return "PMID " + path
    match = re.search(r"(?:^|/)(PMC\d+)(?:/|$)", path, re.IGNORECASE)
    if host in ("pmc.ncbi.nlm.nih.gov", "www.ncbi.nlm.nih.gov") and match:
        return match.group(1).upper()
    if host in ("doi.org", "dx.doi.org"):
        return "DOI"
    if host == "github.com":
        return "GitHub"
    return host.removeprefix("www.") or "Source"


SOURCE_PREFIX = re.compile(r"(?i)(?<!\S)(?:\*\*|__)?(?:sources?|references?|citations?)(?:\*\*|__)?\s*:(?:\*\*|__)?[ \t]*")
MASKED_SOURCE = re.compile(r"\[[^\]\n]+\]\(<https?://[^\s<>]+>\)")
DISCORD_HEADING = re.compile(r"^#{1,3}[ \t]+\S")


def is_source_line(line):
    return line.startswith("-# ") and bool(MASKED_SOURCE.search(line))

def space_source_lines(text):
    """Keep citations attached to prose, with one blank line after a citation group."""
    result = []
    in_fence = False
    after_source = False
    for line in text.split("\n"):
        if not in_fence and is_source_line(line):
            while result and not result[-1].strip():
                result.pop()
            result.append(line)
            after_source = True
            continue
        if after_source:
            if line == "\u200b":
                result.append(line)
                after_source = False
                continue
            if not line.strip():
                continue
            result.append("")
            after_source = False
        result.append(line)
        if line.lstrip().startswith("\x60\x60\x60"):
            in_fence = not in_fence
    return "\n".join(result)

def space_discord_messages(sections):
    """Preserve a visible blank line even across separate Discord messages."""
    messages = list(sections)
    for i in range(len(messages) - 1):
        if (not is_source_line(sections[i].rstrip().split("\n")[-1])
                or DISCORD_HEADING.match(sections[i + 1])):
            continue
        # Discord may trim empty trailing lines; a zero width space keeps the line.
        if len(messages[i].encode("utf-16-le")) // 2 + 2 <= MAX_CONTENT:
            messages[i] += "\n\u200b"
        elif len(messages[i + 1].encode("utf-16-le")) // 2 + 2 <= MAX_CONTENT:
            messages[i + 1] = "\u200b\n" + messages[i + 1]
    return messages


def source_subtext(text):
    """Format explicit citation lines without changing citations in running prose."""
    lines = []
    bibliography = False
    in_fence = False
    for line in text.split("\n"):
        if line.lstrip().startswith("\x60\x60\x60"):
            in_fence = not in_fence
            bibliography = False
            lines.append(line)
            continue
        if in_fence:
            lines.append(line)
            continue
        stripped = line.strip()
        prefix = SOURCE_PREFIX.match(stripped)
        if prefix and not stripped[prefix.end():]:
            bibliography = True
            continue
        links = list(MASKED_SOURCE.finditer(line))
        if not stripped or stripped.startswith("#"):
            bibliography = False
        marker = SOURCE_PREFIX.search(line) if links else None
        if marker and any(link.start() <= marker.start() < link.end() for link in links):
            marker = None
        subtext = stripped.startswith("-# ")
        only_links = bool(links) and not re.sub(r"[\s,;.]|\band\b", "", MASKED_SOURCE.sub("", line))
        if not links or not (marker or subtext or bibliography or only_links):
            lines.append(line)
            continue
        if marker:
            before = line[:marker.start()].rstrip()
            if before and before != "-#":
                lines.append(before)
            body = line[marker.end():].strip()
        else:
            body = stripped.removeprefix("-# ").strip()
        matches = list(MASKED_SOURCE.finditer(body))
        if not matches:
            lines.append("-# " + body)
            continue
        pieces = [body[:matches[0].start()], matches[0].group()]
        end = matches[0].end()
        for match in matches[1:]:
            gap = body[end:match.start()].strip()
            gap = re.sub(r"(?:[,;]\s*|\band\s*)+$", "", gap, flags=re.IGNORECASE).strip()
            if gap:
                pieces.append(" " + gap.lstrip(",;").strip())
            pieces.extend((", ", match.group()))
            end = match.end()
        pieces.append(body[end:])
        lines.append("-# " + "".join(pieces).strip())
    return space_source_lines("\n".join(lines))



# Promote structural labels, not every bold lead-in, to Discord headings.
MAJOR_SECTION = re.compile(
    r"^\*\*(Question|Research question|Human evidence|Animal evidence|Evidence|"
    r"Interpretation|Next question|Findings|Key findings|Conclusion|Limitations|"
    r"Mechanism|Clinical evidence|Preclinical evidence):\*\*[ \t]*(.*)$",
    re.IGNORECASE,
)

def section_headings(text):
    """Keep Discord headings flush with adjacent text without touching code blocks."""
    lines = []
    in_fence = False
    after_heading = False

    def is_spacer(line):
        return not line.strip().strip("\u200b").strip()

    for line in text.split("\n"):
        if after_heading and is_spacer(line):
            continue
        after_heading = False
        if line.lstrip().startswith("\x60\x60\x60"):
            in_fence = not in_fence
            lines.append(line)
            continue
        if in_fence:
            lines.append(line)
            continue
        match = MAJOR_SECTION.fullmatch(line)
        if match or DISCORD_HEADING.match(line):
            while lines and is_spacer(lines[-1]):
                lines.pop()
            lines.append("## " + match.group(1) if match else line)
            if match and match.group(2):
                lines.append(match.group(2))
            else:
                after_heading = True
        else:
            lines.append(line)
    return "\n".join(lines)


def discord_format(text):
    def replace(match):
        masked = match.group("masked_angle") or match.group("masked_bare")
        if masked:
            return f'[{match.group("label")}](<{masked}>)'
        url = match.group("angle") or match.group("bare")
        if not url:
            return match.group()
        suffix = ""
        if match.group("bare"):
            # Do not include sentence punctuation in a bare URL.
            clean = url.rstrip(".,;:!?")
            suffix = url[len(clean):]
            url = clean
        return f"[{source_label(url)}](<{url}>){suffix}"
    return section_headings(source_subtext(LINK_TOKEN.sub(replace, editorial_style(text))))


def webhook_request_url():
    """Use server-confirmed delivery when targeting a particular Discord thread."""
    if not THREAD_ID:
        return URL
    if not re.fullmatch(r"[0-9]{17,20}", THREAD_ID):
        raise ValueError("Expected a Discord thread snowflake.")
    parsed = urllib.parse.urlsplit(URL)
    if parsed.query or parsed.fragment:
        raise ValueError("Use the plain parent-channel webhook URL for thread delivery.")
    query = urllib.parse.urlencode({"thread_id": THREAD_ID, "wait": "true"})
    return urllib.parse.urlunsplit(parsed._replace(query=query))


def send(content, image=None):
    payload = {"content": discord_format(content), "flags": 4, "allowed_mentions": {"parse": []}}
    if image is None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        content_type = "application/json"
    else:
        boundary = uuid.uuid4().hex
        def part(header, data):
            return (f"--{boundary}\r\n{header}\r\n\r\n".encode()
                    + data + b"\r\n")
        body = part('Content-Disposition: form-data; name="payload_json"\r\nContent-Type: application/json',
                    json.dumps(payload, ensure_ascii=False).encode())
        body += part('Content-Disposition: form-data; name="files[0]"; filename="' + image.name + '"\r\nContent-Type: image/png',
                     image.read_bytes())
        body += f"--{boundary}--\r\n".encode()
        content_type = f"multipart/form-data; boundary={boundary}"
    request = urllib.request.Request(webhook_request_url(), data=body, method="POST",
                                    headers={"Content-Type": content_type, "User-Agent": "NMDAResearchPublisher/1.0"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                if response.status not in (200, 204):
                    raise RuntimeError(f"Unexpected HTTP status {response.status}")
                if THREAD_ID:
                    if response.status != 200:
                        raise RuntimeError("Discord did not confirm thread delivery.")
                    try:
                        message = json.loads(response.read())
                    except (ValueError, TypeError):
                        raise RuntimeError("Discord returned an invalid delivery confirmation.") from None
                    if not isinstance(message, dict) or str(message.get("channel_id", "")) != THREAD_ID or not message.get("id"):
                        raise RuntimeError("Discord did not confirm the configured thread.")
                return
        except urllib.error.HTTPError as error:
            if error.code == 429 and attempt < 4:
                try:
                    delay = float(json.loads(error.read()).get("retry_after", 2))
                except (ValueError, TypeError):
                    delay = 2
                time.sleep(min(max(delay, 1), 60))
                continue
            raise RuntimeError(f"Discord rejected delivery (HTTP {error.code}).") from None
        except urllib.error.URLError:
            raise RuntimeError("Could not reach Discord.") from None

def chunks(text):
    for section in re.split(r"(?m)^---\s*$", text):
        section = discord_format(section.strip())
        if not section:
            continue
        # Keep message boundaries explicit to preserve Markdown/code fences.
        if len(section.encode("utf-16-le")) // 2 > MAX_CONTENT:
            raise ValueError("Research section exceeds Discord's message limit; divide it with --- before publishing.")
        yield section

def main():
    if not URL:
        print("No DISCORD_WEBHOOK_URL secret configured; nothing was sent.")
        return 0
    parsed = urllib.parse.urlsplit(URL)
    if parsed.scheme != "https" or parsed.netloc != "discord.com" or not re.fullmatch(r"/api/webhooks/\d+/[A-Za-z0-9_-]+", parsed.path):
        raise ValueError("Expected a Discord HTTPS webhook URL.")
    webhook_request_url()
    parser = argparse.ArgumentParser()
    parser.add_argument('--diagrams', action='store_true')
    parser.add_argument('--base', help='Prior commit used for exact-section deduplication')
    parser.add_argument('paths', nargs='*')
    args = parser.parse_args()
    paths = [Path(arg) for arg in args.paths]
    seen = set()
    if args.base:
        previous_paths = subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', '-z', args.base, 'research/'], cwd=ROOT).decode().split('\0')
        for previous_path in previous_paths:
            if previous_path.endswith('.md'):
                previous = subprocess.check_output(['git', 'show', f'{args.base}:{previous_path}'], cwd=ROOT).decode('utf-8')
                seen.update(discord_format(s.strip()) for s in re.split(r"(?m)^---\s*$", previous) if s.strip())
    sections = []
    for path in paths:
        file = (ROOT / path).resolve()
        if not file.is_relative_to(ROOT / "research") or file.suffix != ".md":
            raise ValueError("Only Markdown research entries may be published.")
        for section in chunks(file.read_text(encoding='utf-8')):
            if section not in seen:
                sections.append(section)
                seen.add(section)
    diagrams = []
    if args.diagrams:
        if args.base:
            changed = subprocess.check_output(
                ['git', 'diff', '--name-only', '-z', '--diff-filter=ACMR', args.base, 'HEAD', '--', 'diagrams/'],
                cwd=ROOT).decode().split('\0')
            diagrams = [ROOT / name for name in changed if name.endswith('.svg')]
        else:
            diagrams = sorted((ROOT / 'diagrams').glob('*.svg'))
    for section in space_discord_messages(sections):
        send(section)
        time.sleep(0.6)
    if diagrams:
        with tempfile.TemporaryDirectory() as tmp:
            for diagram in diagrams:
                image = Path(tmp) / (diagram.stem + '.png')
                subprocess.run(['rsvg-convert', str(diagram), '-o', str(image)], check=True)
                title = diagram.stem.replace('-', ' ').title()
                send(f'**Research figure: {title}**: conceptual illustration; not clinical data.', image)
                time.sleep(0.6)
    print(f'Published {len(sections)} new research sections and {len(diagrams)} diagram attachment(s).')
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as error:
        print(f"Publishing failed: {type(error).__name__}", file=sys.stderr)
        sys.exit(1)
