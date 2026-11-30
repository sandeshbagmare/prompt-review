import hashlib
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from prompt_review.contracts import physical_lines, validate_findings

ROOT = Path(__file__).parents[1]


def _valid_review(prompt: str = "Do the task.\nReturn JSON.") -> dict:
    lines = physical_lines(prompt)
    return {
        "schema_version": "1.0",
        "review_id": "review-001",
        "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
        "intent": "Complete the task and return JSON.",
        "score": 7,
        "dimensions": [
            {"id": "intent_specificity", "score": 2, "reason": "Clear goal", "source_ids": ["E001"]},
            {"id": "consistency_priority", "score": 1, "reason": "No priority order", "source_ids": ["E002"]},
            {"id": "context_boundaries", "score": 1, "reason": "Context is limited", "source_ids": ["E003"]},
            {"id": "output_contract", "score": 2, "reason": "JSON is specified", "source_ids": ["E004"]},
            {"id": "examples_edges", "score": 1, "reason": "No examples needed for this short task", "source_ids": ["E001"]},
        ],
        "lines": [
            {
                "line_number": number,
                "original": line,
                "verdict": "keep",
                "reason": "Supports the task contract.",
                "dimension_ids": ["output_contract"],
                "source_ids": ["E004"],
                "replacement": None,
            }
            for number, line in enumerate(lines, start=1)
        ],
        "conflicts": [],
        "rewritten_prompt": prompt,
        "limitations": [],
    }


def test_schema_is_valid_and_rejects_extra_properties() -> None:
    schema = json.loads((ROOT / "schemas/findings.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    payload = _valid_review()
    payload["untrusted_markup"] = "<script>run()</script>"
    errors = list(Draft202012Validator(schema).iter_errors(payload))
    assert errors


def test_physical_lines_preserves_blank_lines_without_trailing_phantom() -> None:
    assert physical_lines("first\n\nthird\n") == ["first", "", "third"]
    assert physical_lines("first\r\n\rthird\r") == ["first", "", "third"]
    assert physical_lines("") == []


def test_physical_lines_keeps_non_newline_content_unchanged() -> None:
    assert physical_lines("  café \t\nlast  ") == ["  café \t", "last  "]


def test_valid_review_covers_every_line_and_matches_digest() -> None:
    prompt = "Do the task.\n\nReturn JSON.\n"
    payload = _valid_review(prompt)
    payload["lines"] = [
        {
            "line_number": number,
            "original": line,
            "verdict": "keep",
            "reason": "Supports the task contract.",
            "dimension_ids": ["output_contract"],
            "source_ids": ["E004"],
            "replacement": None,
        }
        for number, line in enumerate(physical_lines(prompt), start=1)
    ]
    payload["score"] = 7
    assert validate_findings(payload, prompt, {"E001", "E002", "E003", "E004"}) == payload


@pytest.mark.parametrize("mutation", ["missing_line", "wrong_text", "unknown_source", "wrong_digest", "wrong_score"])
def test_invalid_review_invariants_are_rejected(mutation: str) -> None:
    prompt = "Do the task.\nReturn JSON."
    payload = _valid_review(prompt)
    if mutation == "missing_line":
        payload["lines"].pop()
    elif mutation == "wrong_text":
        payload["lines"][0]["original"] = "changed"
    elif mutation == "unknown_source":
        payload["lines"][0]["source_ids"] = ["https://untrusted.example"]
    elif mutation == "wrong_digest":
        payload["prompt_sha256"] = "0" * 64
    else:
        payload["score"] = 9
    with pytest.raises(ValueError):
        validate_findings(payload, prompt, {"E001", "E002", "E003", "E004"})


def test_dimension_scores_use_the_applicable_dimension_denominator() -> None:
    prompt = "Do the task.\nReturn JSON."
    payload = _valid_review(prompt)
    payload["dimensions"][0]["score"] = 0
    payload["dimensions"][1]["score"] = 1
    payload["dimensions"][2]["score"] = None
    payload["dimensions"][3]["score"] = None
    payload["dimensions"][4]["score"] = None
    payload["score"] = 2.5

    assert validate_findings(payload, prompt, {"E001", "E002", "E003", "E004"}) == payload


def test_unscored_review_uses_null_score() -> None:
    prompt = "Do the task.\nReturn JSON."
    payload = _valid_review(prompt)
    for dimension in payload["dimensions"]:
        dimension["score"] = None
    payload["score"] = None

    assert validate_findings(payload, prompt, {"E001", "E002", "E003", "E004"}) == payload


def test_unknown_source_ids_in_any_section_are_rejected() -> None:
    prompt = "Do the task.\nReturn JSON."
    payload = _valid_review(prompt)
    payload["dimensions"][0]["source_ids"] = ["E999"]

    with pytest.raises(ValueError):
        validate_findings(payload, prompt, {"E001", "E002", "E003", "E004"})
