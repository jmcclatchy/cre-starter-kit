
from __future__ import annotations
import httpx, hashlib
from datetime import datetime
from typing import List, Optional
from bs4 import BeautifulSoup
from app.store import Store
from app.config import SEC_HEADERS

ATOM_URL = "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={ticker}&type={ftype}&owner=exclude&count=40&output=atom"

class EdgarClient:
    def __init__(self, store: Store):
        self.store = store
        self.headers = SEC_HEADERS

    def poll_latest(self, tickers: List[str], ftypes: List[str] = ["8-K","10-Q","10-K"]) -> int:
        ingested = 0
        for t in tickers:
            for ft in ftypes:
                url = ATOM_URL.format(ticker=t, ftype=ft)
                try:
                    r = httpx.get(url, headers=self.headers, timeout=30)
                    r.raise_for_status()
                except Exception:
                    continue
                soup = BeautifulSoup(r.text, "lxml-xml")
                for entry in soup.find_all("entry"):
                    title = entry.find("title").text if entry.find("title") else ""
                    link = entry.find("link")["href"] if entry.find("link") else ""
                    updated = entry.find("updated").text if entry.find("updated") else None
                    published_at = datetime.fromisoformat(updated.replace("Z","+00:00")) if updated else None
                    doc_id = hashlib.sha256(f"{t}|{link}".encode()).hexdigest()[:24]
                    self.store.upsert_doc({
                        "doc_id": doc_id,
                        "publisher": "SEC/EDGAR",
                        "title": f"{t} - {title}",
                        "published_at": published_at,
                        "url": link,
                        "snippet": ft,
                        "span": "",
                        "sector": None,
                        "property_type": None,
                        "tickers": [t]
                    })
                    ingested += 1
        return ingested

    def fetch_press_release_text(self, filing_url: str) -> Optional[dict]:
        """Find the filing’s Documents index and the likely press-release exhibit (HTML/PDF) and return text."""
        try:
            r = httpx.get(filing_url, headers=self.headers, timeout=30)
            r.raise_for_status()
        except Exception:
            return None
        soup = BeautifulSoup(r.text, "lxml")
        docs_link = None
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if "Archives/edgar/data" in href and ("-index.htm" in href or "-index.html" in href):
                docs_link = "https://www.sec.gov" + href if href.startswith("/") else href
                break
        if docs_link is None and "/Archives/edgar/data" in filing_url:
            docs_link = filing_url
        if not docs_link:
            return None

        try:
            r2 = httpx.get(docs_link, headers=self.headers, timeout=30)
            r2.raise_for_status()
        except Exception:
            return None
        soup2 = BeautifulSoup(r2.text, "lxml")
        candidate = None
        for a in soup2.find_all("a", href=True):
            text = (a.get_text(" ") or "").lower()
            href = a["href"]
            if any(k in text for k in ["press release","earnings release","ex-99","exhibit 99"]):
                if href.endswith((".htm",".html",".pdf",".txt")):
                    candidate = "https://www.sec.gov" + href if href.startswith("/") else href
                    break
        if not candidate:
            for a in soup2.find_all("a", href=True):
                href = a["href"]
                if href.endswith((".htm",".html",".pdf")):
                    candidate = "https://www.sec.gov" + href if href.startswith("/") else href
                    break
        if not candidate:
            return None

        try:
            r3 = httpx.get(candidate, headers=self.headers, timeout=60)
            r3.raise_for_status()
        except Exception:
            return None

        content_type = r3.headers.get("Content-Type","").lower()
        title = soup2.title.get_text() if soup2.title else "Press Release/Exhibit"

        if "pdf" in content_type or candidate.lower().endswith(".pdf"):
            text_content = r3.content.decode("latin-1", errors="ignore")
        else:
            soup3 = BeautifulSoup(r3.text, "lxml")
            for s in soup3(["script","style"]): s.extract()
            text_content = " ".join(soup3.get_text(" ").split())

        return {"title": title, "text": text_content[:100000], "exhibit_url": candidate}
