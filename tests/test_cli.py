import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from prompt_review import cli as cli_module
from prompt_review.review import findings_digest

ROOT = Path(__file__).resolve().parents[1]


def cli(*args):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    return subprocess.run(
        [sys.executable, "-m", "prompt_review", *map(str, args)],
        cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", timeout=90, check=False,
    )


def test_mock_review_writes_separate_artifacts_and_never_edits_source(tmp_path):
    source = tmp_path / "prompt.md"
    original = b"Be helpful.\r\n\r\nReturn JSON.\r\n"
    source.write_bytes(original)
    output = tmp_path / "run"
    result = cli("review", source, "--mock", "--output", output)
    assert result.returncode == 0, result.stderr
    assert source.read_bytes() == original
    report = json.loads((output / "report.json").read_text(encoding="utf-8"))
    assert report["metadata"]["mode"] == "mock"
    assert report["findings"]["score"] is None
    assert len(report["findings"]["lines"]) == 3
    assert (output / "report.html").is_file()
    assert (output / "prompt.txt").read_bytes() == original
    assert (output / "history.json").is_file()
    assert "Unscored" in result.stdout


def test_review_requires_explicit_mode_and_refuses_existing_artifacts(tmp_path):
    source = tmp_path / "prompt.md"
    source.write_text("Do the task.", encoding="utf-8")
    result = cli("review", source, "--output", tmp_path / "missing")
    assert result.returncode != 0
    assert "--mock" in result.stderr or "config" in result.stderr.lower()
    output = tmp_path / "existing"
    output.mkdir()
    sentinel = output / "report.json"
    sentinel.write_text("preserve", encoding="utf-8")
    result = cli("review", source, "--mock", "--output", output)
    assert result.returncode != 0
    assert sentinel.read_text() == "preserve"


def test_apply_roundtrip_preserves_source_and_records_parent(tmp_path):
    source = tmp_path / "prompt.md"
    source.write_bytes(b"Be helpful.\nReturn JSON.\n")
    before = tmp_path / "before"
    assert cli("review", source, "--mock", "--output", before).returncode == 0
    report = json.loads((before / "report.json").read_text())
    findings = report["findings"]
    findings["lines"][0].update(verdict="change", replacement="Summarize the supplied text.")
    findings["rewritten_prompt"] = "Summarize the supplied text.\nReturn JSON.\n"
    report_path = tmp_path / "supplied-report.json"
    report_path.write_text(json.dumps(report), encoding="utf-8")
    decisions = tmp_path / "decisions.json"
    decisions.write_text(json.dumps({
        "schema_version": "1.0", "review_id": findings["review_id"],
        "prompt_sha256": findings["prompt_sha256"],
        "findings_sha256": findings_digest(findings),
        "decisions": [{"suggestion_id": "line-1", "choice": "apply"}],
    }))
    after = tmp_path / "after"
    result = cli("apply", source, "--report", report_path, "--decisions", decisions,
                 "--mock", "--output", after)
    assert result.returncode == 0, result.stderr
    assert source.read_bytes() == b"Be helpful.\nReturn JSON.\n"
    assert (after / "candidate.txt").read_bytes().startswith(b"Summarize")
    history = json.loads((after / "history.json").read_text())
    assert history["parent_review_id"] == findings["review_id"]
    assert (after / "report.html").is_file()


def test_mock_harness_writes_raw_promptfoo_results(tmp_path):
    source = tmp_path / "prompt.md"
    source.write_text("Return OK.")
    cases = tmp_path / "cases.json"
    cases.write_text(json.dumps({
        "cases": [{"id": "one", "input": "hello", "mock_output": "OK"}],
        "checks": [{"type": "string", "value": "OK"}],
    }))
    output = tmp_path / "eval"
    result = cli("harness", source, "--cases", cases, "--repeat", "2", "--mock",
                 "--output", output)
    assert result.returncode == 0, result.stderr
    data = json.loads((output / "harness.json").read_text(encoding="utf-8"))
    assert data["mode"] == "mock"
    assert data["summary"]["generation_count"] == 2
    assert data["promptfoo"]["exit_code"] == 0
    assert (output / "promptfoo.raw.json").is_file()
    assert hashlib.sha256((output / "promptfoo.raw.json").read_bytes()).hexdigest() == data["promptfoo"]["raw_artifact_sha256"]


def test_ci_returns_failure_for_failed_declared_check(tmp_path):
    source = tmp_path / "prompt.md"
    source.write_text("Return OK.")
    cases = tmp_path / "cases.json"
    cases.write_text(json.dumps({
        "cases": [{"input": "hello", "mock_output": "NO"}],
        "checks": [{"type": "string", "value": "OK"}],
    }))
    result = cli("ci", source, "--cases", cases, "--mock", "--output", tmp_path / "ci")
    assert result.returncode == 1, result.stderr
    assert (tmp_path / "ci" / "promptfoo.raw.json").is_file()


def test_redaction_derivative_disclosed_without_overwriting_source(tmp_path):
    source = tmp_path / "private.md"
    source.write_text("Summarize.\napi_key=abcdefghijklmnopqrstuv", encoding="utf-8")
    output = tmp_path / "redacted"
    result = cli("review", source, "--mock", "--redact", "--output", output)
    assert result.returncode == 0, result.stderr
    report = json.loads((output / "report.json").read_text(encoding="utf-8"))
    assert report["metadata"]["derivative"] is True
    assert report["metadata"]["redaction"]["original_prompt_sha256"] != report["findings"]["prompt_sha256"]
    assert "abcdefghijklmnopqrstuv" not in (output / "report.html").read_text(encoding="utf-8")
    assert "abcdefghijklmnopqrstuv" in source.read_text(encoding="utf-8")


def test_assertion_engine_failure_preserves_completed_trials(tmp_path, monkeypatch):
    cases = tmp_path / "cases.json"
    cases.write_text(json.dumps({"cases": [{"input": "hello", "mock_output": "OK"}],
                                 "checks": [{"type": "string", "value": "OK"}]}))
    args = SimpleNamespace(cases=cases, repeat=1, depth="quick", mock=True)

    def fail(*args):
        raise RuntimeError("missing engine")

    monkeypatch.setattr(cli_module, "run_promptfoo", fail)
    output = tmp_path / "retained"
    with pytest.raises(RuntimeError, match="preserved"):
        cli_module._evaluate("Return OK.", args, output)
    raw = json.loads((output / "trials.raw.json").read_text(encoding="utf-8"))
    assert raw["trials"][0]["raw_output"] == "OK"
    result = json.loads((output / "harness.json").read_text(encoding="utf-8"))
    assert result["promptfoo"]["status"] == "failed"


def test_mock_cannot_silently_enable_embedding_calls(tmp_path):
    source = tmp_path / "prompt.md"
    source.write_text("Return OK.")
    cases = tmp_path / "cases.json"
    cases.write_text(json.dumps({"cases": [{"input": "hello", "mock_output": "OK"}],
                                 "checks": [{"type": "string", "value": "OK"}]}))
    result = cli("harness", source, "--cases", cases, "--mock", "--embeddings",
                 "--output", tmp_path / "eval")
    assert result.returncode == 2
    assert "mock mode" in result.stderr.lower() and "embeddings" in result.stderr.lower()


def test_live_embedding_option_calls_only_configured_adapter(tmp_path, monkeypatch):
    from prompt_review import embeddings

    source = tmp_path / "prompt.md"
    source.write_text("Return OK.")
    cases = tmp_path / "cases.json"
    cases.write_text(json.dumps({"cases": [{"input": "hello", "mock_output": "OK"}],
                                 "checks": [{"type": "string", "value": "OK"}]}))
    config = tmp_path / "config.json"
    section = {"deployment": "configured", "api_base": "https://test.openai.azure.com",
               "api_version": "2024-10-21", "settings": {"max_tokens": 1},
               "cost_estimate": {"amount_usd": None, "status": "unknown", "calls": 1,
                                 "input_tokens": 1, "output_tokens": 1}}
    config.write_text(json.dumps({"harness": section, "embeddings": section}))
    called = []

    def generate(prompt, cases, repeats, checks, **kwargs):
        result = cli_module.run_mock(prompt, cases, repeats, checks)
        result["mode"] = "azure"
        return result

    def embed(texts, **kwargs):
        called.append((texts, kwargs))
        return {"vectors": [[1.0, 0.0] for text in texts], "model": "configured"}

    monkeypatch.setattr(cli_module, "run_azure", generate)
    monkeypatch.setattr(embeddings, "azure_embeddings", embed)
    monkeypatch.setattr(cli_module, "run_promptfoo", lambda *args: {
        "exit_code": 0, "raw_artifact": "{}", "raw_artifact_sha256": "stub"})
    monkeypatch.setattr(cli_module, "parse_promptfoo_verdicts", lambda *args: [
        {"test_index": 0, "passed": True, "checks": [{"type": "string", "passed": True}]}])
    output = tmp_path / "embedded"
    code = cli_module.main(["harness", str(source), "--cases", str(cases), "--config", str(config),
                            "--approve-cost", "--embeddings", "--output", str(output)])
    assert code == 0
    assert len(called) == 1 and called[0][1]["deployment"] == "configured"
    assert called[0][0] == ["OK"]
    artifact = json.loads((output / "harness.json").read_text(encoding="utf-8"))
    assert artifact["embeddings"]["enabled"] is True
    assert artifact["embeddings"]["pair_count"] == 0


def test_failed_paid_review_retains_screened_raw_artifact(tmp_path, monkeypatch):
    from prompt_review import review

    source = tmp_path / "prompt.md"
    source.write_text("Return OK.")
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"cost_estimate": {"amount_usd": None, "status": "unknown"}}))

    def fail(*args, **kwargs):
        raise review.ReviewFailed("invalid response", artifact={
            "mode": "azure", "provider_calls": 2,
            "attempts": [{"status": "invalid", "raw_output": "not json"}],
        })

    monkeypatch.setattr(review, "review_prompt", fail)
    output = tmp_path / "failed"
    code = cli_module.main(["review", str(source), "--config", str(config), "--approve-cost",
                            "--output", str(output)])
    assert code == 2
    artifact = json.loads((output / "review.raw.json").read_text(encoding="utf-8"))
    assert artifact["status"] == "failed" and artifact["provider_calls"] == 2
    assert artifact["attempts"][0]["raw_output"] == "not json"
    assert not (output / "report.html").exists()


def test_community_verdict_is_authoritative_over_local_precheck(tmp_path, monkeypatch):
    cases = tmp_path / "cases.json"
    cases.write_text(json.dumps({"cases": [{"input": "hello", "mock_output": "OK"}],
                                 "checks": [{"type": "string", "value": "OK"}]}))
    args = SimpleNamespace(cases=cases, repeat=1, depth="quick", mock=True)
    monkeypatch.setattr(cli_module, "run_promptfoo", lambda *args: {
        "exit_code": 100, "raw_artifact": "{}", "raw_artifact_sha256": "stub"})
    monkeypatch.setattr(cli_module, "parse_promptfoo_verdicts", lambda *args: [
        {"test_index": 0, "passed": False, "checks": [{"type": "string", "passed": False}]}])
    result = cli_module._evaluate("Return OK.", args, tmp_path / "engine")
    assert result["trials"][0]["prechecks"][0]["passed"] is True
    assert result["trials"][0]["checks"][0]["passed"] is False
    assert result["summary"]["pooled_pass_rate"] == 0
    assert result["assertion_engine"] == "promptfoo 0.126.0"
