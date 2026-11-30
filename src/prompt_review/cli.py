"""Local artifact workflow; model/provider work is delegated to validated adapters."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from .harness import authorize_cost, run_azure, run_mock
from .promptfoo_bridge import parse_promptfoo_verdicts, run_promptfoo
from .render import render_report
from .stats import summarize_trials


def _json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise TypeError(f"{path.name} must contain a JSON object")
    return value


def _write_json(path: Path, data: dict) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")


def _text(path: Path) -> str:
    text = path.read_bytes().decode("utf-8")
    if not text.strip():
        raise ValueError("prompt must contain non-whitespace UTF-8 text")
    return text


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _output(path: Path | None) -> Path:
    if path is None:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        path = Path("runs") / f"{stamp}-{uuid4().hex[:8]}"
    if path.exists() and any(path.iterdir()):
        raise ValueError("output directory must be empty; previous artifacts are preserved")
    path.mkdir(parents=True, exist_ok=True)
    return path


def _config(args, section: str) -> dict:
    if not args.config:
        return {}
    config = _json(args.config)
    config = config.get(section, config)
    if not isinstance(config, dict):
        raise TypeError(f"config {section} section must be an object")
    if args.max_cost_usd is not None:
        config = {**config, "max_cost_usd": args.max_cost_usd}
    return config


def _preflight_pipeline(args, *, review: bool, harness_count: int = 0) -> None:
    if args.mock:
        if args.embeddings:
            raise ValueError("Mock mode cannot enable embeddings")
        return
    if args.embeddings and not harness_count:
        raise ValueError("--embeddings requires a declared --cases suite")
    configs = ([_config(args, "review")] if review and not args.findings else [])
    configs += [_config(args, "harness")] * harness_count
    if args.embeddings:
        configs += [_config(args, "embeddings")] * harness_count
    if not configs:
        return
    if not args.config:
        raise ValueError("choose --mock, supply --findings, or provide a live --config")
    amounts = [config.get("cost_estimate", {}).get("amount_usd") for config in configs]
    estimate = {
        "amount_usd": sum(amounts) if all(x is not None for x in amounts) else None,
        "status": "estimated" if all(x is not None for x in amounts) else "unknown",
    }
    authorize_cost(estimate, consent=args.approve_cost, max_cost_usd=args.max_cost_usd)


def _evaluate(prompt: str, args, folder: Path) -> dict:
    suite = _json(args.cases)
    cases, checks = suite.get("cases", []), suite.get("checks", [])
    repeats = args.repeat if args.repeat is not None else (5 if args.depth == "full" else 1)
    if args.mock:
        result = run_mock(prompt, cases, repeats, checks)
    else:
        from .safety import require_safe_to_send

        require_safe_to_send(prompt + "\n" + json.dumps(cases, ensure_ascii=False))
        config = _config(args, "harness")
        result = run_azure(
            prompt, cases, repeats, checks,
            deployment=config.get("deployment", ""), api_base=config.get("api_base", ""),
            api_version=config.get("api_version", ""),
            cost_estimate=config.get("cost_estimate", {}), consent=args.approve_cost,
            max_cost_usd=config.get("max_cost_usd"), settings=config.get("settings"),
        )
    folder.mkdir(parents=True, exist_ok=True)
    _write_json(folder / "trials.raw.json", result)
    if getattr(args, "embeddings", False):
        from .embeddings import azure_embeddings, pairwise_drift
        from .safety import require_safe_to_send

        usable = [trial for trial in result["trials"] if trial.get("completion_status") == "complete"
                  and isinstance(trial.get("raw_output"), str) and trial["raw_output"]]
        if usable:
            config = _config(args, "embeddings")
            try:
                require_safe_to_send("\n".join(trial["raw_output"] for trial in usable))
                data = azure_embeddings(
                    [trial["raw_output"] for trial in usable],
                    deployment=config.get("deployment", ""), api_base=config.get("api_base", ""),
                    api_version=config.get("api_version", ""),
                    estimate=config.get("cost_estimate", {}), consent=args.approve_cost,
                    max_cost_usd=config.get("max_cost_usd"),
                )
            except Exception as err:  # noqa: BLE001 - retain previously completed provider trials
                result["embeddings"] = {"enabled": True, "status": "failed",
                                        "error_type": type(err).__name__}
                _write_json(folder / "harness.json", result)
                raise RuntimeError("Embedding step failed; raw trials are preserved") from None
            by_case: dict[str, list] = {}
            for trial, vector in zip(usable, data["vectors"], strict=True):
                by_case.setdefault(trial["case_id"], []).append(vector)
            drift = {key: pairwise_drift(vectors) for key, vectors in by_case.items()}
            result["embeddings"] = {
                "enabled": True, **data, "trial_ids": [trial["trial_id"] for trial in usable],
                "cases": drift, "pair_count": sum(item["pair_count"] for item in drift.values()),
                "interpretation": "Within-case output drift only; not correctness or contradiction.",
            }
        else:
            result["embeddings"] = {"enabled": True, "status": "not-run",
                                    "reason": "No complete nonempty outputs to embed."}
    complete = [trial for trial in result["trials"] if isinstance(trial.get("raw_output"), str)]
    if complete:
        try:
            engine = run_promptfoo(complete, checks)
            raw = engine.pop("raw_artifact")
            (folder / "promptfoo.raw.json").write_bytes(raw.encode("utf-8"))
            engine["raw_artifact_path"] = "promptfoo.raw.json"
            verdicts = parse_promptfoo_verdicts(raw, len(complete))
            for trial, verdict in zip(complete, verdicts, strict=True):
                trial["prechecks"] = trial["checks"]
                trial["checks"] = verdict["checks"]
                trial["passed"] = (verdict["passed"] and trial.get("completion_status") == "complete"
                                   and trial.get("provider_error") is None)
            result["summary"] = summarize_trials(result["trials"])
            result["assertion_engine"] = "promptfoo 0.126.0"
        except Exception as err:  # noqa: BLE001 - preserve trials on subprocess/adapter failures
            result["promptfoo"] = {"status": "failed", "error_type": type(err).__name__}
            if (folder / "promptfoo.raw.json").is_file():
                result["promptfoo"]["raw_artifact_path"] = "promptfoo.raw.json"
            _write_json(folder / "harness.json", result)
            raise RuntimeError("Assertion engine failed; raw trials are preserved in the output directory") from None
        result["promptfoo"] = engine
    else:
        result["promptfoo"] = {"status": "not-run", "reason": "No recorded output to grade."}
    _write_json(folder / "harness.json", result)
    return result


def _save_review(prompt: str, findings: dict, metadata: dict, folder: Path, parent=None) -> None:
    (folder / "prompt.txt").write_bytes(prompt.encode("utf-8"))
    (folder / "rewrite.txt").write_bytes(findings["rewritten_prompt"].encode("utf-8"))
    _write_json(folder / "findings.json", findings)
    _write_json(folder / "report.json", {"schema_version": "1.0", "findings": findings,
                                       "metadata": metadata})
    history = {"review_id": findings["review_id"], "prompt_sha256": _digest(prompt),
               "parent_review_id": parent, "mode": metadata.get("mode"),
               "created_at": datetime.now(timezone.utc).isoformat()}
    _write_json(folder / "history.json", history)
    render_report(findings, folder / "report.html", metadata)
    score = findings["score"]
    label = "Unscored" if score is None else f"{score:.1f}/10 (static index)"
    print(f"{label}; {len(findings['lines'])} lines; mode={metadata.get('mode', 'unknown')}")
    print(f"Report: {(folder / 'report.html').resolve()}")


def _invoke_review(prompt: str, args, folder: Path, supplied: dict | None = None) -> tuple[dict, dict]:
    from .review import ReviewFailed, review_prompt

    start = time.monotonic()
    try:
        findings, metadata = review_prompt(
            prompt, mock=args.mock, supplied=supplied,
            config=None if args.mock or supplied is not None else _config(args, "review"),
            consent=args.approve_cost,
        )
    except ReviewFailed as err:
        _write_json(folder / "review.raw.json", {**err.artifact, "status": "failed"})
        raise
    metadata["latency_seconds"] = time.monotonic() - start
    _write_json(folder / "review.raw.json", {
        "status": "validated", "mode": metadata.get("mode"),
        "provider_calls": metadata.get("provider_calls"), "attempts": metadata.get("attempts", []),
    })
    return findings, metadata


def _review(args) -> int:

    prompt = _text(args.prompt)
    supplied = _json(args.findings) if args.findings else None
    redaction = None
    if args.redact:
        from .safety import redact_prompt

        prompt, redaction = redact_prompt(prompt)
    _preflight_pipeline(args, review=True, harness_count=int(bool(args.cases)))
    folder = _output(args.output)
    findings, metadata = _invoke_review(prompt, args, folder, supplied)
    if redaction is not None:
        metadata["redaction"] = redaction
        metadata["original_prompt_sha256"] = redaction["original_prompt_sha256"]
        metadata["transmitted_prompt_sha256"] = (
            redaction["transmitted_prompt_sha256"] if metadata.get("provider_calls") else None
        )
        metadata["derivative"] = redaction["derivative"]
    if args.cases:
        metadata["harness"] = _evaluate(prompt, args, folder / "evaluation")
    _save_review(prompt, findings, metadata, folder)
    return 0


def _apply(args) -> int:
    from .apply import apply_decisions

    prompt = _text(args.prompt)
    original_report = _json(args.report)
    original = original_report.get("findings", original_report)
    candidate = apply_decisions(prompt, original, _json(args.decisions))
    _preflight_pipeline(args, review=True, harness_count=2 * int(bool(args.cases)))
    folder = _output(args.output)
    (folder / "candidate.txt").write_bytes(candidate.encode("utf-8"))
    findings, metadata = _invoke_review(
        candidate, args, folder, _json(args.findings) if args.findings else None,
    )
    metadata["comparison"] = {"original_score": original["score"],
                              "candidate_score": findings["score"]}
    metadata["parent_review_id"] = original["review_id"]
    if args.cases:
        metadata["baseline_harness"] = _evaluate(prompt, args, folder / "original-evaluation")
        metadata["harness"] = _evaluate(candidate, args, folder / "candidate-evaluation")
        metadata["comparison"]["interpretation"] = (
            "Identical tests/settings; descriptive case results. Mock fixtures do not measure improvements."
        )
    _save_review(candidate, findings, metadata, folder, parent=original["review_id"])
    return 0


def _harness(args) -> int:
    prompt = _text(args.prompt)
    _preflight_pipeline(args, review=False, harness_count=1)
    folder = _output(args.output)
    result = _evaluate(prompt, args, folder)
    print(json.dumps(result["summary"], indent=2))
    if args.command == "ci":
        trials = result["trials"]
        engine_ok = result.get("promptfoo", {}).get("exit_code") == 0
        return 0 if trials and all(t["passed"] for t in trials) and engine_ok else 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="prompt-review")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("review", "apply", "harness", "ci"):
        command = sub.add_parser(name)
        command.add_argument("prompt", type=Path)
        command.add_argument("--output", type=Path)
        mode = command.add_mutually_exclusive_group()
        mode.add_argument("--mock", action="store_true")
        mode.add_argument("--findings", type=Path, help="Host-produced validated review JSON")
        command.add_argument("--config", type=Path)
        command.add_argument("--approve-cost", action="store_true")
        command.add_argument("--max-cost-usd", type=float)
        command.add_argument("--embeddings", action="store_true",
                             help="Explicitly enable the configured Azure embedding adapter")
        command.add_argument("--cases", type=Path, required=name in ("harness", "ci"))
        command.add_argument("--repeat", type=int)
        command.add_argument("--depth", choices=("quick", "full"), default="quick")
        if name == "review":
            command.add_argument("--redact", action="store_true",
                                 help="Review an explicitly redacted derivative; keep source intact")
        if name == "apply":
            command.add_argument("--report", type=Path, required=True)
            command.add_argument("--decisions", type=Path, required=True)
        command.set_defaults(handler={"review": _review, "apply": _apply,
                                      "harness": _harness, "ci": _harness}[name])
    args = parser.parse_args(argv)
    try:
        return args.handler(args)
    except (ValueError, TypeError, OSError, RuntimeError) as err:
        print(f"prompt-review: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
