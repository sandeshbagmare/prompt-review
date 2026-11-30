"""Build the local documentation with claim-level evidence and link checks."""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import shutil
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "site"
EVIDENCE_ID = re.compile(r"E\d{3}")
SLUG = re.compile(r"[a-z][a-z0-9-]*")
MARKDOWN_LINK = re.compile(r"\[([^\]]+)\]\((https://[^\s)]+)\)")


def evidence_entries(path: Path) -> dict[str, tuple[str, str, str]]:
    entries = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) == 4 and EVIDENCE_ID.fullmatch(cells[0]):
            if not MARKDOWN_LINK.search(cells[2]):
                raise ValueError(f"evidence {cells[0]} has no direct HTTPS source link")
            entries[cells[0]] = tuple(cells[1:])
    if not entries:
        raise ValueError("evidence ledger has no recognized entries")
    return entries


def validate_content(content: dict, entries: dict) -> list[dict]:
    pages = content.get("pages")
    if not isinstance(pages, list) or not pages:
        raise ValueError("content needs a non-empty pages array")
    slugs = set()
    for page in pages:
        slug = page.get("slug", "")
        if not isinstance(slug, str) or not SLUG.fullmatch(slug) or slug in slugs:
            raise ValueError("page slugs must be unique lower-case path-free names")
        slugs.add(slug)
        if not isinstance(page.get("title"), str) or not page["title"].strip():
            raise ValueError(f"{slug} needs a title")
        sections = page.get("sections")
        if not isinstance(sections, list) or not sections:
            raise ValueError(f"{slug} needs sections")
        section_ids = set()
        for section in sections:
            heading = section.get("heading")
            section_id = section.get("id", "")
            if not isinstance(heading, str) or not heading.strip():
                raise ValueError(f"{slug} needs a section heading")
            if not SLUG.fullmatch(section_id) or section_id in section_ids:
                raise ValueError(f"{slug} needs unique section IDs")
            section_ids.add(section_id)
            blocks = section.get("blocks")
            if not isinstance(blocks, list) or not blocks:
                raise ValueError(f"{slug}/{section_id} needs evidence-linked blocks")
            for block in blocks:
                evidence = block.get("evidence")
                if not isinstance(evidence, list) or not evidence:
                    raise ValueError(f"{slug}/{section_id}: every claim needs evidence")
                if any(not isinstance(item, str) or item not in entries for item in evidence):
                    raise ValueError(f"{slug}/{section_id}: unknown evidence ID")
                if block.get("type") not in {"paragraph", "code", "list", "link"}:
                    raise ValueError(f"{slug}/{section_id}: unsupported content type")
                if block["type"] == "list":
                    if not isinstance(block.get("items"), list) or not block["items"]:
                        raise ValueError("list blocks need items")
                    if any(not isinstance(item, str) for item in block["items"]):
                        raise ValueError("list items must be text")
                elif not isinstance(block.get("text"), str) or not block["text"].strip():
                    raise ValueError("claim blocks need non-empty text")
                if block["type"] == "link":
                    target = block.get("href", "")
                    parsed = urlsplit(target)
                    pinned_origin = (
                        parsed.scheme == "https" and parsed.netloc == "github.com"
                        and re.fullmatch(r"/[^/]+/[^/]+/blob/[0-9a-f]{40}/.+", parsed.path)
                        and not parsed.query and not parsed.fragment
                    )
                    if (parsed.scheme or parsed.netloc) and not pinned_origin:
                        raise ValueError("content links must be local or pinned GitHub source origins")
                    if ".." in Path(parsed.path).parts:
                        raise ValueError("content links must stay within their stated path")
    return pages


def citations(evidence: list[str]) -> str:
    links = " ".join(
        f'<a href="evidence.html#{item.lower()}" aria-label="Evidence {item}">{item}</a>'
        for item in evidence
    )
    return f'<span class="evidence-links">{links}</span>'


def block_html(block: dict) -> str:
    evidence = citations(block["evidence"])
    text = html.escape(block.get("text", ""))
    if block["type"] == "code":
        return f'<div class="code-example"><pre><code>{text}</code></pre>{evidence}</div>'
    if block["type"] == "list":
        items = "".join(f"<li>{html.escape(item)}</li>" for item in block["items"])
        return f'<div class="claim-list"><ul>{items}</ul>{evidence}</div>'
    if block["type"] == "link":
        target = html.escape(block["href"], quote=True)
        return f'<p><a href="{target}">{text}</a> {evidence}</p>'
    label = block.get("label")
    prefix = f'<strong>{html.escape(label)}:</strong> ' if isinstance(label, str) else ""
    return f"<p>{prefix}{text} {evidence}</p>"


def navigation(pages: list[dict], active: str) -> str:
    items = []
    for page in pages:
        current = ' aria-current="page"' if page["slug"] == active else ""
        items.append(
            f'<li><a href="{page["slug"]}.html"{current}>{html.escape(page["title"])}</a></li>'
        )
    return '<ul class="page-links">' + "".join(items) + "</ul>"


def page_html(page: dict, pages: list[dict], body: str) -> str:
    index = next(number for number, item in enumerate(pages) if item["slug"] == page["slug"])
    adjacent = []
    for offset, label in ((-1, "Previous"), (1, "Next")):
        if 0 <= index + offset < len(pages):
            target = pages[index + offset]
            adjacent.append(
                f'<a href="{target["slug"]}.html"><span>{label}</span>'
                f'{html.escape(target["title"])}</a>'
            )
    toc = "".join(
        f'<li><a href="#{section["id"]}">{html.escape(section["heading"])}</a></li>'
        for section in page["sections"]
    )
    nav = navigation(pages, page["slug"])
    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light">
  <title>{html.escape(page["title"])} | Prompt Review</title>
  <link rel="stylesheet" href="site.css">
  <script src="site.js" defer></script>
</head>
<body>
  <a class="skip-link" href="#main">Skip to content</a>
  <header class="site-header">
    <a class="brand" href="index.html">Prompt Review <span>Documentation</span></a>
    <a href="evidence.html">Evidence ledger</a>
  </header>
  <div class="docs-layout">
    <aside class="sidebar">
      <label for="page-finder">Find a page</label>
      <input id="page-finder" type="search" autocomplete="off" placeholder="e.g. Concepts">
      <p id="search-status" class="search-status" role="status" aria-live="polite"></p>
      <nav aria-label="Documentation">{nav}</nav>
    </aside>
    <details class="mobile-nav">
      <summary>Browse documentation</summary>
      <nav aria-label="Mobile documentation">{nav}</nav>
    </details>
    <main id="main" tabindex="-1">
      <h1>{html.escape(page["title"])}</h1>
      {body}
      <nav class="adjacent-pages" aria-label="Adjacent pages">{"".join(adjacent)}</nav>
    </main>
    <aside class="toc"><nav aria-label="On this page"><h2>On this page</h2><ul>{toc}</ul></nav></aside>
  </div>
  <footer class="site-footer"><a href="evidence.md">Read the source ledger</a><span>Prompt Review contributors · MIT</span></footer>
</body>
</html>
'''


def linked_markdown(text: str) -> str:
    parts, previous = [], 0
    for match in MARKDOWN_LINK.finditer(text):
        parts.append(html.escape(text[previous:match.start()]))
        label, url = match.groups()
        parts.append(f'<a href="{html.escape(url, quote=True)}" rel="noreferrer">{html.escape(label)}</a>')
        previous = match.end()
    parts.append(html.escape(text[previous:]))
    return "".join(parts)


class _LinkReader(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []
        self.ids: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if values.get("id"):
            self.ids.add(values["id"] or "")
        if tag in {"a", "link", "script"}:
            target = values.get("src" if tag == "script" else "href")
            if target:
                self.links.append(target)


def check_links(output: Path) -> None:
    documents = {}
    for path in output.rglob("*.html"):
        reader = _LinkReader()
        reader.feed(path.read_text(encoding="utf-8"))
        documents[path.resolve()] = reader
    for page, document in documents.items():
        for link in document.links:
            parsed = urlsplit(link)
            if parsed.scheme or parsed.netloc:
                continue
            target = (page.parent / (parsed.path or page.name)).resolve()
            if not target.is_relative_to(output.resolve()) or not target.is_file():
                raise ValueError(f"{page.name}: broken or outside local link {link}")
            if parsed.fragment and target in documents and parsed.fragment not in documents[target].ids:
                raise ValueError(f"{page.name}: missing local anchor {link}")


def publish_case_artifacts(output: Path, root: Path = ROOT) -> None:
    """Publish only recorded public cases after binding paths, bytes and notices."""
    root = root.resolve()
    case_root = (root / "docs/case-studies").resolve()
    if not case_root.is_relative_to(root):
        raise ValueError("case-study path escapes the repository")

    def read_case_file(relative: str, digest: str | None = None) -> bytes:
        path = (root / relative).resolve()
        if not path.is_relative_to(case_root) or not path.is_file():
            raise ValueError("case artifact path must be a file inside docs/case-studies")
        data = path.read_bytes()
        if digest is not None and hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"case artifact hash mismatch: {relative}")
        return data

    manifest_bytes = read_case_file("docs/case-studies/manifest.json")
    manifest = json.loads(manifest_bytes)
    results_bytes = read_case_file("docs/case-studies/results.json")
    results = json.loads(results_bytes)
    if hashlib.sha256(manifest_bytes).hexdigest() != results["input_manifest_sha256"]:
        raise ValueError("case manifest hash does not match the recorded results")
    if manifest["protocol_sha256"] != results["protocol_sha256"]:
        raise ValueError("case protocol hash differs between manifest and results")
    files = {
        "case-study-assets/manifest.json": manifest_bytes,
        "case-study-assets/results.json": results_bytes,
        "case-study-assets/protocol.md": read_case_file("docs/case-studies/protocol.md", results["protocol_sha256"]),
        "case-study-assets/results.md": read_case_file("docs/case-studies/results.md"),
    }
    selected = {case["case_id"]: case for case in manifest["selected"]}
    records = results["cases"]
    ids = [case["case_id"] for case in records]
    if (not ids or len(ids) != len(set(ids)) or len(selected) != len(manifest["selected"])
            or set(ids) != set(selected)):
        raise ValueError("case identities must match the frozen manifest exactly")
    for case in records:
        case_id = case["case_id"]
        if not re.fullmatch(r"case-[0-9]{2}", case_id):
            raise ValueError("case ID must be path-free")
        source = selected[case_id]
        for field in ("repository", "commit", "upstream_path"):
            if case[field] != source[field]:
                raise ValueError(f"case source identity mismatch: {case_id}")
        origin = f'https://github.com/{source["repository"]}/blob/{source["commit"]}/{source["upstream_path"]}'
        if source["blob_url"] != origin or not re.fullmatch(r"[0-9a-f]{40}", source["commit"]):
            raise ValueError("case origin must identify the exact pinned GitHub source")
        if case["source_path"] != source["local_path"] or case["source_sha256"] != source["sha256"]:
            raise ValueError("case source path/hash does not match the frozen manifest")
        report_path = f"docs/case-studies/reviews/{case_id}/artifacts/report.html"
        if case["report_path"] != report_path:
            raise ValueError("case report path must match its recorded case directory")
        prefix = f"case-artifacts/{case_id}"
        files[f"{prefix}/report.html"] = read_case_file(report_path)
        files[f"{prefix}/original.txt"] = read_case_file(source["local_path"], source["sha256"])
        notice = source["license"]
        files[f"{prefix}/LICENSE"] = read_case_file(notice["local_path"], notice["sha256"])
        if notice.get("full_license"):
            full = notice["full_license"]
            files[f"{prefix}/APACHE-2.0.txt"] = read_case_file(full["local_path"], full["sha256"])

    # All inputs are verified before replacing these two generated namespaces.
    output.mkdir(parents=True, exist_ok=True)
    for name in ("case-study-assets", "case-artifacts"):
        target = output / name
        if target.exists() or target.is_symlink():
            if target.is_symlink() or target.resolve().parent != output.resolve() or not target.is_dir():
                raise ValueError("generated case output path is unsafe")
            shutil.rmtree(target)
    for relative, data in files.items():
        target = output / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def build_site(output: Path, content_path: Path, sample_report: Path | None = None) -> int:
    entries = evidence_entries(ROOT / "docs" / "evidence.md")
    content = json.loads(content_path.read_text(encoding="utf-8"))
    pages = validate_content(content, entries)
    evidence_page = {
        "slug": "evidence", "title": "Evidence",
        "sections": [{"id": "scope", "heading": "Read claims at their stated scope"}],
    }
    pages = pages + [evidence_page]
    output.mkdir(parents=True, exist_ok=True)
    for asset in ("site.css", "site.js"):
        shutil.copyfile(SOURCE / asset, output / asset)
    shutil.copyfile(ROOT / "docs" / "evidence.md", output / "evidence.md")
    (output / "reference-assets").mkdir(exist_ok=True)
    for filename in ("findings.schema.json", "decisions.schema.json"):
        shutil.copyfile(ROOT / "schemas" / filename, output / "reference-assets" / filename)
    for filename in ("cases.json", "azure-config.example.json", "authored-findings.json"):
        shutil.copyfile(ROOT / "examples" / filename, output / "reference-assets" / filename)
    publish_case_artifacts(output)
    for page in pages[:-1]:
        body = "".join(
            f'<section aria-labelledby="{section["id"]}"><h2 id="{section["id"]}">{html.escape(section["heading"])}</h2>'
            + "".join(block_html(block) for block in section["blocks"]) + "</section>"
            for section in page["sections"]
        )
        (output / f'{page["slug"]}.html').write_text(page_html(page, pages, body), encoding="utf-8")
    evidence_body = '<section><h2 id="scope">Read claims at their stated scope</h2>'
    evidence_body += '<p>The entries below support scoped decisions. Rubric weights and thresholds remain project hypotheses; mock results establish plumbing, not model quality. ' + citations(["E004", "E017"]) + '</p></section>'
    for source_id, (decision, source, claim) in entries.items():
        evidence_body += (
            f'<section class="evidence-entry" aria-labelledby="{source_id.lower()}">'
            f'<h2 id="{source_id.lower()}">{source_id}</h2><p><strong>{html.escape(decision)}</strong></p>'
            f'<p>{linked_markdown(source)}</p><p>{html.escape(claim)}</p></section>'
        )
    (output / "evidence.html").write_text(page_html(evidence_page, pages, evidence_body), encoding="utf-8")
    if sample_report is not None:
        if not sample_report.is_file():
            raise ValueError("the explicitly selected sample report does not exist")
        shutil.copyfile(sample_report, output / "sample-report.html")
    else:
        sample = {"slug": "sample-report", "title": "Sample report", "sections": [{"id": "status", "heading": "No published artifact"}]}
        sample_pages = pages + [sample]
        body = '<section><h2 id="status">No published artifact</h2><p>No report artifact is included in this build. Run the mock quickstart to create a local report. A publisher must explicitly select a report to include it in the public site. ' + citations(["E004", "E020"]) + '</p><p><a href="quickstart.html">Open the mock quickstart</a></p></section>'
        (output / "sample-report.html").write_text(page_html(sample, sample_pages, body), encoding="utf-8")
    (output / ".nojekyll").write_text("", encoding="utf-8")
    check_links(output)
    return len(pages)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=SOURCE / "_site")
    parser.add_argument("--content", type=Path, default=SOURCE / "content.json")
    parser.add_argument("--sample-report", type=Path, help="Explicitly publish this already-reviewed HTML artifact")
    args = parser.parse_args()
    try:
        count = build_site(args.output, args.content, args.sample_report)
    except (OSError, ValueError, TypeError, KeyError) as err:
        parser.exit(1, f"Site build failed: {err}\n")
    print(f"Built {count} documentation pages plus sample-report.html; evidence and local links verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
