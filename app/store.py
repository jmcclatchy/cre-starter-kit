
from __future__ import annotations
import duckdb, json
from datetime import datetime

class Store:
    def __init__(self, db_url: str = "duckdb:///cre.db"):
        # duckdb:///path.db -> we strip the prefix for local file path
        self.con = duckdb.connect(database=db_url.replace("duckdb:///", ""), read_only=False)
        self._init()

    def _init(self):
        self.con.execute('''
            CREATE TABLE IF NOT EXISTS docs (
                doc_id TEXT PRIMARY KEY,
                publisher TEXT,
                title TEXT,
                published_at TIMESTAMP,
                url TEXT,
                snippet TEXT,
                span TEXT,
                sector TEXT,
                property_type TEXT,
                tickers TEXT
            );
        ''')
        self.con.execute('''
            CREATE TABLE IF NOT EXISTS call_schedule (
                call_id TEXT PRIMARY KEY,
                ticker TEXT,
                company TEXT,
                sector TEXT,
                property_type TEXT,
                call_time_utc TIMESTAMP,
                webcast_url TEXT,
                transcript_url TEXT,
                release_url TEXT,
                status TEXT
            );
        ''')

    def upsert_doc(self, d: dict):
        tickers = json.dumps(d.get("tickers", []))
        self.con.execute('''
            INSERT INTO docs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (doc_id) DO UPDATE SET
                publisher=excluded.publisher,
                title=excluded.title,
                published_at=excluded.published_at,
                url=excluded.url,
                snippet=excluded.snippet,
                span=excluded.span,
                sector=excluded.sector,
                property_type=excluded.property_type,
                tickers=excluded.tickers
        ''', [
            d["doc_id"], d.get("publisher"), d.get("title"), d.get("published_at"),
            d.get("url"), d.get("snippet"), d.get("span"),
            d.get("sector"), d.get("property_type"), tickers
        ])

    def get_doc(self, doc_id: str) -> dict | None:
        df = self.con.execute("SELECT * FROM docs WHERE doc_id = ?", [doc_id]).fetchdf()
        if df.empty:
            return None
        row = df.iloc[0].to_dict()
        row["tickers"] = json.loads(row["tickers"]) if row["tickers"] else []
        return row

    def recent_docs(self, since: datetime, limit: int = 50):
        df = self.con.execute(
            "SELECT * FROM docs WHERE published_at >= ? ORDER BY published_at DESC NULLS LAST LIMIT ?",
            [since, limit]
        ).fetchdf()
        out = []
        for _, r in df.iterrows():
            out.append({
                "doc_id": r["doc_id"],
                "publisher": r["publisher"],
                "title": r["title"],
                "published_at": r["published_at"],
                "url": r["url"],
            })
        return out

    def search(self, query: str, date_from=None, date_to=None, tickers=None, sectors=None, property_types=None, sources=None):
        clauses = []
        params = []
        if query:
            clauses.append("(lower(title) LIKE ? OR lower(snippet) LIKE ?)")
            like = f"%{query.lower()}%"
            params += [like, like]
        if date_from:
            clauses.append("published_at >= ?"); params.append(date_from)
        if date_to:
            clauses.append("published_at <= ?"); params.append(date_to)
        if tickers:
            for t in tickers:
                clauses.append("tickers LIKE ?"); params.append(f"%{t}%")
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        sql = f"SELECT * FROM docs{where} ORDER BY published_at DESC NULLS LAST LIMIT 50"
        df = self.con.execute(sql, params).fetchdf()
        results = []
        for _, r in df.iterrows():
            tick = json.loads(r["tickers"]) if r["tickers"] else []
            results.append({
                "doc_id": r["doc_id"], "publisher": r["publisher"], "title": r["title"],
                "published_at": r["published_at"], "url": r["url"],
                "snippet": r["snippet"], "span": r["span"],
                "sector": r["sector"], "property_type": r["property_type"],
                "tickers": tick
            })
        return results

    def upsert_schedule(self, item: dict):
        self.con.execute('''
            INSERT INTO call_schedule VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (call_id) DO UPDATE SET
                ticker=excluded.ticker,
                company=excluded.company,
                sector=excluded.sector,
                property_type=excluded.property_type,
                call_time_utc=excluded.call_time_utc,
                webcast_url=excluded.webcast_url,
                transcript_url=excluded.transcript_url,
                release_url=excluded.release_url,
                status=excluded.status
        ''', [
            item["call_id"], item["ticker"], item["company"], item.get("sector"), item.get("property_type"),
            item["call_time_utc"], item.get("webcast_url"), item.get("transcript_url"),
            item.get("release_url"), item.get("status","scheduled")
        ])

    def get_schedule(self, date_from=None, date_to=None, sector=None, limit: int = 200):
        clauses = []
        params = []
        if date_from:
            clauses.append("call_time_utc >= ?"); params.append(date_from)
        if date_to:
            clauses.append("call_time_utc <= ?"); params.append(date_to)
        if sector:
            clauses.append("sector = ?"); params.append(sector)
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        df = self.con.execute(
            f"SELECT * FROM call_schedule{where} ORDER BY call_time_utc ASC LIMIT {limit}",
            params
        ).fetchdf()
        items = []
        for _, r in df.iterrows():
            items.append({
                "call_id": r["call_id"], "ticker": r["ticker"], "company": r["company"],
                "sector": r["sector"], "property_type": r["property_type"],
                "call_time_utc": r["call_time_utc"], "webcast_url": r["webcast_url"],
                "transcript_url": r["transcript_url"], "release_url": r["release_url"],
                "status": r["status"],
            })
        return items
