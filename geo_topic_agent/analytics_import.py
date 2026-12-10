# SPDX-License-Identifier: Apache-2.0
"""Local, provenance-preserving import for GSC and GA4 CSV/JSON exports."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import sqlite3
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .execution_state import migrate_execution_schema

HEADER_ALIASES = {
    "query": "query", "top queries": "query", "запрос": "query", "пошуковий запит": "query", "запит": "query", "zapytanie": "query", "zapytania": "query",
    "page": "page", "pages": "page", "landing page": "page", "landing page URL": "page", "страница": "page", "сторінка": "page", "strona": "page",
    "country": "country", "countries": "country", "страна": "country", "країна": "country", "kraj": "country",
    "device": "device", "devices": "device", "устройство": "device", "пристрій": "device", "urządzenie": "device",
    "date": "date", "дата": "date", "dzień": "date", "day": "date",
    "search appearance": "search_appearance", "ai feature": "ai_feature", "generative ai feature": "ai_feature", "ai mode": "ai_mode", "ai overview": "ai_overview",
    "clicks": "clicks", "клики": "clicks", "кліки": "clicks", "kliknięcia": "clicks",
    "impressions": "impressions", "показы": "impressions", "покази": "impressions", "wyświetlenia": "impressions",
    "ctr": "ctr", "average position": "position", "averageposition": "position", "position": "position", "средняя позиция": "position", "середня позиція": "position", "średnia pozycja": "position",
    "sessions": "sessions", "сеансы": "sessions", "сеанси": "sessions", "sesje": "sessions",
    "total users": "total_users", "totalusers": "total_users", "users": "total_users", "пользователи": "total_users", "користувачі": "total_users", "użytkownicy": "total_users",
    "active users": "active_users", "activeusers": "active_users", "aktywni użytkownicy": "active_users", "активные пользователи": "active_users", "активні користувачі": "active_users", "event count": "event_count", "eventcount": "event_count", "liczba zdarzeń": "event_count", "количество событий": "event_count", "кількість подій": "event_count", "event name": "event_name", "eventname": "event_name", "key events": "key_events", "keyevents": "key_events", "kluczowe zdarzenia": "key_events", "ключевые события": "key_events", "ключові події": "key_events", "conversions": "key_events", "revenue": "revenue", "total revenue": "revenue", "totalrevenue": "revenue",
    "source": "source", "medium": "medium", "referrer": "referrer", "session source": "session_source", "session source / medium": "session_source_medium", "session source/medium": "session_source_medium", "session medium": "session_medium", "sessionsource": "session_source", "sessionsourcemedium": "session_source_medium", "sessionmedium": "session_medium",
}
NUMERIC = {"clicks", "impressions", "ctr", "position", "sessions", "total_users", "active_users", "event_count", "key_events", "revenue"}


def _number(value: Any) -> float | None:
    if value is None: return None
    raw = str(value).strip().replace("\u00a0", "").replace("%", "")
    if not raw or raw in {"-", "—"}: return None
    if "," in raw and "." in raw:
        raw = raw.replace(",", "") if raw.rfind(".") > raw.rfind(",") else raw.replace(".", "").replace(",", ".")
    elif "," in raw:
        decimals = len(raw.rsplit(",", 1)[-1])
        raw = raw.replace(",", ".") if decimals <= 4 else raw.replace(",", "")
    try: return float(raw)
    except ValueError: return None


def _decode(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-16", "cp1251", "cp1250", "latin-1"):
        try: return data.decode(encoding)
        except UnicodeDecodeError: continue
    raise ValueError("unsupported text encoding")


def _normalize_date(value: Any) -> str | None:
    if value is None: return None
    raw=str(value).strip()
    for fmt in ("%Y-%m-%d","%Y%m%d","%d/%m/%Y","%d.%m.%Y","%m/%d/%Y"):
        try: return datetime.strptime(raw,fmt).date().isoformat()
        except ValueError: pass
    return raw or None


def _read_sources(path: Path) -> list[tuple[str, bytes]]:
    if path.suffix.lower() == ".zip":
        out = []
        with zipfile.ZipFile(path) as archive:
            for info in archive.infolist():
                candidate = Path(info.filename)
                if candidate.is_absolute() or ".." in candidate.parts or info.file_size > 50_000_000:
                    raise ValueError(f"unsafe or oversized archive member: {info.filename}")
                if info.is_dir(): continue
                if candidate.suffix.lower() in {".csv", ".json", ".jsonl"}: out.append((info.filename, archive.read(info)))
        if not out: raise ValueError("archive contains no supported analytics report")
        return out
    return [(path.name, path.read_bytes())]


def _rows(name: str, data: bytes) -> tuple[list[dict[str, Any]], str, dict[str, Any]]:
    if name.lower().endswith(".json") or name.lower().endswith(".jsonl"):
        text = _decode(data)
        parsed = [json.loads(line) for line in text.splitlines() if line.strip()] if name.lower().endswith(".jsonl") else json.loads(text)
        if isinstance(parsed, dict):
            metadata = {k: parsed.get(k) for k in ("property", "propertyUrl", "dateRange", "reportType", "dimensions", "dimensionHeaders", "metricHeaders", "filters") if k in parsed}
            rows = parsed.get("rows", parsed.get("data", []))
            dimension_headers=parsed.get("dimensionHeaders") or parsed.get("dimensions") or []
            metric_headers=parsed.get("metricHeaders") or []
            dimension_names=[str(x.get("name")) if isinstance(x,dict) else str(x) for x in dimension_headers]
            metric_names=[str(x.get("name")) if isinstance(x,dict) else str(x) for x in metric_headers]
            expanded=[]
            for item in rows if isinstance(rows,list) else []:
                if not isinstance(item,dict): continue
                row=dict(item)
                if isinstance(item.get("keys"),list) and dimension_names:
                    row.update({name:value for name,value in zip(dimension_names,item["keys"])})
                if isinstance(item.get("dimensionValues"),list) and dimension_names:
                    row.update({name:value.get("value") if isinstance(value,dict) else value for name,value in zip(dimension_names,item["dimensionValues"])})
                if isinstance(item.get("metricValues"),list) and metric_names:
                    row.update({name:value.get("value") if isinstance(value,dict) else value for name,value in zip(metric_names,item["metricValues"])})
                for structural_key in ("keys","dimensionValues","metricValues"):
                    row.pop(structural_key,None)
                expanded.append(row)
            rows=expanded
        else: metadata, rows = {}, parsed
        if not isinstance(rows, list): raise ValueError("JSON report rows must be an array")
        return [r for r in rows if isinstance(r, dict)], "json", metadata
    text = _decode(data)
    sample = text[:8192]
    try: dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error: dialect = csv.excel
    rows = list(csv.DictReader(io.StringIO(text), dialect=dialect))
    return rows, "csv", {}


def _normalize(row: dict[str, Any]) -> dict[str, Any]:
    normalized = {}
    for key, value in row.items():
        clean = re.sub(r"\s+", " ", str(key).replace("\ufeff", "").strip().lower())
        target = HEADER_ALIASES.get(clean, clean.replace(" ", "_"))
        normalized[target] = value
    return normalized


def detect_report_type(rows: list[dict[str, Any]], filename: str = "") -> str:
    keys = set()
    for row in rows[:20]: keys.update(_normalize(row))
    lower = filename.lower()
    ai_feature_observed=any(re.search(r"generative\s*ai|ai\s*(overview|mode)|google\s*ai",str(value),re.I) for row in rows[:100] for key,value in _normalize(row).items() if key in {"search_appearance","ai_feature","ai_mode","ai_overview"})
    if ("ai" in lower or ai_feature_observed) and ("impressions" in keys or "clicks" in keys): return "GSC_GENERATIVE_AI"
    if {"query", "clicks", "impressions"}.issubset(keys) or {"page", "clicks", "impressions"}.issubset(keys): return "GSC_PERFORMANCE"
    if "sessions" in keys or "event_count" in keys or "total_users" in keys: return "GA4"
    if "page" in keys and any(x in lower for x in ("index", "coverage")): return "GSC_PAGE_INDEXING"
    if "link" in lower: return "GSC_LINKS"
    raise ValueError("could not identify supported GSC or GA4 report type from headers")


def import_analytics(conn: sqlite3.Connection, file_path: str | Path, project_id: int | None = None, property_identity: str | None = None, domain_mapping: str | None = None) -> dict[str, Any]:
    path = Path(file_path).resolve()
    if not path.is_file(): raise FileNotFoundError(path)
    migrate_execution_schema(conn)
    conn.row_factory = sqlite3.Row
    output = []
    for member, data in _read_sources(path):
        digest = hashlib.sha256(data).hexdigest()
        rows, fmt, metadata = _rows(member, data)
        if not rows: raise ValueError(f"report has no data rows: {member}")
        report_type = detect_report_type(rows, member)
        prop = property_identity or metadata.get("property") or metadata.get("propertyUrl")
        if report_type == "GA4" and not prop and not domain_mapping:
            status = "QUARANTINED_AMBIGUOUS_PROPERTY"
        else: status = "IMPORTED"
        normalized = [_normalize(row) for row in rows]
        for row in normalized:
            if row.get("date") is not None: row["date"]=_normalize_date(row.get("date"))
        dates = [str(r.get("date")) for r in normalized if r.get("date")]
        date_range=metadata.get("dateRange") or {}
        if isinstance(date_range,list) and date_range: date_range=date_range[0]
        fallback_start=date_range.get("startDate") or date_range.get("start") if isinstance(date_range,dict) else None
        fallback_end=date_range.get("endDate") or date_range.get("end") if isinstance(date_range,dict) else None
        import_key = hashlib.sha256(f"{digest}|{report_type}|{prop or domain_mapping or ''}".encode()).hexdigest()
        with conn:
            existing = conn.execute("SELECT id FROM analytics_imports WHERE import_key=?", (import_key,)).fetchone()
            if existing:
                output.append({"report": member, "status": "DUPLICATE", "import_id": existing[0], "rows": 0}); continue
            cur = conn.execute("INSERT INTO analytics_imports(import_key,source_path,sha256,project_id,report_type,property_identity,date_start,date_end,status,metadata_json,imported_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)", (import_key,str(path),digest,project_id,report_type,prop or domain_mapping,min(dates) if dates else _normalize_date(fallback_start),max(dates) if dates else _normalize_date(fallback_end),status,json.dumps({"container":fmt,"member":member,"metadata":metadata,"domain_mapping":domain_mapping},ensure_ascii=False,sort_keys=True),datetime.now(timezone.utc).isoformat()))
            import_id = cur.lastrowid
            if status == "IMPORTED":
                for row in normalized:
                    dims = {k:v for k,v in row.items() if k not in NUMERIC and k != "date"}
                    nums = {k:_number(row.get(k)) for k in NUMERIC}
                    # Calculate ratio from source totals only when absent; do not make a missing value zero.
                    if nums["ctr"] is None and nums["clicks"] is not None and nums["impressions"] not in (None,0): nums["ctr"] = nums["clicks"] / nums["impressions"]
                    scope = hashlib.sha256(json.dumps([report_type,row],ensure_ascii=False,sort_keys=True,default=str).encode()).hexdigest()
                    conn.execute("INSERT OR IGNORE INTO analytics_observations(import_id,report_type,date,dimension_json,clicks,impressions,ctr,position,sessions,total_users,active_users,event_count,key_events,revenue,raw_json,scope_hash) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (import_id,report_type,row.get("date"),json.dumps(dims,ensure_ascii=False,sort_keys=True),nums["clicks"],nums["impressions"],nums["ctr"],nums["position"],nums["sessions"],nums["total_users"],nums["active_users"],nums["event_count"],nums["key_events"],nums["revenue"],json.dumps(row,ensure_ascii=False,sort_keys=True,default=str),scope))
            output.append({"report":member,"status":status,"import_id":import_id,"rows":len(rows) if status=="IMPORTED" else 0,"sha256":digest,"report_type":report_type,"property":prop or domain_mapping,"date_range":[min(dates),max(dates)] if dates else None})
    return {"source":str(path),"reports":output}

