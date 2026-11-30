"""Pinned dependencies and unchanged community references are release inputs."""

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_community_inputs_match_the_frozen_inventory():
    manifest = json.loads((ROOT / "docs/community-provenance.json").read_text(encoding="utf-8"))
    assert re.fullmatch(r"[a-f0-9]{40}", manifest["commit"])
    assert manifest["license"] == "MIT"
    assert len(manifest["files"]) == 5
    for item in manifest["files"]:
        path = (ROOT / item["path"]).resolve()
        assert path.is_relative_to(ROOT / "vendor" / "community")
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"]


def test_every_resolved_python_release_is_pinned_with_published_hashes():
    inventory = json.loads((ROOT / "docs/dependencies.lock").read_text(encoding="utf-8"))
    requirements = (ROOT / "requirements.lock").read_text(encoding="utf-8")
    assert len(inventory["python_resolved"]) >= len(inventory["python_direct"])
    for item in inventory["python_resolved"]:
        assert f"{item['name']}=={item['version']}" in requirements
        assert item["source"].startswith("https://pypi.org/")
        assert item["license"]
        assert item["hashes"]
        for digest in item["hashes"]:
            assert re.fullmatch(r"[a-f0-9]{64}", digest)
            assert f"--hash=sha256:{digest}" in requirements


def test_npm_runtime_inputs_have_registry_integrity():
    lock = json.loads((ROOT / "package-lock.json").read_text(encoding="utf-8"))
    assert lock["packages"]["node_modules/promptfoo"]["version"] == "0.126.0"
    for name, item in lock["packages"].items():
        if not name:
            continue
        assert item["resolved"].startswith("https://registry.npmjs.org/")
        assert item["integrity"].startswith("sha512-")
