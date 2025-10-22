
from pydantic import BaseModel
from typing import List, Optional, Literal
from datetime import datetime

class DocChunk(BaseModel):
    doc_id: str
    publisher: Optional[str] = None
    title: Optional[str] = None
    published_at: Optional[datetime] = None
    url: Optional[str] = None
    snippet: Optional[str] = None
    span: Optional[str] = None
    sector: Optional[str] = None
    property_type: Optional[str] = None
    tickers: List[str] = []

class SearchRequest(BaseModel):
    query: str
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    tickers: Optional[List[str]] = None
    sectors: Optional[List[str]] = None
    property_types: Optional[List[str]] = None
    sources: Optional[List[str]] = None

class SearchResponse(BaseModel):
    results: List[DocChunk]

class CallScheduleItem(BaseModel):
    call_id: str
    ticker: str
    company: str
    sector: Optional[str] = None
    property_type: Optional[str] = None
    call_time_utc: datetime
    webcast_url: Optional[str] = None
    transcript_url: Optional[str] = None
    release_url: Optional[str] = None
    status: Literal["scheduled","completed","cancelled"] = "scheduled"

class ScheduleResponse(BaseModel):
    items: List[CallScheduleItem]

class SummarizeRequest(BaseModel):
    doc_ids: List[str]
    style: Literal["earnings","news","macro"] = "earnings"

class Summary(BaseModel):
    bottom_line: List[str]
    key_metrics: List[str]
    guidance: List[str]
    risks: List[str]
    sources: List[str]

class DailyBriefRequest(BaseModel):
    date: Optional[datetime] = None          # if None, use now
    window_days: int = 1                      # look back this many days
    max_headlines: int = 12
    max_filings: int = 8
    max_calls: int = 12

class DailyBrief(BaseModel):
    date: datetime
    macro: List[str]
    headlines: List[str]
    filings: List[str]
    upcoming_calls: List[str]
