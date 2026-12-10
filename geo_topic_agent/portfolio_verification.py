# SPDX-License-Identifier: Apache-2.0
"""Recalculate supplied portfolio claims without inferring causation."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from typing import Any

from .analytics_analysis import growth
from .execution_state import migrate_execution_schema


def verify_claim(claim: dict[str, Any]) -> dict[str, Any]:
    baseline = claim.get("baseline_value"); comparison = claim.get("comparison_value")
    periods_known = bool(claim.get("baseline_period") and claim.get("comparison_period"))
    evidence = claim.get("source_evidence_ids") or []
    if claim.get("not_applicable"):
        return {"verification_status":"NOT_APPLICABLE","recalculated_percentage":None,"absolute_change":None,"limitations":"The claim was explicitly marked not applicable."}
    if not evidence:
        return {"verification_status":"NOT_MEASURED","recalculated_percentage":None,"absolute_change":None,"limitations":"No source evidence IDs were provided."}
    if not periods_known or baseline is None or comparison is None:
        return {"verification_status":"INSUFFICIENT_DATA","recalculated_percentage":None,"absolute_change":None,"limitations":"Matching source evidence, metric values and both comparison periods are required; before/after association does not establish causation."}
    calc = growth(float(baseline),float(comparison))
    recalculated = calc["relative_change_pct"]
    claimed = claim.get("claimed_percentage")
    if recalculated is None or claimed is None:
        status="INSUFFICIENT_DATA"
    elif claim.get("evidence_verification_status") != "verified":
        status="PARTIALLY_VERIFIED"
    elif abs(recalculated-float(claimed)) <= 0.5:
        status="VERIFIED" if abs(recalculated-float(claimed)) <= 0.05 else "VERIFIED_WITH_ROUNDING"
    else: status="CONTRADICTED"
    return {"verification_status":status,"recalculated_percentage":recalculated,"absolute_change":calc["absolute_change"],"limitations":"Recalculation verifies arithmetic for the supplied metric and periods only; it does not establish causation."}


def persist_claim(conn: sqlite3.Connection, project_id: int, claim: dict[str, Any]) -> dict[str, Any]:
    migrate_execution_schema(conn)
    valid_ids=[eid for eid in (claim.get("source_evidence_ids") or []) if conn.execute("SELECT 1 FROM research_evidence WHERE id=? AND project_id=?",(eid,project_id)).fetchone()]
    statuses=[r[0] for eid in valid_ids for r in conn.execute("SELECT verification_status FROM research_evidence WHERE id=? AND project_id=?",(eid,project_id))]
    evidence_status="verified" if statuses and all(status=="verified" for status in statuses) else "partially_verified"
    claim={**claim,"source_evidence_ids":valid_ids,"evidence_verification_status":evidence_status}
    verified=verify_claim(claim)
    claim_key=hashlib.sha256(json.dumps([project_id,claim],ensure_ascii=False,sort_keys=True,default=str).encode()).hexdigest()
    with conn:
        conn.execute("INSERT OR IGNORE INTO portfolio_claims(claim_key,project_id,original_claim,metric_definition,claimed_percentage,baseline_period,comparison_period,baseline_value,comparison_value,recalculated_percentage,absolute_change,source_evidence_ids_json,verification_status,limitations,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(claim_key,project_id,str(claim.get("original_claim") or ""),str(claim.get("metric_definition") or ""),claim.get("claimed_percentage"),claim.get("baseline_period"),claim.get("comparison_period"),claim.get("baseline_value"),claim.get("comparison_value"),verified["recalculated_percentage"],verified["absolute_change"],json.dumps(claim.get("source_evidence_ids") or []),verified["verification_status"],verified["limitations"],datetime.now(timezone.utc).isoformat()))
    return {"claim_key":claim_key,**verified}

