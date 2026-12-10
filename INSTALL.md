# Racoon Euro Geo Agent — Installation Guide

Version: 1.0.1
Developer: Raccoon SEO Studio
Project origin: Ukraine
Website: https://raccoon-studio.com.ua/
Copyright: © 2026 Raccoon SEO Studio
License: Apache License 2.0 (SPDX: Apache-2.0)
Release status: development

## 1. Overview

Racoon Euro Geo Agent is an evidence-based research runtime for SEO, GEO, AEO, semantic research, technical accessibility, AI visibility, competitive intelligence, content planning and brand reputation.

The base Python runtime uses the standard library.

External providers are optional.

Declared research capabilities must be validated against the installed implementation.

## 2. Requirements

- Python 3.10 or newer for local execution.
- SQLite support in the Python runtime.
- Access to the installed runtime files.
- Optional network access for authorized research.
- Optional provider credentials.
- Optional Playwright for rendered page evidence.

Supported operating systems:

- macOS.
- Linux.
- Windows.

Host-specific capabilities may vary.

## 3. Installation

Copy or extract the complete runtime into the target project or an accessible runtime directory.

Preserve all required files, including hidden adapter directories.

Do not rename the internal Python package:

    geo_topic_agent

Do not remove FILES.sha256.

Do not commit private credentials or client research databases.

## 4. Supported Runtime Entrypoints

- Codex: AGENTS.md and adapters/CODEX.md.
- Claude Code: CLAUDE.md and adapters/CLAUDE.md.
- Cursor: .cursor/rules/geo-topic-agent.mdc.
- OpenCode: opencode.json and adapters/OPENCODE.md.
- Antigravity: .antigravity/AGENTS.md and adapters/ANTIGRAVITY.md.
- Generic agents: AGENT.md and adapters/GENERIC_AGENT.md.
- Python CLI: adapters/PYTHON_MODULE.md.
- Node or mixed projects: adapters/NODE_PROJECT.md.
- ChatGPT and ChatGPT Projects: AGENT.md with available host capabilities.

Read adapters/target-conformance.json before claiming runtime parity.

ChatGPT compatibility depends on actual host file, web and execution capabilities.

## 5. Runtime Setup

Use the active runtime identifier.

Examples:

    python -m geo_topic_agent.cli setup --runtime codex --apply-runtime-adaptation

    python -m geo_topic_agent.cli setup --runtime claude --apply-runtime-adaptation

    python -m geo_topic_agent.cli setup --runtime generic --apply-runtime-adaptation

Existing runtime identifiers:

    codex
    claude
    cursor
    opencode
    antigravity
    generic
    cli
    node

Expected setup artifacts:

- geo_agent/runtime/runtime-profile.json
- geo_agent/runtime/birth-plan.json
- reports/ADAPTATION_REPORT.md

Reuse an existing valid runtime profile.

Do not repeat setup unnecessarily.

If local Python execution is unavailable, use authorized host capabilities and disclose unavailable local functions.

## 6. Python Module Access

Run commands from a directory where the geo_topic_agent package is accessible.

When necessary, configure PYTHONPATH.

macOS and Linux:

    export PYTHONPATH="/path/to/runtime"

Windows PowerShell:

    $env:PYTHONPATH="C:\path\to\runtime"

Windows Command Prompt:

    set PYTHONPATH=C:\path\to\runtime

Replace example paths with the actual installation path.

## 7. Execution Modes

### Hybrid

Preferred mode.

Combine available native web research, local analysis, SQLite persistence and imported evidence.

### Local

Analyze existing research artifacts, local snapshots and databases without requiring network access.

### Provider

Collect live evidence through implemented and validated provider adapters.

Require approved credentials, scope, market, language and budget.

For a persisted autonomous run of available local modules:

    python -m geo_topic_agent.cli run-research --project-dir . --topic "topic"

The run checkpoints tasks in SQLite and can emit a `WAITING_HOST` request. Inspect and resume it with `execution-status`, `next-task`, `ingest-task-result` and `resume-research`. Public read-only research is within the authorized request scope; paid provider calls still require explicit scope and budget approval.

## 8. Project Context

Identify the project domain, brand, products, services, target audience and research objectives.

For authorized local site discovery:

    python -m geo_topic_agent.cli collect-context --domain example.com --brand Example --allow-site-discovery --network-approved --max-pages 30

Use only when the actual network capability and research scope are authorized.

Native web research and supplied documents may provide alternative context evidence.

Context collection is separate from technical accessibility auditing.

## 9. Market Configuration

Determine the actual project market and research language.

There is no universal default country, city, region, location ID or research language.

Google is the primary search engine.

Bing is optional and requires verified collection capability or imported evidence.

Validate provider-specific location identifiers before live collection.

Do not rely on provider account location defaults.

## 10. Accessibility Audit

For a domain-level accessibility audit:

    python -m geo_topic_agent.cli audit-access --domain example.com

For an authorized page-level rendered audit:

    python -m geo_topic_agent.cli llm-access-audit --url https://example.com/target-page --network-approved --render

Rendered evidence requires an available browser capability.

If browser execution is unavailable, record the skipped checks.

Do not claim rendered screenshots or DOM evidence without actual collection.

## 11. Semantic Cluster Intake

Prepare a confirmed query list.

Example input file:

    cluster.txt

Use one confirmed query per line.

Initialize a topic:

    python -m geo_topic_agent.cli init-project --domain example.com --brand Example --topic "cluster name" --cluster-queries-file cluster.txt

A topic name alone is not a confirmed semantic cluster.

Free autonomous research may request analytical query expansions from its host and continue with them when labeled. They are not observed demand and cannot support formal comparative measurements until the query set is confirmed.

## 12. Provider Audit

Use:

    python -m geo_topic_agent.cli provider-audit

Validate available adapters and credentials.

Do not expose actual credential values.

DataForSEO and Firecrawl may be used only when their existing adapters are verified.

Before live SERP collection, establish:

- Search engine.
- Market.
- Research language.
- Provider location identifier.
- Confirmed query list.
- Requested depth.
- AI evidence scope.
- Estimated request count.
- Approved budget.

Use collect-serp dry-run planning with explicitly validated provider arguments.

Do not execute legacy defaults that conflict with the current execution contract.

## 13. Native Web Research

Native host web tools may be used for:

- Source discovery.
- Competitor discovery.
- Content research.
- Business context.
- Brand mentions.
- Reputation research.
- Entity research.
- Qualitative source analysis.

Native web results are not exact Google ranking measurements.

Preserve source URLs, timestamps, research scope and collection methods.

## 14. Manual Evidence Imports

The runtime may analyze accessible evidence in:

- CSV.
- JSON.
- JSONL.
- Markdown.
- HTML.
- Text.
- SQLite.
- Research archives.

Use implemented import mechanisms and applicable schemas.

Preserve evidence provenance.

Do not claim a file was imported without actual access and successful processing.

Manual AI evidence must identify the platform, query, response, timestamp and cited sources where available.

## 15. Topic Workflow

Use the confirmed project context and query cluster.

Existing topic command:

    python -m geo_topic_agent.cli run-topic --topic "cluster name" --cluster-queries-file cluster.txt --domain example.com --brand Example

Execute only after validating that active provider paths comply with the execution contract.

Do not allow incompatible provider defaults.

Use local or imported evidence when live collection is unavailable.

## 16. QFO Research

Read:

- skills/qfo-query-analysis/SKILL.md
- references/qfo-query-analysis-method.md

Existing command:

    python -m geo_topic_agent.cli qfo-analyze

Validate its provider path before execution.

If the installed implementation requires an excluded provider, do not execute that path.

Use available imported QFO or AI-cited title evidence.

Distinguish observed fan-out data from analytical query expansions.

## 17. Page Technical Brief

Use:

    python -m geo_topic_agent.cli generate-page-tz --topic "cluster name" --cluster-queries-file cluster.txt

The workflow requires sufficient relevant competitor evidence.

Local competitor snapshots may be supplied using the implemented --competitor-content-dir option.

Do not claim successful quality validation when generation fails.

## 18. Semantic Handoff

Use the implemented generate-tz workflow.

Read:

- skills/semantic-tz-handoff/SKILL.md
- references/semantic-tz-handoff.md

Invoke external generators only through approved command templates with recorded generator contract references.

## 19. Citation Visibility

Read:

    skills/citation-visibility-tracker/SKILL.md

Existing command:

    python -m geo_topic_agent.cli citation-visibility

Use explicit validated market, language, engine and confirmed query parameters.

Use imported evidence when compatible live collection is unavailable.

Track organic positions, URL citations and answer-body brand mentions separately.

Preserve append-only measurement history.

## 20. Monitoring

Use:

    python -m geo_topic_agent.cli monitor-plan --topic "cluster name"

Preserve comparable query sets, markets, languages and scoring methods.

Monitoring plans are not proof of configured recurring execution.

## 21. Fast Research

Use when sufficient project context already exists.

Example sequence:

    python -m geo_topic_agent.cli init-project --topic "cluster name" --cluster-queries-file cluster.txt

    python -m geo_topic_agent.cli run-topic --topic "cluster name" --cluster-queries-file cluster.txt

    python -m geo_topic_agent.cli generate-page-tz --topic "cluster name" --cluster-queries-file cluster.txt

    python -m geo_topic_agent.cli monitor-plan --topic "cluster name"

Validate active provider paths before execution.

Reuse existing research whenever possible.

## 22. Quality Validation

For applicable completed topic workflows:

    python -m geo_topic_agent.cli completion-audit --topic "cluster name"

    python -m geo_topic_agent.cli final-evidence-audit --topic "cluster name"

Additional existing commands:

    python -m geo_topic_agent.cli final-evidence-readiness

    python -m geo_topic_agent.cli independent-audit-pack

    python -m geo_topic_agent.cli record-descope

Read references/final-evidence-contract.json and references/final-evidence-runbook.md.

Do not execute obsolete provider-specific steps.

Do not claim full live-proven readiness unless applicable evidence requirements are satisfied.

User-approved descopes must remain visible.

Preparation templates are not completed evidence.

## 23. Data Persistence

Preserve existing SQLite persistence.

Preserve existing research artifacts and history.

Use authorized cross-project access only.

Do not assume that access to one project grants access to another.

Do not delete historical evidence.

Do not claim that external knowledge storage is active unless implemented.

Local analytics import and analysis:

    python -m geo_topic_agent.cli import-analytics --file report.csv --project-id <id> --property "sc-domain:example.com"
    python -m geo_topic_agent.cli analyze-analytics --import-id <id>

Portfolio verification and reputation assessment accept local JSON inputs. SQLite archive export/import validates archive paths, checksums and database integrity, and restores to a separate destination by default.

## 24. Credentials

Use a private local .env file or secure host environment storage.

Use only environment variable names supported by the actual provider adapter.

Never include actual credentials in env.example.

Never commit credentials.

Never export credentials in research archives.

Paid provider requests require explicit approval and the existing approval ledger.

## 25. Optional Dependencies

The base runtime uses the Python standard library.

Optional dependencies may be installed when a specific approved workflow requires them.

Playwright may be used for rendered page evidence.

Do not install unrelated dependencies.

## 26. Planned Integrations

The following integrations remain planned until implemented and validated:

- Senuto.
- SEMSTORM.
- SISTRIX.
- Seobility.
- SerpApi.
- Google Search Console.
- Google Analytics 4.
- Supabase.
- PostgreSQL.
- pgvector.
- Google Drive.

Do not configure fictional credentials or API endpoints.

## 27. Package Integrity

Preserve:

- AGENT.md
- AGENTS.md
- CLAUDE.md
- MANIFEST.json
- LICENSE
- NOTICE.md
- agent-ir.json
- geo-topic-contract.json
- geo_topic_agent/
- adapters/
- skills/
- references/
- templates/
- schemas/
- state/
- memory/
- .agents/
- .claude/
- .cursor/
- .antigravity/
- FILES.sha256

Do not automatically remove inactive adapters.

Regenerate FILES.sha256 only after a completed authorized package update.

Preserve UTF-8 encoding.

## 28. Licensing

Follow the Apache License 2.0 terms in LICENSE and preserve applicable third-party notices. NOTICE.md is informational and its suggested attribution is optional.

Preserve applicable third-party license and copyright notices.

Generated deliverables do not require promotional signatures or advertising links.

## 29. Development Status

This release is under development.

A successful installation does not establish full provider compatibility or live-proven research readiness.

Validate the actual implementation before production use.

Report unavailable capabilities and material research limitations accurately.
