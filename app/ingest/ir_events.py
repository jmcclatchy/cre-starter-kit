
from __future__ import annotations
import httpx, re, hashlib
from datetime import datetime
from typing import List, Optional
from bs4 import BeautifulSoup
from icalendar import Calendar
import dateparser, pytz
from app.store import Store
from app.config import IR_HOME, SEC_HEADERS

CANDIDATE_PATHS = [
    "/investors", "/investor-relations", "/investors/events", "/investors/events-and-presentations",
    "/investor-relations/events", "/investor-relations/events-and-presentations"
]

DATE_PAT = re.compile(r"(\b\w{3,9}\s+\d{1,2},\s+\d{4}\b)|(\d{4}-\d{2}-\d{2})", re.I)
TIME_PAT = re.compile(r"(\d{1,2}:\d{2}\s?(am|pm|AM|PM)?)")
ICS_PAT  = re.compile(r"\.ics(\b|$)", re.I)

def to_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        dt = pytz.timezone("US/Eastern").localize(dt)
    return dt.astimezone(pytz.UTC)

class IREvents:
    def __init__(self, store: Store):
        self.store = store
        self.headers = {"User-Agent": SEC_HEADERS.get("User-Agent","CRE-Intel-Starter")}

    def refresh_schedule(self, tickers: List[str]) -> int:
        added = 0
        for t in tickers:
            base = IR_HOME.get(t)
            if not base:
                continue
            ics_url = self._find_ics(base)
            if ics_url:
                added += self._ingest_ics(t, ics_url)
                continue
            for path in CANDIDATE_PATHS:
                url = base.rstrip("/") + path
                try:
                    r = httpx.get(url, headers=self.headers, timeout=25)
                    if r.status_code != 200:
                        continue
                except Exception:
                    continue
                soup = BeautifulSoup(r.text, "lxml")
                for node in soup.find_all(["li","div","article","section"]):
                    txt = " ".join(node.get_text(" ").split())
                    if not any(k in txt.lower() for k in ["earnings", "results", "quarter", "call"]):
                        continue
                    mdate = DATE_PAT.search(txt)
                    if not mdate:
                        continue
                    mtime = TIME_PAT.search(txt)
                    dt = dateparser.parse(mdate.group(0))
                    if not dt:
                        continue
                    if mtime:
                        tm = dateparser.parse(mtime.group(0))
                        if tm:
                            dt = dt.replace(hour=tm.hour, minute=tm.minute)
                    dt_utc = to_utc(dt)
                    call_id = hashlib.sha256(f"{t}|{dt_utc.isoformat()}|{txt[:80]}".encode()).hexdigest()[:24]
                    self.store.upsert_schedule({
                        "call_id": call_id,
                        "ticker": t,
                        "company": t,
                        "sector": None,
                        "property_type": None,
                        "call_time_utc": dt_utc,
                        "webcast_url": None,
                        "transcript_url": None,
                        "release_url": None,
                        "status": "scheduled"
                    })
                    added += 1
                break
        return added

    def _find_ics(self, base: str) -> Optional[str]:
        try:
            r = httpx.get(base, headers=self.headers, timeout=20)
        except Exception:
            return None
        soup = BeautifulSoup(r.text, "lxml")
        for a in soup.find_all("a", href=True):
            if ICS_PAT.search(a["href"] or ""):
                href = a["href"]
                return href if href.startswith("http") else base.rstrip("/") + "/" + href.lstrip("/")
        for path in ["/investors","/investor-relations","/investors/events","/investors/events-and-presentations"]:
            url = base.rstrip("/") + path
            try:
                r = httpx.get(url, headers=self.headers, timeout=20)
            except Exception:
                continue
            soup = BeautifulSoup(r.text, "lxml")
            for a in soup.find_all("a", href=True):
                if ICS_PAT.search(a["href"] or ""):
                    href = a["href"]
                    return href if href.startswith("http") else base.rstrip("/") + "/" + href.lstrip("/")
        return None

    def _ingest_ics(self, ticker: str, ics_url: str) -> int:
        try:
            r = httpx.get(ics_url, headers=self.headers, timeout=25)
            r.raise_for_status()
        except Exception:
            return 0
        try:
            cal = Calendar.from_ical(r.content)
        except Exception:
            return 0
        added = 0
        for comp in cal.walk():
            if comp.name != "VEVENT":
                continue
            summary = str(comp.get("summary",""))
            if not any(k in summary.lower() for k in ["earning","results","call"]):
                continue
            dtstart = comp.get("dtstart").dt
            if isinstance(dtstart, datetime):
                dt = dtstart
            else:
                dt = datetime(dtstart.year, dtstart.month, dtstart.day)
            dt_utc = to_utc(dt)
            call_id = hashlib.sha256(f"{ticker}|{dt_utc.isoformat()}|{summary}".encode()).hexdigest()[:24]
            self.store.upsert_schedule({
                "call_id": call_id,
                "ticker": ticker,
                "company": ticker,
                "sector": None,
                "property_type": None,
                "call_time_utc": dt_utc,
                "webcast_url": str(comp.get("url","")),
                "transcript_url": None,
                "release_url": None,
                "status": "scheduled"
            })
            added += 1
        return added
