#!/usr/bin/env python3
"""Post newly published SUDANZ articles to a Telegram channel.

Reads the Markdown files added in a push, takes the title and the first
paragraph from each one, and sends a short Arabic post with the live link to
the channel through the Telegram Bot API.

A post goes out only after the article answers on the site and shows its own
title. A new article URL exists only once the Pages deploy has succeeded, so
an unverified article is skipped and logged instead of being posted.

Usage:
  python3 scripts/telegram_publish.py --files-from changed.txt \
      --base-url https://sudanz.site [--dry-run]

Environment:
  TELEGRAM_BOT_TOKEN   bot token from BotFather
  TELEGRAM_CHAT_ID     channel @username or numeric id (-100...)

Only Python's standard library is used, so the workflow needs no install step.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

TELEGRAM_LIMIT = 4096          # Bot API hard limit for one message
TEASER_CHARS = 220             # keeps the post short on a phone screen
SEND_PAUSE_SECONDS = 3         # Telegram allows about one message per second per chat
MAX_RETRY_AFTER_SECONDS = 30   # cap waiting time on Telegram 429 responses
LIVE_ATTEMPTS = 10             # about three and a half minutes of waiting for the deploy
LIVE_PAUSE_SECONDS = 20
LIVE_TIMEOUT_SECONDS = 20


def parse_front_matter(text: str) -> tuple[dict, str]:
    """Split a Hugo file into front matter fields and the body.

    Only the simple `key: value` form is needed here; quoted values are
    unquoted, everything else is kept as-is.
    """
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    raw = text[3:end]
    body = text[end + 4:]
    fields: dict[str, str] = {}
    for line in raw.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        fields[key.strip()] = value
    return fields, body


def strip_markdown(text: str) -> str:
    """Convert basic inline/block Markdown into plain text for a teaser."""
    lines = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            if lines:
                break
            continue
        # Skip headings and horizontal rules so the teaser starts with prose.
        if line.startswith("#") or re.fullmatch(r"[-*_]{3,}", line):
            continue
        line = re.sub(r"^>\s*", "", line)
        line = re.sub(r"^(?:[-*+]|\d+\.)\s+", "", line)
        lines.append(line)
    plain = " ".join(lines)
    plain = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"\1", plain)
    plain = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", plain)
    plain = re.sub(r"`([^`]+)`", r"\1", plain)
    plain = re.sub(r"\*\*([^*]+)\*\*", r"\1", plain)
    plain = re.sub(r"__([^_]+)__", r"\1", plain)
    plain = re.sub(r"(?<!\w)\*([^*]+)\*(?!\w)", r"\1", plain)
    plain = re.sub(r"(?<!\w)_([^_]+)_(?!\w)", r"\1", plain)
    return plain


def first_paragraph(body: str) -> str:
    source = body
    article_match = re.search(r"<article[^>]*>(.*?)</article>", body, re.S)
    if article_match:
        source = article_match.group(1)
    match = re.search(r"<p[^>]*>(.*?)</p>", source, re.S)
    if match:
        text = re.sub(r"<[^>]+>", " ", match.group(1))
    else:
        text = re.sub(r"<[^>]+>", " ", strip_markdown(source))
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= TEASER_CHARS:
        return text
    window = text[:TEASER_CHARS]
    # نفضّل قطع الجملة عند آخر نقطة داخل الحد، وإلا عند آخر مسافة
    sentence = max(window.rfind(". "), window.rfind("؟ "), window.rfind("! "))
    if sentence >= TEASER_CHARS // 2:
        return window[: sentence + 1].strip()
    return window.rsplit(" ", 1)[0].rstrip("،,.;:") + "…"


def article_url(path: Path, base_url: str, custom_url: str = "") -> str:
    base = base_url.rstrip("/") + "/"
    if custom_url:
        candidate = urllib.parse.urljoin(base, custom_url.strip())
        if urllib.parse.urlparse(candidate).netloc == urllib.parse.urlparse(base).netloc:
            return candidate
    parts = path.parts
    if parts[0] != "content":
        return ""
    section = parts[1] if len(parts) > 2 else ""
    slug = path.stem
    if slug == "_index":
        return ""
    rel = f"{section}/{slug}/" if section else f"{slug}/"
    return urllib.parse.urljoin(base, rel)


def build_message(fields: dict, body: str, url: str) -> str:
    title = fields.get("title", "").strip()
    teaser = first_paragraph(body)
    tag = fields.get("tag", "").strip()
    lines = [f"<b>{html.escape(title)}</b>"]
    if teaser:
        lines += ["", html.escape(teaser)]
    lines += ["", f'<a href="{html.escape(url)}">{html.escape(url)}</a>']
    if tag:
        # الوسم يصل بصيغة "تصنيف · تصنيف فرعي": نأخذ الأول فقط ليبقى الوسم قصيراً
        primary = re.split(r"\s*·\s*", tag)[0].strip()
        hashtag = "#" + re.sub(r"[^\w\u0600-\u06FF]+", "_", primary).strip("_")
        lines += ["", html.escape(hashtag)]
    message = "\n".join(lines)
    if len(message) > TELEGRAM_LIMIT:
        message = message[: TELEGRAM_LIMIT - 1] + "…"
    return message


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def check_live(url: str, title: str) -> tuple[bool, str]:
    """Say whether the article is live on the site, and why not when it is not.

    A new article URL only answers after the Pages deploy succeeds, so this
    check is the deploy gate as well as the link check: it asks for status 200
    and for the article's own title inside the page. Anything else counts as
    not published yet.
    """
    try:
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "sudanz-telegram/1.0", "Cache-Control": "no-cache"},
        )
        with urllib.request.urlopen(request, timeout=LIVE_TIMEOUT_SECONDS) as response:
            status = response.status
            page = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        return False, f"the page answered {error.code}"
    except Exception as error:  # network error, DNS, timeout
        return False, f"the page did not answer ({type(error).__name__})"
    if status != 200:
        return False, f"the page answered {status}"
    if _normalise(title) not in _normalise(page):
        return False, "the page is live but does not show the article title yet"
    return True, "live"


def wait_until_live(url: str, title: str, attempts: int = LIVE_ATTEMPTS, pause: int = LIVE_PAUSE_SECONDS) -> tuple[bool, str]:
    reason = "not checked"
    for attempt in range(attempts):
        ok, reason = check_live(url, title)
        if ok:
            return True, reason
        if attempt < attempts - 1:
            time.sleep(pause)
    return False, reason


def send(token: str, chat_id: str, text: str) -> None:
    payload = json.dumps(
        {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": False,
        }
    ).encode("utf-8")
    for attempt in range(2):
        request = urllib.request.Request(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                result = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            if err.code == 429 and attempt == 0:
                retry_after = SEND_PAUSE_SECONDS
                try:
                    body = json.loads(err.read().decode("utf-8"))
                    retry_after = int(body.get("parameters", {}).get("retry_after", retry_after))
                except Exception:
                    pass
                time.sleep(min(max(retry_after, 1), MAX_RETRY_AFTER_SECONDS))
                continue
            raise
        if not result.get("ok"):
            raise RuntimeError(result.get("description", "Telegram rejected the message"))
        return


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--files-from", required=True, help="file listing added Markdown paths, one per line")
    parser.add_argument("--base-url", default="https://sudanz.site")
    parser.add_argument("--dry-run", action="store_true", help="print the posts instead of sending them")
    parser.add_argument("--no-wait", action="store_true", help="do not verify the live page before posting")
    parser.add_argument("--live-attempts", type=int, default=LIVE_ATTEMPTS,
                        help=f"how many times to check the live article (default {LIVE_ATTEMPTS})")
    parser.add_argument("--live-pause", type=int, default=LIVE_PAUSE_SECONDS,
                        help=f"seconds between live checks (default {LIVE_PAUSE_SECONDS})")
    args = parser.parse_args()

    # القائمة قد تصل سطراً لكل ملف أو مسافات بينها (حسب طريقة تمرير الإدخال)
    tokens = Path(args.files_from).read_text(encoding="utf-8").split()
    paths = [Path(token) for token in tokens if token.endswith(".md")]
    posts = []
    for path in paths:
        if not path.exists() or path.name == "_index.md":
            continue
        fields, body = parse_front_matter(path.read_text(encoding="utf-8"))
        title = fields.get("title", "").strip()
        if not title:
            continue
        url = article_url(path, args.base_url, fields.get("url", ""))
        if not url:
            continue
        posts.append((path, title, url, build_message(fields, body, url)))

    if not posts:
        print("no new articles to publish")
        return 0

    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    skipped: list[str] = []

    for path, title, url, message in posts:
        if args.dry_run or not token or not chat_id:
            print(f"--- {path} ---")
            print(message)
            print()
            continue
        if not args.no_wait:
            ok, reason = wait_until_live(url, title, attempts=max(1, args.live_attempts), pause=max(0, args.live_pause))
            if not ok:
                # لا نشر لخبر غير منشور: نتخطاه ونسجّله بدل إرسال رابط مكسور
                print(f"::warning::skipped {path}: {reason} ({url})", file=sys.stderr)
                skipped.append(f"{path} ({reason})")
                continue
        try:
            send(token, chat_id, message)
            print(f"posted {path}")
        except (urllib.error.URLError, RuntimeError) as error:
            print(f"failed to post {path}: {error}", file=sys.stderr)
            return 1
        time.sleep(SEND_PAUSE_SECONDS)

    if not args.dry_run and (not token or not chat_id):
        print("TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID is missing; nothing was sent")
    if skipped:
        print(f"skipped {len(skipped)} article(s) that are not live yet; nothing was posted for them:")
        for entry in skipped:
            print(f"  - {entry}")
        print("::notice::some articles were skipped because they are not live yet")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
