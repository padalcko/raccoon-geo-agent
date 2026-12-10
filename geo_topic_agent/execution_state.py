# SPDX-License-Identifier: Apache-2.0
"""Transactional, resumable execution state for local and host-assisted research."""
from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any, Callable

TASK_STATES = {"PENDING", "RUNNING", "RETRY_PENDING", "WAITING_HOST", "COMPLETED", "BLOCKED_EXTERNAL", "FAILED", "NOT_APPLICABLE"}
TERMINAL = {"COMPLETED", "BLOCKED_EXTERNAL", "FAILED", "NOT_APPLICABLE"}


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def migrate_execution_schema(conn: sqlite3.Connection) -> None:
    """Apply additive migrations; callers own the surrounding connection."""
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations(version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL, checksum TEXT NOT NULL)")
    version = conn.execute("SELECT coalesce(max(version),0) FROM schema_migrations").fetchone()[0]
    if version < 1:
      conn.execute("SAVEPOINT migration_v1")
      try:
        statements = [
            "CREATE TABLE execution_runs(id INTEGER PRIMARY KEY, run_key TEXT NOT NULL UNIQUE, project_id INTEGER, objective TEXT NOT NULL, mode TEXT NOT NULL DEFAULT 'autonomous', profile TEXT NOT NULL DEFAULT 'FREE_RESEARCH', status TEXT NOT NULL DEFAULT 'PENDING', created_at TEXT NOT NULL, updated_at TEXT NOT NULL, summary_json TEXT)",
            "CREATE TABLE execution_tasks(id INTEGER PRIMARY KEY, task_key TEXT NOT NULL UNIQUE, run_id INTEGER NOT NULL REFERENCES execution_runs(id), operation TEXT NOT NULL, input_json TEXT NOT NULL DEFAULT '{}', state TEXT NOT NULL DEFAULT 'PENDING', attempts INTEGER NOT NULL DEFAULT 0, max_attempts INTEGER NOT NULL DEFAULT 3, result_json TEXT, error TEXT, host_request_json TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL, CHECK(state IN ('PENDING','RUNNING','RETRY_PENDING','WAITING_HOST','COMPLETED','BLOCKED_EXTERNAL','FAILED','NOT_APPLICABLE')))",
            "CREATE TABLE task_dependencies(task_id INTEGER NOT NULL REFERENCES execution_tasks(id), depends_on_task_id INTEGER NOT NULL REFERENCES execution_tasks(id), PRIMARY KEY(task_id,depends_on_task_id), CHECK(task_id<>depends_on_task_id))",
            "CREATE TABLE task_attempts(id INTEGER PRIMARY KEY, task_id INTEGER NOT NULL REFERENCES execution_tasks(id), attempt INTEGER NOT NULL, started_at TEXT NOT NULL, finished_at TEXT, outcome TEXT, error TEXT, UNIQUE(task_id,attempt))",
            "CREATE TABLE execution_events(id INTEGER PRIMARY KEY, run_id INTEGER NOT NULL REFERENCES execution_runs(id), task_id INTEGER REFERENCES execution_tasks(id), event_type TEXT NOT NULL, payload_json TEXT NOT NULL DEFAULT '{}', created_at TEXT NOT NULL)",
            "CREATE TABLE query_executions(id INTEGER PRIMARY KEY, run_id INTEGER NOT NULL REFERENCES research_runs(id), query_text TEXT NOT NULL, market_key TEXT, language_code TEXT, status TEXT NOT NULL, result_count INTEGER, attribution_level TEXT NOT NULL DEFAULT 'individual', evidence_json TEXT, observed_at TEXT NOT NULL)",
            "CREATE TABLE analytics_imports(id INTEGER PRIMARY KEY, import_key TEXT NOT NULL UNIQUE, source_path TEXT NOT NULL, sha256 TEXT NOT NULL, project_id INTEGER, report_type TEXT NOT NULL, property_identity TEXT, date_start TEXT, date_end TEXT, status TEXT NOT NULL, metadata_json TEXT NOT NULL, imported_at TEXT NOT NULL)",
            "CREATE TABLE analytics_observations(id INTEGER PRIMARY KEY, import_id INTEGER NOT NULL REFERENCES analytics_imports(id), report_type TEXT NOT NULL, date TEXT, dimension_json TEXT NOT NULL, clicks REAL, impressions REAL, ctr REAL, position REAL, sessions REAL, total_users REAL, active_users REAL, event_count REAL, key_events REAL, revenue REAL, raw_json TEXT NOT NULL, scope_hash TEXT NOT NULL, UNIQUE(import_id,scope_hash))",
            "CREATE TABLE portfolio_claims(id INTEGER PRIMARY KEY, claim_key TEXT NOT NULL UNIQUE, project_id INTEGER NOT NULL REFERENCES projects(id), original_claim TEXT NOT NULL, metric_definition TEXT NOT NULL, claimed_percentage REAL, baseline_period TEXT, comparison_period TEXT, baseline_value REAL, comparison_value REAL, recalculated_percentage REAL, absolute_change REAL, source_evidence_ids_json TEXT NOT NULL, verification_status TEXT NOT NULL, limitations TEXT, created_at TEXT NOT NULL)",
            "CREATE TABLE cross_project_evidence_links(id INTEGER PRIMARY KEY, source_project_id INTEGER NOT NULL, target_project_id INTEGER NOT NULL, source_database_identity TEXT NOT NULL, source_evidence_id TEXT NOT NULL, content_hash TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE(target_project_id,source_database_identity,source_evidence_id), CHECK(source_project_id<>target_project_id))",
            "CREATE INDEX idx_execution_tasks_run_state ON execution_tasks(run_id,state)",
            "CREATE INDEX idx_execution_events_run ON execution_events(run_id,created_at)",
        ]
        for sql in statements:
            conn.execute(sql)
        import hashlib
        checksum = hashlib.sha256("\n".join(statements).encode()).hexdigest()
        conn.execute("INSERT INTO schema_migrations(version,applied_at,checksum) VALUES (1,?,?)", (now(), checksum))
        conn.execute("RELEASE migration_v1")
      except Exception:
        conn.execute("ROLLBACK TO migration_v1")
        conn.execute("RELEASE migration_v1")
        raise
    version = conn.execute("SELECT coalesce(max(version),0) FROM schema_migrations").fetchone()[0]
    if version < 2:
      conn.execute("SAVEPOINT migration_v2")
      try:
        statements = [
          "CREATE TABLE evidence_run_links(evidence_id INTEGER NOT NULL REFERENCES research_evidence(id), run_id INTEGER NOT NULL REFERENCES research_runs(id), linked_at TEXT NOT NULL, PRIMARY KEY(evidence_id,run_id))",
          "CREATE INDEX idx_evidence_run_links_run ON evidence_run_links(run_id,evidence_id)",
        ]
        for sql in statements: conn.execute(sql)
        import hashlib
        checksum = hashlib.sha256("\n".join(statements).encode()).hexdigest()
        conn.execute("INSERT INTO schema_migrations(version,applied_at,checksum) VALUES (2,?,?)", (now(),checksum))
        conn.execute("RELEASE migration_v2")
      except Exception:
        conn.execute("ROLLBACK TO migration_v2")
        conn.execute("RELEASE migration_v2")
        raise


def _event(conn: sqlite3.Connection, run_id: int, task_id: int | None, kind: str, payload: dict[str, Any]) -> None:
    conn.execute("INSERT INTO execution_events(run_id,task_id,event_type,payload_json,created_at) VALUES (?,?,?,?,?)", (run_id, task_id, kind, json.dumps(payload, ensure_ascii=False, sort_keys=True), now()))


def create_run(conn: sqlite3.Connection, objective: str, tasks: list[dict[str, Any]], project_id: int | None = None, mode: str = "autonomous", profile: str = "FREE_RESEARCH", max_attempts: int = 3) -> int:
    if mode not in {"autonomous", "interactive", "targeted"}:
        raise ValueError("unsupported execution mode")
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least one")
    conn.execute("PRAGMA foreign_keys=ON")
    migrate_execution_schema(conn)
    run_key = uuid.uuid4().hex
    with conn:
        cur = conn.execute("INSERT INTO execution_runs(run_key,project_id,objective,mode,profile,status,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?)", (run_key, project_id, objective, mode, profile, "PENDING", now(), now()))
        run_id = int(cur.lastrowid)
        ids: dict[str, int] = {}
        for task in tasks:
            if int(task.get("max_attempts",max_attempts)) < 1:
                raise ValueError("task max_attempts must be at least one")
            key = task.get("key") or uuid.uuid4().hex
            cur = conn.execute("INSERT INTO execution_tasks(task_key,run_id,operation,input_json,max_attempts,created_at,updated_at) VALUES (?,?,?,?,?,?,?)", (key, run_id, task["operation"], json.dumps(task.get("input", {}), ensure_ascii=False, sort_keys=True), int(task.get("max_attempts", max_attempts)), now(), now()))
            ids[key] = int(cur.lastrowid)
        for task in tasks:
            for dep in task.get("depends_on", []):
                if dep not in ids:
                    raise ValueError(f"unknown dependency: {dep}")
                conn.execute("INSERT INTO task_dependencies(task_id,depends_on_task_id) VALUES (?,?)", (ids[task.get("key")], ids[dep]))
        _assert_acyclic(conn, run_id)
        _event(conn, run_id, None, "RUN_CREATED", {"task_count": len(tasks), "mode": mode, "profile": profile})
    return run_id


def _assert_acyclic(conn: sqlite3.Connection, run_id: int) -> None:
    graph: dict[int, list[int]] = {}
    for task, dep in conn.execute("SELECT d.task_id,d.depends_on_task_id FROM task_dependencies d JOIN execution_tasks t ON t.id=d.task_id WHERE t.run_id=?", (run_id,)):
        graph.setdefault(task, []).append(dep)
    visiting: set[int] = set(); visited: set[int] = set()
    def visit(node: int) -> None:
        if node in visiting: raise ValueError("execution dependency cycle detected")
        if node in visited: return
        visiting.add(node)
        for dep in graph.get(node, []): visit(dep)
        visiting.remove(node); visited.add(node)
    for node in graph: visit(node)


def task_request(task: sqlite3.Row | tuple) -> dict[str, Any]:
    inputs=json.loads(task["input_json"])
    return {"task_id": task["task_key"], "operation": task["operation"], **inputs, "required_evidence_type": inputs.get("required_evidence_type"), "expected_result_schema": inputs.get("expected_result_schema", "object")}


def run_ready(conn: sqlite3.Connection, run_id: int, handlers: dict[str, Callable[[dict[str, Any]], dict[str, Any]]], max_operations: int = 100) -> dict[str, Any]:
    """Run ready local handlers. Host tasks remain WAITING_HOST; independent work continues."""
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    migrated = conn.execute("SELECT 1 FROM schema_migrations WHERE version=1").fetchone() if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='schema_migrations'").fetchone() else None
    if not migrated: migrate_execution_schema(conn)
    # A process interrupted after RUNNING is safe to retry; its committed result is absent.
    with conn:
        recovered=conn.execute("SELECT id,task_key FROM execution_tasks WHERE run_id=? AND state='RUNNING'",(run_id,)).fetchall()
        conn.execute("UPDATE execution_tasks SET state='RETRY_PENDING',error='Recovered interrupted execution',updated_at=? WHERE run_id=? AND state='RUNNING'", (now(), run_id))
        for task in recovered: _event(conn,run_id,task["id"],"STATE_CHANGED",{"state":"RETRY_PENDING","reason":"interrupted_process_recovery","task_key":task["task_key"]})
        conn.execute("UPDATE execution_runs SET status='RUNNING',updated_at=? WHERE id=? AND status NOT IN ('COMPLETED','PARTIALLY_COMPLETED','BLOCKED_EXTERNAL','FAILED')", (now(), run_id))
    operations = 0
    while operations < max_operations:
        rows = conn.execute("SELECT t.* FROM execution_tasks t WHERE t.run_id=? AND t.state IN ('PENDING','RETRY_PENDING') AND NOT EXISTS (SELECT 1 FROM task_dependencies d JOIN execution_tasks p ON p.id=d.depends_on_task_id WHERE d.task_id=t.id AND p.state<>'COMPLETED') ORDER BY t.id", (run_id,)).fetchall()
        if not rows: break
        progressed = False
        for task in rows:
            handler = handlers.get(task["operation"])
            if handler is None:
                request = task_request(task)
                with conn:
                    claimed=conn.execute("UPDATE execution_tasks SET state='WAITING_HOST',host_request_json=?,updated_at=? WHERE id=? AND state IN ('PENDING','RETRY_PENDING')", (json.dumps(request, ensure_ascii=False), now(), task["id"]))
                    if claimed.rowcount: _event(conn, run_id, task["id"], "WAITING_HOST", request)
                progressed = True; continue
            with conn:
                attempt = int(task["attempts"]) + 1
                claimed=conn.execute("UPDATE execution_tasks SET state='RUNNING',attempts=?,updated_at=? WHERE id=? AND state IN ('PENDING','RETRY_PENDING')", (attempt, now(), task["id"]))
                if not claimed.rowcount:
                    continue
                cur = conn.execute("INSERT INTO task_attempts(task_id,attempt,started_at) VALUES (?,?,?)", (task["id"], attempt, now()))
                attempt_id = cur.lastrowid
                _event(conn, run_id, task["id"], "STATE_CHANGED", {"state": "RUNNING", "attempt": attempt})
            try:
                result = handler(json.loads(task["input_json"]))
                if not isinstance(result, dict): raise TypeError("task handlers must return an object")
                result_status = str(result.get("status", "success")).lower()
                if result_status in {"blocked", "skipped", "unavailable"}:
                    with conn:
                        conn.execute("UPDATE execution_tasks SET state='BLOCKED_EXTERNAL',result_json=?,error=?,updated_at=? WHERE id=?", (json.dumps(result, ensure_ascii=False, sort_keys=True, default=str),result.get("summary") or result.get("message"),now(),task["id"]))
                        conn.execute("UPDATE task_attempts SET finished_at=?,outcome='BLOCKED_EXTERNAL' WHERE id=?", (now(),attempt_id))
                        _event(conn,run_id,task["id"],"STATE_CHANGED",{"state":"BLOCKED_EXTERNAL","attempt":attempt})
                    operations += 1; progressed = True
                    continue
                if result_status in {"failed", "error"}:
                    raise RuntimeError(result.get("summary") or result.get("message") or "handler reported failure")
                with conn:
                    conn.execute("UPDATE execution_tasks SET state='COMPLETED',result_json=?,error=NULL,updated_at=? WHERE id=?", (json.dumps(result, ensure_ascii=False, sort_keys=True, default=str), now(), task["id"]))
                    conn.execute("UPDATE task_attempts SET finished_at=?,outcome='COMPLETED' WHERE id=?", (now(), attempt_id))
                    _event(conn, run_id, task["id"], "STATE_CHANGED", {"state": "COMPLETED", "attempt": attempt})
            except Exception as exc:
                retry = attempt < task["max_attempts"] and bool(getattr(exc, "transient", False))
                state = "RETRY_PENDING" if retry else "FAILED"
                with conn:
                    conn.execute("UPDATE execution_tasks SET state=?,error=?,updated_at=? WHERE id=?", (state, str(exc), now(), task["id"]))
                    conn.execute("UPDATE task_attempts SET finished_at=?,outcome=?,error=? WHERE id=?", (now(), state, str(exc), attempt_id))
                    _event(conn, run_id, task["id"], "STATE_CHANGED", {"state": state, "error": str(exc), "attempt": attempt})
            operations += 1; progressed = True
            if operations >= max_operations: break
        if not progressed: break
    with conn:
        conn.execute("UPDATE execution_tasks SET state='NOT_APPLICABLE',error='dependency failed',updated_at=? WHERE run_id=? AND state='PENDING' AND EXISTS (SELECT 1 FROM task_dependencies d JOIN execution_tasks p ON p.id=d.depends_on_task_id WHERE d.task_id=execution_tasks.id AND p.state IN ('FAILED','NOT_APPLICABLE'))", (now(), run_id))
        conn.execute("UPDATE execution_tasks SET state='BLOCKED_EXTERNAL',error='dependency is externally blocked',updated_at=? WHERE run_id=? AND state='PENDING' AND EXISTS (SELECT 1 FROM task_dependencies d JOIN execution_tasks p ON p.id=d.depends_on_task_id WHERE d.task_id=execution_tasks.id AND p.state='BLOCKED_EXTERNAL')", (now(), run_id))
    state_rows = conn.execute("SELECT state,count(*) AS n FROM execution_tasks WHERE run_id=? GROUP BY state", (run_id,)).fetchall()
    counts = {row["state"]: row["n"] for row in state_rows}
    pending = conn.execute("SELECT count(*) FROM execution_tasks t WHERE t.run_id=? AND t.state IN ('PENDING','RUNNING','RETRY_PENDING') AND NOT EXISTS (SELECT 1 FROM task_dependencies d JOIN execution_tasks p ON p.id=d.depends_on_task_id WHERE d.task_id=t.id AND p.state<>'COMPLETED')", (run_id,)).fetchone()[0]
    waiting = counts.get("WAITING_HOST", 0) + counts.get("BLOCKED_EXTERNAL", 0)
    stage_limitations=0
    for row in conn.execute("SELECT result_json FROM execution_tasks WHERE run_id=? AND state='COMPLETED'",(run_id,)):
        try: task_result=json.loads(row[0] or "{}")
        except (TypeError,ValueError): task_result={}
        stage_status=str(task_result.get("stage_status","")).lower()
        if stage_status in {"blocked","skipped","partial","failed","unavailable","external_pending","descoped"}: stage_limitations+=1
    if pending:
        status = "RUNNING"
    elif counts.get("FAILED", 0): status = "FAILED"
    elif waiting: status = "BLOCKED_EXTERNAL" if waiting == sum(counts.values()) else "PARTIALLY_COMPLETED"
    elif stage_limitations: status = "PARTIALLY_COMPLETED"
    else: status = "COMPLETED"
    with conn:
        conn.execute("UPDATE execution_runs SET status=?,updated_at=? WHERE id=?", (status, now(), run_id))
    return {"run_id": run_id, "status": status, "task_states": counts, "operations_executed": operations, "next_tasks": [task_request(t) for t in conn.execute("SELECT * FROM execution_tasks WHERE run_id=? AND state='WAITING_HOST'", (run_id,)).fetchall()]}


def ingest_host_result(conn: sqlite3.Connection, task_key: str, result: dict[str, Any]) -> None:
    if not isinstance(result, dict) or "status" not in result:
        raise ValueError("host result must be an object with a status")
    row = conn.execute("SELECT id,run_id,state FROM execution_tasks WHERE task_key=?", (task_key,)).fetchone()
    if not row or row[2] != "WAITING_HOST": raise ValueError("task is not waiting for a host result")
    inputs=json.loads(conn.execute("SELECT input_json FROM execution_tasks WHERE id=?",(row[0],)).fetchone()[0])
    evidence=result.get("evidence")
    valid=result["status"]=="completed" and isinstance(evidence,dict)
    if inputs.get("required_evidence_type")=="analytical_query_expansions":
        queries=evidence.get("cluster_queries") if isinstance(evidence,dict) else None
        valid=valid and isinstance(queries,list) and bool(queries) and all(isinstance(q,str) and q.strip() for q in queries) and evidence.get("provenance")=="analytical_expansion"
    if result["status"]=="completed" and not valid:
        raise ValueError("host result does not match the task evidence schema")
    state = "COMPLETED" if valid else "FAILED"
    with conn:
        conn.execute("UPDATE execution_tasks SET state=?,result_json=?,error=?,updated_at=? WHERE id=?", (state,json.dumps(result,ensure_ascii=False,sort_keys=True),None if state=="COMPLETED" else "host result failed validation",now(),row[0]))
        if state=="COMPLETED" and inputs.get("required_evidence_type")=="analytical_query_expansions":
            query_text="\n".join(q.strip() for q in evidence["cluster_queries"])
            for task in conn.execute("SELECT id,operation,input_json FROM execution_tasks WHERE run_id=? AND state='PENDING'",(row[1],)).fetchall():
                if task["operation"] in {"run_topic","page_brief"}:
                    payload=json.loads(task["input_json"]);payload["cluster_queries"]=query_text;payload["cluster_provenance"]="analytical_expansion"
                    conn.execute("UPDATE execution_tasks SET input_json=?,updated_at=? WHERE id=?",(json.dumps(payload,ensure_ascii=False,sort_keys=True),now(),task["id"]))
        _event(conn,row[1],row[0],"HOST_RESULT_INGESTED",{"state":state})

