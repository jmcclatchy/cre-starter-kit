
from __future__ import annotations
import feedparser, hashlib
from datetime import datetime, timezone
from app.store import Store
from app.config import RSS_SOURCES

class NewsIngest:
    def __init__(self, store: Store):
        self.store = store

    def poll(self, max_per_feed: int = 25) -> int:
        added = 0
        for src in RSS_SOURCES:
            d = feedparser.parse(src["url"])
            for entry in d.entries[:max_per_feed]:
                title = entry.get("title","")
                link = entry.get("link","")
                published = entry.get("published_parsed")
                dt = datetime(*published[:6], tzinfo=timezone.utc) if published else None
                doc_id = hashlib.sha256(f"{src['name']}|{link}".encode()).hexdigest()[:24]
                self.store.upsert_doc({
                    "doc_id": doc_id,
                    "publisher": src["name"],
                    "title": title,
                    "published_at": dt,
                    "url": link,
                    "snippet": "",
                    "span": "",
                    "sector": None,
                    "property_type": None,
                    "tickers": []
                })
                added += 1
        return added
