---
name: qfo-query-analysis
description: Analyze a user-provided QFO/query fan-out batch with imported SERP and AI citation evidence, AI-cited title extraction, title semantics inventory, agent/subagent logical clustering, cannibalization-safe hub/child planning, optional ChatGPT QFO import, and content plan creation.
---

# QFO Query Analysis

Use this skill when the user provides a batch of search queries and wants all possible QFO directions, grouped themes, and a content plan.

QFO means Query Fan-Out: the set of follow-up, adjacent, implied, and reformulated searches that AI/search systems may create around the user's seed queries. The goal is to see which questions and page topics the market repeatedly exposes through SERP and AI-answer citation evidence, then turn that evidence into a cannibalization-safe hub + child content structure.

## Required Inputs

- User-provided seed queries as `--queries` or `--queries-file`.
- Imported AI citation CSV via `--ai-csv`; optional organic SERP CSV via `--serp-csv`. Confirm region, language and engine from evidence. Current QFO implementation does not perform live collection.
- Optional ChatGPT QFO export from the user through `--chatgpt-qfo-file`. The user may skip it.

## Workflow

1. Parse every user-provided seed query into an ordered input inventory.
2. Import actual AI citation evidence for confirmed queries using `python -m geo_topic_agent.cli qfo-analyze --topic "<topic>" --queries "<q1>; <q2>" --engines google --region "<market>" --language "<language>" --ai-csv "<file>"`. Optionally supply `--serp-csv`. Collect separately through approved supported methods if evidence is missing.
3. Preserve original imports, parsed organic and AI rows, and collection summary.
4. Extract page titles from AI answer citations using supported imported fields: `citation_url`, `cited_urls`, and links embedded in `answer_text` HTML. When a browser/manual AI snapshot is used, expand all AI/source/citation blocks and save the expanded snapshot before opening any cited URL. When the AI source row has a URL but no title, match the URL against organic rows from the same comparable observation. Never treat provider error payloads as citation evidence.
5. Treat every AI-cited page title as a semantic unit. Do not expand titles into template queries, n-gram masks, or deterministic intent permutations.
6. Ask the user to provide ChatGPT QFO output, but do not block if it is missing. ChatGPT QFO is auxiliary context, not a replacement for AI-cited titles.
7. Read the full AI title inventory, then cluster titles logically by user problem and page job. Use a clean subagent when available; otherwise the agent must do the reasoning itself.
8. Propose hub + child structure only after reading all titles, with a cannibalization guard for each logical cluster.
9. Write a theme stats table showing how often exact AI-cited title evidence appeared and which source queries produced it.
10. Let the user filter agent-created logical clusters. If no selected clusters are provided, keep the plan in `pending_agent_logical_plan` state.
11. Write the final QFO content plan from approved logical clusters, not from exact-title rows alone.

## Outputs

- `reports/QFO_QUERY_ANALYSIS.md`
- `reports/QFO_CHATGPT_REQUEST.md`
- `data/processed/<topic>_qfo_seed_queries.csv`
- `data/processed/<topic>_qfo_serp_rows.csv`
- `data/processed/<topic>_qfo_ai_answers.csv`
- `data/processed/<topic>_qfo_ai_titles.csv`
- `data/processed/<topic>_qfo_title_semantics.csv`
- `data/processed/<topic>_qfo_theme_clusters.csv`
- `data/processed/<topic>_qfo_content_plan.csv`
- `data/processed/<topic>_qfo_analysis.json`
- `data/import/<topic>_qfo_theme_selection_template.csv`

## User-Facing Result

The user should see:

- which seed queries were actually collected;
- where AI answers existed and which pages/titles AI cited;
- the full list of AI-cited titles and title semantic units;
- which exact titles repeat and which logical clusters the agent/subagent created from the full title list;
- which pages should be hubs and which should be child pages;
- where cannibalization risk exists;
- what remains pending because ChatGPT QFO was not supplied or because the user has not filtered themes.

Never claim that ChatGPT, Google AI Overview, or another AI/search system will cite a page. This skill produces evidence-backed planning artifacts only.

The current runtime excludes URL-only fallback titles and blocks when no imported citation titles match confirmed queries. Inspect the CSV and JSON artifacts directly; a successful import is not proof of completed logical clustering or approved content plan.

## Racoon Euro Geo Agent v1.0.1 — execution policy

Follow AGENTS.md, geo-topic-contract.json and LICENSE. Developer: Raccoon SEO Studio. Default response language: Ukrainian; research language follows the confirmed market. Google is primary; Bing is optional only with validated capability. Never assume a country, city or language. Prefer native web research, local analysis and imported evidence; DataForSEO live collection requires validated credentials, market, explicit network and paid approval and budget. Native web results are not controlled organic rankings. Preserve source URLs, collection method, query, market, language, timestamps and raw references when available. Distinguish observed evidence, analytical proposals and unavailable measurements; missing is not zero. Do not invent AI answers, citations, rankings or cross-project access. Use only accessible authorized project data. No mandatory promotional signature; preserve applicable third-party license obligations. Legacy references must not override this policy. Authorized software maintenance is separate from research intake. Validate actual CLI arguments and capabilities before execution; do not claim planned features are implemented.
