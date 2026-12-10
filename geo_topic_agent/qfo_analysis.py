# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import html
import re
import urllib.parse
from collections import defaultdict
from pathlib import Path
from typing import Any

from .core import (
    load_serp_rows,
    load_ai_rows,
    IMPORT_REL,
    PROCESSED_REL,
    RAW_REL,
    REPORTS_REL,
    ensure_dirs,
    escape_md,
    find_project_root,
    normalize_domain,
    normalize_ws,
    observation,
    portable_ref,
    read_csv,
    read_json,
    repair_text_encoding,
    sha12,
    slugify,
    split_csv,
    update_state,
    utc_now,
    write_csv,
    write_json,
    write_text,
)


def qfo_split_input_text(value: str) -> list[str]:
    if not value:
        return []
    value = repair_text_encoding(value)
    normalized = value.replace(";", "\n")
    if "\n" not in normalized and "," in normalized:
        normalized = normalized.replace(",", "\n")
    rows = []
    for line in normalized.splitlines():
        cleaned = normalize_ws(line.strip().strip("-*").strip())
        if cleaned:
            rows.append(cleaned)
    return rows


def load_qfo_seed_queries(queries: str = "", queries_file: str = "") -> list[dict[str, Any]]:
    values: list[tuple[str, str]] = []
    if queries_file:
        path = Path(queries_file)
        if path.exists():
            suffix = path.suffix.lower()
            if suffix == ".csv":
                for row in read_csv(path):
                    query = row.get("query") or row.get("seed_query") or row.get("keyword") or next((v for v in row.values() if v), "")
                    if query:
                        values.append((normalize_ws(repair_text_encoding(str(query))), str(path)))
            elif suffix == ".json":
                payload = read_json(path, [])
                items = payload.get("queries", []) if isinstance(payload, dict) else payload
                if isinstance(items, list):
                    for item in items:
                        query = item.get("query", "") if isinstance(item, dict) else str(item)
                        if query:
                            values.append((normalize_ws(repair_text_encoding(query)), str(path)))
            else:
                for query in qfo_split_input_text(path.read_text(encoding="utf-8-sig")):
                    values.append((query, str(path)))
    for query in qfo_split_input_text(queries):
        values.append((query, "inline"))

    rows = []
    for idx, (query, source_ref) in enumerate(values, start=1):
        rows.append({
            "query_id": f"qfo_seed_{idx:04d}",
            "source_order": idx,
            "query": query,
            "source_ref": source_ref,
            "status": "pending_evidence",
        })
    return rows


def load_qfo_chatgpt_queries(chatgpt_qfo_file: str = "") -> list[dict[str, Any]]:
    if not chatgpt_qfo_file:
        return []
    path = Path(chatgpt_qfo_file)
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    suffix = path.suffix.lower()
    if suffix == ".csv":
        for idx, row in enumerate(read_csv(path), start=1):
            query = row.get("query") or row.get("qfo_query") or row.get("prompt") or row.get("keyword") or next((v for v in row.values() if v), "")
            if query:
                rows.append({"chatgpt_qfo_id": f"chatgpt_qfo_{idx:04d}", "query": normalize_ws(str(query)), "source_ref": str(path)})
    elif suffix == ".json":
        payload = read_json(path, [])
        items = payload.get("queries", []) if isinstance(payload, dict) else payload
        if isinstance(items, list):
            for idx, item in enumerate(items, start=1):
                query = item.get("query", "") if isinstance(item, dict) else str(item)
                if query:
                    rows.append({"chatgpt_qfo_id": f"chatgpt_qfo_{idx:04d}", "query": normalize_ws(query), "source_ref": str(path)})
    else:
        for idx, query in enumerate(qfo_split_input_text(path.read_text(encoding="utf-8-sig")), start=1):
            rows.append({"chatgpt_qfo_id": f"chatgpt_qfo_{idx:04d}", "query": query, "source_ref": str(path)})
    return rows


def qfo_url_key(value: str) -> str:
    if not value:
        return ""
    parsed = urllib.parse.urlsplit(value)
    host = parsed.netloc.lower().removeprefix("www.")
    path = re.sub(r"/+$", "", parsed.path.lower())
    return f"{host}{path}"


def qfo_title_from_url(url: str) -> str:
    parsed = urllib.parse.urlsplit(url)
    parts = [part for part in parsed.path.split("/") if part]
    if parts:
        return normalize_ws(re.sub(r"[-_]+", " ", urllib.parse.unquote(parts[-1]))).title()
    return normalize_domain(url) or url


def qfo_base_title(title: str) -> str:
    cleaned = html.unescape(normalize_ws(title))
    cleaned = re.sub(r"\.?\s+Opens? in (a )?new tab\.?$", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.split(r"\s+[|]\s+|\s+-\s+|\s+::\s+", cleaned, maxsplit=1)[0]
    return cleaned[:180].strip() or title[:180].strip()


def extract_qfo_ai_titles(ai_rows: list[dict[str, Any]], serp_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    organic_titles = {}
    for row in serp_rows:
        key = qfo_url_key(str(row.get("url", "")))
        if key and row.get("title") and key not in organic_titles:
            organic_titles[key] = row.get("title")
    rows = []
    for idx, row in enumerate(ai_rows, start=1):
        url = str(row.get("citation_url", ""))
        title = normalize_ws(str(row.get("citation_title", "")))
        title_source = "ai_source_title" if title else ""
        if not title and url:
            title = normalize_ws(str(organic_titles.get(qfo_url_key(url), "")))
            title_source = "organic_url_match" if title else ""
        if not title and url:
            title = qfo_title_from_url(url)
            title_source = "url_fallback"
        if not title:
            continue
        rows.append({
            "title_id": f"qfo_title_{idx:04d}",
            "source_query": row.get("prompt", ""),
            "provider": row.get("provider", "manual"),
            "model": row.get("model", ""),
            "citation_url": url,
            "citation_domain": normalize_domain(url),
            "citation_title": title,
            "base_title": qfo_base_title(title),
            "title_source": title_source or "unknown",
            "answer_id": row.get("answer_id", ""),
            "answer_text_present": bool(row.get("answer_text")),
            "raw_ref": row.get("raw_ref", ""),
        })
    return rows


def qfo_exact_title_key(value: str) -> str:
    base = qfo_base_title(value).casefold()
    return "title:" + sha12(base or value.casefold())


def qfo_title_semantic_units(ai_titles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Treat each AI-cited page title as the semantic unit. No query/template expansion."""
    rows: list[dict[str, Any]] = []
    for idx, title_row in enumerate(ai_titles, start=1):
        semantic_title = qfo_base_title(str(title_row.get("base_title") or title_row.get("citation_title") or ""))
        if not semantic_title:
            continue
        rows.append({
            "semantic_unit_id": f"qfo_title_semantic_{idx:04d}",
            "source_type": "ai_cited_title",
            "source_query": title_row.get("source_query", ""),
            "source_title_id": title_row.get("title_id", ""),
            "source_title": title_row.get("citation_title", ""),
            "semantic_title": semantic_title,
            "citation_url": title_row.get("citation_url", ""),
            "citation_domain": title_row.get("citation_domain", ""),
            "title_source": title_row.get("title_source", ""),
            "answer_id": title_row.get("answer_id", ""),
            "raw_ref": title_row.get("raw_ref", ""),
            "theme_key": qfo_exact_title_key(semantic_title),
            "cluster_basis": "exact_ai_cited_title_pending_agent_logic",
            "agent_cluster_status": "pending_logical_clustering",
        })
    return rows

def qfo_parse_selected_themes(selected_themes: str) -> set[str]:
    return {item.casefold() for item in qfo_split_input_text(selected_themes) if item.strip()}


def qfo_cluster_queries(
    title_semantic_rows: list[dict[str, Any]],
    ai_titles: list[dict[str, Any]],
    seed_rows: list[dict[str, Any]],
    chatgpt_rows: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Prepare an agent workpack from AI-cited titles without mechanical query expansion.

    The function only deduplicates exact titles for evidence counting. Real semantic
    clustering is intentionally left to the agent or a clean subagent that reads the
    full title list and reasons about user problems, page jobs, and cannibalization.
    """
    if not title_semantic_rows:
        return [], []

    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in title_semantic_rows:
        grouped[row.get("theme_key") or qfo_exact_title_key(row.get("semantic_title", ""))].append(row)

    theme_rows: list[dict[str, Any]] = []
    for idx, (theme_key, rows) in enumerate(sorted(grouped.items(), key=lambda item: (qfo_base_title(item[1][0].get("semantic_title", "")).casefold(), item[0])), start=1):
        semantic_titles = []
        source_queries = []
        citation_urls = []
        citation_domains = []
        raw_refs = []
        for row in rows:
            for value, target in [
                (row.get("semantic_title", ""), semantic_titles),
                (row.get("source_query", ""), source_queries),
                (row.get("citation_url", ""), citation_urls),
                (row.get("citation_domain", ""), citation_domains),
                (row.get("raw_ref", ""), raw_refs),
            ]:
                value = normalize_ws(str(value or ""))
                if value and value not in target:
                    target.append(value)
        label = semantic_titles[0] if semantic_titles else theme_key.replace("title:", "")
        theme_rows.append({
            "theme_id": f"qfo_theme_{idx:03d}",
            "theme_key": theme_key,
            "theme_label": qfo_base_title(label),
            "cluster_mode": "agent_or_clean_subagent_logical_clustering_required",
            "system_requested_count": len(rows),
            "chatgpt_qfo_count": 0,
            "title_semantic_count": len(rows),
            "source_seed_query_count": len(source_queries),
            "ai_title_count": len(rows),
            "ai_citation_count": len(citation_urls),
            "citation_domain_count": len(citation_domains),
            "dominant_intents": "agent_to_determine_from_full_title_list",
            "evidence_title_list": " | ".join(semantic_titles),
            "source_seed_queries": " | ".join(source_queries),
            "citation_domains": " | ".join(citation_domains),
            "raw_refs": " | ".join(raw_refs[:12]),
            "recommended_structure": "pending_agent_logical_cluster",
            "recommended_action": "Agent or clean subagent must read the full AI title list and group titles by user problem/page job before creating hub or child pages.",
            "cannibalization_guard": "Do not create a page from an exact title row alone. Merge titles that solve the same user task; split only when the page job is materially different.",
            "content_plan_status": "pending_agent_review",
        })
    return theme_rows, title_semantic_rows


def qfo_build_content_plan(
    theme_rows: list[dict[str, Any]],
    title_semantic_rows: list[dict[str, Any]],
    selected_themes: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    selected = qfo_parse_selected_themes(selected_themes)
    selection_active = bool(selected)
    selected_rows: list[dict[str, Any]] = []
    for row in theme_rows:
        keys = {
            str(row.get("theme_id", "")).casefold(),
            str(row.get("theme_key", "")).casefold(),
            str(row.get("theme_label", "")).casefold(),
        }
        is_selected = not selection_active or bool(keys & selected)
        selection_row = dict(row)
        selection_row["selected"] = "yes" if is_selected and selection_active else ""
        selected_rows.append(selection_row)

    rows_by_theme: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in title_semantic_rows:
        rows_by_theme[row.get("theme_key", "")].append(row)

    plan_rows: list[dict[str, Any]] = []
    page_index = 0
    for theme in selected_rows:
        if selection_active and theme.get("selected") != "yes":
            continue
        title_rows = rows_by_theme.get(theme.get("theme_key", ""), [])
        source_queries = []
        semantic_titles = []
        citation_urls = []
        for row in title_rows:
            for value, target in [
                (row.get("source_query", ""), source_queries),
                (row.get("semantic_title", ""), semantic_titles),
                (row.get("citation_url", ""), citation_urls),
            ]:
                value = normalize_ws(str(value or ""))
                if value and value not in target:
                    target.append(value)
        page_index += 1
        candidate_slug = slugify(theme.get("theme_label", theme.get("theme_key", "qfo-title")))
        plan_rows.append({
            "page_id": f"qfo_page_{page_index:03d}",
            "theme_id": theme.get("theme_id", ""),
            "page_type": "agent_cluster_candidate",
            "intent": "agent_to_define_from_full_title_list",
            "target_title": theme.get("theme_label", ""),
            "suggested_url": f"/{candidate_slug}/",
            "included_queries": " | ".join(source_queries[:20]),
            "included_titles": " | ".join(semantic_titles),
            "citation_urls": " | ".join(citation_urls[:20]),
            "system_requested_count": theme.get("system_requested_count", 0),
            "chatgpt_qfo_count": theme.get("chatgpt_qfo_count", 0),
            "evidence_counts": f"title_semantics={theme.get('title_semantic_count', 0)}; ai_citations={theme.get('ai_citation_count', 0)}; source_queries={theme.get('source_seed_query_count', 0)}",
            "content_plan_basis": "AI-cited page titles are the semantic units; no template or mask expansion was used.",
            "internal_linking": "Define only after the agent groups titles into hub/child page jobs.",
            "cannibalization_guard": theme.get("cannibalization_guard", ""),
            "status": "selected_pending_agent_logical_plan" if selection_active else "pending_agent_logical_plan",
        })
    return plan_rows, selected_rows


def qfo_summary_payload(
    status: str, topic: str, seed_rows: list[dict[str, Any]], chatgpt_rows: list[dict[str, Any]],
    plan_rows: list[dict[str, Any]], serp_rows: list[dict[str, Any]], ai_rows: list[dict[str, Any]],
    ai_titles: list[dict[str, Any]], title_semantic_rows: list[dict[str, Any]], theme_rows: list[dict[str, Any]],
    content_plan: list[dict[str, Any]], selected_rows: list[dict[str, Any]], paths: dict[str, str],
    errors: list[str], network_approved: bool, paid_approved: bool, engines: list[str], region: str,
    language: str, depth: int, extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload = {
        "status": status, "topic": topic, "provider": "manual_import", "network_approved": network_approved,
        "paid_approved": paid_approved, "engines": engines, "region": region, "language": language,
        "requested_top_urls": None, "planned_paid_requests": 0, "seed_query_count": len(seed_rows),
        "chatgpt_qfo_count": len(chatgpt_rows), "serp_rows_count": len(serp_rows),
        "ai_answer_rows_count": len(ai_rows), "ai_titles_count": len(ai_titles),
        "title_semantic_unit_count": len(title_semantic_rows), "template_query_generation_from_titles": "disabled",
        "theme_clusters_count": len(theme_rows), "content_plan_rows_count": len(content_plan),
        "seed_query_rows": seed_rows, "chatgpt_qfo_rows": chatgpt_rows, "ai_title_rows": ai_titles,
        "title_semantic_rows": title_semantic_rows, "clusters": theme_rows, "content_plan": content_plan,
        "selected_theme_rows": selected_rows, "paths": paths, "errors": errors, "generated_at": utc_now(),
    }
    if extra: payload.update(extra)
    return payload

def record_qfo_xmlriver_approval(*args, **kwargs) -> Path:
    raise RuntimeError("XMLRiver/Yandex QFO collection and approval recording are disabled in v1.0.1.")


def build_qfo_chatgpt_request_report(topic: str, seed_rows: list[dict[str, Any]], chatgpt_rows: list[dict[str, Any]]) -> str:
    status = "provided" if chatgpt_rows else "optional_pending"
    sample_queries = [row.get("query", "") for row in seed_rows[:10]]
    lines = [
        "# QFO_CHATGPT_REQUEST",
        "",
        f"Generated: {utc_now()}",
        f"Topic: {topic}",
        f"Status: {status}",
        "",
        "## What To Provide",
        "",
        "Paste or save the QFO/query fan-out suggestions you collected from ChatGPT. This layer is optional; the imported AI-cited title inventory remains the evidence basis.",
        "",
        "Suggested file formats:",
        "",
        "- TXT: one query per line",
        "- CSV: a `query` or `qfo_query` column",
        "- JSON: a list of strings or `{\"queries\": [...]}`",
        "",
        "## Prompt Template",
        "",
        "```text",
        "For the topic below, produce QFO/query fan-out suggestions. Include adjacent commercial, comparison, how-to, price, review, and problem/solution searches. Return one query per line.",
        f"Topic: {topic}",
        "Seed queries:",
    ]
    lines.extend(sample_queries or ["<paste seed queries here>"])
    lines.extend(["```", "", "If the user skips this step, keep the content plan based on imported evidence and mark ChatGPT QFO as pending/skipped."])
    return "\n".join(lines) + "\n"



def build_qfo_query_analysis_report(
    topic: str,
    seed_rows: list[dict[str, Any]],
    plan_rows: list[dict[str, Any]],
    serp_rows: list[dict[str, Any]],
    ai_rows: list[dict[str, Any]],
    ai_titles: list[dict[str, Any]],
    title_semantic_rows: list[dict[str, Any]],
    theme_rows: list[dict[str, Any]],
    content_plan: list[dict[str, Any]],
    chatgpt_rows: list[dict[str, Any]],
    errors: list[str],
    status: str,
    paths: dict[str, str],
) -> str:
    lines = [
        "# QFO_QUERY_ANALYSIS",
        "",
        f"Generated: {utc_now()}",
        f"Topic: {topic}",
        f"Status: {status}",
        "",
        "## What QFO Means",
        "",
        "QFO means Query Fan-Out: follow-up, adjacent, implied, and reformulated searches that can appear around the user's seed queries. In this runtime the semantic source for QFO planning is the AI-cited page title inventory, not mechanically generated title variants.",
        "",
        "## Scope And Counts",
        "",
        f"- Seed queries supplied: {len(seed_rows)}",
        f"- Imported SERP query x engine rows: {len(plan_rows)}",
        f"- Requested top URLs per pair (`--depth`): {plan_rows[0].get('requested_top_urls', 'not set') if plan_rows else 'not set'}",
        f"- Paid request pagination: not applicable to imported evidence",
        f"- Paid provider requests: 0",
        f"- Paid provider threads: not applicable",
        f"- Provider request attribution: imported evidence only",
        f"- Organic SERP rows parsed: {len(serp_rows)}",
        f"- AI answer/source rows parsed: {len(ai_rows)}",
        f"- AI-cited titles extracted: {len(ai_titles)}",
        f"- Title semantic units: {len(title_semantic_rows)}",
        "- Template/mask query generation from titles: disabled",
        f"- Optional ChatGPT QFO rows: {len(chatgpt_rows)}",
        f"- Exact-title evidence rows for agent clustering: {len(theme_rows)}",
        f"- Content plan candidate rows: {len(content_plan)}",
        "",
        "## Evidence Basis",
        "",
    ]
    if not ai_titles:
        lines.extend([
            "- No AI-cited titles are available yet. The runtime did not create title clusters or a content plan from seed queries alone.",
            "- Import verified AI citation title evidence before QFO content planning.",
            "",
        ])
    else:
        lines.extend([
            "- Each AI-cited page title is treated as a semantic unit.",
            "- The runtime only deduplicates exact repeated titles for evidence counting.",
            "- The agent or a clean subagent must read the full title list below before grouping titles into topics and building the final hub + child plan.",
            "- Do not use expanded query variants, n-gram masks, or template permutations as demand evidence.",
            "",
        ])
    lines.extend([
        "## Full AI-Cited Title Inventory",
        "",
        "| # | Source Query | Domain | Title | URL | Source |",
        "| ---: | --- | --- | --- | --- | --- |",
    ])
    for idx, row in enumerate(ai_titles, start=1):
        lines.append(f"| {idx} | {escape_md(row.get('source_query', ''))} | {escape_md(row.get('citation_domain', ''))} | {escape_md(row.get('base_title', ''))} | {escape_md(row.get('citation_url', ''))} | {escape_md(row.get('title_source', ''))} |")
    if not ai_titles:
        lines.append("| 0 | none | none | none | none | none |")
    lines.extend([
        "",
        "## Exact-Title Evidence Rows For Agent Clustering",
        "",
        "| Row | Title | AI Title Observations | Source Queries | Citation Domains | Status | Guard |",
        "| --- | --- | ---: | --- | --- | --- | --- |",
    ])
    for row in theme_rows:
        lines.append(
            f"| {escape_md(row.get('theme_id', ''))} | {escape_md(row.get('theme_label', ''))} | {row.get('title_semantic_count', 0)} | "
            f"{escape_md(row.get('source_seed_queries', ''))} | {escape_md(row.get('citation_domains', ''))} | {escape_md(row.get('content_plan_status', ''))} | {escape_md(row.get('cannibalization_guard', ''))} |"
        )
    if not theme_rows:
        lines.append("| none | none | 0 | none | none | none | none |")
    lines.extend([
        "",
        "## Content Plan Candidate Rows",
        "",
        "These rows are not a finished content plan. They are a workpack for agent/subagent logical clustering from the full title inventory.",
        "",
        "| Page | Type | Agent Task | Candidate Title | Included AI Titles | Status |",
        "| --- | --- | --- | --- | --- | --- |",
    ])
    for row in content_plan:
        lines.append(f"| {row.get('page_id', '')} | {row.get('page_type', '')} | {row.get('intent', '')} | {escape_md(row.get('target_title', ''))} | {escape_md(row.get('included_titles', ''))} | {row.get('status', '')} |")
    if not content_plan:
        lines.append("| none | none | none | none | none | none |")
    lines.extend(["", "## Artifacts", ""])
    for label, ref in paths.items():
        lines.append(f"- {label}: {ref}")
    lines.extend(["", "## Errors And Limits", ""])
    lines.extend([f"- {escape_md(error)}" for error in errors] or ["- none"])
    lines.extend([
        "",
        "## Next Valid Actions",
        "",
        "- Read the full AI title inventory and `data/processed/<topic>_qfo_title_semantics.csv`.",
        "- Cluster titles manually as the agent or send the full title inventory to a clean subagent; group only by user problem and page job.",
        "- Build the hub + child content plan from the approved logical QFO clusters, not from exact-title rows alone.",
        "- If available, provide ChatGPT QFO through `--chatgpt-qfo-file` as auxiliary context, not as a replacement for AI-cited titles.",
    ])
    return "\n".join(lines) + "\n"

def qfo_query_analysis(project_dir: Path, queries: str = "", queries_file: str = "", topic: str = "", engines: str = "google", region: str = "", language: str = "", depth: int = 10, network_approved: bool = False, paid_approved: bool = False, timeout: int = 60, env_path: str = "", chatgpt_qfo_file: str = "", selected_themes: str = "", serp_csv: str = "", ai_csv: str = "") -> dict[str, Any]:
    root = find_project_root(project_dir)
    ensure_dirs(root)
    seeds = load_qfo_seed_queries(queries, queries_file)
    if not seeds:
        return observation("blocked", "Confirmed queries required.")
    topic = topic or seeds[0]["query"]
    slug = slugify(topic)
    chat = load_qfo_chatgpt_queries(chatgpt_qfo_file)
    serp = load_serp_rows(root, serp_csv, topic, engines) if serp_csv else []
    ai = load_ai_rows(root, ai_csv) if ai_csv else []
    allowed = {r["query"].casefold().strip() for r in seeds}
    serp = [r for r in serp if str(r.get("query", "")).casefold().strip() in allowed]
    ai = [r for r in ai if str(r.get("prompt", "")).casefold().strip() in allowed and r.get("citation_url")]
    titles = [r for r in extract_qfo_ai_titles(ai, serp) if r.get("title_source") != "url_fallback"]
    units = qfo_title_semantic_units(titles)
    themes, units = qfo_cluster_queries(units, titles, seeds, chat)
    plan, selected = qfo_build_content_plan(themes, units, selected_themes)
    paths = {}
    for key, rows in {"seed_queries": seeds, "chatgpt_queries": chat, "serp_rows": serp, "ai_answers": ai, "ai_titles": titles, "title_semantics": units, "theme_clusters": themes, "content_plan": plan}.items():
        path = root / PROCESSED_REL / f"{slug}_qfo_{key}.csv"
        write_csv(path, rows)
        paths[key] = portable_ref(root, path)
    selection = root / IMPORT_REL / f"{slug}_qfo_theme_selection_template.csv"
    write_csv(selection, selected)
    errors = [] if titles else ["No imported AI citation titles matched confirmed queries."]
    status = "success" if titles else "blocked"
    summary = root / PROCESSED_REL / f"{slug}_qfo_analysis.json"
    payload = {"status": status, "topic": topic, "provider": "manual_import", "region": region, "language": language, "engines": split_csv(engines), "planned_paid_requests": 0, "seed_query_count": len(seeds), "ai_titles_count": len(titles), "clusters": themes, "content_plan": plan, "paths": paths, "errors": errors, "generated_at": utc_now()}
    write_json(summary, payload)
    report = root / REPORTS_REL / "QFO_QUERY_ANALYSIS.md"
    write_text(report, "# QFO_QUERY_ANALYSIS\n\nImported AI citation titles: " + str(len(titles)) + "\n\n" + "\n".join(errors))
    request = root / REPORTS_REL / "QFO_CHATGPT_REQUEST.md"
    write_text(request, build_qfo_chatgpt_request_report(topic, seeds, chat))
    update_state(root, "qfo_query_analysis", [str(report), str(summary)])
    return observation(status, "Imported QFO analysis completed" if titles else errors[0], items=[payload], evidence_refs=[str(report), str(summary), str(request)])

