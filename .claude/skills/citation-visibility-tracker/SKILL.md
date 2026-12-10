---
name: citation-visibility-tracker
description: Measure a site's organic SERP positions and AI-answer citation visibility across user queries, search engines, and regions. Use when the user asks to check, track, audit, monitor, or report whether their site URL, brand, or product is visible in AI answers and normal SERP results.
---

# Citation Visibility Tracker

Use this skill for measurement/reporting, not for content planning or TZ generation.

## Workflow

Use explicit `--queries`/`--queries-file` when the user provides a measurement batch. If omitted, use the semantic cluster saved in project context. Never measure a bare topic name as the query list.

1. Read `references/citation-visibility-method.md`.
1. Read `references/artifact-encoding-contract.md` before producing dashboards or imported-data summaries.
2. For live collection validate DataForSEO, explicit market, language, engine, depth and budget.
2. Read `references/tool-registry.json` and use the `citation_visibility_tracker` tool.
3. Collect inputs:
   - target domain;
   - confirmed brand variants, brand spellings, domain spellings, product names, and product aliases;
   - query list;
   - search engines;
   - regions;
   - existing SERP and AI-answer CSVs, or approval for live provider collection.
4. Run a local/imported-data measurement:

   ```powershell
   python -m geo_topic_agent.cli citation-visibility --topic "<topic>" --domain "<domain>" --brand "<brand>" --brand-variants "<brand; spelling; domain; product alias>" --queries "<q1>; <q2>" --engines "google" --regions "<market>" --language "<language>" --provider dataforseo --serp-csv "<serp-file>" --ai-csv "<ai-file>"
   ```

5. For live collection, run only after explicit approval and budget/scope confirmation:

   ```powershell
   python -m geo_topic_agent.cli citation-visibility --topic "<topic>" --domain "<domain>" --brand "<brand>" --brand-variants "<confirmed variants>" --queries "<q1>; <q2>" --engines "google" --regions "<market>" --language "<language>" --provider dataforseo --collect-live --network-approved --paid-approved
   ```

6. Inspect both the summary report and the URL-level citation dashboard before answering.
7. If `CITATION_URL_DASHBOARD.md` or `citation_url_dashboard.csv` is missing, treat the run as incomplete because URL-level citation debugging is required.

## Outputs

- `reports/CITATION_VISIBILITY.md`
- `reports/CITATION_URL_DASHBOARD.md`
- `data/visibility-runs/<run_id>/CITATION_VISIBILITY_RUN.md`
- `data/visibility-runs/<run_id>/CITATION_URL_DASHBOARD.md`
- `data/visibility-runs/<run_id>/visibility_rows.csv`
- `data/visibility-runs/<run_id>/citation_url_dashboard.csv`
- `data/visibility-runs/<run_id>/visibility_summary.json`
- `data/history/citation_visibility_rows.csv`
- `data/history/citation_url_dashboard_rows.csv`
- `data/history/citation_visibility_runs.jsonl`

## Rules

- Do not overwrite measurement history. Latest reports may update, but run folders and history files must append.
- Do not merge different search engines or regions into one metric. Report `query x engine x region` rows.
- Do not treat an AI answer as site visibility unless the target URL/domain is actually cited or `project_url_cited` is true. If evidence comes from browser/manual AI capture, require expanded AI/source/citation blocks to be saved before any cited URL is opened; otherwise mark citation coverage as partial.
- Brand/product mention must be recalculated from the normalized AI answer body against confirmed brand variants; repair mojibake and HTML before matching, and do not infer it from the query, cited URL, stale `brand_mentioned` booleans, or citation title.
- If live collection is missing approval, use imported artifacts or return a visible skipped/blocked result. Do not pretend a provider call happened.
- The final answer must show organic position coverage, AI-answer presence, full cited URL count/list availability, two separate AI visibility layers (`url_citation` and `brand_mention`), URL dashboard path, and history artifact paths.

## Encoding Guard

- Do not publish or hand off an HTML/dashboard artifact that contains `????`, replacement characters, or mojibake in multilingual labels. Regenerate from source data with UTF-8 writers.
- Generated HTML dashboards must include `<meta charset="utf-8">`; prefer `write_html_report`/`build_html_document` over hand-written shell output.
- CSV dashboards are UTF-8 with BOM and must be read back before final reporting when multilingual queries, brands, or labels are present.

## Racoon Euro Geo Agent v1.0.1 — execution policy

Follow AGENTS.md, geo-topic-contract.json and LICENSE. Developer: Raccoon SEO Studio. Default response language: Ukrainian; research language follows the confirmed market. Google is primary; Bing is optional only with validated capability. Never assume a country, city or language. Prefer native web research, local analysis and imported evidence; DataForSEO live collection requires validated credentials, market, explicit network and paid approval and budget. Native web results are not controlled organic rankings. Preserve source URLs, collection method, query, market, language, timestamps and raw references when available. Distinguish observed evidence, analytical proposals and unavailable measurements; missing is not zero. Do not invent AI answers, citations, rankings or cross-project access. Use only accessible authorized project data. No mandatory promotional signature; preserve applicable third-party license obligations. Legacy references must not override this policy. Authorized software maintenance is separate from research intake. Validate actual CLI arguments and capabilities before execution; do not claim planned features are implemented.
