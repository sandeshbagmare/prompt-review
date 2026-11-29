# Prompt Review Implementation Plan

> **For agentic workers:** Use the repository task board and keep every task in its owned paths. Each task must update TASKS.md/PROGRESS.md through the root orchestrator.

**Goal:** Build an evidence-linked prompt review plugin that reuses pinned community evaluation work while adding line findings, apply/retest, an Azure trial adapter, and a deterministic offline report.

**Architecture:** A compact validated JSON contract feeds a static renderer and CLI. LiteLLM handles Azure trials; Promptfoo’s unchanged assertion engine grades recorded outputs through a generated data-only config. Claude and Copilot adapters share core skills but keep host-specific permissions and invocation.

**Tech Stack:** Python 3.14-compatible package, LiteLLM 1.111.1, jsonschema 4.26.0, Jinja2 3.1.6, pytest 9.2.0, Ruff 0.17.6; Node 26.13.1 and Promptfoo 0.126.0. Community reference files are pinned to wshobson/agents commit `c96b5f6552dba32e4492307493ee613581430715`.

**Spec:** `docs/design.md`

## Global Constraints

- Evidence ledger entries precede claims and identify source/date.
- Upstream skill files and raw Promptfoo artifacts remain unchanged and separately provenanced.
- No dependency installation until the user confirms the exact inventory.
- Resolve and inspect the complete dependency lock plus hashes/licences before presenting or executing installation.
- Model output is validated data; it never writes markup.
- Embeddings are optional and cannot prove contradiction/correctness.
- Mock mode has no network, target, judge or embedding calls.
- Reviewed text/configs are untrusted; no public config execution.
- Every commit has a References section.

## Review Focus

- Azure strict schema rejects unsupported keywords: test server/local schema split.
- A stale/overlapping decision could alter the wrong prompt: test digest/range rejection.
- A file:// report could lose choices: test explicit decisions download and CLI round trip.
- A public Promptfoo config could execute code: test generated allowlisted config only.
- Repeated outputs could be misreported as IID: test paired/clustered sparse result labels.

### Task 0: Dependency inventory and provenance

**Files:** `docs/dependencies.lock`, `docs/community-provenance.json`, `vendor/community/`, `tests/test_dependencies.py`.

**Evidence:** E013–E016; R04, R09, R18 and R20 research briefs.

- [ ] Resolve the exact selected versions and transitive lock without installing runtime components; record source URLs, licences, commit/version and hashes.
- [ ] Present the generated inventory for user confirmation, then install only the confirmed files/packages and verify hashes/licences.
- [ ] Run the dependency provenance test; expected no unpinned or unallowlisted runtime input.

### Task 1: Contract, provenance and mock core

**Files:** `schemas/findings.schema.json`, `schemas/decisions.schema.json`, `src/prompt_review/models.py`, `src/prompt_review/validate.py`, `src/prompt_review/sources.py`, `src/prompt_review/mock.py`, `tests/test_contract.py`.

**Evidence:** E001, E004, E007, E010–E012; R01, R02, R15, R20.

- [ ] Write failing fixtures for valid findings, missing physical lines, unknown source IDs, refusal/truncation, stale decisions and mock no-egress.
- [ ] Add redaction fixtures proving original/transmitted digests and explicit derivative disclosure; never silently change reviewed bytes.
- [ ] Implement compact server schema plus local invariants and deterministic mock responses.
- [ ] Run `pytest tests/test_contract.py -q`; expected all fixtures pass.

### Task 2: Deterministic renderer and decisions

**Files:** `src/prompt_review/render.py`, `templates/report.html.j2`, `static/report.css`, `static/report.js`, `tests/test_render.py`.

**Evidence:** E020–E021; R11 and R19. Deterministic rendering is a project contract; browser persistence limits are sourced.

- [ ] Write failing tests for byte-identical rendering, escaped hostile text, line controls, download JSON and stale decision display.
- [ ] Implement data-only template renderer and browser Apply/Reject/Undecided export.
- [ ] Run tests and a headless browser smoke; expected deterministic HTML and accessible controls.

### Task 3: Review/apply CLI and history

**Files:** `src/prompt_review/review.py`, `src/prompt_review/apply.py`, `src/prompt_review/cli.py`, `tests/test_cli.py`.

**Evidence:** E006–E009, E018–E019; R05, R06, R08, R20.

- [ ] Test line splitting, review JSON, summary, candidate rewrite and review history.
- [ ] Implement `prompt-review review`, `apply`, `harness`, `ci` commands with bounded retries and cost gate.
- [ ] Run CLI mock examples; expected report HTML/JSON/decision files and candidate separation.

### Task 4: Reused community assets and host packages

**Files:** `vendor/community/`, `.claude-plugin/`, `skills/review/SKILL.md`, `agents/reviewer.md`, `copilot/`, `hooks/examples/`, `tests/test_package.py`.

**Evidence:** E013, E018–E019; R04–R06, R13–R14.

- [ ] Test pinned file hashes/licences and Claude strict manifest validation.
- [ ] Copy allowlisted upstream files byte-for-byte and add host-specific wrappers with no broad shell grants.
- [ ] Run `claude plugin validate . --strict` where available and static Copilot manifest checks.

### Task 5: Harness bridge and optional embeddings/statistics

**Files:** `src/prompt_review/harness.py`, `src/prompt_review/promptfoo_bridge.py`, `src/prompt_review/embeddings.py`, `src/prompt_review/stats.py`, `tests/test_harness.py`.

**Evidence:** E010–E017; R02, R09, R10, R16, R18, R20–R22.

- [ ] Test fixed-settings repeats, raw artifact preservation, cost approval, optional embeddings omission, paired/clustered result labels and no-egress mock.
- [ ] Test nullable estimated-cost metadata with configured rate/source/date and rejection of unknown cost without explicit approval.
- [ ] Implement LiteLLM adapter, generated allowlisted Promptfoo config, optional Azure embeddings and honest descriptive/interval output.
- [ ] Run mock harness and, only with user-supplied credentials, Azure smoke; expected no universal improvement claim.

### Task 6: Docs, examples and site

**Files:** `README.md`, `docs/site/`, `examples/`, `CONTRIBUTING.md`, `CHANGELOG.md`, `LICENSE`, `.github/workflows/ci.yml`, `.github/workflows/pages.yml`.

**Evidence:** E018–E022; R12, R17, R19.

- [ ] Test evidence links, sample report rendering, offline site build and readme command examples.
- [ ] Validate that every docs-site claim has an evidence ID resolving to `docs/evidence.md`; fail the build on an unlinked claim.
- [ ] Implement quickstart, concepts, how-to, tutorials, reference, FAQ, case-study placeholder and install instructions.
- [ ] Run local Pages build; publish only after authorized repository/visibility is confirmed.

### Task 7: Public validation and final audit

**Files:** `docs/case-studies/`, `docs/evidence.md`, `PROGRESS.md`.

**Evidence:** E004–E008, E017; R03, R07, R16, R20.

- [ ] Freeze metric/test definitions and licence/commit records before fetching public repositories.
- [ ] Run ten isolated local reviews with embeddings off, record nulls/regressions and model identity.
- [ ] Run a final evidence/security/accessibility audit; report unverified items explicitly.
