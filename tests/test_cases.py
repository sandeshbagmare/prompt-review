"""Reproduce the public case-series integrity checks without model or network calls."""

import hashlib
import json
from collections import Counter
from pathlib import Path

from prompt_review.apply import apply_decisions
from prompt_review.contracts import physical_lines
from prompt_review.review import findings_digest, validate_review

ROOT = Path(__file__).resolve().parents[1]


def load(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def test_frozen_public_snapshots_and_all_review_outcomes_are_retained():
    manifest_path = ROOT / "docs/case-studies/manifest.json"
    manifest = load("docs/case-studies/manifest.json")
    results = load("docs/case-studies/results.json")
    assert len(manifest["selected"]) == len(results["cases"]) == 10
    assert len({case["repository"] for case in manifest["selected"]}) == 10
    assert hashlib.sha256(manifest_path.read_bytes()).hexdigest() == results["input_manifest_sha256"]
    assert hashlib.sha256((ROOT / results["protocol_path"]).read_bytes()).hexdigest() == results["protocol_sha256"]
    totals = Counter()
    changed = 0
    for source, result in zip(manifest["selected"], results["cases"], strict=True):
        assert source["case_id"] == result["case_id"]
        raw = (ROOT / source["local_path"]).read_bytes()
        prompt = raw.decode("utf-8")
        assert hashlib.sha256(raw).hexdigest() == source["sha256"] == result["source_sha256"]
        license_info = source["license"]
        license_bytes = (ROOT / license_info["local_path"]).read_bytes()
        assert hashlib.sha256(license_bytes).hexdigest() == license_info["sha256"]
        findings = load(result["findings_path"])
        validate_review(findings, prompt)
        assert findings_digest(findings) == result["findings_sha256"]
        assert len(findings["lines"]) == len(physical_lines(prompt)) == source["physical_lines"]
        totals.update(line["verdict"] for line in findings["lines"])
        changed += findings["rewritten_prompt"] != prompt
        for choice in ("apply", "reject"):
            decisions = {
                "schema_version": "1.0", "review_id": findings["review_id"],
                "prompt_sha256": findings["prompt_sha256"], "findings_sha256": findings_digest(findings),
                "decisions": [{"suggestion_id": f"line-{line['line_number']}", "choice": choice}
                              for line in findings["lines"] if line["verdict"] in {"change", "remove"}],
            }
            candidate = apply_decisions(prompt, findings, decisions)
            assert candidate == (findings["rewritten_prompt"] if choice == "apply" else prompt)
        history = load(result["history_path"])
        assert history["review_id"] == findings["review_id"]
        assert history["prompt_sha256"] == findings["prompt_sha256"]
        assert (ROOT / result["report_path"]).is_file()
    assert sum(totals.values()) == results["physical_lines_reviewed"] == 404
    assert totals == Counter(results["total_verdict_counts"])
    assert changed == results["changed_candidate_count"] == 5
    assert results["behavioral_generations"] == results["azure_evaluation_calls"] == 0
    assert results["confirmed_behavioral_improvements"] is None
    assert results["host_model_identity"] == "unknown"
