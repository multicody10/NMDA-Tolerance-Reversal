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
MAX_CONTENT = 2000

def send(content, image=None):
    payload = {"content": content, "allowed_mentions": {"parse": []}}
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
        body += part('Content-Disposition: form-data; name="files[0]"; filename="recovery.png"\r\nContent-Type: image/png',
                     image.read_bytes())
        body += f"--{boundary}--\r\n".encode()
        content_type = f"multipart/form-data; boundary={boundary}"
    request = urllib.request.Request(URL, data=body, method="POST",
                                    headers={"Content-Type": content_type, "User-Agent": "NMDAResearchPublisher/1.0"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                if response.status not in (200, 204):
                    raise RuntimeError(f"Unexpected HTTP status {response.status}")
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
        section = section.strip()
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
                seen.update(s.strip() for s in re.split(r'(?m)^---\s*    sections = []
    for path in paths:
        file = (ROOT / path).resolve()
        if not file.is_relative_to(ROOT / "research") or file.suffix != ".md":
            raise ValueError("Only Markdown research entries may be published.")
        for section in chunks(file.read_text(encoding='utf-8')):
            if section not in seen:
                sections.append(section)
                seen.add(section)
    for section in sections:
        send(section)
        time.sleep(0.6)
    if args.diagrams:
        with tempfile.TemporaryDirectory() as tmp:
            image = Path(tmp) / 'recovery.png'
            subprocess.run(['rsvg-convert', str(ROOT / 'diagrams/recovery.svg'), '-o', str(image)], check=True)
            send('**Research diagrams:** conceptual adaptation, receptor trafficking and illustrative recovery model. Not clinical data.', image)
    print(f'Published {len(sections)} new research sections and {int(args.diagrams)} diagram attachment(s).')
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as error:
        print(f"Publishing failed: {type(error).__name__}", file=sys.stderr)
        sys.exit(1)
, previous) if s.strip())
    sections = []
    for path in paths:
        file = (ROOT / path).resolve()
        if not file.is_relative_to(ROOT / "research") or file.suffix != ".md":
            raise ValueError("Only Markdown research entries may be published.")
        sections.extend(chunks(file.read_text(encoding="utf-8")))
    with tempfile.TemporaryDirectory() as tmp:
        image = Path(tmp) / "recovery.png"
        subprocess.run(["rsvg-convert", str(ROOT / "diagrams/recovery.svg"), "-o", str(image)], check=True)
        for section in sections:
            send(section)
            time.sleep(0.6)
        send("**Research diagrams:** conceptual adaptation, receptor trafficking and illustrative recovery model. Not clinical data.", image)
    print(f"Published {len(sections)} research sections and one diagram attachment.")
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as error:
        print(f"Publishing failed: {type(error).__name__}", file=sys.stderr)
        sys.exit(1)
