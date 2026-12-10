---
name: project-context-collector
description: Collect product and business context for a GEO/AEO project from the homepage, core landing pages, header/footer links, and commercial pages without running accessibility audits.
---

# Project Context Collector

Use this skill when the user asks to collect, understand, brief, or update project/site/product context.

Do not run `audit-access` or `llm-access-audit` from this skill. Context collection and accessibility audit are separate workflow blocks.

## Procedure

1. Read `references/project-context-brief.md`.
2. Reuse existing project context. When the authorized research request includes public site research, collect bounded context from homepage, supplied landing pages, header/navigation, footer, commercial pages, contacts, cases and reviews without a separate approval pause. If access fails, keep the limitation and continue independent local analysis. Collect brand variants and mark unconfirmed variants; formal visibility measurement still needs confirmed variants. If no query cluster is supplied, use a host-generated analytical expansion for free planning, clearly labeled as not observed demand; confirm query scope before paid or formal comparative measurement.
3. If the user supplied local HTML snapshots, use:
   ```powershell
   python -m geo_topic_agent.cli collect-context --domain "<domain>" --site-html-dir "<folder>" --max-pages 30
   ```
4. If the user approved public site discovery, use:
   ```powershell
   python -m geo_topic_agent.cli collect-context --domain "<domain>" --allow-site-discovery --network-approved --max-pages 30
   ```
5. If the user has not approved network collection and has no local documents/snapshots, save the context scaffold and ask for approval or materials.
6. Review `PROJECT_CONTEXT.md`, `project_context_site_discovery.json`, and `project_context_pages.csv`.
7. When `collect-context` succeeds, treat it as a major completed deliverable: summarize what was collected, list the artifacts, then offer the next block as `offer_site_and_target_page_audit`: site-level `audit-access` plus target-page `llm-access-audit`. Ask for the target page URL if it is not known. Do not ask for topic/semantic cluster until the audit step is completed or explicitly declined.

## Context Focus

Collect facts about product, brand, brand variants/aliases, offer, UTP, mechanics, target customer, user problems solved, what is included, commercial terms, trial/demo/free days, payment/subscription/checkout, delivery, limitations, legal/refund/requisites, proof, cases, reviews, CTA, and important page roles.

## Hard Boundary

- Do not check robots.txt.
- Do not check sitemap.xml.
- Do not probe multiple user agents.
- Do not diagnose WAF, captcha, anti-bot, server blocks, or LLM accessibility.
- Do not create `ACCESSIBILITY_AUDIT.md`.
- Do not call context collection complete when product mechanics, pricing/payment, and limitations are all missing.

## Semantic Cluster Boundary

Context collection may save partial context when the cluster is missing, but it must mark semantic cluster queries as missing. After successful deep context collection, the immediate next offer is site/target-page audit, not semantic intake. Do not start SERP, AI citation, QFO, page TZ, placement, monitoring, or citation visibility work until the audit step is completed/declined and the user provides or explicitly approves the query cluster for the topic. Agent-drafted semantics are only a pending proposal and must not be used in commands until approved.

Native web research may supplement context when local HTTP is unavailable; preserve provenance and do not claim CLI artifacts were created unless they exist.

## Racoon Euro Geo Agent v1.0.1 — execution policy

Follow AGENTS.md, geo-topic-contract.json and LICENSE. Developer: Raccoon SEO Studio. Default response language: Ukrainian; research language follows the confirmed market. Google is primary; Bing is optional only with validated capability. Never assume a country, city or language. Prefer native web research, local analysis and imported evidence; DataForSEO live collection requires validated credentials, market, explicit network and paid approval and budget. Native web results are not controlled organic rankings. Preserve source URLs, collection method, query, market, language, timestamps and raw references when available. Distinguish observed evidence, analytical proposals and unavailable measurements; missing is not zero. Do not invent AI answers, citations, rankings or cross-project access. Use only accessible authorized project data. No mandatory promotional signature; preserve applicable third-party license obligations. Legacy references must not override this policy. Authorized software maintenance is separate from research intake. Validate actual CLI arguments and capabilities before execution; do not claim planned features are implemented.
