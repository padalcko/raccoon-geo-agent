# QFO Query Analysis Method

QFO means Query Fan-Out. In this runtime it is the evidence-backed expansion of a user's seed query batch into likely follow-up, adjacent, implied, and reformulated searches that AI/search systems may use around a topic.

The QFO analysis exists to answer four practical questions:

1. What did the user explicitly ask us to investigate?
2. Which of those queries returned AI-answer blocks in imported AI evidence?
3. Which cited page titles appear in AI-answer source evidence and what user problems/page jobs do they imply?
4. Which content pages should be created as hubs or child pages after agent/subagent logical clustering, without cannibalizing each other?

## Imported Evidence Rule

The current QFO implementation analyzes imported AI and SERP CSV evidence. Use confirmed seed queries, explicit market and language, and actual cited titles. Collect external evidence separately through approved tools.

```bash
python -m geo_topic_agent.cli qfo-analyze --queries "<confirmed queries>" --engines google --region "<market>" --language "<language>" --serp-csv "<file>" --ai-csv "<file>"
```

Missing AI evidence blocks evidence-backed QFO; it is not proof of absence.

## Title Extraction

AI-cited titles are extracted from imported AI source rows. If the source row has a cited URL but no title, the runtime tries to match the URL to the organic rows collected in the same run. Titles without a cited URL are allowed only when the AI block provides a title-like source label.

## Title Semantics Inventory

Each AI-cited page title is already the semantic evidence unit. The runtime must not expand titles into additional search queries with templates, masks, n-grams, or intent permutations.

The title inventory is the source material for agent reasoning. Preserve the full list of titles, source queries, cited URLs, domains, and raw references so the content planner can understand what pages are actually visible in AI answers.

## Clustering And Cannibalization

Clustering is logical and conservative. The deterministic runtime only prepares the full title inventory and exact-title evidence counts. The agent or a clean subagent must read the entire title list and group titles by user problem, buying stage, page job, and cannibalization risk. A hub is proposed when the logical cluster is broad and recurring. A child page is proposed only when the page job is materially distinct enough to deserve its own URL.

Cannibalization guard:

- do not split pages only by word order or synonym;
- keep one hub for broad informational coverage;
- create child pages for separate jobs such as price, comparison, implementation, reviews, or a specific audience;
- mark weak themes as merge candidates until the user approves them.

## ChatGPT QFO Layer

After imported evidence is processed, the agent asks the user to provide a ChatGPT QFO export. This is optional. If the user skips it, the report must say that the ChatGPT layer is pending/skipped and continue with imported evidence.

## Content Plan

The content plan must show:

- page type: hub or child;
- target logical cluster;
- included AI-cited titles plus source queries;
- evidence counts;
- suggested title/URL slug;
- internal linking relationship;
- cannibalization warning;
- status: `pending_user_filter` or `accepted_by_user`.

## Racoon Euro Geo Agent v1.0.1 policy

Use confirmed project-specific market and language; Google is the primary target, Bing only with validated capability. Native web research is not controlled SERP measurement. Preserve source, collection method, timestamp and scope. Missing observations are unknown, not negative measurements. Paid calls require explicit scope and budget approval. No mandatory promotional signature; follow LICENSE and applicable third-party licenses.
