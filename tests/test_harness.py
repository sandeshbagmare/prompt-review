import builtins
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from prompt_review.embeddings import azure_embeddings, cosine_distance, pairwise_drift
from prompt_review.harness import (
    CostApprovalRequired,
    CostLimitExceeded,
    authorize_cost,
    estimate_cost,
    run_azure,
    run_mock,
)
from prompt_review.promptfoo_bridge import (
    _validate_json,
    build_promptfoo_config,
    normalize_checks,
    run_promptfoo,
)
from prompt_review.stats import summarize_trials, wilson_interval


def test_mock_records_every_fixture_output_and_deterministic_check_result() -> None:
    result = run_mock(
        "system prompt",
        [{"id": "arithmetic", "input": "2+2", "mock_output": "4"}],
        repeats=2,
        checks=[{"type": "string", "value": "4"}],
    )

    assert result["mode"] == "mock"
    assert len(result["trials"]) == 2
    assert [trial["raw_output"] for trial in result["trials"]] == ["4", "4"]
    assert [trial["checks"][0]["passed"] for trial in result["trials"]] == [True, True]
    assert all(trial["provider_error"] is None for trial in result["trials"])
    assert result["embeddings"] == {"enabled": False}


def test_mock_rejects_nonpositive_repeats_and_missing_fixture_output() -> None:
    with pytest.raises(ValueError, match="repeats"):
        run_mock("p", [{"id": "c", "input": "i", "mock_output": "o"}], 0, [])
    with pytest.raises(TypeError, match="mock_output"):
        run_mock("p", [{"id": "c", "input": "i"}], 1, [])


def test_mock_rejects_duplicate_case_ids_before_summary_grouping() -> None:
    with pytest.raises(ValueError, match="unique"):
        run_mock(
            "p",
            [
                {"id": "duplicate", "input": "first", "mock_output": "a"},
                {"id": "duplicate", "input": "second", "mock_output": "b"},
            ],
            1,
            [{"type": "contains", "value": "a"}],
        )


def test_mock_path_has_no_provider_import_or_network_call(monkeypatch) -> None:
    import socket

    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "litellm" or name.startswith("litellm."):
            raise AssertionError("mock mode attempted a provider import")
        return real_import(name, *args, **kwargs)

    def fail_network(*args, **kwargs):
        raise AssertionError("mock mode attempted a network connection")

    monkeypatch.setattr(builtins, "__import__", guarded_import)
    monkeypatch.setattr(socket.socket, "connect", fail_network)
    monkeypatch.setattr(socket, "create_connection", fail_network)
    result = run_mock(
        "p",
        [{"id": "c", "input": "i", "mock_output": "o"}],
        1,
        [{"type": "contains", "value": "o"}],
    )
    assert result["trials"][0]["raw_output"] == "o"


def test_promptfoo_config_contains_only_allowlisted_data_assertions() -> None:
    checks = [
        {"type": "string", "value": "exact"},
        {"type": "contains", "value": "part"},
        {"type": "not-contains", "value": "secret"},
        {"type": "jsonschema", "schema": {"type": "object", "required": ["ok"]}},
    ]
    config = build_promptfoo_config(
        trials=[{"case_id": "untrusted", "repeat": 1, "raw_output": "exact part {\"ok\":true}"}],
        checks=checks,
    )

    assert config["providers"] == ["echo"]
    assert config["prompts"] == [{"raw": "prompt-review-recorded-output", "label": "recorded-output"}]
    test_case = config["tests"][0]
    assert test_case["providerOutput"] == 'exact part {"ok":true}'
    assert [assertion["type"] for assertion in test_case["assert"]] == [
        "equals",
        "contains",
        "not-contains",
        "is-json",
    ]
    assert test_case["assert"][3]["value"] == {"type": "object", "required": ["ok"]}
    serialized = json.dumps(config)
    assert "untrusted" not in serialized
    assert set(config) == {"description", "prompts", "providers", "tests"}


def test_promptfoo_bridge_rejects_unknown_or_model_graded_checks() -> None:
    with pytest.raises(ValueError, match="unsupported check"):
        normalize_checks([{"type": "javascript", "value": "process.exit()"}])
    with pytest.raises(ValueError, match="unsupported check"):
        normalize_checks([{"type": "llm-rubric", "value": "judge this"}])
    with pytest.raises(ValueError, match="in-document"):
        normalize_checks([{"type": "jsonschema", "schema": {"$ref": "https://example.com/schema.json"}}])
    with pytest.raises(ValueError, match="at least one"):
        normalize_checks([])


@pytest.mark.parametrize("keyword", ["$ref", "$dynamicRef", "$recursiveRef"])
def test_mock_rejects_external_schema_references_without_network(monkeypatch, keyword) -> None:
    import socket

    attempts = []

    def fail_network(*args, **kwargs):
        attempts.append(args)
        raise AssertionError("schema validation attempted network access")

    monkeypatch.setattr(socket.socket, "connect", fail_network)
    monkeypatch.setattr(socket, "create_connection", fail_network)
    monkeypatch.setattr(socket, "getaddrinfo", fail_network)
    with pytest.raises(ValueError, match="in-document"):
        run_mock(
            "p",
            [{"id": "c", "input": "i", "mock_output": "{}"}],
            1,
            [{"type": "jsonschema", "schema": {"allOf": [{keyword: "http://127.0.0.1:9/schema"}]}}],
        )
    assert attempts == []


def test_schema_registry_cannot_retrieve_external_resources(monkeypatch) -> None:
    import socket

    attempts = []

    def fail_network(*args, **kwargs):
        attempts.append(args)
        raise AssertionError("schema registry attempted network access")

    monkeypatch.setattr(socket.socket, "connect", fail_network)
    monkeypatch.setattr(socket, "create_connection", fail_network)
    monkeypatch.setattr(socket, "getaddrinfo", fail_network)
    passed, _ = _validate_json("{}", {"$ref": "http://127.0.0.1:9/schema"})
    assert passed is False
    assert attempts == []


@pytest.mark.parametrize("output", ["NaN", "Infinity", "-Infinity"])
def test_mock_jsonschema_rejects_nonstandard_json_constants(output) -> None:
    result = run_mock(
        "p", [{"id": "c", "input": "i", "mock_output": output}], 1,
        [{"type": "jsonschema", "schema": {"type": "number"}}],
    )
    assert result["trials"][0]["passed"] is False
    assert result["trials"][0]["checks"][0]["reason"] == "output is not valid JSON"


@pytest.mark.parametrize("prefix", ["file:///untrusted/assert.cjs", "package:untrusted:check"])
@pytest.mark.parametrize("check_type", ["string", "contains", "not-contains", "jsonschema"])
def test_promptfoo_rejects_executable_assertion_values_before_process(monkeypatch, prefix, check_type) -> None:
    def fail_process(*args, **kwargs):
        raise AssertionError("unsafe assertion reached the Promptfoo subprocess")

    monkeypatch.setattr("prompt_review.promptfoo_bridge.subprocess.run", fail_process)
    check = (
        {"type": check_type, "schema": {"properties": {"x": {"enum": [prefix]}}}}
        if check_type == "jsonschema"
        else {"type": check_type, "value": prefix}
    )
    with pytest.raises(ValueError, match="file or package"):
        run_promptfoo([{"raw_output": "output"}], [check])


def test_promptfoo_bridge_decodes_cli_output_as_utf8(monkeypatch) -> None:
    def fake_run(args, **kwargs):
        output_path = Path(args[args.index("--output") + 1])
        output_path.write_text('{"results": {}}', encoding="utf-8")
        assert kwargs["encoding"] == "utf-8"
        assert kwargs["errors"] == "replace"
        assert kwargs["timeout"] == 120
        return SimpleNamespace(returncode=0, stdout="✓", stderr="")

    monkeypatch.setattr("prompt_review.promptfoo_bridge.subprocess.run", fake_run)
    result = run_promptfoo([{"raw_output": "ok"}], [{"type": "contains", "value": "ok"}])
    assert result["stdout"] == "✓"


def test_promptfoo_preload_blocks_node_network_dns_and_subprocess_apis(monkeypatch) -> None:
    import subprocess

    real_run = subprocess.run
    probe = r"""
const probes = [
  () => new (require('node:net').Socket)().connect(9, '127.0.0.1'),
  () => require('node:net').connect(9, '127.0.0.1'),
  () => require('node:net').createConnection(9, '127.0.0.1'),
  () => require('node:tls').connect(9, '127.0.0.1'),
  () => require('node:dgram').createSocket('udp4').send('x', 9, '127.0.0.1'),
  () => require('node:dgram').createSocket('udp4').connect(9, '127.0.0.1'),
  () => require('node:http').request('http://127.0.0.1:9/'),
  () => require('node:http').get('http://127.0.0.1:9/'),
  () => require('node:https').request('https://127.0.0.1:9/'),
  () => require('node:https').get('https://127.0.0.1:9/'),
  () => fetch('http://127.0.0.1:9/'),
  () => require('node:dns').lookup('example.invalid', () => {}),
  () => require('node:dns').resolve4('example.invalid', () => {}),
  () => require('node:dns').promises.lookup('example.invalid'),
  () => require('node:dns/promises').resolve4('example.invalid'),
  () => new (require('node:dns').Resolver)().resolve4('example.invalid', () => {}),
  () => new (require('node:dns/promises').Resolver)().resolve4('example.invalid'),
  () => require('node:child_process').spawn('node', ['-e', 'process.exit(0)']),
  () => require('node:child_process').exec('node -e "process.exit(0)"'),
  () => require('node:child_process').execFile('node', ['-e', 'process.exit(0)']),
  () => require('node:child_process').fork('not-a-real-file.cjs'),
  ...(typeof process.execve === 'function' ? [() => process.execve('not-a-real-executable', [], {})] : []),
];
for (const probe of probes) {
  let blocked = false;
  try { probe(); } catch (error) {
    if (error.code !== 'PROMPT_REVIEW_NO_EGRESS') throw error;
    blocked = true;
  }
  if (!blocked) throw new Error('runtime guard did not block a probe');
}
process.stdout.write(String(probes.length));
"""

    def fake_run(args, **kwargs):
        assert "--require" in args
        preload = args[args.index("--require") + 1]
        completed = real_run(
            [args[0], "--require", preload, "-e", probe],
            capture_output=True, text=True, check=False, timeout=15,
        )
        assert completed.returncode == 0, completed.stderr
        assert int(completed.stdout) >= 21
        Path(args[args.index("--output") + 1]).write_text('{"results": {}}', encoding="utf-8")
        return SimpleNamespace(returncode=0, stdout="guard verified", stderr="")

    monkeypatch.setattr("prompt_review.promptfoo_bridge.subprocess.run", fake_run)
    result = run_promptfoo([{"raw_output": "ok"}], [{"type": "contains", "value": "ok"}])
    assert result["stdout"] == "guard verified"


def test_promptfoo_bridge_runs_only_precomputed_deterministic_assertions() -> None:
    from prompt_review.promptfoo_bridge import parse_promptfoo_verdicts

    raw_output = "literal {{env.SECRET}} {% include 'do-not-read' %} answer"
    result = run_promptfoo(
        [{"raw_output": raw_output}],
        [{"type": "contains", "value": "{{env.SECRET}}"}],
    )
    artifact = json.loads(result["raw_artifact"])
    assert result["exit_code"] == 0
    assert result["raw_artifact_sha256"]
    assert raw_output in result["raw_artifact"]
    assert artifact["results"]["prompts"][0]["raw"] == "prompt-review-recorded-output"
    assert artifact["results"]["results"][0]["success"] is True
    assert parse_promptfoo_verdicts(result["raw_artifact"], 1)[0]["passed"] is True


def test_promptfoo_preserves_empty_recorded_output() -> None:
    from prompt_review.promptfoo_bridge import parse_promptfoo_verdicts

    result = run_promptfoo([{"raw_output": ""}], [{"type": "string", "value": ""}])
    artifact = json.loads(result["raw_artifact"])
    trial = artifact["results"]["results"][0]
    assert trial["response"]["output"] == ""
    assert trial["success"] is True
    assert parse_promptfoo_verdicts(result["raw_artifact"], 1)[0]["checks"][0]["type"] == "string"


def _recorded_promptfoo_artifact() -> dict:
    # Fields retained from a real pinned-CLI artifact containing one pass and one failure.
    return {"results": {"results": [
        {
            "testIdx": index, "success": passed, "provider": {"id": "echo"},
            "testCase": {"description": f"recorded trial {index + 1}"},
            "gradingResult": {"pass": passed, "componentResults": [{
                "pass": passed, "reason": "Assertion passed" if passed else 'Expected output to contain "ok"',
                "assertion": {"type": "contains", "value": "ok"},
            }]},
        }
        for index, passed in enumerate([True, False])
    ]}}


def test_promptfoo_verdict_parser_keeps_recorded_test_identity_and_engine_checks() -> None:
    from prompt_review.promptfoo_bridge import parse_promptfoo_verdicts

    artifact = _recorded_promptfoo_artifact()
    artifact["results"]["results"].reverse()
    verdicts = parse_promptfoo_verdicts(json.dumps(artifact), 2)
    assert verdicts == [
        {"test_index": 0, "passed": True, "checks": [
            {"type": "contains", "passed": True, "reason": "Assertion passed"},
        ]},
        {"test_index": 1, "passed": False, "checks": [
            {"type": "contains", "passed": False, "reason": 'Expected output to contain "ok"'},
        ]},
    ]


@pytest.mark.parametrize("defect", ["missing", "duplicate", "unknown", "verdict", "description", "provider", "grading"])
def test_promptfoo_verdict_parser_rejects_missing_duplicate_or_unknown_rows(defect) -> None:
    from prompt_review.promptfoo_bridge import parse_promptfoo_verdicts

    artifact = _recorded_promptfoo_artifact()
    rows = artifact["results"]["results"]
    if defect == "missing":
        rows.pop()
    elif defect == "duplicate":
        rows[1] = rows[0]
    elif defect == "unknown":
        rows[1]["testIdx"] = 2
    elif defect == "verdict":
        rows[0]["success"] = "true"
    elif defect == "description":
        rows[0]["testCase"]["description"] = "unrelated test"
    elif defect == "provider":
        rows[0]["provider"]["id"] = "unrelated-provider"
    else:
        rows[0]["gradingResult"]["pass"] = False
    with pytest.raises(ValueError, match="Promptfoo"):
        parse_promptfoo_verdicts(json.dumps(artifact), 2)


def test_promptfoo_preserves_executable_looking_output_as_literal_data() -> None:
    outputs = ["file:///does-not-exist.cjs", "package:does-not-exist:export"]
    result = run_promptfoo(
        [{"raw_output": output} for output in outputs],
        [{"type": "not-contains", "value": "forbidden"}],
    )
    trials = json.loads(result["raw_artifact"])["results"]["results"]
    assert [trial["response"]["output"] for trial in trials] == outputs
    assert all(trial["success"] for trial in trials)


def test_unknown_cost_is_not_free_and_requires_explicit_consent() -> None:
    estimate = estimate_cost(input_tokens=100, output_tokens=20)
    assert estimate["amount_usd"] is None
    assert estimate["status"] == "unknown"
    with pytest.raises(CostApprovalRequired):
        authorize_cost(estimate, consent=False)
    with pytest.raises(CostApprovalRequired):
        authorize_cost(estimate, consent=False, max_cost_usd=2.0)
    assert authorize_cost(estimate, consent=True)["approved"] is True
    with pytest.raises(CostLimitExceeded, match="unknown cost"):
        authorize_cost(estimate, consent=True, max_cost_usd=2.0)


def test_azure_runner_requires_consent_before_provider_import(monkeypatch) -> None:
    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "litellm" or name.startswith("litellm."):
            raise AssertionError("provider was imported before consent")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)
    with pytest.raises(CostApprovalRequired):
        run_azure(
            "system",
            [{"id": "one", "input": "first"}],
            repeats=1,
            checks=[{"type": "contains", "value": "ok"}],
            deployment="deployment",
            api_base="https://example.openai.azure.com/openai/v1/",
            api_version="2024-10-21",
            cost_estimate=estimate_cost(input_tokens=20, output_tokens=20),
            consent=False,
            api_key="test-key",
            settings={"max_tokens": 20},
        )


def test_azure_runner_rejects_non_azure_endpoint_before_provider_import(monkeypatch) -> None:
    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "litellm" or name.startswith("litellm."):
            raise AssertionError("provider was imported for a non-Azure endpoint")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)
    with pytest.raises(ValueError, match="Azure HTTPS endpoint"):
        run_azure(
            "system",
            [{"id": "one", "input": "first"}],
            repeats=1,
            checks=[{"type": "contains", "value": "ok"}],
            deployment="deployment",
            api_base="https://attacker.example/openai/v1/",
            api_version="2024-10-21",
            cost_estimate=estimate_cost(input_tokens=20, output_tokens=20, calls=1),
            consent=True,
            api_key="test-key",
            settings={"max_tokens": 20},
        )


def test_azure_cost_estimate_covers_max_output_tokens_before_provider_import(monkeypatch) -> None:
    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "litellm" or name.startswith("litellm."):
            raise AssertionError("provider was imported before output-token cost validation")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)
    with pytest.raises(ValueError, match="output token estimate"):
        run_azure(
            "system",
            [{"id": "one", "input": "question"}],
            repeats=2,
            checks=[{"type": "contains", "value": "ok"}],
            deployment="deployment",
            api_base="https://example.openai.azure.com/openai/v1/",
            api_version="2024-10-21",
            cost_estimate=estimate_cost(input_tokens=10, output_tokens=2, calls=2),
            consent=True,
            api_key="test-key",
            settings={"max_tokens": 5},
        )


def test_known_cost_has_provenance_and_estimate_cap() -> None:
    estimate = estimate_cost(
        input_tokens=1000,
        output_tokens=500,
        input_cost_per_1k=0.01,
        output_cost_per_1k=0.02,
        pricing_source="Azure deployment rate card",
        pricing_date="2026-11-30",
    )
    assert estimate["amount_usd"] == pytest.approx(0.02)
    assert estimate["pricing_source"] == "Azure deployment rate card"
    assert estimate["pricing_date"] == "2026-11-30"
    with pytest.raises(CostLimitExceeded):
        authorize_cost(estimate, consent=True, max_cost_usd=0.019)
    assert authorize_cost(estimate, consent=True, max_cost_usd=0.02)["approved"] is True


def test_live_call_estimate_must_cover_all_repeats_before_provider_import(monkeypatch) -> None:
    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "litellm" or name.startswith("litellm."):
            raise AssertionError("live provider was imported before call-budget validation")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)
    with pytest.raises(ValueError, match="calls"):
        run_azure(
            "system",
            [{"id": "one", "input": "first"}, {"id": "two", "input": "second"}],
            repeats=2,
            checks=[{"type": "contains", "value": "ok"}],
            deployment="deployment",
            api_base="https://example.openai.azure.com/openai/v1/",
            api_version="2024-10-21",
            cost_estimate=estimate_cost(input_tokens=20, output_tokens=20, calls=1),
            consent=True,
            api_key="test-key",
            settings={"max_tokens": 20},
        )


def test_azure_adapter_reuses_fixed_settings_and_records_incomplete_output(monkeypatch) -> None:
    calls = []
    estimate = estimate_cost(input_tokens=10, output_tokens=5, calls=2)
    estimate["credential-canary"] = "should never be reported"
    responses = [
        SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="ok one"), finish_reason="stop")],
            model="deployment-v2",
            system_fingerprint="fp-1",
            usage={"prompt_tokens": 10, "completion_tokens": 2},
        ),
        SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="partial ok"),
                    finish_reason="stop",
                    provider_specific_fields={"native_finish_reason": "content_filtered"},
                )
            ],
            model="deployment-v2",
            system_fingerprint="fp-1",
            usage={"prompt_tokens": 10, "completion_tokens": 5},
        ),
    ]

    def completion(**kwargs):
        calls.append(kwargs)
        return responses[len(calls) - 1]

    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(completion=completion))
    result = run_azure(
        "system prompt",
        [{"id": "case-a", "input": "question"}],
        repeats=2,
        checks=[{"type": "contains", "value": "ok"}],
        deployment="deployment-v2",
        api_base="https://example.openai.azure.com/openai/v1/",
        api_version="2024-10-21",
        cost_estimate=estimate,
        consent=True,
        api_key="test-key",
        settings={"temperature": 0.2, "max_tokens": 5, "seed": 11},
    )

    assert len(calls) == 2
    assert all(call["model"] == "azure/deployment-v2" for call in calls)
    assert all(call["num_retries"] == 0 for call in calls)
    assert all(call["timeout"] == 120 for call in calls)
    assert all(call["max_retries"] == 0 for call in calls)
    assert all(call["retry_policy"] == {"DefaultRetries": 0} for call in calls)
    assert all(call["fallbacks"] == [] and call["context_window_fallback_dict"] == {} for call in calls)
    assert all(call["temperature"] == 0.2 and call["max_tokens"] == 5 and call["seed"] == 11 for call in calls)
    assert [trial["raw_output"] for trial in result["trials"]] == ["ok one", "partial ok"]
    assert result["trials"][0]["provider_model"] == "deployment-v2"
    assert result["trials"][0]["system_fingerprint"] == "fp-1"
    assert result["trials"][1]["finish_reason"] == "stop"
    assert result["trials"][1]["native_finish_reason"] == "content_filtered"
    assert result["trials"][1]["completion_status"] == "incomplete"
    assert result["summary"]["completed_generation_count"] == 1
    assert result["summary"]["incomplete_generation_count"] == 1
    assert result["embeddings"] == {"enabled": False}
    assert "test-key" not in repr(result)
    assert "credential-canary" not in repr(result)
    assert "should never be reported" not in repr(result)


@pytest.mark.parametrize(
    ("content", "refusal"),
    [(None, "I cannot assist"), (None, None), ("ordinary text", "I cannot assist")],
)
def test_azure_refusal_or_null_content_cannot_pass_negative_assertions(monkeypatch, content, refusal) -> None:
    response = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=content, refusal=refusal), finish_reason="stop")],
        usage={"prompt_tokens": 1, "completion_tokens": 1},
    )
    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(completion=lambda **kwargs: response))
    result = run_azure(
        "system", [{"id": "a", "input": "question"}], 1,
        [{"type": "not-contains", "value": "forbidden"}],
        deployment="deployment", api_base="https://example.openai.azure.com/",
        api_version="2024-10-21", cost_estimate=estimate_cost(input_tokens=1, output_tokens=1),
        consent=True, api_key="test-key", settings={"max_tokens": 1},
    )
    trial = result["trials"][0]
    assert trial["passed"] is False
    assert trial["completion_status"] == "incomplete"
    assert trial["raw_output"] == content
    assert trial["refusal"] == refusal
    assert trial["checks"] == []
    assert result["summary"]["incomplete_generation_count"] == 1


@pytest.mark.parametrize(
    "malformed",
    [SimpleNamespace(choices=[], usage={}), SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="ok"), finish_reason="stop")],
    )],
)
def test_azure_records_malformed_response_and_continues_trials(monkeypatch, malformed) -> None:
    valid = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="ok"), finish_reason="stop")],
        usage={"prompt_tokens": 1, "completion_tokens": 1},
    )
    responses = iter([malformed, valid])
    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(completion=lambda **kwargs: next(responses)))
    result = run_azure(
        "system", [{"id": "a", "input": "question"}], 2,
        [{"type": "contains", "value": "ok"}],
        deployment="deployment", api_base="https://example.openai.azure.com/",
        api_version="2024-10-21", cost_estimate=estimate_cost(input_tokens=1, output_tokens=1, calls=2),
        consent=True, api_key="test-key", settings={"max_tokens": 1},
    )
    assert result["trials"][0]["provider_error"] == {"type": "MalformedProviderResponse"}
    assert result["trials"][1]["passed"] is True
    assert result["summary"]["provider_error_count"] == 1


def test_trial_summary_keeps_repeats_nested_under_case() -> None:
    trials = [
        {"case_id": "a", "passed": True},
        {"case_id": "a", "passed": False},
        {"case_id": "b", "passed": True},
    ]
    summary = summarize_trials(trials)
    assert summary["case_count"] == 2
    assert summary["generation_count"] == 3
    assert summary["cases"] == {
        "a": {"passed": 1, "total": 2, "provider_errors": 0, "incomplete_generations": 0, "pass_rate": 0.5},
        "b": {"passed": 1, "total": 1, "provider_errors": 0, "incomplete_generations": 0, "pass_rate": 1.0},
    }
    assert summary["pooled_pass_rate"] == pytest.approx(2 / 3)
    assert summary["interpretation"] == "descriptive; no pooled confidence interval"


def test_trial_summary_separates_provider_and_incomplete_response_failures() -> None:
    summary = summarize_trials(
        [
            {"case_id": "a", "passed": True},
            {"case_id": "a", "passed": False, "provider_error": {"type": "Timeout"}},
            {"case_id": "a", "passed": True, "completion_status": "incomplete"},
        ]
    )
    assert summary["generation_count"] == 3
    assert summary["completed_generation_count"] == 1
    assert summary["provider_error_count"] == 1
    assert summary["incomplete_generation_count"] == 1
    assert summary["cases"]["a"]["pass_rate"] == 1.0


def test_wilson_interval_has_expected_boundary_values() -> None:
    lower, upper = wilson_interval(0, 10)
    assert lower == pytest.approx(0.0)
    assert upper == pytest.approx(0.2775, abs=0.0001)
    assert wilson_interval(0, 0) is None


def test_embedding_distances_are_descriptive_and_validate_vectors() -> None:
    assert cosine_distance([1, 0], [0, 1]) == pytest.approx(1.0)
    assert cosine_distance([1, 0], [2, 0]) == pytest.approx(0.0)
    assert pairwise_drift([[1, 0], [0, 1]])["mean_cosine_distance"] == pytest.approx(1.0)
    with pytest.raises(ValueError, match="same non-zero dimension"):
        cosine_distance([1, 0], [1])
    with pytest.raises(ValueError, match="zero vector"):
        cosine_distance([0, 0], [1, 0])


def test_azure_embeddings_need_a_single_call_cost_envelope_before_import(monkeypatch) -> None:
    real_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "litellm" or name.startswith("litellm."):
            raise AssertionError("embedding provider was imported before budget validation")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)
    with pytest.raises(ValueError, match="calls"):
        azure_embeddings(
            ["prompt line"],
            deployment="embedding-deployment",
            api_base="https://example.openai.azure.com/openai/v1/",
            api_version="2024-10-21",
            estimate=estimate_cost(input_tokens=10, output_tokens=0, calls=2),
            consent=True,
            api_key="test-key",
        )


def test_azure_embeddings_disable_sdk_retries(monkeypatch) -> None:
    calls = []

    def embedding(**kwargs):
        calls.append(kwargs)
        return {"data": [{"index": 0, "embedding": [1, 0]}], "usage": {"prompt_tokens": 1}}

    monkeypatch.setitem(sys.modules, "litellm", SimpleNamespace(embedding=embedding))
    azure_embeddings(
        ["prompt line"], deployment="embedding-deployment",
        api_base="https://example.openai.azure.com/", api_version="2024-10-21",
        estimate=estimate_cost(input_tokens=1, output_tokens=0), consent=True, api_key="test-key",
    )
    assert len(calls) == 1
    assert calls[0]["num_retries"] == 0
    assert calls[0]["max_retries"] == 0
    assert calls[0]["timeout"] == 120
