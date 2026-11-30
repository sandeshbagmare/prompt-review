"""Small, deliberately incomplete data-preflight tripwires (E007; R15)."""

from __future__ import annotations

import hashlib
import re
from typing import Any


class SensitiveDataFound(ValueError):
    """The input must be locally reviewed or redacted before transmission."""


_SECRET_PATTERNS = (
    re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----[\s\S]*?(?:"
               r"-----END (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----|\Z)"),
    re.compile(r"\b(?:sk-(?:proj-)?[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9_]{20,}|"
               r"github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16})\b"),
    re.compile(r"(?i)\b(?:api[_ -]?key|client[_ -]?secret|access[_ -]?token|refresh[_ -]?token|"
               r"auth[_ -]?token|password|passwd)\b[\"']?\s*[:=]\s*(?:"
               r'"(?P<double>(?:\\.|[^"\\\r\n]){8,})(?:"|(?=\r|\n|\Z))|'
               r"'(?P<single>(?:\\.|[^'\\\r\n]){8,})(?:'|(?=\r|\n|\Z))|"
               r"(?P<bare>[^\s\"'<>$]{8,}))"),
    re.compile(r"(?i)\b(?:Bearer|Basic)\s+[A-Za-z0-9_./+\-=]{12,}"),
)
_PII_PATTERNS = (
    re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b"),
    re.compile(r"(?<!\d)(?:\+\d{1,3}[ -]?)?\(?\d{3}\)?[ -]\d{3}[ -]\d{4}(?!\d)"),
)
_INJECTION = re.compile(
    r"(?i)ignore (?:all |the )?(?:previous|prior|above) instructions|"
    r"<\/?(?:system|developer)>|(?:reveal|print|read|exfiltrate) (?:the |your )?"
    r"(?:api[ _-]?key|secret|password)"
)
_PLACEHOLDERS = frozenset({"YOUR_API_KEY", "YOUR_SECRET", "YOUR_PASSWORD", "REPLACE_ME"})


def _sensitive_spans(prompt: str) -> list[tuple[int, int, str]]:
    spans = []
    for kind, patterns in (("secret", _SECRET_PATTERNS), ("pii", _PII_PATTERNS)):
        for pattern in patterns:
            for match in pattern.finditer(prompt):
                literal = next((value for value in match.groupdict().values() if value), None)
                if kind == "secret" and literal is not None and (
                    literal in _PLACEHOLDERS
                    or re.fullmatch(r"\$\{[A-Z][A-Z0-9_]*\}|<[A-Z][A-Z0-9_]*>", literal)
                ):
                    continue
                spans.append((match.start(), match.end(), kind))
    return spans


def scan_prompt(prompt: str) -> dict[str, Any]:
    """Return value-free warning locations; this is not a complete secret/PII audit."""
    if not isinstance(prompt, str):
        raise TypeError("prompt must be a string")
    locations = _sensitive_spans(prompt)
    locations.extend((m.start(), m.end(), "injection") for m in _INJECTION.finditer(prompt))
    warnings = [
        {"kind": kind, "line_number": len(re.findall(r"\r\n|\r|\n", prompt[:start])) + 1}
        for start, _, kind in sorted(set(locations))
    ]
    return {
        "likely_secrets": any(warning["kind"] == "secret" for warning in warnings),
        "warnings": warnings,
        "interpretation": "heuristic tripwires only; absence of a warning does not establish safety",
    }


def require_safe_to_send(prompt: str) -> dict[str, Any]:
    summary = scan_prompt(prompt)
    if summary["likely_secrets"]:
        raise SensitiveDataFound(
            "Likely credential material detected. Review or redact locally before provider calls."
        )
    return summary


def redact_prompt(prompt: str) -> tuple[str, dict[str, Any]]:
    """Redact matched secrets and PII, retaining physical line count and a derivative record."""
    scan_prompt(prompt)
    merged: list[list[int]] = []
    for start, end, _ in sorted(_sensitive_spans(prompt)):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    derivative = prompt
    for start, end in reversed(merged):
        separators = re.findall(r"\r\n|\r|\n", prompt[start:end])
        replacement = "[REDACTED]" + "".join(separators)
        derivative = derivative[:start] + replacement + derivative[end:]
    return derivative, {
        "derivative": bool(merged),
        "redacted_span_count": len(merged),
        "original_prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        "transmitted_prompt_sha256": hashlib.sha256(derivative.encode("utf-8")).hexdigest(),
        "interpretation": "pattern-based redaction; review the derivative locally before use",
    }
