"""Validation helpers for the prompt review findings contract."""

from __future__ import annotations

import hashlib
import json
import re
from decimal import ROUND_HALF_UP, Decimal
from functools import lru_cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, ValidationError

_DIMENSION_IDS = frozenset(
    {
        "intent_specificity",
        "consistency_priority",
        "context_boundaries",
        "output_contract",
        "examples_edges",
    }
)
_LINE_BREAKS = re.compile(r"\r\n|\r|\n")


def physical_lines(prompt: str) -> list[str]:
    """Split text at CRLF, CR, and LF without changing line contents.

    A terminating newline ends the last physical line; it does not create a
    phantom extra line. Empty input contains no physical lines.
    """
    if not isinstance(prompt, str):
        raise TypeError("prompt must be a string")
    if prompt == "":
        return []

    lines = _LINE_BREAKS.split(prompt)
    if prompt.endswith(("\r", "\n")):
        lines.pop()
    return lines


@lru_cache(maxsize=1)
def _findings_validator() -> Draft202012Validator:
    schema_path = Path(__file__).resolve().parents[2] / "schemas" / "findings.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def _validate_source_ids(
    source_ids: list[str], known_source_ids: set[str], location: str
) -> None:
    if not source_ids:
        raise ValueError(f"{location} must cite at least one evidence source")
    for source_id in source_ids:
        if source_id not in known_source_ids:
            raise ValueError(f"{location} cites unknown evidence source {source_id!r}")


def validate_findings(
    payload: dict[str, Any], prompt: str, known_source_ids: set[str]
) -> dict[str, Any]:
    """Validate schema and prompt-specific invariants without altering payload.

    Raises ``ValueError`` when the schema, evidence registry, score, digest,
    conflict witnesses, or line-by-line source text does not match the contract.
    """
    if not isinstance(prompt, str):
        raise TypeError("prompt must be a string")

    try:
        _findings_validator().validate(payload)
    except ValidationError as err:
        raise ValueError(f"findings payload does not match schema: {err.message}") from err

    if not isinstance(known_source_ids, set):
        raise TypeError("known_source_ids must be a set of evidence IDs")

    expected_digest = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    if payload["prompt_sha256"] != expected_digest:
        raise ValueError("prompt_sha256 does not match the original prompt")

    dimensions = payload["dimensions"]
    dimension_ids = [dimension["id"] for dimension in dimensions]
    if len(dimension_ids) != len(_DIMENSION_IDS) or set(dimension_ids) != _DIMENSION_IDS:
        raise ValueError("dimensions must contain each rubric dimension exactly once")

    applicable_scores: list[int] = []
    for dimension in dimensions:
        score = dimension["score"]
        if score is not None:
            if score < 0 or score > 2:
                raise ValueError("dimension scores must be between 0 and 2")
            applicable_scores.append(score)
        _validate_source_ids(
            dimension["source_ids"], known_source_ids, f"dimension {dimension['id']!r}"
        )

    if applicable_scores:
        expected_score = float(
            (Decimal(5 * sum(applicable_scores)) / Decimal(len(applicable_scores))).quantize(
                Decimal("0.1"), rounding=ROUND_HALF_UP
            )
        )
        if payload["score"] != expected_score:
            raise ValueError("score does not match the applicable dimension scores")
    elif payload["score"] is not None:
        raise ValueError("score must be null when no dimensions apply")

    source_lines = physical_lines(prompt)
    findings = payload["lines"]
    if len(findings) != len(source_lines):
        raise ValueError("lines must cover every physical prompt line exactly once")
    for expected_number, (finding, original) in enumerate(zip(findings, source_lines), start=1):
        if finding["line_number"] != expected_number:
            raise ValueError("line findings must be in physical source order with no gaps")
        if finding["original"] != original:
            raise ValueError(f"line {expected_number} original text does not match the prompt")
        _validate_source_ids(
            finding["source_ids"], known_source_ids, f"line {expected_number}"
        )

    for conflict in payload["conflicts"]:
        line_numbers = conflict["line_numbers"]
        if len(line_numbers) < 2 or len(set(line_numbers)) != len(line_numbers):
            raise ValueError("conflicts must identify at least two distinct witness lines")
        if any(number < 1 or number > len(source_lines) for number in line_numbers):
            raise ValueError("conflict line numbers must refer to physical prompt lines")
        _validate_source_ids(conflict["source_ids"], known_source_ids, "conflict")

    return payload
