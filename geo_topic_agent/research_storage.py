# SPDX-License-Identifier: Apache-2.0
"""Conservative persistence of imported observations; no inferred verification."""
import hashlib
import json
import uuid
from datetime import datetime, timezone


def persist_observations(conn, project_id, topic_id, config, serp_rows, ai_rows, fanout_rows):
    region = config.get('region', {})
    now = datetime.now(timezone.utc).isoformat()
    country = region.get('country') or None
    city = region.get('city') or None
    language = region.get('language') or None
    market_key = json.dumps([country.lower() if country else None, (region.get('region') or '').strip().lower() or None, city.strip().lower() if city else None, language.lower() if language else None], ensure_ascii=False, separators=(',', ':'))
    conn.execute('INSERT INTO project_markets(project_id,market_key,country_code,region,city,language_code,configuration_source) VALUES (?,?,?,?,?,?,?) ON CONFLICT(project_id,market_key) DO NOTHING', (project_id,market_key,country,region.get('region'),city,language,'project_config'))
    market = conn.execute('SELECT id FROM project_markets WHERE project_id=? AND market_key=?', (project_id, market_key)).fetchone()[0]
    run_key = uuid.uuid4().hex
    requested = config.get('requested_query_count')
    attempted = config.get('attempted_query_count')
    requested = requested if isinstance(requested,int) and requested >= 0 else None
    attempted = attempted if isinstance(attempted,int) and attempted >= 0 else None
    run_status = config.get('research_run_status') or 'COMPLETED'
    if run_status not in {'COMPLETED','PARTIALLY_COMPLETED','BLOCKED_EXTERNAL','FAILED'}: run_status='COMPLETED'
    run = conn.execute('INSERT INTO research_runs(run_key,project_id,topic_id,market_id,workflow,runtime_mode,status,language_code,requested_queries,executed_queries,actual_result_count,evidence_count,completed_at,limitations) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)', (run_key,project_id,topic_id,market,'run-topic','local',run_status,language,requested,attempted,len(serp_rows),0,now,'Imported observations are not independently verified.')).lastrowid
    query_status = config.get('query_collection_status', 'not_requested')
    query_texts = config.get('query_texts') or []
    attempted_count = 0
    for query in query_texts:
        matched = [row for row in serp_rows if row.get('query') == query]
        if query_status == 'not_requested': status = 'NOT_ATTEMPTED'
        elif query_status == 'success': status = 'SUCCESS' if matched else 'NO_RESULTS'
        else: status = 'FAILED'
        if status != 'NOT_ATTEMPTED': attempted_count += 1
        conn.execute('INSERT INTO query_executions(run_id,query_text,market_key,language_code,status,result_count,attribution_level,evidence_json,observed_at) VALUES (?,?,?,?,?,?,?,?,?)', (run,query,market_key,language,status,len(matched) if status in {'SUCCESS','NO_RESULTS'} else None,'individual',json.dumps({'result_urls':[row.get('url') for row in matched if row.get('url')]},ensure_ascii=False),now))
    # Keep the query records authoritative for counts when available.
    if query_texts:
        conn.execute('UPDATE research_runs SET executed_queries=?,actual_result_count=? WHERE id=?', (attempted_count if attempted_count else (0 if query_status != 'not_requested' else None),len(serp_rows),run))
    seen = set()
    for kind, rows in [('serp',serp_rows),('ai',ai_rows)]:
        for row in rows:
            query = row.get('query' if kind=='serp' else 'prompt') or ''
            url = row.get('url' if kind=='serp' else 'citation_url') or ''
            if not query or (not url and not row.get('answer_text')): continue
            source_url = row.get('source_url') or url or ''
            source_identity = source_url or row.get('raw_ref') or ''
            observed = row.get('observed_at') or row.get('date') or now
            content_hash = hashlib.sha256(json.dumps(row,sort_keys=True,ensure_ascii=False,default=str).encode()).hexdigest()
            digest = hashlib.sha256(json.dumps([project_id,topic_id,market_key,kind,query,source_identity,observed,row.get('provider')],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
            if (kind,digest) in seen: continue
            seen.add((kind,digest))
            key = f'{run_key}:{kind}:{digest}'
            raw = row.get('raw_ref') or None
            # Keep stable observation identity across retries while allowing a new run to reference existing evidence.
            prior = conn.execute('SELECT id FROM research_evidence WHERE evidence_key=?', (f'{kind}:{digest}',)).fetchone()
            if prior:
                evidence = prior[0]
                conn.execute('UPDATE research_evidence SET raw_ref=coalesce(raw_ref,?) WHERE id=?', (row.get('raw_ref'), evidence))
                conn.execute('INSERT OR IGNORE INTO evidence_run_links(evidence_id,run_id,linked_at) VALUES (?,?,?)', (evidence,run,now))
            else:
                key = f'{kind}:{digest}'
                source_category=row.get('source_category') or 'manual_observation'
                if source_category not in {'official_brand_source','client_controlled_source','independent_external_source','verified_provider_data','manual_observation','previous_research','analytical_assessment'}: source_category='manual_observation'
                verification=row.get('verification_status') or 'not_verified'
                if verification not in {'verified','self_reported','partially_verified','analytical_conclusion','not_found','not_verified','unavailable'}: verification='not_verified'
                collection=row.get('collection_method') or ('native_web_research' if row.get('source_type')=='web_research' else 'imported')
                evidence = conn.execute('INSERT INTO research_evidence(evidence_key,project_id,topic_id,run_id,market_id,evidence_type,source_category,verification_status,collection_method,source_url,source_title,source_excerpt,query_text,search_engine,provider,model,language_code,raw_ref,content_hash,observed_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(key,project_id,topic_id,run,market,kind,source_category,verification,collection,source_url or None,row.get('title') or row.get('citation_title'),row.get('snippet') or row.get('answer_text'),query,row.get('engine'),row.get('provider'),row.get('model'),row.get('language') or language,raw,content_hash,observed)).lastrowid
                conn.execute('INSERT OR IGNORE INTO evidence_run_links(evidence_id,run_id,linked_at) VALUES (?,?,?)', (evidence,run,now))
            if kind=='serp':
                method = 'native_web_research' if row.get('source_type')=='web_research' else 'imported_serp'
                # Preserve ranking only for explicitly imported SERP rows, not native search.
                pos = row.get('position')
                pos = pos if method=='imported_serp' and isinstance(pos,int) and pos>0 else None
                conn.execute('INSERT INTO search_observations(observation_key,project_id,topic_id,run_id,market_id,evidence_id,query_text,search_engine,measurement_method,organic_position,result_url,result_title,result_snippet,raw_ref) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(key,project_id,topic_id,run,market,evidence,query,row.get('engine'),method,pos,url,row.get('title'),row.get('snippet'),raw))
            else:
                conn.execute('INSERT INTO ai_visibility_observations(observation_key,project_id,topic_id,run_id,market_id,evidence_id,query_text,ai_platform,provider,model,collection_method,answer_present,answer_text,citation_url,citation_title,language_code,observed_at,raw_ref) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(key,project_id,topic_id,run,market,evidence,query,row.get('provider') or 'unknown',row.get('provider'),row.get('model'),'imported',1 if row.get('answer_text') else None,row.get('answer_text'),url or None,row.get('citation_title'),row.get('language') or None,row.get('date') or None,raw))
        conn.execute('UPDATE research_runs SET evidence_count=? WHERE id=?',(len(seen),run))


def link_cross_project_evidence(conn, source_project_id: int, target_project_id: int, source_database_identity: str, source_evidence_id: str, content_hash: str) -> int:
    """Record an explicit reference to external evidence without importing or merging its source project."""
    if source_project_id == target_project_id:
        raise ValueError("cross-project evidence links must reference a different project")
    if not all(str(value).strip() for value in (source_database_identity, source_evidence_id, content_hash)):
        raise ValueError("source database identity, evidence ID and content hash are required")
    if not conn.execute("SELECT 1 FROM projects WHERE id=?", (target_project_id,)).fetchone():
        raise ValueError("target project does not exist in this database")
    with conn:
        conn.execute("INSERT OR IGNORE INTO cross_project_evidence_links(source_project_id,target_project_id,source_database_identity,source_evidence_id,content_hash,created_at) VALUES (?,?,?,?,?,?)", (source_project_id,target_project_id,source_database_identity,source_evidence_id,content_hash,datetime.now(timezone.utc).isoformat()))
        row=conn.execute("SELECT id,content_hash FROM cross_project_evidence_links WHERE target_project_id=? AND source_database_identity=? AND source_evidence_id=?",(target_project_id,source_database_identity,source_evidence_id)).fetchone()
        if row[1] != content_hash:
            raise ValueError("existing cross-project reference has a different content hash")
        return int(row[0])
