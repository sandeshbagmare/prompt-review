"""Render validated review findings as a deterministic, self-contained report."""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from jinja2 import Environment, FileSystemLoader

from .review import findings_digest

_LINK_RE = re.compile(r"\[([^\]]+)\]\((https://[^)\s]+)\)")
_DIMENSION_LABELS = {
    "intent_specificity": "Intent and specificity",
    "consistency_priority": "Consistency and priority",
    "context_boundaries": "Context boundaries",
    "output_contract": "Output contract",
    "examples_edges": "Examples and edge cases",
}


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _load_evidence_sources(path: Path) -> dict[str, list[dict[str, str]]]:
    """Read trusted public links from the repository's evidence ledger."""
    if not path.is_file():
        return {}

    sources: dict[str, list[dict[str, str]]] = {}
    for row in path.read_text(encoding="utf-8").splitlines():
        cells = row.strip().strip("|").split("|")
        if len(cells) < 3:
            continue
        source_id = cells[0].strip()
        if not re.fullmatch(r"E\d{3}", source_id):
            continue

        links: list[dict[str, str]] = []
        for label, url in _LINK_RE.findall(cells[2]):
            parsed = urlsplit(url)
            if parsed.scheme == "https" and parsed.netloc:
                links.append({"label": label, "url": url})
        if links:
            sources[source_id] = links
    return sources


def _number(value: Any) -> float | int | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value if math.isfinite(value) and value >= 0 else None


def _text(value: Any) -> str | None:
    return value if isinstance(value, str) and value else None


def _metadata_view(metadata: dict[str, Any] | None) -> dict[str, Any]:
    """Allowlist display fields without embedding private runtime metadata."""
    metadata = metadata or {}
    harness = metadata.get("harness")
    harness = harness if isinstance(harness, Mapping) else {}
    summary = harness.get("summary")
    summary = summary if isinstance(summary, Mapping) else {}
    mode = metadata.get("mode")
    mode = mode if mode in ("mock", "supplied", "azure") else "unknown"
    cost = metadata.get("cost")
    cost = cost if isinstance(cost, Mapping) else {}
    estimate = metadata.get("cost_estimate")
    estimate = estimate if isinstance(estimate, Mapping) else {}
    model = _text(metadata.get("model")) or _text(metadata.get("provider_model"))
    embeddings = metadata.get("embeddings") or harness.get("embeddings")
    embeddings = embeddings if isinstance(embeddings, Mapping) else {}
    comparison = metadata.get("comparison")
    comparison = comparison if isinstance(comparison, Mapping) else None
    completed = _number(summary.get("completed_generation_count"))
    rate = _number(summary.get("pooled_pass_rate"))
    history = metadata.get("history")
    history = history if isinstance(history, Mapping) else {}
    return {
        "mode": mode,
        "mock": mode == "mock",
        "model": model or "Unknown",
        "deployment": _text(metadata.get("deployment")) or "Unknown",
        "reviewer_identity": _text(metadata.get("reviewer_identity")),
        "derivative": metadata.get("derivative") is True,
        "original_prompt_sha256": _text(metadata.get("original_prompt_sha256")),
        "transmitted_prompt_sha256": _text(metadata.get("transmitted_prompt_sha256")),
        "latency_seconds": _number(metadata.get("latency_seconds")),
        "actual_cost": _number(cost.get("amount_usd")) if cost.get("status") == "actual" else None,
        "estimated_cost": _number(estimate.get("amount_usd"))
        if estimate.get("status") == "estimated"
        else None,
        "harness_run": bool(harness),
        "harness_mock": harness.get("mode") == "mock",
        "harness_deployment": _text(harness.get("deployment")) or "Unknown",
        "case_count": _number(summary.get("case_count")),
        "generation_count": _number(summary.get("generation_count")),
        "completed_generation_count": completed,
        "provider_error_count": _number(summary.get("provider_error_count")),
        "incomplete_generation_count": _number(summary.get("incomplete_generation_count")),
        "pass_rate": rate if completed and rate is not None and rate <= 1 else None,
        "interpretation": _text(summary.get("interpretation")),
        "scope": _text(harness.get("scope")),
        "embeddings_enabled": embeddings.get("enabled") is True,
        "embedding_deployment": _text(embeddings.get("deployment")),
        "comparison": {
            "original_score": _number(comparison.get("original_score")),
            "candidate_score": _number(comparison.get("candidate_score")),
        }
        if comparison is not None
        else None,
        "previous_review_id": _text(metadata.get("parent_review_id"))
        or _text(history.get("previous_review_id"))
        or _text(history.get("parent_review_id")),
    }


def render_report(
    findings: dict[str, Any], output_html: Path, metadata: dict[str, Any] | None = None
) -> Path:
    """Render findings to a standalone HTML report and return its path.

    ``findings`` is expected to have passed ``validate_findings``. The template
    still escapes values for HTML, and embedded JSON uses Jinja's script-safe
    ``tojson`` filter because prompt text and model output are untrusted data.
    Optional runtime metadata is separate from the findings contract. Only
    allowlisted provenance and descriptive summary fields enter the report.
    """
    root = _project_root()
    environment = Environment(
        loader=FileSystemLoader(root / "templates"),
        autoescape=True,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    template = environment.get_template("report.html.j2")
    html = template.render(
        findings=findings,
        review_digest=findings_digest(findings),
        run=_metadata_view(metadata),
        sources=_load_evidence_sources(root / "docs" / "evidence.md"),
        dimension_labels=_DIMENSION_LABELS,
        report_css=(root / "static" / "report.css").read_text(encoding="utf-8"),
        report_js=(root / "static" / "report.js").read_text(encoding="utf-8"),
    )
    output_html.parent.mkdir(parents=True, exist_ok=True)
    output_html.write_bytes(html.encode("utf-8"))
    return output_html
