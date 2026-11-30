from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

from .harness import (
    _public_cost_estimate,
    _validate_azure_endpoint,
    _validate_cost_envelope,
    authorize_cost,
)


def cosine_distance(left: Sequence[float], right: Sequence[float]) -> float:
    if len(left) == 0 or len(left) != len(right):
        raise ValueError("vectors must have the same non-zero dimension")
    if any(
        isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)
        for value in (*left, *right)
    ):
        raise ValueError("vectors must contain finite numbers")
    left_norm = math.sqrt(sum(float(value) ** 2 for value in left))
    right_norm = math.sqrt(sum(float(value) ** 2 for value in right))
    if left_norm == 0 or right_norm == 0:
        raise ValueError("cosine distance is undefined for a zero vector")
    similarity = sum(float(a) * float(b) for a, b in zip(left, right, strict=True))
    similarity /= left_norm * right_norm
    return 1.0 - max(-1.0, min(1.0, similarity))


def pairwise_drift(vectors: Sequence[Sequence[float]]) -> dict[str, float | int | str | None]:
    distances = [
        cosine_distance(vectors[left], vectors[right])
        for left in range(len(vectors))
        for right in range(left + 1, len(vectors))
    ]
    return {
        "pair_count": len(distances),
        "mean_cosine_distance": sum(distances) / len(distances) if distances else None,
        "interpretation": "descriptive embedding distance; not correctness or contradiction",
    }


def azure_embeddings(
    texts: Sequence[str],
    *,
    deployment: str,
    api_base: str,
    api_version: str,
    estimate: dict[str, Any],
    consent: bool,
    max_cost_usd: float | None = None,
    api_key: str | None = None,
) -> dict[str, Any]:
    """Call a configured Azure embedding deployment only after explicit cost consent."""
    if isinstance(texts, str):
        raise TypeError("texts must be a sequence, not one string")
    if not texts or any(not isinstance(text, str) or not text for text in texts):
        raise ValueError("texts must be a non-empty sequence of non-empty strings")
    _validate_cost_envelope(estimate, expected_calls=1)
    approval = authorize_cost(estimate, consent=consent, max_cost_usd=max_cost_usd)
    if not isinstance(deployment, str) or not isinstance(api_version, str):
        raise TypeError("deployment and API version must be strings")
    if not deployment or not api_version:
        raise ValueError("an Azure deployment and API version are required")
    if not isinstance(api_base, str):
        raise TypeError("api_base must be a string")
    _validate_azure_endpoint(api_base)
    if api_key is None:
        import os

        api_key = os.environ.get("AZURE_API_KEY")
    if not api_key:
        raise ValueError("set AZURE_API_KEY or pass api_key for a live embedding call")

    import litellm

    response = litellm.embedding(
        model=f"azure/{deployment}",
        input=list(texts),
        api_base=api_base,
        api_version=api_version,
        api_key=api_key,
        num_retries=0,
        timeout=120,
        max_retries=0,
    )
    data = response.get("data", [])
    ordered = sorted(data, key=lambda item: item.get("index", 0))
    vectors = [item["embedding"] for item in ordered]
    if len(vectors) != len(texts):
        raise ValueError("embedding response count did not match requested text count")
    return {
        "vectors": vectors,
        "model": response.get("model"),
        "usage": response.get("usage"),
        "cost_approval": approval,
        "cost_estimate": _public_cost_estimate(estimate),
    }
