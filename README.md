# Racoon Euro Geo Agent

**Free and open-source autonomous SEO, GEO and AEO research and analytics.**

Developed by Raccoon SEO Studio, an independent Ukrainian digital studio.

**Created in Ukraine. Open to the world.**

Racoon Euro Geo Agent helps SEO professionals, developers, agencies, researchers and businesses automate technical website analysis, competitor research, semantic analysis, AI visibility research, web analytics and evidence-based content strategy.

## Capabilities

- Project and market context collection with localized research settings.
- SEO, GEO and AEO research workflows with evidence provenance and SQLite storage.
- Resumable execution with persistent tasks and structured host research handoff.
- GSC and GA4 file imports from supported CSV, JSON and ZIP exports.
- Conservative weighted analytics calculations, portfolio claim checks and evidence-linked reputation assessments.
- Competitor page and domain status observations.
- Checksummed SQLite knowledge export and validated restore.
- Native runtime guidance for Codex, Claude Code, Cursor, OpenCode, Antigravity and generic hosts.

See [MANIFEST.json](MANIFEST.json) for implemented features and known limitations.

## Requirements

- Python 3.10 or newer.
- No mandatory third-party Python dependencies for the base runtime.

## Installation

Clone the repository and run the CLI from its root:

```bash
python3 -m geo_topic_agent.cli --help
```

Read [INSTALL.md](INSTALL.md) for runtime setup and supported workflows.

## Autonomous research

Start a local research cycle with a topic and confirmed semantic query cluster:

```bash
python3 -m geo_topic_agent.cli run-research \
  --project-dir . \
  --topic "Example topic" \
  --cluster-queries "example query one; example query two" \
  --language en --region US
```

The workflow checkpoints each stage. If a host tool is required, retrieve the machine-readable task with `next-task`, submit its result with `ingest-task-result`, and continue with `resume-research`. The portable Python runtime does not call native host web tools directly.

Paid or metered provider collection requires the separate `--paid-approved` flag and valid provider configuration. Public read-only collection can be disabled with `--no-public-network`.

## Analytics import

Import supported local GSC or GA4 exports into the project's SQLite database:

```bash
python3 -m geo_topic_agent.cli import-analytics \
  --project-dir . --file ./exports/gsc-performance.csv
```

See `python3 -m geo_topic_agent.cli import-analytics --help` and `analyze-analytics --help` for supported options. Ambiguous GA4 property identity is quarantined rather than assigned to a project.

## SQLite and knowledge archives

The runtime stores project evidence in SQLite and applies additive, versioned schema migrations. Use `export-knowledge` to create a checksummed archive and `import-knowledge` or `restore-research` to validate and restore it to a destination database. Imports do not merge project databases.

## Evidence policy and provider limits

Native web research is qualitative discovery unless it contains controlled ranking evidence. The agent does not infer Google positions from native web result order. It does not invent search volume, AI answers, citations, business outcomes or provider execution. Missing measurements remain unavailable rather than zero.

DataForSEO Google Organic Live Advanced is the implemented paid SERP route and requires valid credentials, market and language scope, explicit paid approval and budget. Bing and planned provider integrations are not enabled without a validated adapter or imported evidence.

This development release has known limitations: the host handoff requires an external host to execute tasks; query-to-URL analysis is available only when query and page dimensions occur together in the same source rows, and full traffic-source analysis is not implemented; reputation component scores are supplied with evidence references rather than calculated by a category rubric; and completion audits do not yet schedule all possible corrective tasks automatically. See [MANIFEST.json](MANIFEST.json) before relying on a capability.

## Environments

The repository includes instructions and adapters for Codex, Claude Code, Cursor, OpenCode, Antigravity and generic Python/Node projects. Host UI language is controlled by the host environment.

## License and attribution

Licensed under the [Apache License 2.0](LICENSE). See [NOTICE.md](NOTICE.md) for project information and an optional suggested attribution. Apache license obligations are defined by `LICENSE`; NOTICE text does not add license conditions.

Raccoon SEO Studio: https://raccoon-studio.com.ua/
