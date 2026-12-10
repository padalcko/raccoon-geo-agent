# SPDX-License-Identifier: Apache-2.0
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from geo_topic_agent.analytics_import import import_analytics
from geo_topic_agent.analytics_analysis import growth, weighted_metrics, analyze_import, query_url_cannibalization
from geo_topic_agent.core import init_database, safe_int, collect_serp
from geo_topic_agent.execution_state import create_run, ingest_host_result, run_ready
from geo_topic_agent.portfolio_verification import verify_claim
from geo_topic_agent.reputation import score_components
from geo_topic_agent.knowledge_archive import export_knowledge, restore_archive
from geo_topic_agent.research_storage import persist_observations, link_cross_project_evidence
from geo_topic_agent.tz_page_generator import classify_competitor_domain


class ReleaseRegressionTests(unittest.TestCase):
    def test_safe_int_preserves_missing_and_observed_zero(self):
        self.assertIsNone(safe_int(None))
        self.assertIsNone(safe_int(""))
        self.assertIsNone(safe_int("not-a-number"))
        self.assertEqual(safe_int("0"), 0)

    def test_apache_license_identity_and_notice_metadata_are_consistent(self):
        root=Path(__file__).parents[1]
        license_text=(root/"LICENSE").read_text(encoding="utf-8")
        notice=(root/"NOTICE.md").read_text(encoding="utf-8")
        self.assertIn("Apache License",license_text)
        self.assertIn("Version 2.0, January 2004",license_text)
        self.assertIn("Created in Ukraine. Open to the world.",notice)
        self.assertTrue((root/"README.md").is_file())
        self.assertFalse((root/"LICENSE.md").exists())
        for name in ("MANIFEST.json","agent-ir.json","geo-topic-contract.json"):
            data=json.loads((root/name).read_text(encoding="utf-8"))
            self.assertEqual(data["usage_license"]["spdx_identifier"],"Apache-2.0")
            self.assertEqual(data["usage_license"]["license_file"],"LICENSE")
        self.assertIn("ru",json.loads((root/"MANIFEST.json").read_text(encoding="utf-8"))["supported_languages"])

    def test_migration_preserves_existing_legacy_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "geo_agent/data/geo_topic_agent.sqlite"
            db.parent.mkdir(parents=True)
            with closing(sqlite3.connect(db)) as conn, conn:
                conn.execute("CREATE TABLE projects(id INTEGER PRIMARY KEY,domain TEXT,brand TEXT,language TEXT,target_goal TEXT,created_at TEXT)")
                conn.execute("INSERT INTO projects VALUES(7,'example.test','Example','uk','both','then')")
            init_database(Path(tmp))
            with closing(sqlite3.connect(db)) as conn:
                self.assertEqual(conn.execute("SELECT id,brand FROM projects").fetchone(), (7,"Example"))
                self.assertEqual(conn.execute("SELECT max(version) FROM schema_migrations").fetchone()[0],2)
            self.assertEqual(len(list((Path(tmp)/"geo_agent/data/backups").glob("*.sqlite"))),1)

    def test_repeated_project_market_observations_are_safe(self):
        conn = sqlite3.connect(":memory:")
        schema = Path(__file__).parents[1] / "schemas/geo_topic_agent.schema.sql"
        conn.executescript(schema.read_text())
        from geo_topic_agent.execution_state import migrate_execution_schema
        migrate_execution_schema(conn)
        project = conn.execute("INSERT INTO projects(domain,brand,created_at) VALUES('example.test','Example','now')").lastrowid
        topic = conn.execute("INSERT INTO topics(project_id,topic,slug,status,created_at) VALUES(?,?,?,?,?)",(project,"Topic","topic","ready","now")).lastrowid
        args = (conn,project,topic,{"region":{"country":"PL","city":"Wroclaw","language":"pl"},"requested_query_count":2},[],[],[])
        persist_observations(*args); persist_observations(*args)
        self.assertEqual(conn.execute("SELECT count(*) FROM project_markets").fetchone()[0],1)
        self.assertEqual(conn.execute("SELECT count(*) FROM research_evidence").fetchone()[0],0)
        self.assertEqual(conn.execute("SELECT id FROM projects").fetchone()[0],project)
        conn.close()

    def test_query_attempts_record_no_results_and_preserve_evidence_run_links(self):
        conn = sqlite3.connect(":memory:")
        schema = Path(__file__).parents[1] / "schemas/geo_topic_agent.schema.sql"
        conn.executescript(schema.read_text())
        from geo_topic_agent.execution_state import migrate_execution_schema
        migrate_execution_schema(conn)
        project = conn.execute("INSERT INTO projects(domain,brand,created_at) VALUES('example.test','Example','now')").lastrowid
        topic = conn.execute("INSERT INTO topics(project_id,topic,slug,status,created_at) VALUES(?,?,?,?,?)",(project,"Topic","topic","ready","now")).lastrowid
        cfg={"region":{"country":"PL","language":"pl"},"requested_query_count":2,"attempted_query_count":2,"query_texts":["one","two"],"query_collection_status":"success"}
        result={"query":"one","url":"https://source.test/","title":"Evidence","observed_at":"2026-01-01","verification_status":"verified","source_category":"verified_provider_data","source_type":"web_research","position":1,"engine":"google"}
        persist_observations(conn,project,topic,cfg,[result],[],[])
        persist_observations(conn,project,topic,cfg,[result],[],[])
        rows=conn.execute("SELECT query_text,status,result_count FROM query_executions ORDER BY id").fetchall()
        self.assertEqual([tuple(r) for r in rows],[('one','SUCCESS',1),('two','NO_RESULTS',0),('one','SUCCESS',1),('two','NO_RESULTS',0)])
        self.assertEqual(conn.execute("SELECT count(*) FROM research_evidence").fetchone()[0],1)
        self.assertIsNone(conn.execute("SELECT organic_position FROM search_observations").fetchone()[0])
        self.assertEqual(conn.execute("SELECT count(*) FROM evidence_run_links").fetchone()[0],2)
        self.assertEqual(conn.execute("SELECT count(DISTINCT run_id) FROM evidence_run_links").fetchone()[0],2)
        conn.close()

    def test_cross_project_reference_keeps_database_identity_and_target_isolation(self):
        conn=sqlite3.connect(":memory:")
        schema=Path(__file__).parents[1]/"schemas/geo_topic_agent.schema.sql"
        conn.executescript(schema.read_text())
        from geo_topic_agent.execution_state import migrate_execution_schema
        migrate_execution_schema(conn)
        target=conn.execute("INSERT INTO projects(domain,brand,created_at) VALUES('target.test','Target','now')").lastrowid
        link_id=link_cross_project_evidence(conn,41,target,"source-db-sha256","source-evidence-7","content-hash-abc")
        row=conn.execute("SELECT source_project_id,target_project_id,source_database_identity,source_evidence_id,content_hash FROM cross_project_evidence_links WHERE id=?",(link_id,)).fetchone()
        self.assertEqual(tuple(row),(41,target,"source-db-sha256","source-evidence-7","content-hash-abc"))
        with self.assertRaises(ValueError): link_cross_project_evidence(conn,target,target,"db","id","hash")
        conn.close()

    def test_execution_continues_independent_task_while_host_waits(self):
        conn=sqlite3.connect(":memory:")
        run=create_run(conn,"topic",[{"key":"host","operation":"native_web","input":{"query":"q","required_evidence_type":"source"}},{"key":"local","operation":"local","input":{}}])
        result=run_ready(conn,run,{"local":lambda _: {"value":1}})
        self.assertEqual(result["task_states"].get("COMPLETED"),1)
        self.assertEqual(result["task_states"].get("WAITING_HOST"),1)
        self.assertEqual(result["status"],"PARTIALLY_COMPLETED")
        key=conn.execute("SELECT task_key FROM execution_tasks WHERE operation='native_web'").fetchone()[0]
        ingest_host_result(conn,key,{"status":"completed","evidence":{"url":"https://example.test"}})
        self.assertEqual(conn.execute("SELECT state FROM execution_tasks WHERE task_key=?",(key,)).fetchone()[0],"COMPLETED")
        conn.close()

    def test_execution_dependency_order_and_resume(self):
        conn=sqlite3.connect(":memory:")
        run=create_run(conn,"topic",[{"key":"a","operation":"a"},{"key":"b","operation":"b","depends_on":["a"]}])
        order=[]
        result=run_ready(conn,run,{"a":lambda _: (order.append("a") or {}),"b":lambda _: (order.append("b") or {})})
        self.assertEqual(order,["a","b"])
        self.assertEqual(result["status"],"COMPLETED")
        again=run_ready(conn,run,{"a":lambda _: self.fail("completed task executed twice"),"b":lambda _: self.fail("completed task executed twice")})
        self.assertEqual(again["status"],"COMPLETED")
        conn.close()

    def test_interrupted_running_task_recovers_once(self):
        conn=sqlite3.connect(":memory:")
        run=create_run(conn,"topic",[{"key":"a","operation":"local"}])
        conn.execute("UPDATE execution_tasks SET state='RUNNING',attempts=1 WHERE run_id=?",(run,));conn.commit()
        calls=[]
        result=run_ready(conn,run,{"local":lambda _: (calls.append(1) or {"ok":True})})
        self.assertEqual(len(calls),1);self.assertEqual(result["status"],"COMPLETED")
        self.assertEqual(conn.execute("SELECT attempts FROM execution_tasks WHERE run_id=?",(run,)).fetchone()[0],2)
        conn.close()

    def test_semantic_expansion_host_result_populates_downstream_tasks(self):
        conn=sqlite3.connect(":memory:")
        run=create_run(conn,"topic",[
            {"key":"cluster","operation":"host_semantic_cluster","input":{"required_evidence_type":"analytical_query_expansions"}},
            {"key":"research","operation":"run_topic","input":{"topic":"topic"},"depends_on":["cluster"]},
        ])
        run_ready(conn,run,{})
        key=conn.execute("SELECT task_key FROM execution_tasks WHERE operation='host_semantic_cluster'").fetchone()[0]
        with self.assertRaises(ValueError): ingest_host_result(conn,key,{"status":"completed","evidence":{"cluster_queries":["x"]}})
        ingest_host_result(conn,key,{"status":"completed","evidence":{"cluster_queries":["topic service price"],"provenance":"analytical_expansion"}})
        payload=json.loads(conn.execute("SELECT input_json FROM execution_tasks WHERE operation='run_topic'").fetchone()[0])
        self.assertIn("topic service price",payload["cluster_queries"])
        conn.close()

    def test_run_research_creates_host_task_without_network_or_intermediate_user_gate(self):
        from contextlib import redirect_stdout
        import io
        from geo_topic_agent.cli import main
        with tempfile.TemporaryDirectory() as tmp:
            output=io.StringIO()
            with redirect_stdout(output):
                code=main(["run-research","--project-dir",tmp,"--topic","Sample topic"])
            # No domain means no HTTP tasks; the host-dependent query draft remains checkpointed.
        self.assertEqual(code,0)
        payload=json.loads(output.getvalue())
        self.assertEqual(payload["status"],"partial_success")
        self.assertEqual(payload["next_tasks"][0]["required_evidence_type"],"analytical_query_expansions")

    def test_free_research_runs_all_available_tasks_without_paid_proof(self):
        from contextlib import redirect_stdout
        import io
        from geo_topic_agent.cli import main
        with tempfile.TemporaryDirectory() as tmp:
            output=io.StringIO()
            with redirect_stdout(output): code=main(["run-research","--project-dir",tmp,"--topic","Sample topic","--cluster-queries","sample service price"])
            payload=json.loads(output.getvalue())
            with closing(sqlite3.connect(Path(tmp)/"geo_agent/data/geo_topic_agent.sqlite")) as conn:
                states=[r[0] for r in conn.execute("SELECT state FROM execution_tasks ORDER BY id")]
                events=[r[0] for r in conn.execute("SELECT t.operation FROM execution_events e JOIN execution_tasks t ON t.id=e.task_id ORDER BY e.id")]
            adaptation_report = Path(tmp)/"geo_agent/reports/ADAPTATION_REPORT.md"
            self.assertTrue(adaptation_report.is_file())
        self.assertEqual(code,0)
        self.assertTrue(states)
        self.assertTrue(all(state in {"COMPLETED","BLOCKED_EXTERNAL","FAILED","NOT_APPLICABLE"} for state in states))
        self.assertIn("environment_setup",events)
        self.assertEqual(events[-1],"final_evidence_audit")
        self.assertNotEqual(payload["status"],"failed")

    def test_final_audit_waits_for_local_analytics_import(self):
        from contextlib import redirect_stdout
        import io
        from geo_topic_agent.cli import main
        with tempfile.TemporaryDirectory() as tmp:
            data=Path(tmp)/"gsc.csv"
            data.write_text("Query,Clicks,Impressions\nlaser service,4,40\n",encoding="utf-8")
            out=io.StringIO()
            with redirect_stdout(out): code=main(["run-research","--project-dir",tmp,"--topic","Laser services","--brand","Example","--cluster-queries","laser service","--analytics-file",str(data)])
            payload=json.loads(out.getvalue())
            with closing(sqlite3.connect(Path(tmp)/"geo_agent/data/geo_topic_agent.sqlite")) as conn:
                order=[r[0] for r in conn.execute("SELECT t.operation FROM execution_events e JOIN execution_tasks t ON t.id=e.task_id WHERE e.event_type='STATE_CHANGED' AND json_extract(e.payload_json,'$.state')='RUNNING' ORDER BY e.id")]
        self.assertEqual(code,0)
        self.assertLess(order.index("analytics_imports"),order.index("final_evidence_audit"))
        self.assertNotEqual(payload["status"],"failed")

    def test_paid_provider_is_blocked_without_explicit_paid_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            result=collect_serp(Path(tmp),topic="topic",region="PL",language="pl",cluster_queries="confirmed query",network_approved=True,paid_approved=False)
        self.assertEqual(result["status"],"blocked")

    def test_competitor_domain_status_uses_current_fetch_evidence(self):
        self.assertEqual(classify_competitor_domain("https://x.test","https://x.test",200,"<title>Domain is for sale</title>","laser repair"),"FOR_SALE")
        self.assertEqual(classify_competitor_domain("https://x.test","https://x.test",200,"Parking page. Domain parked","laser repair"),"PARKED")
        self.assertEqual(classify_competitor_domain("https://x.test","https://new.test",200,"Laser repair service","laser repair"),"REDIRECTED")
        self.assertEqual(classify_competitor_domain("https://x.test","https://x.test",200,"Laser repair service","laser repair"),"ACTIVE_RELEVANT")
        self.assertEqual(classify_competitor_domain("https://x.test","https://x.test",200,"Home decor shop","laser repair"),"ACTIVE_UNRELATED")
        self.assertEqual(classify_competitor_domain("https://x.test","https://x.test",404,"","laser repair"),"UNAVAILABLE")

    def test_archive_checksum_tampering_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=init_database(Path(tmp)/"project");archive=Path(tmp)/"research.zip"
            export_knowledge(db,archive)
            import zipfile
            altered=Path(tmp)/"altered.zip"
            with zipfile.ZipFile(archive) as source,zipfile.ZipFile(altered,"w") as target:
                target.writestr("manifest.json",source.read("manifest.json"))
                target.writestr("research.sqlite",source.read("research.sqlite")+b"tampered")
            with self.assertRaisesRegex(ValueError,"checksum"):
                restore_archive(altered,Path(tmp)/"restore.sqlite")

    def test_localized_gsc_csv_import_is_idempotent_and_nullable(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"gsc.csv"
            path.write_text("Põhilised vaated;Klikki;Näitamine;Klikkimäär;Keskmine positsioon\n".replace("Põhilised vaated","Zapytanie").replace("Klikki","Kliknięcia").replace("Näitamine","Wyświetlenia").replace("Klikkimäär","CTR").replace("Keskmine positsioon","Średnia pozycja")+"produkt;0;0;;\n",encoding="utf-8")
            conn=sqlite3.connect(":memory:")
            first=import_analytics(conn,path,project_id=4)
            second=import_analytics(conn,path,project_id=4)
            self.assertEqual(first["reports"][0]["status"],"IMPORTED")
            self.assertEqual(second["reports"][0]["status"],"DUPLICATE")
            row=tuple(conn.execute("SELECT clicks,impressions,ctr,position FROM analytics_observations").fetchone())
            self.assertEqual(row,(0.0,0.0,None,None))
            conn.close()

    def test_ga4_without_property_is_quarantined(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"ga4.csv"; path.write_text("Date,Sessions,Total users\n2026-01-01,3,2\n")
            conn=sqlite3.connect(":memory:")
            result=import_analytics(conn,path)
            self.assertEqual(result["reports"][0]["status"],"QUARANTINED_AMBIGUOUS_PROPERTY")
            conn.close()

    def test_localized_ga4_report_imports_with_explicit_property(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"ga4-pl.csv"
            path.write_text("Data;Sesje;Użytkownicy;Aktywni użytkownicy;Liczba zdarzeń;Kluczowe zdarzenia\n2026-01-03;12;10;8;31;2\n",encoding="utf-8-sig")
            conn=sqlite3.connect(":memory:")
            imported=import_analytics(conn,path,project_id=4,property_identity="properties/123")
            self.assertEqual(imported["reports"][0]["report_type"],"GA4")
            self.assertEqual(imported["reports"][0]["status"],"IMPORTED")
            row=conn.execute("SELECT sessions,total_users,active_users,event_count,key_events FROM analytics_observations").fetchone()
            self.assertEqual(tuple(row),(12.0,10.0,8.0,31.0,2.0))
            conn.close()

    def test_google_generative_ai_aggregate_report_is_identified(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"search-appearance.csv"
            path.write_text("Date,Search appearance,Clicks,Impressions,CTR,Average position\n2026-01-01,AI Overview,4,50,0.08,3.2\n",encoding="utf-8")
            conn=sqlite3.connect(":memory:")
            report=import_analytics(conn,path,project_id=1)["reports"][0]
            self.assertEqual(report["report_type"],"GSC_GENERATIVE_AI")
            self.assertEqual(tuple(conn.execute("SELECT clicks,impressions FROM analytics_observations").fetchone()),(4.0,50.0))
            conn.close()

    def test_structured_gsc_json_maps_explicit_query_dimensions_and_date_range(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"gsc.json"
            path.write_text(json.dumps({"propertyUrl":"https://example.test/","dateRange":{"startDate":"20260101","endDate":"20260131"},"dimensions":["query"],"rows":[{"keys":["laser service"],"clicks":3,"impressions":30,"ctr":0.1,"position":4.0}]}),encoding="utf-8")
            conn=sqlite3.connect(":memory:")
            report=import_analytics(conn,path,project_id=4)["reports"][0]
            self.assertEqual(report["report_type"],"GSC_PERFORMANCE")
            self.assertEqual(tuple(conn.execute("SELECT date,dimension_json,clicks,impressions FROM analytics_observations").fetchone()),(None,'{"query": "laser service"}',3.0,30.0))
            imported=conn.execute("SELECT date_start,date_end FROM analytics_imports").fetchone()
            self.assertEqual(tuple(imported),("2026-01-01","2026-01-31"))
            conn.close()

    def test_unsafe_zip_path_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"bad.zip"
            import zipfile
            with zipfile.ZipFile(path,"w") as z: z.writestr("../escape.csv","Query,Clicks,Impressions\na,1,2")
            conn=sqlite3.connect(":memory:")
            with self.assertRaises(ValueError): import_analytics(conn,path,property_identity="sc-domain:example.test")
            conn.close()

    def test_archive_roundtrip_checks_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"project"; db=init_database(root)
            with closing(sqlite3.connect(db)) as conn, conn: conn.execute("INSERT INTO projects(domain,brand,created_at) VALUES('sample.test','Sample','now')")
            archive=Path(tmp)/"research.zip"; export_knowledge(db,archive)
            destination=Path(tmp)/"restored.sqlite"
            result=restore_archive(archive,destination)
            self.assertEqual(result["integrity"],"ok")
            with closing(sqlite3.connect(destination)) as conn: self.assertEqual(conn.execute("SELECT brand FROM projects").fetchone()[0],"Sample")
            with self.assertRaises(FileExistsError): restore_archive(archive,destination)

    def test_growth_zero_baseline_never_invents_percentage(self):
        self.assertEqual(growth(0,5),{"status":"ZERO_BASELINE","absolute_change":5,"relative_change_pct":None})
        self.assertEqual(growth(None,5)["status"],"INSUFFICIENT_DATA")

    def test_weighted_analytics_metrics_and_incompatible_scopes(self):
        compatible=weighted_metrics([
            {"clicks":1,"impressions":10,"position":2,"total_users":5,"dimensions":{"query":"a"}},
            {"clicks":9,"impressions":90,"position":4,"total_users":7,"dimensions":{"query":"b"}},
        ])
        self.assertAlmostEqual(compatible["weighted_ctr"],0.1)
        self.assertAlmostEqual(compatible["weighted_position"],3.8)
        self.assertIsNone(compatible["total_users"])
        incompatible=weighted_metrics([
            {"clicks":1,"impressions":10,"dimensions":{"query":"a"}},
            {"clicks":5,"impressions":50,"dimensions":{"page":"/a"}},
        ])
        self.assertEqual(incompatible["aggregation_status"],"INCOMPATIBLE_SCOPES_SEPARATED")
        self.assertIsNone(incompatible["clicks"])
        self.assertEqual(incompatible["scope_count"],2)

    def test_analytics_periods_segments_trends_and_query_url_limits(self):
        rows=[
            {"date":"2026-01-01","clicks":10,"impressions":100,"dimensions":{"country":"PL","device":"mobile","query":"laser repair","page":"/laser/"}},
            {"date":"2026-01-02","clicks":15,"impressions":120,"dimensions":{"country":"PL","device":"mobile","query":"laser repair","page":"/repair/"}},
            {"date":"2026-01-08","clicks":20,"impressions":200,"dimensions":{"country":"PL","device":"desktop","query":"laser service","page":"/service/"}},
        ]
        result=analyze_import(rows,{"baseline_start":"2026-01-01","baseline_end":"2026-01-02","comparison_start":"2026-01-08","comparison_end":"2026-01-08","metric":"clicks"})
        self.assertEqual(result["period_comparison"]["change"]["absolute_change"],-5)
        self.assertEqual(len(result["historical_trend"]["points"]),3)
        self.assertEqual(len(result["device_segments"]["segments"]),2)
        self.assertEqual(result["query_url_review"]["status"],"REVIEW_REQUIRED")
        self.assertNotIn("CANNIBALIZED",{candidate["status"] for candidate in result["query_url_review"]["candidates"]})
        self.assertEqual(query_url_cannibalization([{"dimensions":{"query":"q"}},{"dimensions":{"page":"/p"}}])["status"],"INSUFFICIENT_DATA")

    def test_portfolio_claim_without_periods_is_insufficient(self):
        result=verify_claim({"original_claim":"traffic grew 40%","claimed_percentage":40,"baseline_value":100,"comparison_value":140,"source_evidence_ids":[1]})
        self.assertEqual(result["verification_status"],"INSUFFICIENT_DATA")

    def test_portfolio_verification_distinguishes_unmeasured_partial_and_verified(self):
        base={"original_claim":"clicks grew 40%","claimed_percentage":40,"baseline_period":"2025-01","comparison_period":"2025-02","baseline_value":100,"comparison_value":140,"source_evidence_ids":[7]}
        self.assertEqual(verify_claim({**base,"evidence_verification_status":"not_measured"})["verification_status"],"PARTIALLY_VERIFIED")
        self.assertEqual(verify_claim({**base,"evidence_verification_status":"verified"})["verification_status"],"VERIFIED")
        self.assertEqual(verify_claim({**base,"not_applicable":True})["verification_status"],"NOT_APPLICABLE")
        self.assertEqual(verify_claim({**base,"source_evidence_ids":[]})["verification_status"],"NOT_MEASURED")

    def test_reputation_missing_components_remain_null_and_partial_is_normalized(self):
        result=score_components({"brand_identity":{"score":80,"evidence_ids":[1]},"reviews":{"score":60,"evidence_ids":[2]}})
        self.assertIsNone(result["overall_score"])
        self.assertEqual(result["assessed_weight"],25)
        self.assertAlmostEqual(result["normalized_partial_score"],68)

    def test_http_fetch_failure_cannot_be_reported_as_success(self):
        from unittest.mock import patch
        from geo_topic_agent.llm_accessibility import llm_accessibility_audit
        def failed_fetch(url, user_agent, timeout, max_bytes=1000000):
            return {"url":url,"status":"error","summary":"mocked DNS failure","http_status":None,"body_text":"","headers":{}}
        with tempfile.TemporaryDirectory() as tmp, patch("geo_topic_agent.llm_accessibility.fetch_http_capture",side_effect=failed_fetch):
            result=llm_accessibility_audit(Path(tmp),url="https://example.test/",network_approved=True)
        self.assertEqual(result["status"],"failed")


if __name__ == "__main__": unittest.main()
