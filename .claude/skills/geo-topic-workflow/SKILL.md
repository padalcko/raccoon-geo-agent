---
name: geo-topic-workflow
description: Run the one-topic GEO/AEO workflow from environment setup through accessibility, provider audit, fan-out/QFO, SERP/AI analysis, content plan, placements, enrichment, monitoring, and completion audit.
---

# GEO Topic Workflow

Use this skill when the user asks to run a GEO/AEO agent for one site, one topic, one content cluster, or one page opportunity.

## Topic + Cluster Contract

The working unit for formal measurements is `topic + confirmed semantic cluster`. An authorized autonomous run does not pause between free research stages: it may request analytical query expansions from the host, label them as analytical and continue local planning. These are not observed demand or AI fan-out evidence and cannot authorize paid collection or formal comparative visibility measurement. Ask only for essential missing project facts or paid-provider scope/budget approval.

## Workflow

1. Run or verify setup:
   ```powershell
   python -m geo_topic_agent.cli setup --runtime <active-runtime> --apply-runtime-adaptation
   ```
2. Reuse accessible project fields; ask only for missing essential inputs. A specific authorized research request covers ordinary public read-only research and local analysis within its scope. Keep paid-provider and external-write approval separate. Propose likely brand variants and label unconfirmed variants before any formal visibility measurement:
   ```powershell
   python -m geo_topic_agent.cli init-project --domain <domain> --brand <brand> --brand-variants "<brand; brand spelling; domain; product alias>" --topic "<topic/cluster>" --cluster-queries "<query 1>; <query 2>"
   ```
3. In `run-research`, collect bounded product/site context as an autonomous stage; that stage must not run accessibility checks:
   ```powershell
   python -m geo_topic_agent.cli collect-context --domain <domain> --allow-site-discovery --network-approved --max-pages 30
   ```
4. `run-research` continues to the separate site and target-page accessibility tasks after context collection:
   ```powershell
   python -m geo_topic_agent.cli audit-access --domain <domain>
   ```
5. Audit provider readiness and plan SERP collection:
   ```powershell
   python -m geo_topic_agent.cli provider-audit
   python -m geo_topic_agent.cli collect-serp --topic "<topic/cluster>" --cluster-queries "<query 1>; <query 2>" --provider dataforseo --engines google --region "<market>" --language "<language>" --dry-run
   ```
6. Run topic:
   ```powershell
   python -m geo_topic_agent.cli run-topic --topic "<topic/cluster>" --cluster-queries "<query 1>; <query 2>" --domain <domain> --brand <brand> --brand-variants "<confirmed variants>"
   ```
7. Build product-fit external placement ideas for a concrete cluster when the user asks for placements, seeding, outreach targets, or brand/product seeding opportunities:
   ```powershell
   python -m geo_topic_agent.cli find-placements --topic "<cluster>" --queries "<query 1>; <query 2>" --product "<product/service>" --target-action "<conversion/action>" --geo "<region>" --language "<language>" --max-ideas 30
   ```
8. Optional approved live data and URL enrichment:
   ```powershell
   python -m geo_topic_agent.cli collect-serp --topic "<topic/cluster>" --cluster-queries "<query 1>; <query 2>" --provider dataforseo --engines google --region "<market>" --language "<language>" --network-approved --paid-approved --include-ai
   python -m geo_topic_agent.cli enrich-urls --topic "<topic>" --network-approved
   ```
9. Optional approved semantic TZ generator invocation:
   ```powershell
   python -m geo_topic_agent.cli invoke-tz-generator --topic "<topic>" --generator-command "<cmd with {handoff} and {output_dir}>" --generator-contract-ref "<reviewed contract>" --invoke-approved
   ```
10. Run completion audit and disclose lower-assurance items:
   ```powershell
   python -m geo_topic_agent.cli completion-audit --topic "<topic>"
   python -m geo_topic_agent.cli final-evidence-audit --topic "<topic>"
   python -m geo_topic_agent.cli final-evidence-readiness --topic "<topic>"
   python -m geo_topic_agent.cli independent-audit-pack --topic "<topic>"
   python -m geo_topic_agent.cli record-descope --evidence-id <id> --approved-by "<user>" --reason "<reason>"
   ```

## Evidence Rules

- If live SERP is not approved, create manual import templates and continue with explicitly analytical fan-out proposals and planning.
- If AI answers are disabled or missing, state it clearly and continue supported SERP analysis and label fan-out proposals as analytical.
- If only a topic is supplied, continue available free research by drafting analytical query expansions from project evidence and label their provenance. Do not represent them as observed demand or verified user queries. Paid collection or formal comparative measurement requires a confirmed query set and provider scope.
- Context collection must never create `ACCESSIBILITY_AUDIT.md`; `audit-access` is a separate explicit block.
- Project context must preserve product facts: UTP, offer mechanics, target customer, CTA, pricing/payment/trial/delivery, limitations, proof, and important page roles.
- If provider data is imported or collected, preserve row-level CSV/JSON evidence and raw provider references. For browser/manual AI evidence, expand every AI/source/citation block and save expanded HTML/screenshot before opening any cited URL; early citation clicks are invalid because they can lose hidden sources.
- Do not collapse retrieval, URL citation source, and answer-body brand mention into one score. Monitoring must expose `url_citation` and `brand_mention` as separate layers.
- For external placements, use `skills/product-placement-opportunities/SKILL.md`: generate `enter_existing` and `create_owned` ideas only where the user problem naturally leads to the product.

## Required Outputs

- `ADAPTATION_REPORT.md`
- `PROJECT_CONTEXT.md`
- `ACCESSIBILITY_AUDIT.md`
- `PROVIDER_AUDIT.md`
- `SERP_COLLECTION.md`
- `FANOUT_MAP.md`
- `SERP_AI_ANALYSIS.md`
- `CONTENT_PLAN.md`
- `TZ_HANDOFF_REPORT.md`
- `TZ_GENERATOR_INVOCATION.md` when generator invocation is approved
- `PLACEMENT_STRATEGY.md`
- `MONITORING_PLAN.md`
- `COMPLETION_AUDIT.md`
- `FINAL_EVIDENCE_AUDIT.md`

## Quality Gate

Before final response, confirm:

- every report required by the approved scope exists or is explicitly marked missing;
- skipped tools are listed;
- assumptions are visible;
- handoff JSON exists;
- no API keys appear in outputs;
- SQLite storage exists after `run-topic`;
- provider/live collection warnings are visible;
- final evidence audit separates external_pass from external_pending;
- next action is explicit.

For a full intake, offer site and target-page audits after deep context; complete or explicitly defer them before cluster research. Standalone tasks may use relevant existing context without unrelated intake. QFO uses imported evidence; do not invoke live QFO collection.

## Racoon Euro Geo Agent v1.0.1 — execution policy

Follow AGENTS.md, geo-topic-contract.json and LICENSE. Developer: Raccoon SEO Studio. Default response language: Ukrainian; research language follows the confirmed market. Google is primary; Bing is optional only with validated capability. Never assume a country, city or language. Prefer native web research, local analysis and imported evidence; DataForSEO live collection requires validated credentials, market, explicit network and paid approval and budget. Native web results are not controlled organic rankings. Preserve source URLs, collection method, query, market, language, timestamps and raw references when available. Distinguish observed evidence, analytical proposals and unavailable measurements; missing is not zero. Do not invent AI answers, citations, rankings or cross-project access. Use only accessible authorized project data. No mandatory promotional signature; preserve applicable third-party license obligations. Legacy references must not override this policy. Authorized software maintenance is separate from research intake. Validate actual CLI arguments and capabilities before execution; do not claim planned features are implemented.
