"""Apply explicit review-bound decisions to an in-memory candidate (E020; R15)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, ValidationError

from .review import findings_digest, reconstruct_candidate, validate_review


def apply_decisions(prompt: str, findings: dict[str, Any], decisions: dict[str, Any]) -> str:
    """Return a separate candidate string; no decision field is a filesystem path."""
    validate_review(findings, prompt)
    schema_path = Path(__file__).resolve().parents[2] / "schemas" / "decisions.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    try:
        Draft202012Validator(schema).validate(decisions)
    except ValidationError as err:
        raise ValueError("decisions do not match the versioned schema") from err
    if decisions["review_id"] != findings["review_id"]:
        raise ValueError("decisions belong to a different review_id")
    if decisions["prompt_sha256"] != findings["prompt_sha256"]:
        raise ValueError("decisions have a stale prompt digest")
    if decisions.get("findings_sha256") != findings_digest(findings):
        raise ValueError("decisions do not match the approved findings content")

    actionable = {
        f"line-{line['line_number']}": line
        for line in findings["lines"] if line["verdict"] in {"change", "remove"}
    }
    selected: dict[int, dict[str, Any]] = {}
    seen = set()
    for decision in decisions["decisions"]:
        suggestion_id = decision["suggestion_id"]
        if suggestion_id in seen:
            raise ValueError("duplicate decisions target the same line")
        seen.add(suggestion_id)
        if suggestion_id not in actionable:
            raise ValueError("decisions target an unknown or non-actionable suggestion")
        if decision["choice"] == "apply":
            finding = actionable[suggestion_id]
            selected[finding["line_number"]] = finding

    return reconstruct_candidate(prompt, findings, set(selected))
