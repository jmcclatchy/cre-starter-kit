
# CRE Market Intel Starter Kit — Free Sources (v2)

This starter kit lets you build a daily Commercial Real Estate (CRE) intel service using **free, legal sources**:
- SEC/EDGAR filings (8-K, 10-Q/10-K) and **press-release exhibits**
- Company **Investor Relations** pages for **earnings-call schedules** (including `.ics` calendars when available)
- Major media **headlines** via public RSS (Reuters, CNBC, Yahoo Finance, FT)

It exposes a simple API (FastAPI) so you can connect a **custom GPT** via **Actions**.

## Quickstart

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open the API docs at: http://127.0.0.1:8000/docs

## Key endpoints
- `POST /ingest/news/poll` — Fetch free headlines (RSS) and store them.
- `GET /news/latest` — Read recent headlines.
- `POST /ingest/edgar/poll` — Pull recent filings for tickers (8-K/Q/K).
- `POST /ingest/edgar/fetch_exhibits` — Given a filing URL, fetch likely press-release exhibit and index its text.
- `POST /ingest/ir/schedule/refresh` — Refresh earnings-call schedules from IR pages / `.ics` feeds.
- `GET /upcoming_calls` — View earnings-call schedule saved locally.
- `POST /daily_brief` — Build a daily brief from headlines + filings + calls (free-only placeholder macro).

## Notes
- This kit avoids paywalled sources and ToS violations.
- Some linked articles may be paywalled; you'll still have the headline/time for context.
- For better macro, add FRED API pulls later.
