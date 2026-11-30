from __future__ import annotations

import hashlib
import math
import os
from collections.abc import Mapping, Sequence
from typing import Any
from urllib.parse import urlsplit

from .promptfoo_bridge import evaluate_checks, normalize_checks
from .stats import summarize_trials


class CostApprovalRequired(RuntimeError):
    pass


class CostLimitExceeded(RuntimeError):
    pass


class MalformedProviderResponse(ValueError):
    pass


_AZURE_ENDPOINT_SUFFIXES = (
    ".openai.azure.com",
    ".cognitiveservices.azure.com",
    ".services.ai.azure.com",
    ".openai.azure.us",
    ".cognitiveservices.azure.us",
    ".services.ai.azure.us",
    ".openai.azure.cn",
    ".cognitiveservices.azure.cn",
    ".services.ai.azure.cn",
)


def _validate_azure_endpoint(api_base: str) -> None:
    try:
        parsed = urlsplit(api_base)
        port = parsed.port
    except ValueError as err:
        raise ValueError("api_base must be a valid Azure HTTPS endpoint") from err
    hostname = parsed.hostname or ""
    if (
        parsed.scheme != "https"
        or not hostname
        or parsed.username is not None
        or parsed.password is not None
        or port not in (None, 443)
        or parsed.query
        or parsed.fragment
        or not hostname.endswith(_AZURE_ENDPOINT_SUFFIXES)
    ):
        raise ValueError("api_base must be an Azure HTTPS endpoint without URL credentials or query data")


def estimate_cost(
    *,
    input_tokens: int,
    output_tokens: int,
    input_cost_per_1k: float | None = None,
    output_cost_per_1k: float | None = None,
    pricing_source: str | None = None,
    pricing_date: str | None = None,
    calls: int = 1,
) -> dict[str, Any]:
    for name, value in (("input_tokens", input_tokens), ("output_tokens", output_tokens), ("calls", calls)):
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeError(f"{name} must be an integer")
        if value < 0:
            raise ValueError(f"{name} must be a non-negative integer")
    rates = (input_cost_per_1k, output_cost_per_1k)
    if any(
        rate is not None
        and (isinstance(rate, bool) or not isinstance(rate, (int, float)))
        for rate in rates
    ):
        raise TypeError("token rates must be numeric")
    if any(rate is not None and (not math.isfinite(rate) or rate < 0) for rate in rates):
        raise ValueError("token rates must be non-negative finite amounts")
    if any(rate is None for rate in rates):
        return {
            "amount_usd": None,
            "status": "unknown",
            "input_tokens": input_tokens * calls,
            "output_tokens": output_tokens * calls,
            "calls": calls,
            "pricing_source": pricing_source,
            "pricing_date": pricing_date,
        }
    if not pricing_source or not pricing_date:
        raise ValueError("known token rates require a pricing source and date")
    amount = input_tokens * float(input_cost_per_1k) + output_tokens * float(output_cost_per_1k)
    amount = amount * calls / 1000
    return {
        "amount_usd": amount,
        "status": "estimated",
        "input_tokens": input_tokens * calls,
        "output_tokens": output_tokens * calls,
        "calls": calls,
        "pricing_source": pricing_source,
        "pricing_date": pricing_date,
    }


def authorize_cost(
    estimate: Mapping[str, Any], *, consent: bool, max_cost_usd: float | None = None
) -> dict[str, Any]:
    """Gate a caller-supplied estimate; this is not a provider billing guarantee."""
    if not isinstance(consent, bool):
        raise TypeError("consent must be a boolean")
    if max_cost_usd is not None:
        if isinstance(max_cost_usd, bool) or not isinstance(max_cost_usd, (int, float)):
            raise TypeError("max_cost_usd must be numeric")
        if not math.isfinite(max_cost_usd) or max_cost_usd < 0:
            raise ValueError("max_cost_usd must be a non-negative finite amount")
    if not isinstance(estimate, Mapping):
        raise TypeError("estimate must be a mapping")
    amount = estimate.get("amount_usd")
    if amount is None:
        if estimate.get("status") != "unknown":
            raise ValueError("an unknown cost must be explicitly labeled unknown")
        if not consent:
            raise CostApprovalRequired("explicit user consent is required before provider calls")
        if max_cost_usd is not None:
            raise CostLimitExceeded("unknown cost prevents enforcing the configured estimate cap")
        return {"approved": True, "amount_usd": None, "status": "unknown"}
    if amount is not None:
        if not isinstance(amount, (int, float)) or isinstance(amount, bool) or not math.isfinite(amount) or amount < 0:
            raise ValueError("cost estimate amount_usd must be null or a non-negative finite amount")
        if estimate.get("status") != "estimated":
            raise ValueError("known costs must be labeled estimated")
        if max_cost_usd is not None and amount > max_cost_usd:
            raise CostLimitExceeded("estimated cost exceeds the configured estimate cap")
    if not consent:
        raise CostApprovalRequired("explicit user consent is required before provider calls")
    return {"approved": True, "amount_usd": amount, "status": estimate.get("status")}


def _validate_cost_envelope(
    estimate: Mapping[str, Any], *, expected_calls: int, max_output_tokens_per_call: int | None = None
) -> None:
    if not isinstance(estimate, Mapping):
        raise TypeError("cost estimate must be a mapping")
    if estimate.get("calls") != expected_calls:
        raise ValueError("cost estimate calls must equal the requested case and repeat count")
    for token_field in ("input_tokens", "output_tokens"):
        token_count = estimate.get(token_field)
        if isinstance(token_count, bool) or not isinstance(token_count, int):
            raise TypeError(f"cost estimate {token_field} must be an integer")
        if token_count < 0:
            raise ValueError(f"cost estimate {token_field} must be non-negative")
    if (
        max_output_tokens_per_call is not None
        and estimate["output_tokens"] < max_output_tokens_per_call * expected_calls
    ):
        raise ValueError("output token estimate must cover the configured maximum for every call")


def _public_cost_estimate(estimate: Mapping[str, Any]) -> dict[str, Any]:
    fields = ("amount_usd", "status", "input_tokens", "output_tokens", "calls", "pricing_source", "pricing_date")
    return {field: estimate.get(field) for field in fields}


def _record_azure_response(
    trial: dict[str, Any], response: Any, checks: Sequence[Mapping[str, Any]]
) -> None:
    choices = getattr(response, "choices", None)
    if not isinstance(choices, Sequence) or isinstance(choices, str) or not choices:
        raise MalformedProviderResponse("response requires a non-empty choices sequence")
    choice = choices[0]
    message = getattr(choice, "message", None)
    if message is None or not hasattr(message, "content"):
        raise MalformedProviderResponse("response choice requires message content")
    content = message.content
    refusal = getattr(message, "refusal", None)
    if content is not None and not isinstance(content, str):
        raise MalformedProviderResponse("text response content must be a string or null")
    if refusal is not None and not isinstance(refusal, str):
        raise MalformedProviderResponse("response refusal must be a string or null")
    trial["raw_output"] = content
    trial["refusal"] = refusal
    trial["provider_model"] = getattr(response, "model", None)
    trial["system_fingerprint"] = getattr(response, "system_fingerprint", None)
    trial["finish_reason"] = getattr(choice, "finish_reason", None)
    provider_fields = getattr(choice, "provider_specific_fields", None)
    native_finish_reason = provider_fields.get("native_finish_reason") if isinstance(provider_fields, Mapping) else None
    if native_finish_reason is not None:
        trial["native_finish_reason"] = native_finish_reason
    usage = getattr(response, "usage", None)
    usage = usage.model_dump() if hasattr(usage, "model_dump") else usage
    if not isinstance(usage, Mapping) or any(
        isinstance(usage.get(field), bool)
        or not isinstance(usage.get(field), int)
        or usage[field] < 0
        for field in ("prompt_tokens", "completion_tokens")
    ):
        raise MalformedProviderResponse("response requires non-negative input and output token usage")
    trial["usage"] = dict(usage)
    normal_native_reasons = {"stop", "stop_sequence", "end_turn", "completed"}
    native_finish_is_complete = native_finish_reason is None or (
        isinstance(native_finish_reason, str) and native_finish_reason.lower() in normal_native_reasons
    )
    trial["completion_status"] = (
        "complete"
        if trial["finish_reason"] == "stop" and native_finish_is_complete and content is not None and not refusal
        else "incomplete"
    )
    if content is not None and not refusal:
        trial["checks"] = evaluate_checks(content, checks)
        trial["passed"] = trial["completion_status"] == "complete" and all(
            result["passed"] for result in trial["checks"]
        )


def _validated_cases(cases: Sequence[Mapping[str, Any]], *, mock: bool) -> list[tuple[str, str, str | None]]:
    if not cases:
        raise ValueError("at least one case is required")
    validated = []
    case_ids = set()
    for index, case in enumerate(cases, start=1):
        if not isinstance(case, Mapping):
            raise TypeError("each case must be an object")
        case_id = case.get("id", f"case-{index}")
        case_input = case.get("input")
        output = case.get("mock_output") if mock else None
        if not isinstance(case_id, (str, int)) or isinstance(case_id, bool):
            raise TypeError("case id must be a string or integer")
        case_id = str(case_id)
        if case_id in case_ids:
            raise ValueError("case ids must be unique")
        case_ids.add(case_id)
        if not isinstance(case_input, str):
            raise TypeError("each case requires a string input")
        if mock and not isinstance(output, str):
            raise TypeError("each case requires a string mock_output")
        validated.append((case_id, case_input, output))
    return validated


def run_mock(
    prompt: str,
    cases: Sequence[Mapping[str, Any]],
    repeats: int,
    checks: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Evaluate fixed fixture outputs without importing or calling any provider."""
    if not isinstance(prompt, str):
        raise TypeError("prompt must be a string")
    if isinstance(repeats, bool) or not isinstance(repeats, int):
        raise TypeError("repeats must be an integer")
    if repeats < 1:
        raise ValueError("repeats must be a positive integer")
    validated_cases = _validated_cases(cases, mock=True)
    normalize_checks(checks)

    trials = []
    for case_index, (case_id, case_input, output) in enumerate(validated_cases, start=1):
        assert output is not None
        for repeat in range(1, repeats + 1):
            check_results = evaluate_checks(output, checks)
            trials.append(
                {
                    "trial_id": f"case-{case_index}-repeat-{repeat}",
                    "case_id": str(case_id),
                    "repeat": repeat,
                    "input": case_input,
                    "raw_output": output,
                    "checks": check_results,
                    "passed": all(result["passed"] for result in check_results),
                    "provider_error": None,
                    "completion_status": "complete",
                    "fixture_mode": "same recorded fixture reused; not independent generations",
                }
            )

    return {
        "mode": "mock",
        "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        "trials": trials,
        "summary": summarize_trials(trials),
        "cost": {"amount_usd": None, "status": "not-applicable"},
        "embeddings": {"enabled": False},
    }


def run_azure(
    prompt: str,
    cases: Sequence[Mapping[str, Any]],
    repeats: int,
    checks: Sequence[Mapping[str, Any]],
    *,
    deployment: str,
    api_base: str,
    api_version: str,
    cost_estimate: Mapping[str, Any],
    consent: bool,
    max_cost_usd: float | None = None,
    api_key: str | None = None,
    settings: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Run fresh Azure trials via LiteLLM after explicit cost consent."""
    if not isinstance(prompt, str):
        raise TypeError("prompt must be a string")
    if not isinstance(api_base, str):
        raise TypeError("api_base must be a string")
    if not isinstance(deployment, str) or not isinstance(api_version, str):
        raise TypeError("deployment and API version must be strings")
    if not deployment or not api_version:
        raise ValueError("Azure deployment and API version are required")
    _validate_azure_endpoint(api_base)
    if isinstance(repeats, bool) or not isinstance(repeats, int):
        raise TypeError("repeats must be an integer")
    if repeats < 1:
        raise ValueError("repeats must be a positive integer")
    validated_cases = _validated_cases(cases, mock=False)
    normalize_checks(checks)
    expected_calls = len(validated_cases) * repeats
    if settings is not None and not isinstance(settings, Mapping):
        raise TypeError("settings must be a mapping")
    generation_settings = dict(settings or {})
    allowed_settings = {
        "temperature",
        "top_p",
        "max_tokens",
        "seed",
        "frequency_penalty",
        "presence_penalty",
        "logprobs",
        "top_logprobs",
        "response_format",
    }
    if set(generation_settings) - allowed_settings:
        raise ValueError("settings contain unsupported or routing fields")
    max_tokens = generation_settings.get("max_tokens")
    if isinstance(max_tokens, bool) or not isinstance(max_tokens, int):
        raise TypeError("settings.max_tokens is required to bound estimated output cost")
    if max_tokens < 1:
        raise ValueError("settings.max_tokens must be positive")
    _validate_cost_envelope(
        cost_estimate,
        expected_calls=expected_calls,
        max_output_tokens_per_call=max_tokens,
    )
    approval = authorize_cost(cost_estimate, consent=consent, max_cost_usd=max_cost_usd)
    if api_key is None:
        api_key = os.environ.get("AZURE_API_KEY")
    if not api_key:
        raise ValueError("set AZURE_API_KEY or pass api_key for live Azure inference")

    import litellm

    trials = []
    for case_index, (case_id, case_input, _) in enumerate(validated_cases, start=1):
        for repeat in range(1, repeats + 1):
            trial: dict[str, Any] = {
                "trial_id": f"case-{case_index}-repeat-{repeat}",
                "case_id": str(case_id),
                "repeat": repeat,
                "input": case_input,
                "raw_output": None,
                "checks": [],
                "passed": False,
                "provider_error": None,
                "completion_status": "error",
                "requested_settings": generation_settings,
            }
            try:
                response = litellm.completion(
                    model=f"azure/{deployment}",
                    api_base=api_base,
                    api_version=api_version,
                    api_key=api_key,
                    messages=[{"role": "system", "content": prompt}, {"role": "user", "content": case_input}],
                    num_retries=0,
                    timeout=120,
                    max_retries=0,
                    retry_policy={"DefaultRetries": 0},
                    fallbacks=[],
                    context_window_fallback_dict={},
                    **generation_settings,
                )
            except Exception as err:  # noqa: BLE001 - provider adapter exceptions vary by deployment
                trial["provider_error"] = {"type": type(err).__name__}
            else:
                try:
                    _record_azure_response(trial, response, checks)
                except MalformedProviderResponse:
                    trial["provider_error"] = {"type": "MalformedProviderResponse"}
            trials.append(trial)

    return {
        "mode": "azure",
        "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        "deployment": deployment,
        "api_base": api_base,
        "api_version": api_version,
        "requested_settings": generation_settings,
        "cost_estimate": _public_cost_estimate(cost_estimate),
        "cost_approval": approval,
        "trials": trials,
        "summary": summarize_trials(trials),
        "embeddings": {"enabled": False},
    }
