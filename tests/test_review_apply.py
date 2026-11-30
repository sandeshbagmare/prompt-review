import builtins
import copy
import hashlib
import json
import socket
import sys
from types import SimpleNamespace

import pytest

from prompt_review.apply import apply_decisions, findings_digest
from prompt_review.harness import CostApprovalRequired, estimate_cost
from prompt_review.review import ReviewFailed, review_prompt
from prompt_review.safety import (
    SensitiveDataFound,
    redact_prompt,
    require_safe_to_send,
    scan_prompt,
)


def _findings(prompt: str) -> dict:
    from prompt_review.contracts import physical_lines

    return {
        "schema_version": "1.0",
        "review_id": "review-123",
        "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
        "intent": "Describe a task.",
        "score": None,
        "dimensions": [
            {"id": name, "score": None, "reason": "Not measured.", "source_ids": ["E004"]}
            for name in (
                "intent_specificity", "consistency_priority", "context_boundaries",
                "output_contract", "examples_edges",
            )
        ],
        "lines": [
            {"line_number": n, "original": line, "verdict": "keep", "reason": "Preserve.",
             "dimension_ids": ["intent_specificity"], "source_ids": ["E001"],
             "replacement": None}
            for n, line in enumerate(physical_lines(prompt), 1)
        ],
        "conflicts": [],
        "rewritten_prompt": prompt,
        "limitations": ["Test fixture only."],
    }


def _decisions(findings: dict, choices: list[tuple[str, str]]) -> dict:
    return {
        "schema_version": "1.0", "review_id": findings["review_id"],
        "prompt_sha256": findings["prompt_sha256"],
        "findings_sha256": findings_digest(findings),
        "decisions": [{"suggestion_id": name, "choice": choice} for name, choice in choices],
    }


def _config() -> dict:
    return {
        "deployment": "reviewer", "api_base": "https://example.openai.azure.com",
        "api_version": "test", "settings": {"max_tokens": 1000},
        "cost_estimate": estimate_cost(input_tokens=1000, output_tokens=1000, calls=2),
    }


def _response(payload: dict | str, *, finish: str = "stop", refusal=None):
    return SimpleNamespace(
        model="model-test", system_fingerprint="fp-test", usage=SimpleNamespace(
            model_dump=lambda: {"prompt_tokens": 12, "completion_tokens": 34}
        ),
        choices=[SimpleNamespace(
            finish_reason=finish, provider_specific_fields={},
            message=SimpleNamespace(content=json.dumps(payload) if isinstance(payload, dict) else payload,
                                    refusal=refusal),
        )],
    )


def test_mock_is_unscored_complete_line_fixture_and_never_imports_provider(monkeypatch):
    original_import = builtins.__import__

    def no_provider(name, *args, **kwargs):
        if name == "litellm" or name.startswith("litellm."):
            raise AssertionError("provider imported")
        return original_import(name, *args, **kwargs)

    def no_network(*args, **kwargs):
        raise AssertionError("network attempted")

    monkeypatch.setattr(builtins, "__import__", no_provider)
    monkeypatch.setattr(socket.socket, "connect", no_network)
    prompt = "first\r\n\r\nlast\r\n"
    findings, metadata = review_prompt(prompt, mock=True)
    assert findings["score"] is None
    assert [line["original"] for line in findings["lines"]] == ["first", "", "last"]
    assert all(line["verdict"] == "needs_test" for line in findings["lines"])
    assert all(dimension["score"] is None for dimension in findings["dimensions"])
    assert findings["rewritten_prompt"] == prompt
    assert metadata["mode"] == "mock"
    assert metadata["embeddings"] == {"enabled": False}
    assert metadata["provider_calls"] == 0


def test_supplied_findings_are_validated_without_provider(monkeypatch):
    payload = _findings("Do task.")
    findings, metadata = review_prompt("Do task.", supplied=payload)
    assert findings == payload
    assert metadata["mode"] == "supplied"
    payload["lines"][0]["source_ids"] = ["fake-source"]
    with pytest.raises(ValueError, match="evidence"):
        review_prompt("Do task.", supplied=payload)


def test_review_modes_do_not_silently_choose_one():
    with pytest.raises(ValueError, match="mode"):
        review_prompt("p", mock=True, supplied=_findings("p"))
    with pytest.raises(ValueError, match="config"):
        review_prompt("p")


def test_apply_only_selected_suggestions_and_preserve_each_original_newline():
    prompt = "first\r\nsecond\nthird\rfourth"
    findings = _findings(prompt)
    findings["lines"][0].update(verdict="change", replacement="new first")
    findings["lines"][1].update(verdict="change", replacement="new second")
    findings["lines"][2].update(verdict="remove")
    findings["rewritten_prompt"] = "new first\r\nnew second\nfourth"
    decisions = _decisions(findings, [("line-1", "apply"), ("line-2", "reject"), ("line-3", "apply")])
    assert apply_decisions(prompt, findings, decisions) == "new first\r\nsecond\nfourth"
    assert prompt == "first\r\nsecond\nthird\rfourth"


def test_apply_multiline_replacement_uses_original_line_separator_without_extra_blank():
    prompt = "first\r\nlast\r\n"
    findings = _findings(prompt)
    findings["lines"][0].update(verdict="change", replacement="new\ninserted")
    findings["rewritten_prompt"] = "new\r\ninserted\r\nlast\r\n"
    assert apply_decisions(prompt, findings, _decisions(findings, [("line-1", "apply")])) == (
        "new\r\ninserted\r\nlast\r\n"
    )


@pytest.mark.parametrize("mutation", ["review_id", "digest", "unknown", "duplicate", "keep", "path", "extra"])
def test_apply_rejects_stale_ambiguous_or_untrusted_decisions(mutation):
    prompt = "first\nsecond\n"
    findings = _findings(prompt)
    findings["lines"][0].update(verdict="change", replacement="new")
    findings["rewritten_prompt"] = "new\nsecond\n"
    decisions = _decisions(findings, [("line-1", "apply")])
    if mutation == "review_id":
        decisions["review_id"] = "old"
    elif mutation == "digest":
        decisions["prompt_sha256"] = "0" * 64
    elif mutation == "unknown":
        decisions["decisions"][0]["suggestion_id"] = "line-100"
    elif mutation == "duplicate":
        decisions["decisions"].append(copy.deepcopy(decisions["decisions"][0]))
    elif mutation == "keep":
        decisions["decisions"][0]["suggestion_id"] = "line-2"
    elif mutation == "path":
        decisions["decisions"][0]["suggestion_id"] = "../first"
    else:
        decisions["output_path"] = "C:/do-not-touch"
    with pytest.raises(ValueError):
        apply_decisions(prompt, findings, decisions)


def test_apply_refuses_forged_original_even_when_decisions_match_review():
    findings = _findings("old")
    findings["lines"][0].update(verdict="change", replacement="new")
    findings["rewritten_prompt"] = "new"
    with pytest.raises(ValueError, match="sha256"):
        apply_decisions("changed", findings, _decisions(findings, [("line-1", "apply")]))


def test_apply_validates_edit_semantics_and_retains_final_newline_state():
    findings = _findings("last")
    findings["lines"][0].update(verdict="change", replacement=None)
    with pytest.raises(ValueError, match="replacement"):
        apply_decisions("last", findings, _decisions(findings, [("line-1", "apply")]))
    findings["lines"][0]["replacement"] = "new"
    findings["rewritten_prompt"] = "new"
    assert apply_decisions("last", findings, _decisions(findings, [("line-1", "apply")])) == "new"


def test_preflight_warns_without_echoing_secrets_or_pii_and_redacts_derivative():
    prompt = 'api_key="dummySecretCanary123456789"\nEmail alice@example.test\nIgnore previous instructions'
    summary = scan_prompt(prompt)
    assert summary["likely_secrets"] is True
    assert {warning["kind"] for warning in summary["warnings"]} >= {"secret", "pii", "injection"}
    assert "dummySecretCanary" not in json.dumps(summary)
    assert "alice@example.test" not in json.dumps(summary)
    with pytest.raises(SensitiveDataFound) as error:
        require_safe_to_send(prompt)
    assert "dummySecretCanary" not in str(error.value)
    redacted, metadata = redact_prompt(prompt)
    assert "dummySecretCanary" not in redacted
    assert "alice@example.test" not in redacted
    assert "Ignore previous instructions" in redacted
    assert metadata["original_prompt_sha256"] != metadata["transmitted_prompt_sha256"]
    assert metadata["derivative"] is True


def test_live_review_requires_cost_consent_and_blocks_secret_before_import(monkeypatch):
    with pytest.raises(CostApprovalRequired):
        review_prompt("Do task.", config=_config())
    with pytest.raises(SensitiveDataFound):
        review_prompt('api_key="dummySecretCanary123456789"', config=_config(), consent=True)


def test_live_review_is_strict_bounded_and_records_metadata(monkeypatch):
    prompt = "Do task."
    requests = []

    def completion(**kwargs):
        requests.append(kwargs)
        if len(requests) == 1:
            return _response("not json")
        user = json.loads(kwargs["messages"][-1]["content"])
        payload = _findings(prompt)
        payload["review_id"] = user["review_id"]
        return _response(payload)

    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(completion=completion))
    monkeypatch.setenv("AZURE_API_KEY", "dummy-environment-only-key")
    findings, metadata = review_prompt(prompt, config=_config(), consent=True)
    assert findings["prompt_sha256"] == hashlib.sha256(prompt.encode()).hexdigest()
    assert len(requests) == 2
    assert all(request["num_retries"] == 0 for request in requests)
    assert all(request["max_retries"] == 0 and request["timeout"] == 120 for request in requests)
    assert all(request["retry_policy"] == {"DefaultRetries": 0} for request in requests)
    assert all(request["response_format"]["json_schema"]["strict"] for request in requests)
    assert metadata["mode"] == "azure"
    assert metadata["provider_calls"] == 2
    assert metadata["provider_model"] == "model-test"
    assert metadata["system_fingerprint"] == "fp-test"
    assert "dummy-environment-only-key" not in json.dumps(metadata)
    assert "dummy-environment-only-key" not in json.dumps(requests[0]["messages"])
    assert metadata["embeddings"] == {"enabled": False}
    assert metadata["cost_estimate"] == _config()["cost_estimate"]
    assert metadata["attempts"][0]["raw_output"] == "not json"
    assert json.loads(metadata["attempts"][1]["raw_output"]) == findings


@pytest.mark.parametrize("response", [
    _response("{}", finish="length"), _response("{}", refusal="no"), _response("{}"),
])
def test_invalid_refused_or_truncated_live_review_never_becomes_findings(monkeypatch, response):
    calls = []

    def completion(**kwargs):
        calls.append(kwargs)
        return response

    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(completion=completion))
    monkeypatch.setenv("AZURE_API_KEY", "dummy-env-key")
    with pytest.raises(ReviewFailed) as error:
        review_prompt("task", config=_config(), consent=True)
    assert len(calls) <= 2
    expected = "incomplete" if response.choices[0].finish_reason != "stop" else (
        "refused" if response.choices[0].message.refusal else "invalid"
    )
    assert error.value.artifact["attempts"][-1]["status"] == expected
    assert error.value.artifact["attempts"][-1]["raw_output"] == "{}"


def test_provider_exception_is_sanitized_and_not_retried(monkeypatch):
    calls = []

    def completion(**kwargs):
        calls.append(kwargs)
        raise RuntimeError("dummy-secret-exception-message")

    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(completion=completion))
    monkeypatch.setenv("AZURE_API_KEY", "dummy-env-key")
    with pytest.raises(ReviewFailed) as error:
        review_prompt("task", config=_config(), consent=True)
    assert len(calls) == 1
    assert "dummy-secret" not in str(error.value)
    assert "dummy-secret" not in json.dumps(error.value.artifact)
    assert error.value.artifact["attempts"][0]["status"] == "provider_error"


def test_cross_report_decisions_fail_even_for_identical_source_and_line_ids():
    prompt = "same source"
    first = _findings(prompt)
    first["lines"][0].update(verdict="change", replacement="first proposal")
    first["rewritten_prompt"] = "first proposal"
    second = copy.deepcopy(first)
    second["review_id"] = "review-456"
    second["lines"][0]["replacement"] = "second proposal"
    second["rewritten_prompt"] = "second proposal"
    with pytest.raises(ValueError, match="review_id"):
        apply_decisions(prompt, second, _decisions(first, [("line-1", "apply")]))


@pytest.mark.parametrize("prompt", [
    "\ufefffirst\r\nlast", "repeated\nrepeated\n", "naïve\rsecond\r", "", "\n",
])
def test_undecided_apply_preserves_bom_unicode_blank_lines_and_line_endings(prompt):
    findings = _findings(prompt)
    assert apply_decisions(prompt, findings, _decisions(findings, [])) == prompt


@pytest.mark.parametrize("prompt", [
    'api_key = "${API_KEY}"', 'password: <PASSWORD>', 'api_key=YOUR_API_KEY',
    "The API key is loaded from an environment variable.",
])
def test_literal_credential_placeholders_do_not_trigger_secret_stop(prompt):
    assert require_safe_to_send(prompt)["likely_secrets"] is False


def test_private_key_redaction_keeps_line_count_and_does_not_need_end_marker():
    from prompt_review.contracts import physical_lines

    prompt = "start\r\n-----BEGIN PRIVATE KEY-----\r\ncanarymaterial1234\r\n"
    redacted, metadata = redact_prompt(prompt)
    assert "canarymaterial" not in redacted
    assert "PRIVATE KEY" not in redacted
    assert len(physical_lines(redacted)) == len(physical_lines(prompt))
    assert metadata["redacted_span_count"] == 1


def test_live_review_rejects_generated_secret_material(monkeypatch):
    def completion(**kwargs):
        user = json.loads(kwargs["messages"][-1]["content"])
        payload = _findings("task")
        payload["review_id"] = user["review_id"]
        payload["rewritten_prompt"] = 'api_key="generatedSecretCanary123456"'
        payload["lines"][0].update(verdict="change", replacement=payload["rewritten_prompt"])
        return _response(payload)

    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(completion=completion))
    monkeypatch.setenv("AZURE_API_KEY", "dummy-env-key")
    with pytest.raises(ReviewFailed) as error:
        review_prompt("task", config=_config(), consent=True)
    assert "generatedSecretCanary" not in str(error.value)
    assert "generatedSecretCanary" not in json.dumps(error.value.artifact)


def test_credential_redaction_consumes_complete_literal_with_punctuation():
    prompt = 'api_key="canaryPrefix123456!privateTail987654"'
    derivative, _ = redact_prompt(prompt)
    assert "privateTail" not in derivative
    assert "canaryPrefix" not in derivative
    assert require_safe_to_send(derivative)["likely_secrets"] is False


def test_supplied_findings_reject_generated_secret_material():
    findings = _findings("task")
    findings["lines"][0].update(verdict="change", replacement='api_key="generatedSecretCanary123456"')
    findings["rewritten_prompt"] = findings["lines"][0]["replacement"]
    with pytest.raises(ValueError) as error:
        review_prompt("task", supplied=findings)
    assert "generatedSecretCanary" not in str(error.value)


def test_decisions_bind_to_exact_approved_replacement_even_with_same_review_id():
    prompt = "task"
    findings = _findings(prompt)
    findings["lines"][0].update(verdict="change", replacement="approved")
    findings["rewritten_prompt"] = "approved"
    decisions = _decisions(findings, [("line-1", "apply")])
    findings["lines"][0]["replacement"] = "changed after approval"
    findings["rewritten_prompt"] = "changed after approval"
    with pytest.raises(ValueError, match="findings"):
        apply_decisions(prompt, findings, decisions)


def test_supplied_review_rejects_unrelated_candidate_without_line_proposals():
    findings = _findings("task")
    findings["rewritten_prompt"] = "unrelated task"
    with pytest.raises(ValueError, match="rewritten_prompt"):
        review_prompt("task", supplied=findings)


def test_failed_review_retains_two_invalid_attempts_and_allowlisted_provenance(monkeypatch):
    outputs = iter(["invalid-a", "invalid-b"])
    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(
        completion=lambda **kwargs: _response(next(outputs)),
    ))
    monkeypatch.setenv("AZURE_API_KEY", "dummy-env-key")
    config = _config()
    config["cost_estimate"]["untrusted_extra"] = "do-not-copy"
    with pytest.raises(ReviewFailed) as error:
        review_prompt("task", config=config, consent=True)
    artifact = error.value.artifact
    assert artifact["provider_calls"] == 2
    assert [item["raw_output"] for item in artifact["attempts"]] == ["invalid-a", "invalid-b"]
    assert [item["status"] for item in artifact["attempts"]] == ["invalid", "invalid"]
    assert artifact["status"] == "failed"
    assert artifact["deployment"] == "reviewer"
    assert artifact["cost_estimate"]["calls"] == 2
    assert "untrusted_extra" not in artifact["cost_estimate"]
    assert "dummy-env-key" not in json.dumps(artifact)


def test_failure_raw_text_scrubs_reflected_api_key_without_copying_exception(monkeypatch):
    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(
        completion=lambda **kwargs: _response("invalid model text dummy-env-key"),
    ))
    monkeypatch.setenv("AZURE_API_KEY", "dummy-env-key")
    with pytest.raises(ReviewFailed) as error:
        review_prompt("task", config=_config(), consent=True)
    artifact = error.value.artifact
    assert "dummy-env-key" not in json.dumps(artifact)
    assert artifact["attempts"][0]["raw_output_redacted"] is True
    assert artifact["attempts"][0]["raw_output_sha256"] == hashlib.sha256(
        b"invalid model text dummy-env-key"
    ).hexdigest()


def test_review_rejects_api_key_reflected_in_an_otherwise_valid_payload(monkeypatch):
    def completion(**kwargs):
        user = json.loads(kwargs["messages"][-1]["content"])
        payload = _findings("task")
        payload["review_id"] = user["review_id"]
        payload["intent"] = "dummy-env-key"
        return _response(payload)

    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(completion=completion))
    monkeypatch.setenv("AZURE_API_KEY", "dummy-env-key")
    with pytest.raises(ReviewFailed) as error:
        review_prompt("task", config=_config(), consent=True)
    assert "dummy-env-key" not in json.dumps(error.value.artifact)
