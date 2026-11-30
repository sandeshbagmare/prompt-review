import hashlib
import json
import re
import subprocess
from pathlib import Path

from prompt_review.render import render_report


def _review() -> dict:
    return {
        "schema_version": "1.0",
        "review_id": "review-001",
        "prompt_sha256": "a" * 64,
        "intent": "Answer a user question and return a JSON object.",
        "score": 7.5,
        "dimensions": [
            {
                "id": "intent_specificity",
                "score": 2,
                "reason": "The task is explicit.",
                "source_ids": ["E020"],
            },
            {
                "id": "output_contract",
                "score": 1,
                "reason": "The JSON shape is not defined.",
                "source_ids": ["E021"],
            },
        ],
        "lines": [
            {
                "line_number": 1,
                "original": "Answer the question.",
                "verdict": "keep",
                "reason": "This states the task.",
                "dimension_ids": ["intent_specificity"],
                "source_ids": ["E020"],
                "replacement": None,
            },
            {
                "line_number": 2,
                "original": "Be concise.",
                "verdict": "change",
                "reason": "Define the expected response structure.",
                "dimension_ids": ["output_contract"],
                "source_ids": ["E021"],
                "replacement": "Return one JSON object with an answer field.",
            },
            {
                "line_number": 3,
                "original": "",
                "verdict": "needs_test",
                "reason": "Check whether the blank line carries meaning.",
                "dimension_ids": [],
                "source_ids": ["E020"],
                "replacement": None,
            },
        ],
        "conflicts": [
            {
                "line_numbers": [1, 2],
                "explanation": "The output format is underspecified.",
                "source_ids": ["E021"],
            }
        ],
        "rewritten_prompt": "Answer the question.\nReturn one JSON object with an answer field.",
        "limitations": ["A static review does not measure task performance."],
    }


def test_report_is_self_contained_and_shows_review_evidence_and_decisions(tmp_path: Path) -> None:
    output = tmp_path / "review.html"

    result = render_report(_review(), output)

    html = result.read_text(encoding="utf-8")
    assert result == output
    assert "Static review index" in html
    assert "Prompt intent" in html
    assert "Line review" in html
    assert "Source evidence" in html
    assert "Candidate rewrite" in html
    assert "Download decisions JSON" in html
    assert 'value="undecided"' in html
    assert 'value="apply"' in html
    assert 'value="reject"' in html
    assert 'data-suggestion-id="line-2"' in html
    assert "review-001" in html
    assert "a" * 64 in html
    assert "https://developer.mozilla.org/en-US/docs/Web/API/Window/showSaveFilePicker" in html
    assert "https://www.w3.org/TR/WCAG22/" in html
    assert '<link rel="stylesheet" href="https://' not in html
    assert '<script src="https://' not in html


def test_report_is_deterministic_for_the_same_review(tmp_path: Path) -> None:
    first = tmp_path / "first.html"
    second = tmp_path / "second.html"

    render_report(_review(), first)
    render_report(_review(), second)

    assert first.read_bytes() == second.read_bytes()


def test_untrusted_prompt_text_is_script_safe_and_unknown_sources_are_not_links(
    tmp_path: Path,
) -> None:
    payload = _review()
    payload["lines"][0]["original"] = "</script><script>alert('x')</script>"
    payload["lines"][0]["reason"] = '<img src=x onerror="alert(1)">'
    payload["lines"][0]["source_ids"] = ["https://attacker.example"]
    output = tmp_path / "hostile.html"

    render_report(payload, output)

    html = output.read_text(encoding="utf-8")
    assert "</script><script>alert('x')</script>" not in html
    assert '<img src=x onerror="alert(1)">' not in html
    assert 'href="https://attacker.example"' not in html
    assert "No public link is listed in the evidence ledger." in html
    assert "\\u003c/script\\u003e\\u003cscript\\u003e" in html


def test_report_without_metadata_says_harness_not_run_and_model_unknown(tmp_path: Path) -> None:
    output = tmp_path / "no-run.html"

    render_report(_review(), output)

    html = output.read_text(encoding="utf-8")
    assert "Harness not run" in html
    assert "No measured behavior is available" in html
    assert "Model identity" in html
    assert "Unknown" in html
    assert "Embeddings disabled" in html
    assert "All checks passed" not in html


def test_mock_metadata_has_a_prominent_banner_and_escaped_provenance(tmp_path: Path) -> None:
    output = tmp_path / "mock.html"
    hostile = '</script><img src=x onerror="alert(1)">'
    metadata = {"mode": "mock", "model": hostile, "latency_seconds": 0.0125}

    render_report(_review(), output, metadata)

    html = output.read_text(encoding="utf-8")
    assert 'id="mock-banner"' in html
    assert "Mock review" in html
    assert "Fixture output does not establish model quality" in html
    assert hostile not in html
    assert "&lt;/script&gt;&lt;img" in html
    assert "0.0125 seconds" in html
    assert "Actual cost unknown" in html


def test_harness_metadata_shows_descriptive_scope_errors_and_incomplete_trials(
    tmp_path: Path,
) -> None:
    output = tmp_path / "harness.html"
    metadata = {
        "mode": "azure",
        "model": "deployment-a / provider-model",
        "latency_seconds": 0.24125,
        "cost": {"amount_usd": 0.0123, "status": "actual"},
        "harness": {
            "mode": "azure",
            "deployment": "deployment-a",
            "summary": {
                "case_count": 2,
                "generation_count": 4,
                "completed_generation_count": 2,
                "provider_error_count": 1,
                "incomplete_generation_count": 1,
                "pooled_pass_rate": 0.5,
                "interpretation": "descriptive; no pooled confidence interval",
                "cases": {},
            },
        },
    }

    render_report(_review(), output, metadata)

    html = output.read_text(encoding="utf-8")
    assert "deployment-a / provider-model" in html
    assert "0.24125 seconds" in html
    assert "$0.0123 USD" in html
    assert "Provider errors" in html
    assert "Incomplete generations" in html
    assert "50.0%" in html
    assert "descriptive; no pooled confidence interval" in html
    assert "Completed generations only; errors and incomplete generations are excluded" in html
    assert "All checks passed" not in html


def test_estimated_cost_does_not_become_actual_cost(tmp_path: Path) -> None:
    output = tmp_path / "estimated.html"

    render_report(_review(), output, {"cost_estimate": {"amount_usd": 9, "status": "estimated"}})

    html = output.read_text(encoding="utf-8")
    assert "Actual cost unknown" in html
    assert "Estimated cost: $9 USD" in html


def test_comparison_shows_a_static_rubric_delta_without_behavior_claim(tmp_path: Path) -> None:
    output = tmp_path / "comparison.html"

    render_report(_review(), output, {"comparison": {"original_score": 5, "candidate_score": 7.5}})

    html = output.read_text(encoding="utf-8")
    assert "Static rubric comparison" in html
    assert "Original" in html
    assert "Updated" in html
    assert "+2.5" in html
    assert "A rubric change is not a measured behavior improvement" in html
    assert "Harness not run" in html


def test_metadata_rendering_is_deterministic_and_does_not_mutate_inputs(tmp_path: Path) -> None:
    import copy

    review = _review()
    metadata = {
        "mode": "mock",
        "model": "fixture",
        "comparison": {"original_score": 7.5, "candidate_score": 7.5},
    }
    original_metadata = copy.deepcopy(metadata)
    first = tmp_path / "first-metadata.html"
    second = tmp_path / "second-metadata.html"

    render_report(review, first, metadata)
    render_report(review, second, metadata)

    assert first.read_bytes() == second.read_bytes()
    assert metadata == original_metadata


def test_metadata_is_allowlisted_and_estimates_never_imply_measured_results(tmp_path: Path) -> None:
    metadata = {
        "provider_model": "provider-model-v1",
        "api_key": "metadata-secret-that-must-not-ship",
        "harness": {
            "api_base": "https://private.example/never-publish",
            "summary": {"completed_generation_count": 0, "pooled_pass_rate": 1.0},
        },
    }
    output = tmp_path / "allowlist.html"

    render_report(_review(), output, metadata)

    html = output.read_text(encoding="utf-8")
    assert "provider-model-v1" in html
    assert "metadata-secret-that-must-not-ship" not in html
    assert "https://private.example/never-publish" not in html
    assert "100.0%" not in html
    assert "No completed generations" in html


def test_run_provenance_shows_requested_deployment_parent_and_unverified_supplied_mode(
    tmp_path: Path,
) -> None:
    output = tmp_path / "supplied.html"

    render_report(
        _review(),
        output,
        {
            "mode": "supplied",
            "deployment": "requested-deployment",
            "parent_review_id": "original-review-123",
            "reviewer_identity": "not verified by this CLI",
            "comparison": {"original_score": None, "candidate_score": 7.5},
        },
    )

    html = output.read_text(encoding="utf-8")
    assert "requested-deployment" in html
    assert "original-review-123" in html
    assert "Supplied findings" in html
    assert "not verified by this CLI" in html
    assert "Unscored" in html
    assert "+7.5" not in html


def test_unknown_cost_estimate_and_nonfinite_values_remain_unknown(tmp_path: Path) -> None:
    output = tmp_path / "unknown.html"

    render_report(
        _review(),
        output,
        {
            "latency_seconds": float("inf"),
            "cost": {"amount_usd": float("nan"), "status": "actual"},
            "cost_estimate": {"amount_usd": 99, "status": "unknown"},
        },
    )

    html = output.read_text(encoding="utf-8")
    assert "Actual cost unknown" in html
    assert "$99 USD" not in html
    assert "inf seconds" not in html


def test_report_binding_hash_changes_when_same_id_findings_are_replaced(tmp_path: Path) -> None:
    review = _review()
    first = tmp_path / "original-review.html"
    render_report(review, first)
    expected = hashlib.sha256(
        json.dumps(review, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode(
            "utf-8"
        )
    ).hexdigest()
    first_html = first.read_text(encoding="utf-8")

    assert expected in first_html
    assert 'id="review-binding"' in first_html

    review["lines"][1]["replacement"] = "Different replacement with the same review and source IDs."
    second = tmp_path / "replaced-review.html"
    render_report(review, second)

    assert expected not in second.read_text(encoding="utf-8")


def test_downloaded_decisions_bind_the_exact_findings_content(tmp_path: Path) -> None:
    output = tmp_path / "export.html"
    review = _review()
    render_report(review, output, {"api_key": "must-not-export"})
    html = output.read_text(encoding="utf-8")
    scripts = re.findall(r"<script([^>]*)>(.*?)</script>", html, re.DOTALL)
    data_scripts = {
        re.search(r'id="([^"]+)"', attributes).group(1): body
        for attributes, body in scripts
        if 'type="application/json"' in attributes
    }
    executable = "\n".join(body for attributes, body in scripts if not attributes.strip())
    driver = r"""
const vm = require('node:vm');
const data = JSON.parse(process.argv[1]);
let downloaded, activate;
const group = {dataset: {suggestionId: 'line-2'}, querySelector: () => ({value: 'apply'})};
const nodes = {
  'review-data': {textContent: data.dataScripts['review-data']},
  'review-binding': {textContent: data.dataScripts['review-binding']},
  'decision-status': {textContent: ''},
  'download-decisions': {addEventListener: (name, handler) => {activate = handler;}}
};
vm.runInNewContext(data.script, {
  document: {
    getElementById: (id) => nodes[id],
    querySelectorAll: (selector) => selector.includes('[data-suggestion-id]') ? [group] : [],
    createElement: () => ({click() {}, remove() {}}), body: {append() {}}
  },
  Blob: class {constructor(parts) {downloaded = parts.join('');}},
  URL: {createObjectURL: () => 'blob:test', revokeObjectURL() {}},
  window: {setTimeout() {}}
});
activate();
process.stdout.write(downloaded);
"""
    result = subprocess.run(
        ["node", "-e", driver, json.dumps({"dataScripts": data_scripts, "script": executable})],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    decisions = json.loads(result.stdout)
    expected_digest = hashlib.sha256(
        json.dumps(review, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode(
            "utf-8"
        )
    ).hexdigest()

    assert decisions == {
        "schema_version": "1.0",
        "review_id": review["review_id"],
        "prompt_sha256": review["prompt_sha256"],
        "findings_sha256": expected_digest,
        "decisions": [{"suggestion_id": "line-2", "choice": "apply"}],
    }


def test_redacted_derivative_is_explicit_without_exporting_redaction_details(
    tmp_path: Path,
) -> None:
    output = tmp_path / "derivative.html"

    render_report(
        _review(),
        output,
        {
            "mode": "azure",
            "derivative": True,
            "original_prompt_sha256": "b" * 64,
            "transmitted_prompt_sha256": "c" * 64,
            "redaction": {"original_secret": "raw-secret-that-must-not-ship"},
        },
    )

    html = output.read_text(encoding="utf-8")
    assert 'id="derivative-banner"' in html
    assert "Redacted derivative" in html
    assert "Review and decisions are bound to that derivative" in html
    assert "b" * 64 in html
    assert "c" * 64 in html
    assert "raw-secret-that-must-not-ship" not in html
