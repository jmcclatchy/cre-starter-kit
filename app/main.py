
from fastapi import FastAPI
from typing import List
from datetime import datetime, timedelta, timezone
from app.schemas import (SearchRequest, SearchResponse, ScheduleResponse, SummarizeRequest, Summary,
                         DailyBriefRequest, DailyBrief)
from app.store import Store
from app.ingest.edgar import EdgarClient
from app.ingest.ir_events import IREvents
from app.ingest.news import NewsIngest

app = FastAPI(title="CRE Market Intel API", version="0.2.0")
store = Store(db_url="duckdb:///cre.db")
edgar = EdgarClient(store=store)
ir = IREvents(store=store)
news = NewsIngest(store=store)

@app.get("/healthz")
def healthz():
    return {"ok": True}

@app.post("/ingest/edgar/poll")
def ingest_edgar(tickers: List[str], ftypes: List[str] = ["8-K","10-Q","10-K"]):
    count = edgar.poll_latest(tickers=tickers, ftypes=ftypes)
    return {"ingested": count}

@app.post("/ingest/edgar/fetch_exhibits")
def fetch_edgar_exhibits(filing_url: str):
    result = edgar.fetch_press_release_text(filing_url)
    if not result:
        return {"ok": False, "reason": "No exhibit text found."}
    doc_id = f"EXH-{abs(hash(result['exhibit_url'])):x}"
    now = datetime.now(timezone.utc)
    store.upsert_doc({
        "doc_id": doc_id,
        "publisher": "SEC/EDGAR Exhibit",
        "title": result["title"],
        "published_at": now,
        "url": result["exhibit_url"],
        "snippet": result["text"][:500],
        "span": "",
        "sector": None,
        "property_type": None,
        "tickers": []
    })
    return {"ok": True, "doc_id": doc_id, "exhibit_url": result["exhibit_url"]}

@app.post("/ingest/ir/schedule/refresh")
def refresh_ir_schedule(tickers: List[str]):
    added = ir.refresh_schedule(tickers=tickers)
    return {"scheduled_items": added}

@app.post("/ingest/news/poll")
def poll_news(max_per_feed: int = 25):
    added = news.poll(max_per_feed=max_per_feed)
    return {"added_headlines": added}

@app.get("/news/latest")
def latest_news(hours: int = 48, limit: int = 50):
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    return {"items": store.recent_docs(since=since, limit=limit)}

@app.post("/search", response_model=SearchResponse)
def search(req: SearchRequest):
    results = store.search(req.query, req.date_from, req.date_to, req.tickers, req.sectors, req.property_types, req.sources)
    return {"results": results}

@app.get("/upcoming_calls", response_model=ScheduleResponse)
def upcoming_calls(date_from: datetime | None = None, date_to: datetime | None = None, sector: str | None = None):
    items = store.get_schedule(date_from, date_to, sector)
    return {"items": items}

@app.post("/summarise", response_model=Summary)
def summarise(req: SummarizeRequest):
    # Placeholder: replace with your LLM call later
    docs = [store.get_doc(doc_id) for doc_id in req.doc_ids]
    bottom_line = [f"{(d or {}).get('title','(untitled)')}" for d in docs[:3]]
    key_metrics, guidance, risks = [], [], []
    sources = [(d or {}).get("url","") for d in docs if d]
    return Summary(bottom_line=bottom_line, key_metrics=key_metrics, guidance=guidance, risks=risks, sources=sources)

@app.post("/daily_brief", response_model=DailyBrief)
def daily_brief(req: DailyBriefRequest):
    base_date = req.date or datetime.now(timezone.utc)
    since = base_date - timedelta(days=req.window_days)
    headlines_docs = store.recent_docs(since=since, limit=req.max_headlines)
    filings_docs = store.recent_docs(since=since, limit=req.max_filings)
    calls = store.get_schedule(date_from=since, date_to=base_date + timedelta(days=1), limit=req.max_calls)

    macro = [
        "Macro (free-only placeholder): add FRED pulls later for 10Y UST, 2s10s, MBA apps, CPI/PCE dates."
    ]
    headlines = [f"{d['publisher']}: {d['title']} ({d['url']})" for d in headlines_docs if d['publisher']!='SEC/EDGAR']
    filings = [f"{d['publisher']}: {d['title']} ({d['url']})" for d in filings_docs if d['publisher']=='SEC/EDGAR']
    upcoming_calls = [f"{c['call_time_utc']} — {c['ticker']} earnings call" for c in calls]

    return DailyBrief(date=base_date, macro=macro, headlines=headlines, filings=filings, upcoming_calls=upcoming_calls)
