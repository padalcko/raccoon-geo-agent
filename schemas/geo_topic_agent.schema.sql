-- SPDX-License-Identifier: Apache-2.0
-- Racoon Euro Geo Agent
-- Version: 1.0.1
-- Developer: Raccoon SEO Studio
-- Copyright 2026 Raccoon SEO Studio
-- https://raccoon-studio.com.ua/
--
-- SQLite schema
-- Additive, backward-compatible schema extension.
-- Existing tables and historical records must be preserved.
-- Geographic and language settings are project-specific.
-- Missing evidence must not be interpreted as a negative result.

-- =========================================================
-- 01. LEGACY PROJECTS
-- =========================================================

CREATE TABLE IF NOT EXISTS projects (
  id INTEGER PRIMARY KEY,
  domain TEXT,
  brand TEXT,
  language TEXT,
  target_goal TEXT,
  created_at TEXT
);

-- =========================================================
-- 02. LEGACY TOPICS
-- =========================================================

CREATE TABLE IF NOT EXISTS topics (
  id INTEGER PRIMARY KEY,
  project_id INTEGER,
  topic TEXT,
  slug TEXT,
  status TEXT,
  created_at TEXT
);

-- =========================================================
-- 03. LEGACY FANOUT QUERIES
-- =========================================================

CREATE TABLE IF NOT EXISTS fanout_queries (
  id INTEGER PRIMARY KEY,
  topic_id INTEGER,
  source_query TEXT,
  fanout_query TEXT,
  branch TEXT,
  priority TEXT,
  evidence_ref TEXT
);

-- =========================================================
-- 04. LEGACY SERP RESULTS
-- =========================================================

CREATE TABLE IF NOT EXISTS serp_results (
  id INTEGER PRIMARY KEY,
  topic_id INTEGER,
  query TEXT,
  engine TEXT,
  position INTEGER,
  url TEXT,
  title TEXT,
  snippet TEXT,
  cited_in_ai INTEGER DEFAULT 0,
  evidence_ref TEXT
);

-- =========================================================
-- 05. LEGACY AI ANSWERS
-- =========================================================

CREATE TABLE IF NOT EXISTS ai_answers (
  id INTEGER PRIMARY KEY,
  topic_id INTEGER,
  prompt TEXT,
  provider TEXT,
  model TEXT,
  answer_text TEXT,
  citation_url TEXT,
  citation_title TEXT,
  brand_mentioned INTEGER DEFAULT 0,
  project_url_cited INTEGER DEFAULT 0,
  evidence_ref TEXT
);

-- =========================================================
-- 06. LEGACY PLACEMENT OPPORTUNITIES
-- =========================================================

CREATE TABLE IF NOT EXISTS placement_opportunities (
  id INTEGER PRIMARY KEY,
  topic_id INTEGER,
  url TEXT,
  domain TEXT,
  opportunity_type TEXT,
  rationale TEXT,
  priority TEXT,
  evidence_ref TEXT
);

-- =========================================================
-- 07. PROJECT MARKETS
-- =========================================================

CREATE TABLE IF NOT EXISTS project_markets (
  id INTEGER PRIMARY KEY,
  project_id INTEGER NOT NULL,
  market_key TEXT NOT NULL,
  country_code TEXT,
  region TEXT,
  city TEXT,
  language_code TEXT,
  geographic_scope TEXT,
  search_engine TEXT NOT NULL DEFAULT 'google',
  provider TEXT,
  provider_location_id TEXT,
  configuration_source TEXT,
  verification_status TEXT NOT NULL DEFAULT 'not_verified',
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TEXT,
  FOREIGN KEY (project_id) REFERENCES projects(id),
  UNIQUE (project_id, market_key)
);

-- =========================================================
-- 08. RESEARCH RUNS
-- =========================================================

CREATE TABLE IF NOT EXISTS research_runs (
  id INTEGER PRIMARY KEY,
  run_key TEXT NOT NULL UNIQUE,
  project_id INTEGER NOT NULL,
  topic_id INTEGER,
  market_id INTEGER,
  agent_version TEXT NOT NULL DEFAULT '1.0.1',
  workflow TEXT NOT NULL,
  runtime_mode TEXT,
  status TEXT NOT NULL DEFAULT 'pending',
  search_engine TEXT,
  provider TEXT,
  language_code TEXT,
  requested_queries INTEGER,
  executed_queries INTEGER,
  requested_depth INTEGER,
  actual_result_count INTEGER,
  evidence_count INTEGER,
  started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  completed_at TEXT,
  limitations TEXT,
  artifact_ref TEXT,
  FOREIGN KEY (project_id) REFERENCES projects(id),
  FOREIGN KEY (topic_id) REFERENCES topics(id),
  FOREIGN KEY (market_id) REFERENCES project_markets(id),
  CHECK (requested_queries IS NULL OR requested_queries >= 0),
  CHECK (executed_queries IS NULL OR executed_queries >= 0),
  CHECK (requested_depth IS NULL OR requested_depth >= 0),
  CHECK (actual_result_count IS NULL OR actual_result_count >= 0),
  CHECK (evidence_count IS NULL OR evidence_count >= 0)
);

-- =========================================================
-- 09. RESEARCH EVIDENCE
-- =========================================================

CREATE TABLE IF NOT EXISTS research_evidence (
  id INTEGER PRIMARY KEY,
  evidence_key TEXT NOT NULL UNIQUE,
  project_id INTEGER NOT NULL,
  topic_id INTEGER,
  run_id INTEGER,
  market_id INTEGER,
  evidence_type TEXT NOT NULL,
  source_category TEXT NOT NULL,
  verification_status TEXT NOT NULL DEFAULT 'not_verified',
  collection_method TEXT,
  source_url TEXT,
  source_domain TEXT,
  source_title TEXT,
  source_excerpt TEXT,
  query_text TEXT,
  search_engine TEXT,
  provider TEXT,
  model TEXT,
  language_code TEXT,
  observed_at TEXT,
  imported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  raw_ref TEXT,
  content_hash TEXT,
  limitations TEXT,
  FOREIGN KEY (project_id) REFERENCES projects(id),
  FOREIGN KEY (topic_id) REFERENCES topics(id),
  FOREIGN KEY (run_id) REFERENCES research_runs(id),
  FOREIGN KEY (market_id) REFERENCES project_markets(id),
  CHECK (
    verification_status IN (
      'verified',
      'self_reported',
      'partially_verified',
      'analytical_conclusion',
      'not_found',
      'not_verified',
      'unavailable'
    )
  ),
  CHECK (
    source_category IN (
      'official_brand_source',
      'client_controlled_source',
      'independent_external_source',
      'verified_provider_data',
      'manual_observation',
      'previous_research',
      'analytical_assessment'
    )
  )
);

-- =========================================================
-- 10. SEARCH OBSERVATIONS
-- =========================================================

CREATE TABLE IF NOT EXISTS search_observations (
  id INTEGER PRIMARY KEY,
  observation_key TEXT NOT NULL UNIQUE,
  project_id INTEGER NOT NULL,
  topic_id INTEGER,
  run_id INTEGER,
  market_id INTEGER,
  evidence_id INTEGER,
  query_text TEXT NOT NULL,
  search_engine TEXT,
  provider TEXT,
  measurement_method TEXT NOT NULL,
  organic_position INTEGER,
  requested_depth INTEGER,
  result_url TEXT,
  result_domain TEXT,
  result_title TEXT,
  result_snippet TEXT,
  observed_at TEXT,
  verification_status TEXT NOT NULL DEFAULT 'not_verified',
  raw_ref TEXT,
  FOREIGN KEY (project_id) REFERENCES projects(id),
  FOREIGN KEY (topic_id) REFERENCES topics(id),
  FOREIGN KEY (run_id) REFERENCES research_runs(id),
  FOREIGN KEY (market_id) REFERENCES project_markets(id),
  FOREIGN KEY (evidence_id) REFERENCES research_evidence(id),
  CHECK (organic_position IS NULL OR organic_position > 0),
  CHECK (requested_depth IS NULL OR requested_depth >= 0),
  CHECK (
    verification_status IN (
      'verified',
      'self_reported',
      'partially_verified',
      'analytical_conclusion',
      'not_found',
      'not_verified',
      'unavailable'
    )
  ),
  CHECK (
    measurement_method IN (
      'controlled_serp',
      'native_web_research',
      'manual_serp_observation',
      'imported_serp',
      'previous_research'
    )
  ),
  CHECK (
    organic_position IS NULL OR
    measurement_method IN (
      'controlled_serp',
      'manual_serp_observation',
      'imported_serp'
    )
  )
);

-- =========================================================
-- 11. AI VISIBILITY OBSERVATIONS
-- =========================================================

CREATE TABLE IF NOT EXISTS ai_visibility_observations (
  id INTEGER PRIMARY KEY,
  observation_key TEXT NOT NULL UNIQUE,
  project_id INTEGER NOT NULL,
  topic_id INTEGER,
  run_id INTEGER,
  market_id INTEGER,
  evidence_id INTEGER,
  query_text TEXT NOT NULL,
  ai_platform TEXT NOT NULL,
  provider TEXT,
  model TEXT,
  collection_method TEXT,
  answer_present INTEGER,
  answer_text TEXT,
  brand_mentioned INTEGER,
  product_mentioned INTEGER,
  project_url_cited INTEGER,
  citation_url TEXT,
  citation_title TEXT,
  language_code TEXT,
  observed_at TEXT,
  verification_status TEXT NOT NULL DEFAULT 'not_verified',
  raw_ref TEXT,
  FOREIGN KEY (project_id) REFERENCES projects(id),
  FOREIGN KEY (topic_id) REFERENCES topics(id),
  FOREIGN KEY (run_id) REFERENCES research_runs(id),
  FOREIGN KEY (market_id) REFERENCES project_markets(id),
  FOREIGN KEY (evidence_id) REFERENCES research_evidence(id),
  CHECK (answer_present IS NULL OR answer_present IN (0, 1)),
  CHECK (brand_mentioned IS NULL OR brand_mentioned IN (0, 1)),
  CHECK (product_mentioned IS NULL OR product_mentioned IN (0, 1)),
  CHECK (project_url_cited IS NULL OR project_url_cited IN (0, 1)),
  CHECK (
    verification_status IN (
      'verified',
      'self_reported',
      'partially_verified',
      'analytical_conclusion',
      'not_found',
      'not_verified',
      'unavailable'
    )
  )
);

-- =========================================================
-- 12. BRAND REPUTATION ASSESSMENTS
-- =========================================================

CREATE TABLE IF NOT EXISTS reputation_assessments (
  id INTEGER PRIMARY KEY,
  assessment_key TEXT NOT NULL UNIQUE,
  project_id INTEGER NOT NULL,
  run_id INTEGER,
  market_id INTEGER,
  methodology_version TEXT NOT NULL DEFAULT '1.0.0',
  assessment_status TEXT NOT NULL DEFAULT 'pending',
  overall_score REAL,
  evidence_coverage REAL,
  assessed_weight REAL,
  total_weight REAL NOT NULL DEFAULT 100,
  assessed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  limitations TEXT,
  artifact_ref TEXT,
  FOREIGN KEY (project_id) REFERENCES projects(id),
  FOREIGN KEY (run_id) REFERENCES research_runs(id),
  FOREIGN KEY (market_id) REFERENCES project_markets(id),
  CHECK (overall_score IS NULL OR overall_score BETWEEN 0 AND 100),
  CHECK (evidence_coverage IS NULL OR evidence_coverage BETWEEN 0 AND 100),
  CHECK (total_weight > 0),
  CHECK (assessed_weight IS NULL OR assessed_weight BETWEEN 0 AND total_weight)
);

-- =========================================================
-- 13. REPUTATION COMPONENTS
-- =========================================================

CREATE TABLE IF NOT EXISTS reputation_components (
  id INTEGER PRIMARY KEY,
  assessment_id INTEGER NOT NULL,
  component_key TEXT NOT NULL,
  component_weight REAL NOT NULL,
  component_score REAL,
  evidence_count INTEGER,
  verification_status TEXT NOT NULL DEFAULT 'not_verified',
  rationale TEXT,
  limitations TEXT,
  FOREIGN KEY (assessment_id) REFERENCES reputation_assessments(id),
  UNIQUE (assessment_id, component_key),
  CHECK (
    component_key IN (
      'brand_identity',
      'search_presence',
      'independent_mentions',
      'reviews',
      'eeat',
      'portfolio',
      'geo_aeo_readiness'
    )
  ),
  CHECK (component_weight > 0 AND component_weight <= 100),
  CHECK (component_score IS NULL OR component_score BETWEEN 0 AND 100),
  CHECK (evidence_count IS NULL OR evidence_count >= 0),
  CHECK (
    verification_status IN (
      'verified',
      'self_reported',
      'partially_verified',
      'analytical_conclusion',
      'not_found',
      'not_verified',
      'unavailable'
    )
  )
);

-- =========================================================
-- 14. REPUTATION EVIDENCE LINKS
-- =========================================================

CREATE TABLE IF NOT EXISTS reputation_evidence_links (
  component_id INTEGER NOT NULL,
  evidence_id INTEGER NOT NULL,
  relevance_note TEXT,
  linked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (component_id, evidence_id),
  FOREIGN KEY (component_id) REFERENCES reputation_components(id),
  FOREIGN KEY (evidence_id) REFERENCES research_evidence(id)
);

-- =========================================================
-- INDEXES
-- =========================================================

CREATE INDEX IF NOT EXISTS idx_topics_project
ON topics(project_id);

CREATE INDEX IF NOT EXISTS idx_fanout_topic
ON fanout_queries(topic_id);

CREATE INDEX IF NOT EXISTS idx_serp_topic_query
ON serp_results(topic_id, query);

CREATE INDEX IF NOT EXISTS idx_serp_engine
ON serp_results(engine);

CREATE INDEX IF NOT EXISTS idx_ai_topic_provider
ON ai_answers(topic_id, provider);

CREATE INDEX IF NOT EXISTS idx_placements_topic
ON placement_opportunities(topic_id);

CREATE INDEX IF NOT EXISTS idx_markets_project
ON project_markets(project_id);

CREATE INDEX IF NOT EXISTS idx_runs_project_date
ON research_runs(project_id, started_at);

CREATE INDEX IF NOT EXISTS idx_runs_topic
ON research_runs(topic_id);

CREATE INDEX IF NOT EXISTS idx_evidence_project
ON research_evidence(project_id);

CREATE INDEX IF NOT EXISTS idx_evidence_run
ON research_evidence(run_id);

CREATE INDEX IF NOT EXISTS idx_evidence_source
ON research_evidence(source_domain, source_category);

CREATE INDEX IF NOT EXISTS idx_evidence_hash
ON research_evidence(content_hash);

CREATE INDEX IF NOT EXISTS idx_evidence_verification
ON research_evidence(verification_status);

CREATE INDEX IF NOT EXISTS idx_search_project_query
ON search_observations(project_id, query_text);

CREATE INDEX IF NOT EXISTS idx_search_market_engine
ON search_observations(market_id, search_engine);

CREATE INDEX IF NOT EXISTS idx_search_observed_at
ON search_observations(observed_at);

CREATE INDEX IF NOT EXISTS idx_ai_visibility_project_platform
ON ai_visibility_observations(project_id, ai_platform);

CREATE INDEX IF NOT EXISTS idx_ai_visibility_query
ON ai_visibility_observations(query_text);

CREATE INDEX IF NOT EXISTS idx_ai_visibility_observed_at
ON ai_visibility_observations(observed_at);

CREATE INDEX IF NOT EXISTS idx_reputation_project_date
ON reputation_assessments(project_id, assessed_at);

CREATE INDEX IF NOT EXISTS idx_reputation_components_assessment
ON reputation_components(assessment_id);

CREATE INDEX IF NOT EXISTS idx_reputation_links_evidence
ON reputation_evidence_links(evidence_id);

-- End of Racoon Euro Geo Agent SQLite schema v1.0.1.
