# парсит открытый канал t.me/s/... и репостит новые посты в чат
import json
import os
import re
import sys
from html import unescape
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

SEEN_FILE = Path(__file__).parent / "data" / "seen.json"
SOURCE = os.getenv("SOURCE_CHANNEL", "durov").lstrip("@")
PAGE_URL = f"https://t.me/s/{SOURCE}"

MSG_RE = re.compile(
    r'data-post="([^"]+)"[\s\S]*?'
    r'(?:<div class="tgme_widget_message_text[^"]*"[^>]*>([\s\S]*?)</div>)?',
    re.MULTILINE,
)
TAG_RE = re.compile(r"<[^>]+>")


def read_seen():
    if not SEEN_FILE.exists():
        return set()
    return set(json.loads(SEEN_FILE.read_text(encoding="utf-8")))


def write_seen(ids):
    SEEN_FILE.parent.mkdir(exist_ok=True)
    SEEN_FILE.write_text(json.dumps(sorted(ids), ensure_ascii=False, indent=2), encoding="utf-8")


def clean_html(raw):
    if not raw:
        return ""
    text = TAG_RE.sub("", raw)
    return unescape(text).strip()


def get_posts():
    req = Request(PAGE_URL, headers={"User-Agent": "Mozilla/5.0"})
    html = urlopen(req, timeout=25).read().decode("utf-8", errors="replace")

    out = []
    for post_id, raw_text in MSG_RE.findall(html):
        text = clean_html(raw_text)
        link = f"https://t.me/{post_id}"
        if text:
            body = f"{text}\n\n{link}"
        else:
            body = link
        out.append((post_id, body))
    return out


def tg_send(token, chat_id, text):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    body = urlencode({"chat_id": chat_id, "text": text}).encode()
    req = Request(url, data=body, method="POST")
    resp = urlopen(req, timeout=25).read().decode()
    if '"ok":true' not in resp:
        raise RuntimeError(resp)


def main():
    token = os.getenv("BOT_TOKEN")
    chat_id = os.getenv("TARGET_CHAT_ID")
    if not token or not chat_id:
        print("нужны BOT_TOKEN и TARGET_CHAT_ID в .env", file=sys.stderr)
        sys.exit(1)

    seen = read_seen()
    sent = 0

    for post_id, body in get_posts():
        if post_id in seen:
            continue
        tg_send(token, chat_id, body)
        seen.add(post_id)
        sent += 1
        print("отправил:", post_id)

    write_seen(seen)
    print(f"готово, новых: {sent}")


if __name__ == "__main__":
    main()
