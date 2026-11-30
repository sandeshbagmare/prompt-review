from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

_ASSERTION_FIELDS = {
    "string": ("equals", "value"),
    "contains": ("contains", "value"),
    "not-contains": ("not-contains", "value"),
    "jsonschema": ("is-json", "schema"),
}

_NODE_RUNTIME_GUARD = r"""
'use strict';
function deny() {
  const error = new Error('Prompt Review blocks network and subprocess APIs in recorded-output grading');
  error.code = 'PROMPT_REVIEW_NO_EGRESS';
  throw error;
}
const net = require('node:net');
net.Socket.prototype.connect = deny;
net.connect = deny;
net.createConnection = deny;
require('node:tls').connect = deny;
const dgram = require('node:dgram');
dgram.Socket.prototype.send = deny;
dgram.Socket.prototype.connect = deny;
for (const protocol of ['node:http', 'node:https']) {
  const api = require(protocol);
  api.request = deny;
  api.get = deny;
}
require('node:http2').connect = deny;
globalThis.fetch = deny;
if (typeof globalThis.WebSocket !== 'undefined') globalThis.WebSocket = deny;
const dns = require('node:dns');
for (const api of [dns, dns.promises]) {
  for (const name of Object.getOwnPropertyNames(api)) {
    if (name.startsWith('lookup') || name.startsWith('resolve') || name === 'reverse') api[name] = deny;
  }
  for (let prototype = api.Resolver.prototype; prototype !== Object.prototype; prototype = Object.getPrototypeOf(prototype)) {
    for (const name of Object.getOwnPropertyNames(prototype)) {
      if (name.startsWith('lookup') || name.startsWith('resolve') || name === 'reverse') prototype[name] = deny;
    }
  }
}
const childProcess = require('node:child_process');
for (const name of Object.getOwnPropertyNames(childProcess)) {
  if (name.startsWith('exec') || name.startsWith('spawn') || name === 'fork') childProcess[name] = deny;
}
childProcess.ChildProcess.prototype.spawn = deny;
if (typeof process.execve === 'function') process.execve = deny;
require('node:worker_threads').Worker = deny;
require('node:module').syncBuiltinESMExports();
"""


def _no_external_schema_refs(value: Any) -> None:
    if isinstance(value, Mapping):
        for keyword in ("$ref", "$dynamicRef", "$recursiveRef"):
            ref = value.get(keyword)
            if ref is not None and (not isinstance(ref, str) or not ref.startswith("#")):
                raise ValueError("jsonschema checks may use only in-document references")
        for child in value.values():
            _no_external_schema_refs(child)
    elif isinstance(value, list):
        for child in value:
            _no_external_schema_refs(child)


def _no_executable_values(value: Any) -> None:
    if isinstance(value, str) and value.lstrip().lower().startswith(("file://", "package:")):
        raise ValueError("checks may not contain file or package references")
    if isinstance(value, Mapping):
        for child in value.values():
            _no_executable_values(child)
    elif isinstance(value, list):
        for child in value:
            _no_executable_values(child)


def normalize_checks(checks: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    if not checks:
        raise ValueError("at least one deterministic check is required")
    normalized = []
    for check in checks:
        if not isinstance(check, Mapping):
            raise TypeError("each check must be an object")
        check_type = check.get("type")
        if not isinstance(check_type, str) or check_type not in _ASSERTION_FIELDS:
            raise ValueError(f"unsupported check: {check_type!r}")
        assertion_type, value_field = _ASSERTION_FIELDS[check_type]
        expected_fields = {"type", value_field}
        if set(check) != expected_fields:
            raise ValueError(f"{check_type} check requires exactly {sorted(expected_fields)}")
        value = check[value_field]
        _no_executable_values(value)
        if check_type == "jsonschema":
            if not isinstance(value, dict):
                raise ValueError("jsonschema check requires a schema object")
            _no_external_schema_refs(value)
            try:
                json.dumps(value, allow_nan=False)
            except (TypeError, ValueError) as err:
                raise ValueError("jsonschema check must be JSON data") from err
            from jsonschema import Draft202012Validator
            from jsonschema.exceptions import SchemaError

            try:
                Draft202012Validator.check_schema(value)
            except SchemaError as err:
                raise ValueError("jsonschema check is not a valid JSON Schema") from err
        elif not isinstance(value, str):
            raise ValueError(f"{check_type} check requires a string value")
        normalized.append({"type": check_type, "assertion_type": assertion_type, "value": value})
    return normalized


def evaluate_checks(output: str, checks: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    normalized = normalize_checks(checks)
    results = []
    for check in normalized:
        if check["type"] == "string":
            passed = output == check["value"]
            reason = "output equals the expected string" if passed else "output does not equal the expected string"
        elif check["type"] == "contains":
            passed = check["value"] in output
            reason = "output contains the expected text" if passed else "output does not contain the expected text"
        elif check["type"] == "not-contains":
            passed = check["value"] not in output
            reason = "output excludes the forbidden text" if passed else "output contains forbidden text"
        else:
            passed, reason = _validate_json(output, check["value"])
        results.append({"type": check["type"], "passed": passed, "reason": reason})
    return results


def _validate_json(output: str, schema: dict[str, Any]) -> tuple[bool, str]:
    def reject_constant(value: str) -> None:
        raise ValueError(f"nonstandard JSON constant: {value}")

    try:
        value = json.loads(output, parse_constant=reject_constant)
    except ValueError:
        return False, "output is not valid JSON"
    from jsonschema import Draft202012Validator
    from referencing import Registry
    from referencing.exceptions import Unresolvable

    # An explicit empty registry denies retrieval, even if a future caller skips normalization.
    validator = Draft202012Validator(schema, registry=Registry())
    try:
        errors = list(validator.iter_errors(value))
    except Unresolvable:
        return False, "JSON schema reference cannot be resolved locally"
    return (False, "JSON does not match the supplied schema") if errors else (True, "JSON matches the supplied schema")


def build_promptfoo_config(
    trials: Sequence[Mapping[str, Any]],
    checks: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Generate an inert Promptfoo config from allowlisted checks and recorded output only."""
    normalized = normalize_checks(checks)
    assertions = [
        {"type": item["assertion_type"], "value": item["value"]}
        for item in normalized
    ]
    tests = []
    prompts = [{"raw": "prompt-review-recorded-output", "label": "recorded-output"}]
    has_empty_output = False
    for index, trial in enumerate(trials, start=1):
        if not isinstance(trial, Mapping):
            raise TypeError("each recorded trial must be an object")
        output = trial.get("raw_output")
        if not isinstance(output, str):
            raise TypeError("each recorded trial requires a string raw_output")
        test = {
            "description": f"recorded trial {index}",
            "prompts": ["recorded-output" if output else "recorded-empty"],
            "assert": assertions,
        }
        if output:
            test["providerOutput"] = output
        else:
            # Promptfoo ignores an empty providerOutput; its native echo must receive a blank prompt.
            has_empty_output = True
        tests.append(test)
    if has_empty_output:
        prompts.append({"raw": "", "label": "recorded-empty"})
    return {
        "description": "Prompt Review recorded-output assertions",
        "prompts": prompts,
        "providers": ["echo"],
        "tests": tests,
    }


def parse_promptfoo_verdicts(raw_artifact: str, expected_trials: int) -> list[dict[str, Any]]:
    """Read pinned-engine verdicts only when every generated recorded trial is identified."""
    if type(expected_trials) is not int or expected_trials < 0:
        raise ValueError("Promptfoo expected trial count must be a non-negative integer")
    try:
        artifact = json.loads(raw_artifact)
    except (TypeError, ValueError) as err:
        raise ValueError("Promptfoo artifact must be valid JSON") from err
    result = artifact.get("results") if isinstance(artifact, Mapping) else None
    rows = result.get("results") if isinstance(result, Mapping) else None
    if not isinstance(rows, list) or len(rows) != expected_trials:
        raise ValueError("Promptfoo artifact must contain exactly the expected recorded trial rows")
    check_types = {assertion: name for name, (assertion, _) in _ASSERTION_FIELDS.items()}
    verdicts = {}
    for row in rows:
        if not isinstance(row, Mapping):
            raise ValueError("Promptfoo result row must be an object")  # noqa: TRY004 - invalid decoded data
        index, passed = row.get("testIdx"), row.get("success")
        if type(index) is not int or not 0 <= index < expected_trials or index in verdicts:
            raise ValueError("Promptfoo result contains an unknown or duplicate recorded trial")
        test_case, provider = row.get("testCase"), row.get("provider")
        if (
            not isinstance(test_case, Mapping)
            or test_case.get("description") != f"recorded trial {index + 1}"
            or not isinstance(provider, Mapping)
            or provider.get("id") != "echo"
        ):
            raise ValueError("Promptfoo result does not identify a generated recorded trial")
        grading = row.get("gradingResult")
        if not isinstance(passed, bool) or not isinstance(grading, Mapping) or grading.get("pass") is not passed:
            raise ValueError("Promptfoo result has missing or inconsistent boolean verdicts")
        components = grading.get("componentResults", [])
        if not isinstance(components, list):
            raise ValueError("Promptfoo assertion results must be a list")  # noqa: TRY004 - invalid decoded data
        checks = []
        for component in components:
            if not isinstance(component, Mapping) or not isinstance(component.get("pass"), bool):
                raise ValueError("Promptfoo assertion result requires a boolean verdict")  # noqa: TRY004 - decoded data
            assertion = component.get("assertion")
            assertion_type = assertion.get("type") if isinstance(assertion, Mapping) else None
            reason = component.get("reason", "")
            if not isinstance(assertion_type, str) or assertion_type not in check_types or not isinstance(reason, str):
                raise ValueError("Promptfoo result contains an unknown or malformed assertion")
            checks.append({"type": check_types[assertion_type], "passed": component["pass"], "reason": reason})
        if passed and (not checks or not all(check["passed"] for check in checks)):
            raise ValueError("Promptfoo passing verdict requires passing assertion results")
        verdicts[index] = {"test_index": index, "passed": passed, "checks": checks}
    return [verdicts[index] for index in range(expected_trials)]


def run_promptfoo(
    trials: Sequence[Mapping[str, Any]],
    checks: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Run generated deterministic assertions and preserve Promptfoo's raw JSON artifact."""
    config = build_promptfoo_config(trials, checks)
    repository = Path(__file__).resolve().parents[2]
    cli = repository / "node_modules" / "promptfoo" / "dist" / "src" / "entrypoint.js"
    node = shutil.which("node")
    if not node or not cli.is_file():
        raise RuntimeError("Promptfoo 0.126.0 and Node.js must be installed in the project")

    with tempfile.TemporaryDirectory(prefix="prompt-review-promptfoo-") as temporary:
        workdir = Path(temporary)
        config_path = workdir / "generated-config.json"
        result_path = workdir / "promptfoo-results.json"
        guard_path = workdir / "runtime-guard.cjs"
        guard_path.write_text(_NODE_RUNTIME_GUARD, encoding="utf-8")
        config_bytes = json.dumps(config, ensure_ascii=False, allow_nan=False).encode("utf-8")
        config_path.write_bytes(config_bytes)
        isolated_env = {
            key: value
            for key, value in os.environ.items()
            if key in {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP"}
        }
        isolated_env.update(
            {
                "HOME": str(workdir),
                "USERPROFILE": str(workdir),
                "PROMPTFOO_DISABLE_TELEMETRY": "true",
                "PROMPTFOO_DISABLE_UPDATE": "true",
                "PROMPTFOO_DISABLE_TEMPLATING": "true",
                "PROMPTFOO_DISABLE_TEMPLATE_ENV_VARS": "true",
            }
        )
        completed = subprocess.run(
            [
                node,
                "--require",
                str(guard_path),
                str(cli),
                "eval",
                "--config",
                str(config_path),
                "--output",
                str(result_path),
                "--no-cache",
                "--no-share",
            ],
            cwd=workdir,
            env=isolated_env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=120,
        )
        raw_bytes = result_path.read_bytes() if result_path.exists() else b""
        if not raw_bytes:
            raise RuntimeError(f"Promptfoo failed without a JSON artifact (exit {completed.returncode})")
        return {
            "exit_code": completed.returncode,
            "raw_artifact": raw_bytes.decode("utf-8"),
            "raw_artifact_sha256": hashlib.sha256(raw_bytes).hexdigest(),
            "generated_config_sha256": hashlib.sha256(config_bytes).hexdigest(),
            "stdout": completed.stdout,
            "stderr": completed.stderr,
        }
