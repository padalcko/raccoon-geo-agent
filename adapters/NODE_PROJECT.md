# Racoon Euro Geo Agent — Node and Mixed Project Adapter

Version: 1.0.1
Developer: Raccoon SEO Studio

This package remains a Python runtime.

Node and mixed repositories may use it as a sidecar CLI.

It is not a native npm implementation.

## Installation

Place the runtime in the authorized project or configure PYTHONPATH.

Run setup when required:

    python -m geo_topic_agent.cli setup --runtime node --project-dir <project-root> --apply-runtime-adaptation

Keep generated research artifacts under:

    <project-root>/geo_agent/

Do not add npm dependencies for the base workflow.

## CLI integration

Invoke commands through:

    python -m geo_topic_agent.cli <command>

Validate available arguments through the installed CLI.

Do not invent command names or provider integrations.

## Research workflows

QFO analysis uses confirmed queries and imported AI evidence supported by the installed runtime.

Page-level briefs use:

    python -m geo_topic_agent.cli generate-page-tz

Relevant skill:

    skills/page-tz-generator/SKILL.md

Local competitor snapshots may be supplied through --competitor-content-dir.

Live competitor HTTP requests require --network-approved and host permission.

Citation visibility uses:

    python -m geo_topic_agent.cli citation-visibility

Relevant skill:

    skills/citation-visibility-tracker/SKILL.md

Imported SERP and AI CSV files may be analyzed locally.

Live collection requires --collect-live, --network-approved and --paid-approved.

Preserve append-only history under:

- geo_agent/data/visibility-runs/
- geo_agent/data/history/

## Provider policy

Google is the primary search engine.

Bing requires a validated compatible capability.

DataForSEO is available only through the implemented adapter and approved scope.

Resolve location and language from project configuration or explicit research parameters.

The depth parameter represents requested organic top-N URLs, not pagination pages.

Do not assume provider-specific request counts or costs without validated accounting.

## Permissions

Wrapper scripts must preserve CLI approval flags and host permission boundaries.

Do not embed credentials in JavaScript, package.json or committed scripts.

External writes and publishing require separate authorization.

## Maintenance

Explicitly authorized runtime maintenance is separate from research execution.

Follow LICENSE.

No mandatory promotional signature is required.
