# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import argparse
import json
import sys
import sqlite3
from contextlib import closing
from pathlib import Path

from .core import (
    audit_accessibility,
    collect_project_context,
    collect_serp,
    completion_audit,
    enrich_urls,
    final_evidence_audit,
    final_evidence_readiness,
    find_placements,
    generate_tz_handoff,
    init_project_context,
    independent_audit_pack,
    invoke_tz_generator,
    monitor_plan,
    record_final_evidence_descope,
    provider_audit,
    run_topic_workflow,
    setup_environment,
)
from .llm_accessibility import llm_accessibility_audit
from .qfo_analysis import qfo_query_analysis
from .citation_visibility import citation_visibility_audit
from .tz_page_generator import generate_page_tz
from .execution_state import create_run, ingest_host_result, run_ready


def configure_stdio_utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="geo-agent", description="One-topic GEO/AEO workflow agent.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("setup", help="Adapt to the current project and discover existing tools.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--scan-neighbors", action="store_true")
    p.add_argument("--runtime", default="auto", choices=["auto", "codex", "claude", "cursor", "opencode", "antigravity", "generic", "cli", "node"])
    p.add_argument("--apply-runtime-adaptation", action="store_true")

    p = sub.add_parser("init-project", help="Capture manual project context fields without site audit.")
    add_context_args(p)

    p = sub.add_parser("collect-context", help="Collect product/site context from homepage, landing pages, header/footer, and commercial pages without accessibility audit.")
    add_context_args(p)
    p.add_argument("--network-approved", action="store_true")
    p.add_argument("--site-html-dir", default="")
    p.add_argument("--max-pages", type=int, default=30)
    p.add_argument("--timeout", type=int, default=12)

    p = sub.add_parser("audit-access", help="Prepare or run accessibility audit.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--domain", default="")
    p.add_argument("--network-approved", action="store_true")
    p.add_argument("--timeout", type=int, default=12)

    p = sub.add_parser("llm-access-audit", help="Audit one page for LLM/search/agent accessibility.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--url", required=True)
    p.add_argument("--network-approved", action="store_true")
    p.add_argument("--render", action="store_true")
    p.add_argument("--timeout", type=int, default=20)

    p = sub.add_parser("provider-audit", help="Audit provider credentials and implemented adapters without live calls.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--provider", default="all")
    p.add_argument("--env", default="")

    p = sub.add_parser("collect-serp", help="Plan or run approved live SERP collection.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--topic", required=True)
    p.add_argument("--provider", default="dataforseo", choices=["dataforseo"])
    p.add_argument("--engines", default="google")
    p.add_argument("--region", default="")
    p.add_argument("--language", default="")
    p.add_argument("--cluster-queries", default="", help="Semicolon/comma/newline separated user semantic cluster queries for this topic.")
    p.add_argument("--cluster-queries-file", default="", help="TXT or CSV file with semantic cluster queries.")
    p.add_argument("--seed-queries", default="", help="Legacy alias for --cluster-queries; do not use as a separate query source.")
    p.add_argument("--depth", type=int, default=20)
    p.add_argument("--max-queries", type=int, default=0, help="0 means all cluster queries; positive values intentionally cap the cluster.")
    p.add_argument("--include-ai", action="store_true")
    p.add_argument("--load-async-ai-overview", action="store_true")
    p.add_argument("--network-approved", action="store_true")
    p.add_argument("--paid-approved", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--timeout", type=int, default=60)
    p.add_argument("--env", default="")
    p = sub.add_parser("qfo-analyze")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--topic", default="")
    p.add_argument("--queries", default="")
    p.add_argument("--queries-file", default="")
    p.add_argument("--engines", default="google")
    p.add_argument("--region", default="")
    p.add_argument("--language", default="")
    p.add_argument("--depth", type=int, default=10)
    p.add_argument("--network-approved", action="store_true")
    p.add_argument("--paid-approved", action="store_true")
    p.add_argument("--timeout", type=int, default=60)
    p.add_argument("--env", default="")
    p.add_argument("--serp-csv", default="")
    p.add_argument("--ai-csv", default="")
    p.add_argument("--chatgpt-qfo-file", default="")
    p.add_argument("--selected-themes", default="")
    p = sub.add_parser("citation-visibility", help="Measure organic SERP position and AI citation visibility for queries.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--topic", default="")
    p.add_argument("--domain", default="")
    p.add_argument("--brand", default="")
    p.add_argument("--brand-variants", default="", help="Semicolon/comma/newline separated confirmed brand spellings, aliases, transliterations, domain spellings, and product aliases used for AI answer body mention tracking.")
    p.add_argument("--products", default="")
    p.add_argument("--queries", default="")
    p.add_argument("--queries-file", default="")
    p.add_argument("--serp-csv", default="")
    p.add_argument("--ai-csv", default="")
    p.add_argument("--engines", default="google")
    p.add_argument("--regions", default="")
    p.add_argument("--language", default="")
    p.add_argument("--provider", default="dataforseo", choices=["dataforseo"])
    p.add_argument("--depth", type=int, default=20)
    p.add_argument("--collect-live", action="store_true")
    p.add_argument("--network-approved", action="store_true")
    p.add_argument("--paid-approved", action="store_true")
    p.add_argument("--env", default="")
    p.add_argument("--run-label", default="")
    p.add_argument("--timeout", type=int, default=60)
    p = sub.add_parser("run-topic", help="Run one-topic GEO/AEO workflow.")
    add_context_args(p)
    p.add_argument("--seed-queries", default="", help="Legacy alias for --cluster-queries; do not use as a separate query source.")
    p.add_argument("--serp-csv", default="")
    p.add_argument("--ai-csv", default="")
    p.add_argument("--collect-live-serp", action="store_true")
    p.add_argument("--network-approved", action="store_true")
    p.add_argument("--paid-approved", action="store_true")
    p.add_argument("--include-ai", action="store_true")
    p.add_argument("--load-async-ai-overview", action="store_true")
    p.add_argument("--depth", type=int, default=20)
    p.add_argument("--provider", default="dataforseo", choices=["dataforseo"])

    p = sub.add_parser("run-research", help="Run the available local research cycle with persistent checkpoints.")
    add_context_args(p)
    p.add_argument("--serp-csv", default="")
    p.add_argument("--ai-csv", default="")
    p.add_argument("--collect-live-serp", action="store_true")
    p.add_argument("--network-approved", action="store_true", default=True, help="Public read-only research is included in this authorized research request.")
    p.add_argument("--no-public-network", dest="network_approved", action="store_false", help="Limit this run to local evidence and processing.")
    p.add_argument("--paid-approved", action="store_true")
    p.add_argument("--include-ai", action="store_true")
    p.add_argument("--depth", type=int, default=20)
    p.add_argument("--provider", default="dataforseo", choices=["dataforseo"])
    p.add_argument("--mode", choices=["autonomous", "interactive", "targeted"], default="autonomous")
    p.add_argument("--analytics-file", action="append", default=[], help="Local GSC/GA4 export to import as part of this run; repeat for multiple files.")
    p.add_argument("--analytics-property", default="")
    p.add_argument("--analytics-domain-mapping", default="")

    p = sub.add_parser("resume-research", help="Resume a persisted research run.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--run-id", type=int, required=True)
    p = sub.add_parser("execution-status", help="Show task and run status.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--run-id", type=int, required=True)
    p = sub.add_parser("next-task", help="Print pending host tasks as JSON.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--run-id", type=int, required=True)
    p = sub.add_parser("ingest-task-result", help="Validate and ingest one host result JSON object.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--task-id", required=True)
    p.add_argument("--result-file", required=True)
    p = sub.add_parser("import-analytics", help="Import local GSC or GA4 CSV/ZIP/JSON into SQLite.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--file", required=True)
    p.add_argument("--project-id", type=int)
    p.add_argument("--property", default="")
    p.add_argument("--domain-mapping", default="")
    p = sub.add_parser("analyze-analytics", help="Analyze imported metrics, compatible periods and available dimensions.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--import-id", type=int, required=True)
    p.add_argument("--baseline-start", default="")
    p.add_argument("--baseline-end", default="")
    p.add_argument("--comparison-start", default="")
    p.add_argument("--comparison-end", default="")
    p.add_argument("--metric", default="clicks", choices=["clicks","impressions","sessions","event_count","key_events","revenue","weighted_ctr","weighted_position"])
    p = sub.add_parser("verify-portfolio", help="Recalculate claims from a local JSON file with periods and evidence IDs.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--project-id", type=int, required=True)
    p.add_argument("--input", required=True)
    p = sub.add_parser("assess-reputation", help="Persist an evidence-linked reputation component assessment from JSON.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--project-id", type=int, required=True)
    p.add_argument("--input", required=True)
    p = sub.add_parser("export-knowledge", help="Export an integrity-checked SQLite research archive.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--output", required=True)
    p = sub.add_parser("import-knowledge", help="Validate and restore an archive to a separate destination database.")
    p.add_argument("--archive", required=True)
    p.add_argument("--destination", required=True)
    p = sub.add_parser("restore-research", help="Restore a validated archive to a new or explicitly selected database path.")
    p.add_argument("--archive", required=True)
    p.add_argument("--destination", required=True)
    p.add_argument("--overwrite", action="store_true")
    p = sub.add_parser("migrate-db", help="Back up and migrate the project SQLite database.")
    p.add_argument("--project-dir", default=".")


    p = sub.add_parser("generate-page-tz", help="Generate a page-level TZ from QFO and AI-cited competitor evidence.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--topic", required=True)
    p.add_argument("--competitor-urls", default="")
    p.add_argument("--competitor-content-dir", default="")
    p.add_argument("--qfo-queries-file", default="")
    p.add_argument("--cluster-queries", default="", help="Semicolon/comma/newline separated user semantic cluster queries for this topic.")
    p.add_argument("--cluster-queries-file", default="", help="TXT or CSV file with semantic cluster queries.")
    p.add_argument("--max-competitors", type=int, default=5)
    p.add_argument("--network-approved", action="store_true")
    p.add_argument("--timeout", type=int, default=15)
    p.add_argument("--language", default="")
    p = sub.add_parser("generate-tz", help="Create or refresh semantic SEO TZ handoff JSON.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--topic", default="")

    p = sub.add_parser("invoke-tz-generator", help="Invoke an approved semantic SEO TZ generator command template.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--topic", default="")
    p.add_argument("--generator-command", default="")
    p.add_argument("--invoke-approved", action="store_true")
    p.add_argument("--generator-contract-ref", default="")
    p.add_argument("--timeout", type=int, default=300)

    p = sub.add_parser("find-placements", help="Create product-fit placement ideas from cluster, SERP, AI, and QFO evidence.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--topic", default="", help="Cluster name or topic.")
    p.add_argument("--cluster-name", default="", help="Alias for --topic when the user frames the input as a query cluster.")
    p.add_argument("--queries", default="", help="Semicolon/comma/newline separated cluster queries.")
    p.add_argument("--queries-file", default="", help="TXT or CSV file with cluster queries.")
    p.add_argument("--product", default="", help="Product or service description.")
    p.add_argument("--target-action", default="", help="Target action: buy, register, request consultation, compare provider, etc.")
    p.add_argument("--geo", default="", help="Target GEO/region for placement fit checks.")
    p.add_argument("--language", default="", help="Language code for placement fit checks.")
    p.add_argument("--serp-urls", default="", help="SERP-visible URLs, separated by semicolon/comma/newline.")
    p.add_argument("--ai-urls", default="", help="AI citation/source URLs, separated by semicolon/comma/newline.")
    p.add_argument("--qfo-queries", default="", help="QFO/fan-out queries, separated by semicolon/comma/newline.")
    p.add_argument("--qfo-queries-file", default="", help="TXT or CSV file with QFO/fan-out queries.")
    p.add_argument("--allowed-platforms", default="", help="Allowed or preferred platforms/domains.")
    p.add_argument("--max-ideas", type=int, default=30)

    p = sub.add_parser("enrich-urls", help="Fetch approved URLs and create enrichment/chunk signals.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--topic", default="")
    p.add_argument("--urls", default="")
    p.add_argument("--network-approved", action="store_true")
    p.add_argument("--max-urls", type=int, default=20)
    p.add_argument("--timeout", type=int, default=12)

    p = sub.add_parser("completion-audit", help="Write a requirement-level completion audit for the installed project.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--topic", default="")

    p = sub.add_parser("final-evidence-audit", help="Audit external evidence and descope decisions before a final 100%% claim boundary.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--topic", default="")

    p = sub.add_parser("final-evidence-readiness", help="Create approval packets for remaining final evidence items without live calls.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--topic", default="")
    p.add_argument("--max-queries", type=int, default=2)
    p.add_argument("--depth", type=int, default=20)
    p.add_argument("--max-urls", type=int, default=10)
    p.add_argument("--env", default="")

    p = sub.add_parser("independent-audit-pack", help="Prepare compact context packs for approved independent reviewers without spawning subagents.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--topic", default="")

    p = sub.add_parser("record-descope", help="Record an explicitly approved final-evidence descope decision.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--evidence-id", required=True)
    p.add_argument("--approved-by", required=True)
    p.add_argument("--reason", required=True)
    p.add_argument("--date", default="")
    p.add_argument("--scope", default="")

    p = sub.add_parser("monitor-plan", help="Create monitoring prompt/KPI plan.")
    p.add_argument("--project-dir", default=".")
    p.add_argument("--topic", default="")
    p.add_argument("--goal", default="both")

    return parser


def add_context_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--project-dir", default=".")
    parser.add_argument("--domain", default="")
    parser.add_argument("--brand", default="")
    parser.add_argument("--brand-variants", default="", help="Semicolon/comma/newline separated confirmed brand spellings, aliases, transliterations, domain spellings, and product aliases.")
    parser.add_argument("--topic", default="")
    parser.add_argument("--region", default="")
    parser.add_argument("--language", default="")
    parser.add_argument("--engines", default="google")
    parser.add_argument("--goal", default="both", choices=["url_citation", "brand_as_solution", "both"])
    parser.add_argument("--competitors", default="")
    parser.add_argument("--pages", default="")
    parser.add_argument("--products", default="")
    parser.add_argument("--documents", default="")
    parser.add_argument("--allow-site-discovery", action="store_true")
    parser.add_argument("--context-notes", default="")
    parser.add_argument("--cluster-queries", default="", help="Semicolon/comma/newline separated user semantic cluster queries for this topic.")
    parser.add_argument("--cluster-queries-file", default="", help="TXT or CSV file with semantic cluster queries.")


def main(argv: list[str] | None = None) -> int:
    configure_stdio_utf8()
    parser = build_parser()
    args = parser.parse_args(argv)
    project_dir = Path(getattr(args, "project_dir", ".")).resolve()

    if args.command in {"resume-research", "execution-status", "next-task", "ingest-task-result", "run-research"}:
        from .core import init_database
        from .execution_state import create_run, ingest_host_result, run_ready
        db_path = init_database(project_dir)
        with closing(sqlite3.connect(db_path)) as conn:
            conn.row_factory = sqlite3.Row
            if args.command == "run-research":
                from .core import load_config, utc_now
                saved_project=load_config(project_dir).get("project",{})
                domain_value=args.domain or saved_project.get("domain","")
                brand_value=args.brand or saved_project.get("brand","")
                project_row=conn.execute("SELECT id FROM projects WHERE lower(coalesce(domain,''))=lower(?) AND lower(coalesce(brand,''))=lower(?) ORDER BY id LIMIT 1",(domain_value,brand_value)).fetchone()
                project_id=project_row["id"] if project_row else None
                if project_id is None and (domain_value or brand_value):
                    project_id=conn.execute("INSERT INTO projects(domain,brand,language,target_goal,created_at) VALUES (?,?,?,?,?)",(domain_value,brand_value,args.language or saved_project.get("language",""),args.goal,utc_now())).lastrowid
                topic = args.topic or ""
                run_input = {"project_dir": str(project_dir), "topic": topic, "domain": args.domain, "brand": args.brand, "brand_variants": args.brand_variants, "region": args.region, "language": args.language, "engines": args.engines, "goal": args.goal, "cluster_queries": args.cluster_queries, "cluster_queries_file": args.cluster_queries_file, "serp_csv": args.serp_csv, "ai_csv": args.ai_csv, "collect_live_serp": args.collect_live_serp, "network_approved": args.network_approved, "paid_approved": args.paid_approved, "include_ai": args.include_ai, "depth": args.depth, "provider": args.provider, "load_async_ai_overview": False}
                has_queries=bool(args.cluster_queries.strip() or args.cluster_queries_file.strip())
                tasks = [{"key":"environment_setup","operation":"environment_setup","input":{"project_dir":str(project_dir)}}]
                topic_deps=["environment_setup"]
                if args.domain:
                    tasks.append({"key":"project_context","operation":"collect_context","input":{"project_dir":str(project_dir),"domain":args.domain,"brand":args.brand,"brand_variants":args.brand_variants,"topic":topic,"region":args.region,"language":args.language,"engines":args.engines,"goal":args.goal,"competitors":args.competitors,"pages":args.pages,"products":args.products,"documents":args.documents,"context_notes":args.context_notes,"cluster_queries":args.cluster_queries,"cluster_queries_file":args.cluster_queries_file,"allow_site_discovery":True,"network_approved":args.network_approved,"max_pages":30}})
                    topic_deps.append("project_context")
                if topic and not has_queries:
                    tasks.append({"key":"semantic_cluster","operation":"host_semantic_cluster","input":{"project_dir":str(project_dir),"topic":topic,"domain":args.domain,"products":args.products,"market":args.region,"language":args.language,"required_evidence_type":"analytical_query_expansions","expected_result_schema":{"cluster_queries":"non-empty array of strings","provenance":"analytical_expansion"}}})
                    topic_deps.append("semantic_cluster")
                tasks.extend([
                    {"key": "topic_workflow", "operation": "run_topic", "input": run_input, "depends_on": topic_deps},
                    {"key": "page_brief", "operation": "page_brief", "input": {"project_dir": str(project_dir), "topic": topic, "cluster_queries": args.cluster_queries, "cluster_queries_file": args.cluster_queries_file, "language": args.language}, "depends_on": ["topic_workflow"]},
                    {"key": "monitoring_plan", "operation": "monitoring_plan", "input": {"project_dir": str(project_dir), "topic": topic, "goal": args.goal}, "depends_on": ["topic_workflow"]},
                    {"key": "completion_audit", "operation": "completion_audit", "input": {"project_dir": str(project_dir), "topic": topic}, "depends_on": ["page_brief", "monitoring_plan"]},
                    {"key": "final_evidence_audit", "operation": "final_evidence_audit", "input": {"project_dir": str(project_dir), "topic": topic}, "depends_on": ["completion_audit"]},
                ])
                if args.domain:
                    tasks.extend([
                        {"key":"site_accessibility","operation":"audit_access","input":{"project_dir":str(project_dir),"domain":args.domain,"network_approved":args.network_approved}},
                        {"key":"target_accessibility","operation":"llm_access_audit","input":{"project_dir":str(project_dir),"url":args.pages.split(",")[0].strip() if args.pages.strip() else (args.domain if args.domain.startswith("http") else "https://"+args.domain),"network_approved":args.network_approved}},
                    ])
                    # Completion runs after accessibility operations as well as local workflow outputs.
                    for task in tasks:
                        if task.get("key")=="completion_audit": task["depends_on"] += ["site_accessibility","target_accessibility"]
                if args.analytics_file:
                    tasks.append({"key":"analytics_imports","operation":"analytics_imports","input":{"files":args.analytics_file,"project_id":project_id,"property_identity":args.analytics_property,"domain_mapping":args.analytics_domain_mapping,"project_dir":str(project_dir)}})
                    for task in tasks:
                        if task.get("key")=="completion_audit": task["depends_on"].append("analytics_imports")
                run_id = create_run(conn, topic or "GEO/AEO research", tasks, mode=args.mode)
                result = _resume_execution(conn, run_id)
            elif args.command == "resume-research": result = _resume_execution(conn, args.run_id)
            elif args.command == "execution-status":
                run = conn.execute("SELECT id,run_key,objective,mode,profile,status,created_at,updated_at FROM execution_runs WHERE id=?", (args.run_id,)).fetchone()
                if not run: result = {"status":"not_found","run_id":args.run_id}
                else:
                    tasks = [dict(t) for t in conn.execute("SELECT task_key,operation,state,attempts,max_attempts,error,updated_at FROM execution_tasks WHERE run_id=? ORDER BY id", (args.run_id,))]
                    result = {"status":run["status"],"run":dict(run),"tasks":tasks}
            elif args.command == "next-task":
                result = {"status":"success","tasks":[json.loads(r[0]) for r in conn.execute("SELECT host_request_json FROM execution_tasks WHERE run_id=? AND state='WAITING_HOST' ORDER BY id",(args.run_id,))]}
            elif args.command == "ingest-task-result":
                ingest_host_result(conn, args.task_id, json.loads(Path(args.result_file).read_text(encoding="utf-8")))
                row = conn.execute("SELECT run_id FROM execution_tasks WHERE task_key=?", (args.task_id,)).fetchone()
                result = _resume_execution(conn, row[0])

    elif args.command == "import-analytics":
        from .core import init_database
        from .analytics_import import import_analytics
        with closing(sqlite3.connect(init_database(project_dir))) as conn:
            payload = import_analytics(conn,args.file,args.project_id,args.property or None,args.domain_mapping or None)
        result = {"status":"success","items":payload.get("reports",[])}
    elif args.command == "analyze-analytics":
        from .core import init_database
        from .analytics_analysis import imported_rows, analyze_import
        with closing(sqlite3.connect(init_database(project_dir))) as conn:
            rows = imported_rows(conn,args.import_id)
        if not rows: result = {"status":"not_found","import_id":args.import_id}
        else:
            period_values=[args.baseline_start,args.baseline_end,args.comparison_start,args.comparison_end]
            if any(period_values) and not all(period_values): result={"status":"invalid_args","summary":"Provide all four period boundaries for a comparable-period analysis."}
            else:
                periods={"baseline_start":args.baseline_start,"baseline_end":args.baseline_end,"comparison_start":args.comparison_start,"comparison_end":args.comparison_end,"metric":args.metric} if all(period_values) else None
                result={"status":"success","import_id":args.import_id,"row_count":len(rows),**analyze_import(rows,periods)}
    elif args.command == "verify-portfolio":
        from .core import init_database
        from .portfolio_verification import persist_claim
        payload=json.loads(Path(args.input).read_text(encoding="utf-8"))
        claims=payload if isinstance(payload,list) else payload.get("claims",[])
        with closing(sqlite3.connect(init_database(project_dir))) as conn:
            items=[persist_claim(conn,args.project_id,claim) for claim in claims]
        result={"status":"success","items":items}
    elif args.command == "assess-reputation":
        from .core import init_database
        from .reputation import persist_assessment
        payload=json.loads(Path(args.input).read_text(encoding="utf-8"))
        with closing(sqlite3.connect(init_database(project_dir))) as conn:
            item=persist_assessment(conn,args.project_id,payload.get("components",payload),payload.get("market_id"))
        result={"status":"success","items":[item]}
    elif args.command == "export-knowledge":
        from .core import DB_REL, init_database
        from .knowledge_archive import export_knowledge
        result={"status":"success",**export_knowledge(project_dir/DB_REL if (project_dir/DB_REL).exists() else init_database(project_dir),args.output)}
    elif args.command in {"import-knowledge","restore-research"}:
        from .knowledge_archive import restore_archive
        result={"status":"success",**restore_archive(args.archive,args.destination,getattr(args,"overwrite",False))}
    elif args.command == "migrate-db":
        from .core import init_database
        result={"status":"success","database":str(init_database(project_dir)),"integrity":"ok"}
    elif args.command == "setup":
        result = setup_environment(project_dir, scan_neighbors=args.scan_neighbors, runtime=args.runtime, apply_runtime_adaptation_flag=args.apply_runtime_adaptation)
    elif args.command == "init-project":
        result = init_project_context(
            project_dir,
            domain=args.domain,
            brand=args.brand,
            brand_variants=args.brand_variants,
            topic=args.topic,
            region=args.region,
            language=args.language,
            engines=args.engines,
            goal=args.goal,
            competitors=args.competitors,
            pages=args.pages,
            products_services=args.products,
            documents=args.documents,
            allow_site_discovery=args.allow_site_discovery,
            context_notes=args.context_notes,
            cluster_queries=args.cluster_queries,
            cluster_queries_file=args.cluster_queries_file,
        )
    elif args.command == "collect-context":
        result = collect_project_context(
            project_dir,
            domain=args.domain,
            brand=args.brand,
            brand_variants=args.brand_variants,
            topic=args.topic,
            region=args.region,
            language=args.language,
            engines=args.engines,
            goal=args.goal,
            competitors=args.competitors,
            pages=args.pages,
            products_services=args.products,
            documents=args.documents,
            allow_site_discovery=args.allow_site_discovery,
            context_notes=args.context_notes,
            cluster_queries=args.cluster_queries,
            cluster_queries_file=args.cluster_queries_file,
            network_approved=args.network_approved,
            site_html_dir=args.site_html_dir,
            max_pages=args.max_pages,
            timeout=args.timeout,
        )
    elif args.command == "audit-access":
        result = audit_accessibility(project_dir, domain=args.domain, network_approved=args.network_approved, timeout=args.timeout)
    elif args.command == "llm-access-audit":
        result = llm_accessibility_audit(project_dir, url=args.url, network_approved=args.network_approved, render=args.render, timeout=args.timeout)
    elif args.command == "provider-audit":
        result = provider_audit(project_dir, provider=args.provider, env_path=args.env)
    elif args.command == "collect-serp":
        result = collect_serp(
            project_dir,
            topic=args.topic,
            provider=args.provider,
            engines=args.engines,
            region=args.region,
            language=args.language,
            seed_queries=args.seed_queries,
            cluster_queries=args.cluster_queries,
            cluster_queries_file=args.cluster_queries_file,
            depth=args.depth,
            max_queries=args.max_queries,
            include_ai=args.include_ai,
            network_approved=args.network_approved,
            paid_approved=args.paid_approved,
            dry_run=args.dry_run,
            timeout=args.timeout,
            env_path=args.env,
            load_async_ai_overview=args.load_async_ai_overview,
        )
    elif args.command == "qfo-analyze":
        result = qfo_query_analysis(
            project_dir,
            topic=args.topic,
            queries=args.queries,
            queries_file=args.queries_file,
            engines=args.engines,
            region=args.region,
            language=args.language,
            depth=args.depth,
            network_approved=args.network_approved,
            paid_approved=args.paid_approved,
            timeout=args.timeout,
            env_path=args.env,
            serp_csv=args.serp_csv,
            ai_csv=args.ai_csv,
            chatgpt_qfo_file=args.chatgpt_qfo_file,
            selected_themes=args.selected_themes,
        )
    elif args.command == "citation-visibility":
        result = citation_visibility_audit(
            project_dir,
            topic=args.topic,
            domain=args.domain,
            brand=args.brand,
            brand_variants=args.brand_variants,
            products=args.products,
            queries=args.queries,
            queries_file=args.queries_file,
            serp_csv=args.serp_csv,
            ai_csv=args.ai_csv,
            engines=args.engines,
            regions=args.regions,
            language=args.language,
            provider=args.provider,
            depth=args.depth,
            collect_live=args.collect_live,
            network_approved=args.network_approved,
            paid_approved=args.paid_approved,
            env_path=args.env,
            run_label=args.run_label,
            timeout=args.timeout,
        )
    elif args.command == "run-topic":
        result = run_topic_workflow(
            project_dir,
            topic=args.topic,
            domain=args.domain,
            brand=args.brand,
            brand_variants=args.brand_variants,
            region=args.region,
            language=args.language,
            engines=args.engines,
            goal=args.goal,
            seed_queries=args.seed_queries,
            cluster_queries=args.cluster_queries,
            cluster_queries_file=args.cluster_queries_file,
            serp_csv=args.serp_csv,
            ai_csv=args.ai_csv,
            collect_live_serp=args.collect_live_serp,
            network_approved=args.network_approved,
            paid_approved=args.paid_approved,
            include_ai=args.include_ai,
            depth=args.depth,
            provider=args.provider,
            load_async_ai_overview=args.load_async_ai_overview,
        )
    elif args.command == "generate-page-tz":
        result = generate_page_tz(
            project_dir,
            topic=args.topic,
            competitor_urls=args.competitor_urls,
            competitor_content_dir=args.competitor_content_dir,
            qfo_queries_file=args.qfo_queries_file,
            cluster_queries=args.cluster_queries,
            cluster_queries_file=args.cluster_queries_file,
            max_competitors=args.max_competitors,
            network_approved=args.network_approved,
            timeout=args.timeout,
            language=args.language,
        )
    elif args.command == "generate-tz":
        result = generate_tz_handoff(project_dir, topic=args.topic)
    elif args.command == "invoke-tz-generator":
        result = invoke_tz_generator(project_dir, topic=args.topic, generator_command=args.generator_command, invoke_approved=args.invoke_approved, timeout=args.timeout, generator_contract_ref=args.generator_contract_ref)
    elif args.command == "find-placements":
        result = find_placements(
            project_dir,
            topic=args.topic,
            cluster_name=args.cluster_name,
            queries=args.queries,
            queries_file=args.queries_file,
            product=args.product,
            target_action=args.target_action,
            geo=args.geo,
            language=args.language,
            serp_urls=args.serp_urls,
            ai_urls=args.ai_urls,
            qfo_queries=args.qfo_queries,
            qfo_queries_file=args.qfo_queries_file,
            allowed_platforms=args.allowed_platforms,
            max_ideas=args.max_ideas,
        )
    elif args.command == "enrich-urls":
        result = enrich_urls(project_dir, topic=args.topic, urls=args.urls, network_approved=args.network_approved, max_urls=args.max_urls, timeout=args.timeout)
    elif args.command == "completion-audit":
        result = completion_audit(project_dir, topic=args.topic)
    elif args.command == "final-evidence-audit":
        result = final_evidence_audit(project_dir, topic=args.topic)
    elif args.command == "final-evidence-readiness":
        result = final_evidence_readiness(project_dir, topic=args.topic, max_queries=args.max_queries, depth=args.depth, max_urls=args.max_urls, env_path=args.env)
    elif args.command == "independent-audit-pack":
        result = independent_audit_pack(project_dir, topic=args.topic)
    elif args.command == "record-descope":
        result = record_final_evidence_descope(project_dir, evidence_id=args.evidence_id, approved_by=args.approved_by, reason=args.reason, date=args.date, scope=args.scope)
    elif args.command == "monitor-plan":
        result = monitor_plan(project_dir, topic=args.topic, goal=args.goal)
    else:
        parser.error(f"unknown command: {args.command}")
        return 2

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("status") in {"success", "skipped", "partial_success"} else 1


def _resume_execution(conn: sqlite3.Connection, run_id: int) -> dict:
    from .core import audit_accessibility, collect_project_context, completion_audit, final_evidence_audit, monitor_plan
    from .tz_page_generator import generate_page_tz
    from .core import run_topic_workflow
    from .core import setup_environment

    def run_topic(data):
        args = dict(data); args.pop("project_dir",None)
        result=run_topic_workflow(Path(data["project_dir"]), **args)
        if result.get("status") in {"blocked","skipped","partial_success"}:
            return {"status":"partial_success","stage_status":result.get("status"),"result":result}
        return result
    def page_brief(data):
        args = dict(data); root=Path(args.pop("project_dir")); topic=args.pop("topic"); args.pop("cluster_provenance",None); args.setdefault("cluster_queries",""); args.setdefault("cluster_queries_file","")
        result=generate_page_tz(root,topic=topic,**args)
        if result.get("status") in {"blocked","skipped","partial_success"}:
            return {"status":"partial_success","stage_status":result.get("status"),"result":result}
        return result
    def context(data):
        args=dict(data);root=Path(args.pop("project_dir"))
        result=collect_project_context(root,**args)
        return {"status":"partial_success","stage_status":result.get("status"),"result":result}
    def setup(data):
        result=setup_environment(Path(data["project_dir"]))
        return result
    def site_audit(data):
        result=audit_accessibility(Path(data["project_dir"]),domain=data["domain"],network_approved=data["network_approved"])
        return {"status":"partial_success","stage_status":result.get("status"),"result":result}
    def page_audit(data):
        from .llm_accessibility import llm_accessibility_audit
        result=llm_accessibility_audit(Path(data["project_dir"]),url=data["url"],network_approved=data["network_approved"])
        return {"status":"partial_success","stage_status":result.get("status"),"result":result}
    def analytics_imports(data):
        from .analytics_import import import_analytics
        from .analytics_analysis import imported_rows, analyze_import
        reports=[]
        for path in data.get("files",[]):
            imported=import_analytics(conn,path,data.get("project_id"),data.get("property_identity") or None,data.get("domain_mapping") or None)
            for report in imported.get("reports",[]):
                if report.get("import_id") and report.get("status") in {"IMPORTED","DUPLICATE"}:
                    rows=imported_rows(conn,report["import_id"])
                    report["analysis"]=analyze_import(rows) if rows else None
            reports.extend(imported.get("reports",[]))
        partial=any(report.get("status")=="QUARANTINED_AMBIGUOUS_PROPERTY" for report in reports)
        return {"status":"partial_success" if partial else "success","stage_status":"partial" if partial else "success","reports":reports}
    def monitor(data): return monitor_plan(Path(data["project_dir"]),topic=data["topic"],goal=data["goal"])
    def complete(data):
        result=completion_audit(Path(data["project_dir"]),topic=data["topic"])
        if result.get("status") != "success":
            return {"status":"partial_success","stage_status":result.get("status"),"result":result}
        return result
    def final_audit(data):
        result=final_evidence_audit(Path(data["project_dir"]),topic=data["topic"])
        final_status=(result.get("items") or [{}])[0].get("status")
        if final_status=="external_pending": return {"status":"partial_success","stage_status":"external_pending","result":result}
        if final_status=="ready_with_descopes": return {"status":"partial_success","stage_status":"descoped","result":result}
        if result.get("status") != "success": return {"status":"partial_success","stage_status":result.get("status"),"result":result}
        return result
    result = run_ready(conn,run_id,{"run_topic":run_topic,"page_brief":page_brief,"monitoring_plan":monitor,"completion_audit":complete,"final_evidence_audit":final_audit,"collect_context":context,"environment_setup":setup,"audit_access":site_audit,"llm_access_audit":page_audit,"analytics_imports":analytics_imports})
    result["status"] = {"COMPLETED":"success","PARTIALLY_COMPLETED":"partial_success","BLOCKED_EXTERNAL":"skipped","FAILED":"failed","RUNNING":"partial_success"}.get(result["status"],"failed")
    return result


if __name__ == "__main__":
    raise SystemExit(main())
