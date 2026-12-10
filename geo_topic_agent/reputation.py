# SPDX-License-Identifier: Apache-2.0
"""Deterministic evidence-linked reputation component scoring and persistence."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from typing import Any

from .execution_state import migrate_execution_schema

WEIGHTS={"brand_identity":10,"search_presence":15,"independent_mentions":15,"reviews":15,"eeat":20,"portfolio":10,"geo_aeo_readiness":15}


def score_components(components: dict[str, Any]) -> dict[str, Any]:
    assessed={k:v for k,v in components.items() if k in WEIGHTS and isinstance(v,dict) and isinstance(v.get("score"),(int,float)) and 0<=v["score"]<=100 and bool(v.get("evidence_ids"))}
    assessed_weight=sum(WEIGHTS[k] for k in assessed)
    weighted=sum(float(assessed[k]["score"])*WEIGHTS[k] for k in assessed)
    full=assessed_weight==100 and len(assessed)==len(WEIGHTS)
    return {"methodology_version":"1.0.0","component_weights":WEIGHTS,"assessed_weight":assessed_weight,"evidence_coverage":assessed_weight,"normalized_partial_score":weighted/assessed_weight if assessed_weight else None,"overall_score":weighted/100 if full else None,"status":"ASSESSED" if full else "PARTIAL" if assessed else "NOT_ASSESSED"}


def persist_assessment(conn: sqlite3.Connection, project_id: int, components: dict[str, Any], market_id: int|None=None) -> dict[str, Any]:
    migrate_execution_schema(conn)
    verified_components={}
    for key,item in components.items():
        if key not in WEIGHTS or not isinstance(item,dict): continue
        valid=[eid for eid in item.get("evidence_ids",[]) if conn.execute("SELECT 1 FROM research_evidence WHERE id=? AND project_id=?",(eid,project_id)).fetchone()]
        if valid: verified_components[key]={**item,"evidence_ids":valid}
    result=score_components(verified_components)
    key=hashlib.sha256(json.dumps([project_id,components,market_id],ensure_ascii=False,sort_keys=True,default=str).encode()).hexdigest()
    with conn:
        cur=conn.execute("INSERT OR IGNORE INTO reputation_assessments(assessment_key,project_id,market_id,methodology_version,assessment_status,overall_score,evidence_coverage,assessed_weight,total_weight,assessed_at,limitations) VALUES (?,?,?,?,?,?,?,?,?,?,?)",(key,project_id,market_id,result["methodology_version"],result["status"],result["overall_score"],result["evidence_coverage"],result["assessed_weight"],100,datetime.now(timezone.utc).isoformat(),"Partial scores use assessed weights only; overall_score stays NULL until all components are assessed."))
        assessment_id=conn.execute("SELECT id FROM reputation_assessments WHERE assessment_key=?",(key,)).fetchone()[0]
        for component_key,weight in WEIGHTS.items():
            item=verified_components.get(component_key) or {}
            score=item.get("score") if isinstance(item,dict) else None
            evidence_ids=item.get("evidence_ids",[]) if isinstance(item,dict) else []
            valid_ids=[]
            for evidence_id in evidence_ids:
                if conn.execute("SELECT 1 FROM research_evidence WHERE id=? AND project_id=?",(evidence_id,project_id)).fetchone(): valid_ids.append(evidence_id)
            conn.execute("INSERT OR IGNORE INTO reputation_components(assessment_id,component_key,component_weight,component_score,evidence_count,verification_status,rationale,limitations) VALUES (?,?,?,?,?,?,?,?)",(assessment_id,component_key,weight,score,len(valid_ids) if evidence_ids or score is not None else None,item.get("verification_status","not_verified") if isinstance(item,dict) else "not_verified",item.get("rationale") if isinstance(item,dict) else None,item.get("limitations") if isinstance(item,dict) else None))
            comp_id=conn.execute("SELECT id FROM reputation_components WHERE assessment_id=? AND component_key=?",(assessment_id,component_key)).fetchone()[0]
            for evidence_id in valid_ids:
                conn.execute("INSERT OR IGNORE INTO reputation_evidence_links(component_id,evidence_id,relevance_note) SELECT ?,id,? FROM research_evidence WHERE id=? AND project_id=?",(comp_id,item.get("rationale"),evidence_id,project_id))
    return {"assessment_id":assessment_id,**result}

