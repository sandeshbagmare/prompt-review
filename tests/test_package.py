"""Host package contracts; native validation is recorded separately."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]


def frontmatter(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n")
    _, metadata, body = text.split("---", 2)
    return yaml.safe_load(metadata), body


def test_claude_manifest_and_local_marketplace_are_consistent() -> None:
    manifest = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
    marketplace = json.loads(
        (ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8")
    )
    assert manifest["name"] == "prompt-review"
    assert manifest["version"] == "0.1.0"
    assert "hooks" not in manifest
    assert "mcpServers" not in manifest
    assert marketplace["plugins"] == [{"name": "prompt-review", "source": "./"}]
    assert marketplace["owner"]["name"]
    assert not (ROOT / "plugin.json").exists()
    assert not (ROOT / "hooks/hooks.json").exists()


@pytest.mark.parametrize("name", ["review", "apply"])
def test_claude_skills_are_explicit_and_do_not_grant_shell_permissions(name: str) -> None:
    metadata, body = frontmatter(ROOT / "skills" / name / "SKILL.md")
    assert metadata["name"] == name
    assert metadata["description"]
    assert metadata["disable-model-invocation"] is True
    assert metadata["context"] == "fork"
    assert metadata["background"] is False
    assert "allowed-tools" not in metadata
    assert "TASKS.md" in body and "PROGRESS.md" in body and "CONTEXT.md" in body
    assert "prompt_review" in body
    assert "cost" in body.lower()


def test_review_protocol_uses_pinned_references_and_validated_data() -> None:
    _, body = frontmatter(ROOT / "skills/review/SKILL.md")
    for relative in (
        "../../vendor/community/prompt-engineering-patterns/SKILL.md",
        "../../vendor/community/prompt-engineering-patterns/references/details.md",
        "../../vendor/community/llm-evaluation/SKILL.md",
        "../../vendor/community/llm-evaluation/references/details.md",
        "../../schemas/findings.schema.json",
        "../../docs/evidence.md",
    ):
        assert relative in body
        assert (ROOT / "skills/review" / relative).resolve().is_file()
    assert "--findings" in body
    assert "static review index" in body.lower()
    assert "unknown" in body.lower()
    assert "untrusted" in body.lower()


def test_agent_formats_are_scoped_to_each_host() -> None:
    claude, claude_body = frontmatter(ROOT / "agents/reviewer.md")
    worker, worker_body = frontmatter(ROOT / "agents/behaviour-test.md")
    assert claude["model"] == "inherit" and worker["model"] == "inherit"
    assert "Agent" in claude["tools"]
    assert "permissionMode" not in claude
    assert "unknown" in claude_body and "unknown" in worker_body
    native, native_body = frontmatter(ROOT / "copilot/agents/prompt-review.agent.md")
    assert native["description"]
    assert "agent" in native["tools"]
    assert "Bash" not in native["tools"] and "Agent" not in native["tools"]
    assert "context" not in native and "handoffs" not in native
    assert "task" in native_body and "unknown" in native_body


@pytest.mark.parametrize("name", ["review", "apply"])
def test_workflow_keeps_coordination_outside_empty_cli_artifact_directory(name: str) -> None:
    _, body = frontmatter(ROOT / "skills" / name / "SKILL.md")
    assert "run directory" in body
    assert "--output <empty-artifact-directory>" in body
    assert "coordination files" in body


def _hook(payload: str, watched_file: str = "prompt.md") -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(ROOT / "hooks/examples/remind.py"), "--watched-file", watched_file],
        input=payload,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def test_opt_in_hook_notifies_only_exact_added_or_changed_file(tmp_path: Path) -> None:
    name = "prompt '$(do-not-run);'.md"
    payload = {
        "hook_event_name": "FileChanged",
        "cwd": str(tmp_path),
        "file_path": str(tmp_path / name),
        "event": "change",
    }
    completed = _hook(json.dumps(payload), name)
    assert completed.returncode == 0 and not completed.stderr
    assert "systemMessage" in json.loads(completed.stdout)
    assert list(tmp_path.iterdir()) == []
    for field, value in (
        ("hook_event_name", "PostToolUse"),
        ("event", "unlink"),
        ("file_path", str(tmp_path / "other.md")),
        ("file_path", str(tmp_path.parent / name)),
        ("cwd", "relative"),
        ("event", {"bad": "shape"}),
    ):
        completed = _hook(json.dumps({**payload, field: value}), name)
        assert completed.returncode == 0
        assert json.loads(completed.stdout) == {}


@pytest.mark.parametrize("payload", ["{", "[]", "null", "x" * 65537])
def test_opt_in_hook_rejects_malformed_input_without_exposing_it(payload: str) -> None:
    completed = _hook(payload)
    assert completed.returncode == 0
    assert completed.stderr == ""
    assert json.loads(completed.stdout) == {}


def test_opt_in_hook_accepts_utf8_json_without_reading_or_creating_files(tmp_path: Path) -> None:
    payload = {
        "hook_event_name": "FileChanged",
        "cwd": str(tmp_path),
        "file_path": str(tmp_path / "caf\u00e9.md"),
        "event": "add",
    }
    completed = _hook(json.dumps(payload, ensure_ascii=False), "caf\u00e9.md")
    assert completed.returncode == 0
    assert "systemMessage" in json.loads(completed.stdout)
    assert list(tmp_path.iterdir()) == []


def test_opt_in_hook_manifest_uses_a_literal_filename() -> None:
    config = json.loads(
        (ROOT / "hooks/examples/claude-filechanged.example.json").read_text(encoding="utf-8")
    )
    group = config["hooks"]["FileChanged"][0]
    assert group["matcher"] == "prompt.md"
    assert len(group["hooks"]) == 1
    command = group["hooks"][0]
    assert command["type"] == "command"
    assert "remind.py" in command["command"]
    assert "--watched-file" in command["command"]
