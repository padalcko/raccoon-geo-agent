# First Run Birth Flow

This reference controls the first setup pass after the GEO Topic Agent runtime is imported into a project.

## Principle

Reuse the current runtime profile. An authorized autonomous research request proceeds through all available ordinary public read-only and local analysis stages without intermediate approval. Paid or metered provider calls, external writes, sensitive data access, and scope expansion remain gated.

## Phase 1: Runtime Detection

The active adapter should call setup with an explicit runtime value:

- Codex: `python -m geo_topic_agent.cli setup --runtime codex --apply-runtime-adaptation`
- Claude Code: `python -m geo_topic_agent.cli setup --runtime claude --apply-runtime-adaptation`
- Cursor: `python -m geo_topic_agent.cli setup --runtime cursor --apply-runtime-adaptation`
- OpenCode: `python -m geo_topic_agent.cli setup --runtime opencode --apply-runtime-adaptation`
- Antigravity: `python -m geo_topic_agent.cli setup --runtime antigravity --apply-runtime-adaptation`
- Generic agent runtime: `python -m geo_topic_agent.cli setup --runtime generic --apply-runtime-adaptation`
- CLI/Python: `python -m geo_topic_agent.cli setup --runtime cli --apply-runtime-adaptation`
- Node sidecar: `python -m geo_topic_agent.cli setup --runtime node --apply-runtime-adaptation`

If no explicit runtime is supplied and several native markers exist, write an ambiguous profile and ask which IDE is active before cleanup.

## Phase 2: Native Adapter Cleanup

Only with explicit authorization and a known active runtime, move inactive native entrypoints and inactive adapter notes to `geo_agent/runtime/inactive-adapters/`. Keep `AGENTS.md` as the canonical router and keep the active native entrypoint. Never move or remove `LICENSE`, `references/attribution-and-license.md`, `geo-topic-contract.json`, `geo_topic_agent/`, `skills/`, `references/`, `templates/`, `schemas/`, `state/`, or `memory/`.

This cleanup is a local installed-project adaptation. The export runtime remains universal.

## Phase 3: Project Context Intake

After setup, guide the user one question at a time. The order is strict:

1. site/domain;
2. Collect bounded public site context when covered by the authorized request; otherwise use available local documents or snapshots and record lower assurance;
3. brand;
4. proposed brand variants/aliases: the agent suggests likely spellings from brand, domain, and product names, then asks the user to confirm, edit, or add all variants;
5. products/services;
6. priority topic or page;
7. region and language;
8. search engines;
9. target goal: URL citation, brand/product as solution, or both;
10. important pages;
11. competitors;
12. available documents, strategy files, briefs, analytics, or prior SERP/AI evidence.

Project context collection can study the homepage, user-provided landing pages, header/navigation, footer, product/service/course pages, pricing/payment/subscription/checkout pages, trial/demo/free-access pages, delivery/shipping when relevant, contacts, about/company/team/author, legal/terms/refund/requisites, cases, reviews, and FAQ. It must not run robots.txt, sitemap, user-agent, WAF, anti-bot, server, or LLM accessibility checks.

## Phase 4: First Workflow Choice

In `run-research`, continue to the separate site and target-page accessibility operations after context collection. A direct context-only request remains separate from technical auditing. Reuse an existing priority page; otherwise use the supplied domain homepage and record that scope.

## License

Follow LICENSE. No mandatory promotional notice.

## Topic Cluster Intake

During project intake, collect both the topic/cluster name and semantic cluster queries. An autonomous run may draft analytical query expansions from available project evidence and label their provenance; it must not present them as observed demand or verified queries. Paid collection and formal comparative measurements use only confirmed or user-approved queries. A bare topic must not be reported as a verified query cluster.

## Full First-Run Path

When a user authorizes a research objective, the orchestrator may perform available local and public read-only operations within that scope without pausing for semantic approval between modules. Paid provider calls still require explicit provider, market, request and budget approval; external writes and sensitive data access remain separately gated. For standalone interactive intake, use the normal path below:

1. environment adaptation;
2. project and brand context, including confirmed brand variants;
3. site-level audit and target-page LLM accessibility audit offer/run/decline;
4. topic + semantic cluster intake;
5. content plan;
6. page TZ;
7. monitoring.

The autonomous orchestration may start topic research and accessibility operations in the same run; it must not wait for an intermediate user approval between them.

## Fast Cluster Run

Fast run is a shortcut for an already configured project. Reuse saved settings; if no cluster exists, request analytical expansions from the host for free planning and label them accordingly. Confirm query scope before formal measurement or paid collection.

## Racoon Euro Geo Agent v1.0.1 policy

Use confirmed project-specific market and language; Google is the primary target, Bing only with validated capability. Native web research is not controlled SERP measurement. Preserve source, collection method, timestamp and scope. Missing observations are unknown, not negative measurements. Paid calls require explicit scope and budget approval. No mandatory promotional signature; follow LICENSE and applicable third-party licenses.
