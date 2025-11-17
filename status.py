import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
import re
from html import unescape

RSS_URL = "https://status.openai.com/feed.rss"
POLL_INTERVAL = 60  # sec
def now_utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

def fetch_rss():
    with urllib.request.urlopen(RSS_URL, timeout=10) as resp:
        return resp.read().decode("utf-8", errors="ignore")

def strip_html(html: str) -> str:
    if not html:
        return ""
    text = unescape(html)
    text = re.sub(r"<\s*br\s*/?>", "\n", text, flags=re.I)
    text = re.sub(r"<\s*li\s*>", "- ", text, flags=re.I)
    text = re.sub(r"</\s*li\s*>", "\n", text, flags=re.I)
    text = re.sub(r"<\s*ul\s*>", "\n", text, flags=re.I)
    text = re.sub(r"</\s*ul\s*>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def parse_items(rss_xml: str):
    root = ET.fromstring(rss_xml)
    channel = root.find("channel")
    if channel is None:
        return []

    items = []
    for item in channel.findall("item"):
        title = (item.findtext("title") or "").strip()
        desc = (item.findtext("description") or "").strip()
        pub = (item.findtext("pubDate") or "").strip()
        link = (item.findtext("link") or "").strip()
        key = f"{title}::{pub}"

        items.append(
            {
                "id": key,
                "title": title or "No title",
                "description": strip_html(desc) or "No description",
                "published_at": pub or "No pubDate",
                "link": link,
            }
        )
    return items


def log_incident(inc):
    print(f"[{now_utc()}] Product: {inc['title']}")
    print(f"Status: {inc['description']}")
    if inc["link"]:
        print(f"More details: {inc['link']}")
    print("-" * 80)


def check_once(seen_ids: set):
    items = parse_items(fetch_rss())
    if not items:
        print(f"[{now_utc()}] No incidents in feed.")
        return

    new_count = 0
    for inc in reversed(items):
        if inc["id"] not in seen_ids:
            log_incident(inc)
            seen_ids.add(inc["id"])
            new_count += 1

    if new_count == 0:
        print(f"[{now_utc()}] No new incidents since last check.")


def main():
    print(f"Src: {RSS_URL}")
    print(f"Polling every {POLL_INTERVAL} seconds.\n")

    seen_ids = set()
    try:
        check_once(seen_ids)
    except Exception as e:
        print(f"[{now_utc()}] Initial check failed: {e!r}")

    while True:
        try:
            time.sleep(POLL_INTERVAL)
            check_once(seen_ids)
        except KeyboardInterrupt:
            print("\n[INFO] Stopped")
            break
        except Exception as e:
            print(f"[{now_utc()}] Error:{e!r}")


if __name__ == "__main__":
    main()
