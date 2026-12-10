# Racoon Euro Geo Agent — Python Module Adapter

Version: 1.0.1
Developer: Raccoon SEO Studio

The runtime supports Python module and CLI integration.

## CLI entrypoint

    python -m geo_topic_agent.cli <command>

Use the installed CLI help to validate command arguments.

## Python entrypoints

The existing package namespace remains geo_topic_agent.

Core functions in geo_topic_agent.core include:

- setup_environment
- init_project_context
- collect_project_context
- audit_accessibility
- provider_audit
- collect_serp
- run_topic_workflow
- generate_tz_handoff
- invoke_tz_generator
- find_placements
- enrich_urls
- monitor_plan
- completion_audit
- final_evidence_audit
- final_evidence_readiness
- independent_audit_pack
- record_final_evidence_descope

Specialized functions:

- geo_topic_agent.llm_accessibility.llm_accessibility_audit
- geo_topic_agent.qfo_analysis.qfo_query_analysis
- geo_topic_agent.tz_page_generator.generate_page_tz
- geo_topic_agent.citation_visibility.citation_visibility_audit

Preserve existing callable names and supported signatures.

Structured workflow observations use:

- status
- summary
- items
- evidence_refs
- next_valid_actions

Validate actual function signatures before direct integration.

## Research execution

Use Google as the primary search engine.

Bing requires validated capability.

DataForSEO may be used through the implemented adapter after credential, market and budget validation.

Do not invoke excluded legacy providers.

Resolve market, region and language from explicit parameters or saved project configuration.

Do not assume a default country or city.

The depth parameter represents requested organic top-N URLs.

Provider-specific costs and request counts must be validated separately.

## QFO

Use confirmed query sets and imported AI evidence supported by the installed implementation.

Do not fabricate observed fan-out queries or AI citations.

## Page briefs

Use:

    python -m geo_topic_agent.cli generate-page-tz

Local snapshots may be supplied through --competitor-content-dir.

Live competitor fetching requires --network-approved.

## Citation visibility

Use:

    python -m geo_topic_agent.cli citation-visibility

Live collection requires --collect-live, --network-approved and --paid-approved.

Imported SERP and AI CSV files can be processed locally.

Preserve append-only visibility history.

## Persistence

Preserve existing SQLite schema compatibility and project output paths.

Do not delete or rewrite historical research evidence without authorization.

Do not assume access to databases belonging to other projects.

## Permissions

CLI approval flags do not replace host security permissions.

Never disclose credentials.

Paid provider calls and external writes require explicit authorization.

## Maintenance

Authorized runtime development is separate from research execution.

Follow LICENSE.

No mandatory promotional signature is required.
