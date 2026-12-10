---
name: semantic-tz-handoff
description: Prepare a semantic SEO TZ generator handoff from GEO/AEO topic evidence, including source rows, intent clusters, content modules, and generator invocation boundaries.
---

# Semantic TZ Handoff

Use this skill when the task asks to generate, prepare, or pass data into a semantic SEO TZ generator.

## Procedure

1. Read `references/semantic-tz-handoff.md`.
2. Confirm whether project setup found an available semantic TZ or brief generator.
3. Refresh the existing handoff JSON. If prerequisites are missing, report them and obtain approval before running the full `geo-topic-workflow`; this direct skill must not silently expand into a full topic run:
   ```powershell
   python -m geo_topic_agent.cli generate-tz --topic "<topic>"
   ```
4. If the user explicitly wants invocation and the generator is available, inspect the generator's own tool contract before running it and pass `--generator-contract-ref`.
5. Report whether the output is only a handoff or a generated TZ.

## Boundaries

- Do not call a handoff a completed TZ.
- Do not run the full topic workflow from this direct skill when the handoff is missing; block with the missing prerequisite instead.
- Do not lower semantic generator quality gates.
- Do not hide missing SERP/AI evidence.
- Do not pass raw secrets or `.env` values.

## Racoon Euro Geo Agent v1.0.1 — execution policy

Follow AGENTS.md, geo-topic-contract.json and LICENSE. Developer: Raccoon SEO Studio. Default response language: Ukrainian; research language follows the confirmed market. Google is primary; Bing is optional only with validated capability. Never assume a country, city or language. Prefer native web research, local analysis and imported evidence; DataForSEO live collection requires validated credentials, market, explicit network and paid approval and budget. Native web results are not controlled organic rankings. Preserve source URLs, collection method, query, market, language, timestamps and raw references when available. Distinguish observed evidence, analytical proposals and unavailable measurements; missing is not zero. Do not invent AI answers, citations, rankings or cross-project access. Use only accessible authorized project data. No mandatory promotional signature; preserve applicable third-party license obligations. Legacy references must not override this policy. Authorized software maintenance is separate from research intake. Validate actual CLI arguments and capabilities before execution; do not claim planned features are implemented.
