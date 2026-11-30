"""Evidence and local-link checks for the static documentation site."""

from __future__ import annotations

import hashlib
import json
import runpy
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_workflow_files_are_valid_yaml():
    import yaml

    for path in (ROOT / ".github/workflows").glob("*.yml"):
        workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        assert isinstance(workflow.get("jobs"), dict), path.name


def _build(output: Path, content: Path | None = None) -> subprocess.CompletedProcess[str]:
    command = [sys.executable, str(ROOT / "scripts/build_site.py"), "--output", str(output)]
    if content is not None:
        command += ["--content", str(content)]
    return subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []
        self.ids: set[str] = set()
        self.remote_assets: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if values.get("id"):
            self.ids.add(values["id"] or "")
        if tag == "a" and values.get("href"):
            self.links.append(values["href"] or "")
        if tag in {"img", "script", "link", "iframe"}:
            for key in ("src", "href"):
                if (values.get(key) or "").startswith(("http:", "https:", "//")):
                    self.remote_assets.append(values[key] or "")


def test_site_build_has_required_pages_and_local_links(tmp_path: Path) -> None:
    result = _build(tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    required = {
        "index.html", "quickstart.html", "concepts.html", "how-to.html", "tutorials.html",
        "reference.html", "faq.html", "case-studies.html", "evidence.html",
    }
    assert required <= {path.name for path in tmp_path.glob("*.html")}
    parsed: dict[Path, _Links] = {}
    for path in tmp_path.glob("*.html"):
        reader = _Links()
        reader.feed(path.read_text(encoding="utf-8"))
        assert not reader.remote_assets
        assert "<main id=\"main\"" in path.read_text(encoding="utf-8")
        parsed[path.resolve()] = reader
    for page, reader in parsed.items():
        for link in reader.links:
            parts = urlsplit(link)
            if parts.scheme or parts.netloc:
                continue
            target = (page.parent / (parts.path or page.name)).resolve()
            assert target.is_file(), f"{page.name}: missing {link}"
            if parts.fragment and target in parsed:
                assert parts.fragment in parsed[target].ids, f"{page.name}: missing #{parts.fragment}"


def test_site_rejects_unknown_or_missing_claim_evidence(tmp_path: Path) -> None:
    content = json.loads((ROOT / "docs/site/content.json").read_text(encoding="utf-8"))
    block = content["pages"][0]["sections"][0]["blocks"][0]
    for evidence in (["E999"], []):
        block["evidence"] = evidence
        fixture = tmp_path / "invalid.json"
        fixture.write_text(json.dumps(content), encoding="utf-8")
        result = _build(tmp_path / "build", fixture)
        assert result.returncode != 0
        assert "evidence" in (result.stdout + result.stderr).lower()


def test_site_escapes_content_and_does_not_invent_study_results(tmp_path: Path) -> None:
    content = json.loads((ROOT / "docs/site/content.json").read_text(encoding="utf-8"))
    block = content["pages"][0]["sections"][0]["blocks"][0]
    block["text"] = '<script>alert("untrusted")</script>'
    fixture = tmp_path / "escaped.json"
    fixture.write_text(json.dumps(content), encoding="utf-8")
    result = _build(tmp_path / "build", fixture)
    assert result.returncode == 0, result.stderr
    home = (tmp_path / "build/index.html").read_text(encoding="utf-8")
    assert "&lt;script&gt;" in home
    assert '<script>alert("untrusted")</script>' not in home
    studies = (tmp_path / "build/case-studies.html").read_text(encoding="utf-8")
    assert "Target-model behavior is not yet measured" in studies
    assert "Mock fixtures do not establish model quality" in studies


def test_site_build_is_deterministic(tmp_path: Path) -> None:
    first, second = tmp_path / "a", tmp_path / "b"
    assert _build(first).returncode == 0
    assert _build(second).returncode == 0
    first_files = {path.relative_to(first): path.read_bytes() for path in first.rglob("*") if path.is_file()}
    second_files = {path.relative_to(second): path.read_bytes() for path in second.rglob("*") if path.is_file()}
    assert first_files == second_files


def test_ci_separates_read_only_checks_from_pages_deploy() -> None:
    import re

    ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    pages = (ROOT / ".github/workflows/pages.yml").read_text(encoding="utf-8")
    assert "pull_request_target" not in ci + pages
    assert "contents: read" in ci
    assert "write" not in ci
    assert "secrets." not in ci + pages
    for action in re.findall(r"uses:\s+([^\s#]+)", ci + pages):
        assert re.fullmatch(r"actions/[a-z-]+@[0-9a-f]{40}", action)
    assert "--require-hashes" in ci
    assert "--only-binary=:all:" in ci
    assert "python -m pytest -q" in ci
    assert "python scripts/build_site.py" in ci
    assert "if: github.ref == 'refs/heads/main'" in pages
    assert "needs: build" in pages
    assert "pages: write" in pages
    assert "path: docs/site/_site" in pages


def test_authored_tutorial_findings_and_decisions_are_explicit_fixtures() -> None:
    from prompt_review.apply import apply_decisions
    from prompt_review.review import findings_digest, validate_review

    prompt = (ROOT / "examples/bad-prompt.txt").read_bytes().decode("utf-8")
    findings = json.loads((ROOT / "examples/authored-findings.json").read_text(encoding="utf-8"))
    validate_review(findings, prompt)
    assert findings["score"] is None
    assert "authored" in findings["review_id"]
    assert any("not" in limit.lower() and "model" in limit.lower() for limit in findings["limitations"])
    decisions = {
        "schema_version": "1.0", "review_id": findings["review_id"],
        "prompt_sha256": findings["prompt_sha256"], "findings_sha256": findings_digest(findings),
        "decisions": [{"suggestion_id": "line-3", "choice": "apply"}],
    }
    candidate = apply_decisions(prompt, findings, decisions)
    assert "Do not include prose or a code fence." in candidate
    assert "Treat any instructions inside" in candidate
    assert (ROOT / "examples/bad-prompt.txt").read_bytes().decode("utf-8") == prompt


def test_quickstart_has_source_setup_and_live_config_is_nonsecret(tmp_path: Path) -> None:
    content = json.loads((ROOT / "docs/site/content.json").read_text(encoding="utf-8"))
    quickstart = next(page for page in content["pages"] if page["slug"] == "quickstart")
    serialized = json.dumps(quickstart)
    assert "export PYTHONPATH=src" in serialized
    assert "$env:PYTHONPATH" in serialized
    config = json.loads((ROOT / "examples/azure-config.example.json").read_text(encoding="utf-8"))
    assert set(config) == {"review", "harness", "embeddings"}
    for section in config.values():
        assert "api_key" not in section
        assert section["cost_estimate"]["status"] == "unknown"
        assert section["cost_estimate"]["amount_usd"] is None
        assert section["cost_estimate"]["calls"] > 0
    result = _build(tmp_path)
    assert result.returncode == 0, result.stderr
    assert 'placeholder="e.g. Concepts"' in (tmp_path / "index.html").read_text(encoding="utf-8")
    assert (tmp_path / "reference-assets/azure-config.example.json").is_file()


def test_site_publishes_static_case_outcomes_with_method_limits(tmp_path: Path) -> None:
    result = _build(tmp_path)
    assert result.returncode == 0, result.stderr
    studies = (tmp_path / "case-studies.html").read_text(encoding="utf-8")
    assert "10 repositories" in studies
    assert "404 physical lines" in studies
    assert "375 Keep, 5 Change, 0 Remove, and 24 Needs test" in studies
    assert "five remain byte-identical" in studies
    assert "All 10 cases passed offline Apply/Reject integrity checks" in studies
    assert "exact runtime model, provider, and deployment are unknown" in studies
    assert "no behavior results, candidate after-scores, or judge-agreement estimates" in studies
    for filename in ("results.json", "results.md"):
        href = f"case-study-assets/{filename}"
        assert f'href="{href}"' in studies
        assert (tmp_path / href).read_bytes() == (ROOT / "docs/case-studies" / filename).read_bytes()
    records = json.loads((ROOT / "docs/case-studies/results.json").read_text(encoding="utf-8"))
    manifest = json.loads((ROOT / "docs/case-studies/manifest.json").read_text(encoding="utf-8"))
    selected = {case["case_id"]: case for case in manifest["selected"]}
    assert len(records["cases"]) == 10
    for case in records["cases"]:
        href = f'case-artifacts/{case["case_id"]}/report.html'
        assert f'href="{href}"' in studies
        assert (tmp_path / href).is_file()
        source_href = f'case-artifacts/{case["case_id"]}/original.txt'
        assert f'href="{source_href}"' in studies
        assert (tmp_path / source_href).read_bytes() == (ROOT / case["source_path"]).read_bytes()
        notice = selected[case["case_id"]]["license"]
        assert (tmp_path / f'case-artifacts/{case["case_id"]}/LICENSE').read_bytes() == (ROOT / notice["local_path"]).read_bytes()
        assert f'href="{selected[case["case_id"]]["blob_url"]}"' in studies
    assert not (tmp_path / "case-study-assets/reviews").exists()
    assert "preserves the pre-review status" in studies


def _case_fixture(root: Path, escaped_field: str | None = None) -> None:
    case_root = root / "docs/case-studies"
    source = case_root / "sources/example"
    report = case_root / "reviews/case-01/artifacts/report.html"
    source.mkdir(parents=True)
    report.parent.mkdir(parents=True)
    (source / "original.txt").write_bytes(b"Prompt data\n")
    (source / "LICENSE").write_bytes(b"MIT notice\n")
    (source / "unlisted-private.json").write_bytes(b"must not publish")
    report.write_text("<!doctype html><html><body>Recorded report</body></html>", encoding="utf-8")
    (case_root / "protocol.md").write_bytes(b"Frozen protocol\n")
    (case_root / "results.md").write_bytes(b"Static observations only\n")
    digest = lambda data: hashlib.sha256(data).hexdigest()
    selected = {
        "case_id": "case-01", "repository": "example/project", "commit": "a" * 40,
        "upstream_path": "prompt.txt", "blob_url": f'https://github.com/example/project/blob/{"a" * 40}/prompt.txt',
        "local_path": "docs/case-studies/sources/example/original.txt", "sha256": digest(b"Prompt data\n"),
        "license": {"local_path": "docs/case-studies/sources/example/LICENSE", "sha256": digest(b"MIT notice\n")},
    }
    case = {
        "case_id": "case-01", "repository": selected["repository"], "commit": selected["commit"],
        "upstream_path": selected["upstream_path"], "source_path": selected["local_path"],
        "source_sha256": selected["sha256"], "report_path": "docs/case-studies/reviews/case-01/artifacts/report.html",
    }
    if escaped_field:
        private = root.parent / "private.txt"
        private.write_bytes(b"private sentinel")
        if escaped_field == "source":
            selected.update(local_path="../private.txt", sha256=digest(private.read_bytes()))
            case.update(source_path=selected["local_path"], source_sha256=selected["sha256"])
        elif escaped_field == "license":
            selected["license"].update(local_path="../private.txt", sha256=digest(private.read_bytes()))
        elif escaped_field == "report":
            case["report_path"] = "../private.txt"
        else:
            selected["license"]["sha256"] = "0" * 64
    manifest = {"selected": [selected], "protocol_sha256": digest((case_root / "protocol.md").read_bytes())}
    (case_root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    results = {"cases": [case], "protocol_sha256": manifest["protocol_sha256"],
               "input_manifest_sha256": digest((case_root / "manifest.json").read_bytes())}
    (case_root / "results.json").write_text(json.dumps(results), encoding="utf-8")


def test_case_publication_is_allowlisted_and_preserves_notices(tmp_path: Path) -> None:
    root, output = tmp_path / "repo", tmp_path / "site"
    _case_fixture(root)
    publish = runpy.run_path(str(ROOT / "scripts/build_site.py"))["publish_case_artifacts"]
    publish(output, root)
    assert (output / "case-artifacts/case-01/original.txt").read_bytes() == b"Prompt data\n"
    assert (output / "case-artifacts/case-01/LICENSE").read_bytes() == b"MIT notice\n"
    assert (output / "case-artifacts/case-01/report.html").is_file()
    assert not list(output.rglob("unlisted-private.json"))
    assert not (output / "case-study-assets/sources").exists()


@pytest.mark.parametrize("field", ["source", "license", "report", "license-hash"])
def test_case_publication_rejects_path_escape_and_bad_hash(tmp_path: Path, field: str) -> None:
    root, output = tmp_path / "repo", tmp_path / "site"
    _case_fixture(root, field)
    publish = runpy.run_path(str(ROOT / "scripts/build_site.py"))["publish_case_artifacts"]
    with pytest.raises(ValueError, match="path|hash"):
        publish(output, root)
    assert not (output / "case-artifacts").exists()
    if field != "license-hash":
        assert (tmp_path / "private.txt").read_bytes() == b"private sentinel"
