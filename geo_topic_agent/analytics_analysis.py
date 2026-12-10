# SPDX-License-Identifier: Apache-2.0
"""Conservative metric calculations over imported normalized analytics rows."""
from __future__ import annotations

import sqlite3
from typing import Any
from collections import defaultdict
import re


def weighted_metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    scopes: dict[tuple[str, ...], list[dict[str, Any]]] = {}
    for row in rows:
        dimensions = row.get("dimensions") if isinstance(row.get("dimensions"), dict) else {}
        signature = tuple(sorted(k for k in dimensions if k != "date"))
        scopes.setdefault(signature, []).append(row)
    def calculate(group: list[dict[str, Any]], signature: tuple[str, ...]) -> dict[str, Any]:
        clicks = [r["clicks"] for r in group if isinstance(r.get("clicks"), (int, float))]
        impressions = [r["impressions"] for r in group if isinstance(r.get("impressions"), (int, float))]
        position_rows = [r for r in group if isinstance(r.get("position"), (int, float)) and isinstance(r.get("impressions"), (int, float))]
        total_clicks = sum(clicks) if clicks else None
        total_impressions = sum(impressions) if impressions else None
        weighted_position_denominator = sum(r["impressions"] for r in position_rows)
        return {
            "dimension_names": list(signature),
            "row_count": len(group),
            "clicks": total_clicks,
            "impressions": total_impressions,
            "weighted_ctr": total_clicks / total_impressions if total_clicks is not None and total_impressions else None,
            "weighted_position": sum(r["position"] * r["impressions"] for r in position_rows) / weighted_position_denominator if weighted_position_denominator else None,
            "position_rows": len(position_rows),
            "sessions": sum(r["sessions"] for r in group if isinstance(r.get("sessions"),(int,float))) if any(isinstance(r.get("sessions"),(int,float)) for r in group) else None,
            "event_count": sum(r["event_count"] for r in group if isinstance(r.get("event_count"),(int,float))) if any(isinstance(r.get("event_count"),(int,float)) for r in group) else None,
            "key_events": sum(r["key_events"] for r in group if isinstance(r.get("key_events"),(int,float))) if any(isinstance(r.get("key_events"),(int,float)) for r in group) else None,
            "revenue": sum(r["revenue"] for r in group if isinstance(r.get("revenue"),(int,float))) if any(isinstance(r.get("revenue"),(int,float)) for r in group) else None,
            "total_users": None,
            "active_users": None,
        }
    calculated = [calculate(group, signature) for signature,group in sorted(scopes.items())]
    compatible = len(calculated) == 1
    primary = calculated[0] if compatible else {}
    return {
        **{key:primary.get(key) for key in ("clicks","impressions","weighted_ctr","weighted_position","position_rows","sessions","event_count","key_events","revenue","total_users","active_users")},
        "scope_count": len(calculated),
        "scopes": calculated,
        "aggregation_status": "COMPATIBLE" if compatible else "INCOMPATIBLE_SCOPES_SEPARATED",
        "note": "Unique users are not summed; incompatible dimension sets stay separate and are not combined.",
    }


def growth(baseline: float | None, comparison: float | None) -> dict[str, Any]:
    if baseline is None or comparison is None:
        return {"status": "INSUFFICIENT_DATA", "absolute_change": None, "relative_change_pct": None}
    absolute = comparison - baseline
    if baseline == 0:
        return {"status": "ZERO_BASELINE", "absolute_change": absolute, "relative_change_pct": None}
    return {"status": "CALCULATED", "absolute_change": absolute, "relative_change_pct": absolute / abs(baseline) * 100}


def imported_rows(conn: sqlite3.Connection, import_id: int) -> list[dict[str, Any]]:
    conn.row_factory = sqlite3.Row
    result = []
    for row in conn.execute("SELECT date,dimension_json,clicks,impressions,ctr,position,sessions,total_users,active_users,event_count,key_events,revenue FROM analytics_observations WHERE import_id=? ORDER BY date", (import_id,)):
        record = dict(row); dims = record.pop("dimension_json")
        import json
        record["dimensions"] = json.loads(dims)
        result.append(record)
    return result


def segment_metrics(rows: list[dict[str, Any]], dimension: str) -> dict[str, Any]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        value=(row.get("dimensions") or {}).get(dimension)
        if value not in (None, ""): groups[str(value)].append(row)
    if not groups: return {"status":"UNAVAILABLE","dimension":dimension,"segments":[]}
    segments=[]
    for value,group in sorted(groups.items()):
        metrics=weighted_metrics(group)
        segments.append({"value":value,"row_count":len(group),"metrics":metrics})
    return {"status":"ANALYZED","dimension":dimension,"segments":segments,"note":"Users are not summed. Each segment preserves compatible metric scopes."}


def period_comparison(rows: list[dict[str, Any]], baseline_start: str, baseline_end: str, comparison_start: str, comparison_end: str, metric: str="clicks") -> dict[str, Any]:
    if metric in {"total_users","active_users"}:
        return {"status":"UNSUPPORTED_AGGREGATION","metric":metric,"limitations":"Unique users cannot be summed from daily rows."}
    date_rows=[r for r in rows if r.get("date")]
    baseline=[r for r in date_rows if baseline_start<=str(r["date"])<=baseline_end]
    comparison=[r for r in date_rows if comparison_start<=str(r["date"])<=comparison_end]
    if not baseline or not comparison:
        return {"status":"INSUFFICIENT_DATA","metric":metric,"baseline":None,"comparison":None,"change":growth(None,None)}
    baseline_metrics=weighted_metrics(baseline); comparison_metrics=weighted_metrics(comparison)
    if baseline_metrics.get("aggregation_status")!="COMPATIBLE" or comparison_metrics.get("aggregation_status")!="COMPATIBLE":
        return {"status":"INCOMPATIBLE_SCOPES","metric":metric,"baseline":baseline_metrics,"comparison":comparison_metrics,"change":growth(None,None)}
    before=baseline_metrics.get(metric);after=comparison_metrics.get(metric)
    result=growth(before,after)
    return {"status":"ANALYZED" if result["status"]!="INSUFFICIENT_DATA" else "INSUFFICIENT_DATA","metric":metric,"baseline_period":[baseline_start,baseline_end],"comparison_period":[comparison_start,comparison_end],"baseline":before,"comparison":after,"change":result,"limitations":"Comparable period arithmetic only; this does not establish causation."}


def historical_trend(rows: list[dict[str, Any]], metric: str="clicks") -> dict[str, Any]:
    dates=sorted({str(r.get("date")) for r in rows if r.get("date")})
    return {"status":"ANALYZED" if dates else "UNAVAILABLE","metric":metric,"points":[{"date":date,**period_metric([r for r in rows if str(r.get("date"))==date],metric)} for date in dates]}


def period_metric(rows: list[dict[str, Any]], metric: str) -> dict[str, Any]:
    metrics=weighted_metrics(rows)
    if metrics.get("aggregation_status")!="COMPATIBLE": return {"value":None,"status":"INCOMPATIBLE_SCOPES"}
    return {"value":metrics.get(metric),"status":"ANALYZED" if metrics.get(metric) is not None else "UNAVAILABLE"}


def page_opportunities(rows: list[dict[str, Any]]) -> dict[str, Any]:
    result=segment_metrics(rows,"page")
    if result["status"]!="ANALYZED": return {**result,"status":"UNAVAILABLE"}
    return {**result,"opportunities":sorted(result["segments"],key=lambda item:(-(item["metrics"].get("impressions") or 0),item["value"]))[:50],"interpretation":"Descriptive pages with impressions and click metrics; no expected CTR or ranking uplift is inferred."}


def query_url_cannibalization(rows: list[dict[str, Any]]) -> dict[str, Any]:
    pairs=defaultdict(set)
    for row in rows:
        dimensions=row.get("dimensions") or {}
        query=dimensions.get("query");page=dimensions.get("page")
        if query and page: pairs[str(query)].add(str(page))
    if not pairs:
        return {"status":"INSUFFICIENT_DATA","candidates":[],"limitations":"No same-row query and URL dimensions are available; independent query and page reports are not joined."}
    candidates=[{"query":query,"urls":sorted(urls),"status":"REVIEW_REQUIRED"} for query,urls in sorted(pairs.items()) if len(urls)>1]
    return {"status":"REVIEW_REQUIRED" if candidates else "NO_MULTI_URL_QUERIES_OBSERVED","candidates":candidates,"limitations":"Multiple URLs for a query are review candidates only; they do not prove cannibalization."}


def query_clusters(rows: list[dict[str, Any]]) -> dict[str, Any]:
    queries=sorted({str((r.get("dimensions") or {}).get("query")) for r in rows if (r.get("dimensions") or {}).get("query")})
    tokens={q:set(re.findall(r"[\w-]{3,}",q.casefold())) for q in queries}
    clusters=[]
    while queries:
        seed=queries.pop(0);cluster=[seed];remaining=[]
        for candidate in queries:
            overlap=tokens[seed]&tokens[candidate]
            union=tokens[seed]|tokens[candidate]
            if overlap and (len(overlap)>=2 or len(overlap)/max(len(union),1)>=0.5): cluster.append(candidate)
            else: remaining.append(candidate)
        queries=remaining
        clusters.append({"queries":cluster,"classification":"ANALYTICAL_LEXICAL_CLUSTER"})
    return {"status":"ANALYZED" if clusters else "UNAVAILABLE","clusters":clusters,"limitations":"Lexical clustering is analytical and is not search-demand or observed AI fan-out evidence."}


def event_analysis(rows: list[dict[str, Any]]) -> dict[str, Any]:
    return segment_metrics(rows,"event_name")


def ai_referral_analysis(rows: list[dict[str, Any]]) -> dict[str, Any]:
    matches=[]
    pattern=re.compile(r"chatgpt|openai|perplexity|claude|gemini|copilot|you\.com|mistral",re.I)
    for row in rows:
        dims=row.get("dimensions") or {}
        source=" ".join(str(dims.get(k) or "") for k in ("source","medium","session_source","session_medium","referrer"))
        if pattern.search(source): matches.append(row)
    return {"status":"ANALYZED" if matches else "UNAVAILABLE","metrics":weighted_metrics(matches) if matches else None,"rows":len(matches),"limitations":"Only imported source/referrer values are classified; this is not AI answer visibility or citation evidence."}


def analyze_import(rows: list[dict[str, Any]], periods: dict[str,str] | None=None) -> dict[str, Any]:
    result = {
        "metrics":weighted_metrics(rows),
        "historical_trend":historical_trend(rows),
        "country_segments":segment_metrics(rows,"country"),
        "device_segments":segment_metrics(rows,"device"),
        "landing_pages":page_opportunities(rows),
        "traffic_sources":segment_metrics(rows,"session_source" if any("session_source" in (r.get("dimensions") or {}) for r in rows) else "source"),
        "events":event_analysis(rows),
        "ai_referral_traffic":ai_referral_analysis(rows),
        "query_clusters":query_clusters(rows),
        "query_url_review":query_url_cannibalization(rows),
    }
    if periods:
        result["period_comparison"]=period_comparison(rows,periods["baseline_start"],periods["baseline_end"],periods["comparison_start"],periods["comparison_end"],periods.get("metric","clicks"))
    return result

