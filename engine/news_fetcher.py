"""Fetch and cache real dated news articles from public RSS feeds.

Uses BBC News, The Guardian, and NPR RSS feeds (standard library only).
Caches articles by UTC published_date under data/news_cache/YYYY-MM-DD.json
so repeated runs are fast, deterministic, and offline-friendly once fetched.
"""
from __future__ import annotations

import html
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / "data" / "news_cache"

# (topic, source_name, rss_url)
FEEDS: List[Tuple[str, str, str]] = [
    # Sports
    ("sports", "BBC Sport", "https://feeds.bbci.co.uk/sport/rss.xml"),
    ("sports", "BBC Football", "https://feeds.bbci.co.uk/sport/football/rss.xml"),
    ("sports", "BBC Cricket", "https://feeds.bbci.co.uk/sport/cricket/rss.xml"),
    ("sports", "Guardian Sport", "https://www.theguardian.com/sport/rss"),
    ("sports", "Guardian Football", "https://www.theguardian.com/football/rss"),
    ("sports", "Guardian Cricket", "https://www.theguardian.com/sport/cricket/rss"),
    ("sports", "Guardian Tennis", "https://www.theguardian.com/sport/tennis/rss"),
    ("sports", "Guardian F1", "https://www.theguardian.com/sport/formulaone/rss"),
    ("sports", "Guardian Rugby", "https://www.theguardian.com/sport/rugby-union/rss"),
    # Entertainment
    ("entertainment", "BBC Entertainment", "https://feeds.bbci.co.uk/news/entertainment_and_arts/rss.xml"),
    ("entertainment", "Guardian Film", "https://www.theguardian.com/film/rss"),
    ("entertainment", "Guardian Music", "https://www.theguardian.com/music/rss"),
    ("entertainment", "Guardian Culture", "https://www.theguardian.com/culture/rss"),
    ("entertainment", "Guardian Books", "https://www.theguardian.com/books/rss"),
    ("entertainment", "Guardian TV & Radio", "https://www.theguardian.com/tv-and-radio/rss"),
    ("entertainment", "Guardian Stage", "https://www.theguardian.com/stage/rss"),
    ("entertainment", "NPR Movies", "https://feeds.npr.org/1045/rss.xml"),
    ("entertainment", "NPR Music", "https://feeds.npr.org/1039/rss.xml"),
    # Current affairs (politics, business, tech, world)
    ("current_affairs", "BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    ("current_affairs", "BBC Business", "https://feeds.bbci.co.uk/news/business/rss.xml"),
    ("current_affairs", "BBC Technology", "https://feeds.bbci.co.uk/news/technology/rss.xml"),
    ("current_affairs", "BBC Politics", "https://feeds.bbci.co.uk/news/politics/rss.xml"),
    ("current_affairs", "Guardian World", "https://www.theguardian.com/world/rss"),
    ("current_affairs", "Guardian Business", "https://www.theguardian.com/business/rss"),
    ("current_affairs", "Guardian Technology", "https://www.theguardian.com/technology/rss"),
    ("current_affairs", "Guardian Politics", "https://www.theguardian.com/politics/rss"),
    ("current_affairs", "Guardian Science", "https://www.theguardian.com/science/rss"),
    ("current_affairs", "NPR News", "https://feeds.npr.org/1001/rss.xml"),
]

TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")


def _clean_text(raw: str | None) -> str:
    if not raw:
        return ""
    txt = html.unescape(raw)
    txt = TAG_RE.sub(" ", txt)
    txt = WS_RE.sub(" ", txt).strip()
    return txt


def _parse_date(pub_date: str | None) -> str | None:
    if not pub_date:
        return None
    try:
        dt = parsedate_to_datetime(pub_date)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%d")
    except Exception:
        return None


def fetch_all_feeds(timeout: int = 10) -> Dict[str, List[dict]]:
    """Fetch all configured RSS feeds and group deduplicated articles by date."""
    by_date: Dict[str, List[dict]] = {}
    seen_urls: set[str] = set()

    for topic, source_name, url in FEEDS:
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0 (compatible; CrosswordEngine/1.0)"},
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read()
            root = ET.fromstring(data)
        except Exception as exc:
            print(f"[news_fetcher] skipped {source_name}: {exc}")
            continue

        for item in root.findall(".//item"):
            title = _clean_text(item.findtext("title"))
            link = (item.findtext("link") or "").strip()
            pub_date = _parse_date(item.findtext("pubDate"))
            description = _clean_text(item.findtext("description"))
            if not title or not link.startswith("http") or not pub_date:
                continue
            if link in seen_urls:
                continue
            seen_urls.add(link)

            # Strip trailing boilerplate Guardian "Continue reading..."
            description = re.sub(r"\s*Continue reading\.*\s*$", "", description, flags=re.I).strip()

            article = {
                "title": title,
                "url": link,
                "published_date": pub_date,
                "topic": topic,
                "source_name": source_name,
                "summary": description,
            }
            by_date.setdefault(pub_date, []).append(article)

    return by_date


def cache_feeds(force: bool = False) -> List[str]:
    """Fetch feeds and merge/write per-day JSON files into data/news_cache/."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    if not force and list(CACHE_DIR.glob("*.json")):
        return sorted(p.stem for p in CACHE_DIR.glob("*.json"))

    by_date = fetch_all_feeds()
    for d, items in sorted(by_date.items()):
        path = CACHE_DIR / f"{d}.json"
        existing: List[dict] = []
        if path.exists():
            try:
                existing = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                existing = []
        seen = {a["url"] for a in existing}
        merged = existing + [a for a in items if a["url"] not in seen]
        path.write_text(json.dumps(merged, indent=2, ensure_ascii=False), encoding="utf-8")

    return sorted(p.stem for p in CACHE_DIR.glob("*.json"))


def load_news_for_date(news_date: str) -> List[dict]:
    """Load cached news articles for a given YYYY-MM-DD date."""
    path = CACHE_DIR / f"{news_date}.json"
    if not path.exists():
        cache_feeds(force=True)
    if not path.exists():
        raise FileNotFoundError(f"No cached news articles found for {news_date}")
    return json.loads(path.read_text(encoding="utf-8"))


def summarize_cache() -> Dict[str, Dict[str, int]]:
    """Return article counts per date and topic."""
    out: Dict[str, Dict[str, int]] = {}
    for p in sorted(CACHE_DIR.glob("*.json")):
        items = json.loads(p.read_text(encoding="utf-8"))
        counts = {"sports": 0, "entertainment": 0, "current_affairs": 0, "other": 0}
        for a in items:
            t = a.get("topic", "other")
            counts[t] = counts.get(t, 0) + 1
        out[p.stem] = counts
    return out


if __name__ == "__main__":
    dates = cache_feeds(force=True)
    summary = summarize_cache()
    print(f"Cached {len(dates)} dates:")
    for d in reversed(dates[-12:]):
        print(f"  {d}: {summary[d]}")
