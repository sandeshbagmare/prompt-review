# Progress log

## 2026-11-29 — Root

- Read user specification and amendments. Started parallel Phase 0 research; no product code written.
- Opened installed brainstorming, ponytail, writing-plans, GitHub workflow, prompt-engineering-patterns and impeccable skills. User's explicit proceed-after-synthesis instruction controls execution; community installation remains confirmation-gated.
- Created coordination documents immediately on amendment. Agent research briefs have disjoint owners; root applies shared board updates serially to avoid concurrent edits.
- Received R01/R02/R03 briefs. Sources support task-specific criteria, local schema validation and empirical evaluation; universal scoring weights remain hypotheses. Sources: https://platform.claude.com/docs/en/test-and-evaluate/develop-tests ; https://developers.openai.com/api/docs/guides/structured-outputs ; https://arxiv.org/html/2310.11324v2 (accessed 2026-11-29).
- All R01–R22 research briefs were received and read. R20's adversarial audit found no sampled fabricated citations and required explicit resolution of runner architecture, redaction, Azure schema subset, mock no-egress, and dependency lock sequencing. Sources: [docs/research/r20.md](docs/research/r20.md) and its linked primary sources (accessed 2026-11-29).
- Root marked R01–R22 complete and S01 active. Dependency installation remains blocked until the user confirms the concrete pinned inventory. Selected plan: LiteLLM SDK for Azure trial calls plus Promptfoo 0.126.0 unchanged assertion engine over recorded outputs; preserve raw artifacts, use generated allowlisted config, and keep mock mode provider-free.
- R20 completed the synthesis audit conditionally. Root repaired the direct source links, report/engine wording, dependency-lock task, task-to-evidence references, redaction fixtures and cost-metadata fixtures. Implementation remains gated on the user’s dependency and repository confirmation.

## 2026-11-30 — Root

- User said “continue” after the selected dependency list and public `prompt-review` repository question. Installed Python pins in `.venv` and Promptfoo 0.126.0 in `node_modules`; npm reported 0 vulnerabilities. `pip check` reported no broken requirements.
- Fetched only wshobson/agents at commit `c96b5f6552dba32e4492307493ee613581430715`; verified SHA-256 for four skill files and MIT licence against R04. Added the npm lock and a Python requirements lock with SHA-256 wheel hashes.
- `pip install --dry-run --require-hashes -r requirements.lock` completed against installed packages. Litellm/jsonschema/Jinja imports succeeded. One pip inspect JSON export failed due Windows console encoding; it was not used for the lock.
- Created schema contracts and wrote the first contract tests. Verified RED: tests fail because `prompt_review.contracts` is not implemented yet. No Azure inference or external repository writes.

- Recovered implementation state and completed core integration. Added explicit CLI modes, source-preserving candidate output/history, exact findings-bound decisions, controlled redaction and opt-in embeddings. Windows contract/renderer/harness/package suites were exercised; full release recheck is pending.
- Security audit reproduced and remediated executable assertion-value prefixes, remote dynamic schema references, null/refused completions, empty Promptfoo outputs, mutable approved findings, unbound candidate rewrites and loss of generated trials on bridge failure. See docs/worklogs/B09-audit.md and targeted regression tests.
- Verified authenticated GitHub account and absence of an accessible target repository; no GitHub write yet. No AZURE_API_KEY is configured, so live Azure/embedding behavior and real billing remain unverified. Ten licensed pinned source snapshots were frozen before semantic review; reviewers are working independently with embeddings off.

- Final local release gate passed:161 tests in48.53s; Ruff, compileall, pip dependency check, CLI source shim, authored public sample, evidence-checked nine-page site and local-link checks all passed. The constrained publisher exposes exactly31 allowlisted per-case assets plus four metadata files; path escapes and hash mismatches are rejected.
- Ten reviews cover404 exact lines:375Keep,5Change,0Remove,24NeedsTest. Five candidates changed and five remained identical. All10 Apply-all and all10 Reject-all byte-integrity checks passed. Actual runtime model identity, host usage/billing, target-model behavior and efficacy remain unknown/unmeasured.
- Public repository creation was confirmed through GitHub API. Release workflows and root publication are the remaining external operations after this recorded local gate; current hosted status is observable in Actions/Pages. No live Azure credential is configured.

- Hosted publication diagnosed a CI-only YAML parse failure at line40: the inline pip --only-binary=:all: argument contained a colon-space token. Reproduced with a new YAML regression test before fixing it as a block scalar, matching the successful Pages workflow. The targeted docs suite now has14 passing tests; Ruff passes. Pages build on Linux had already passed the full161-test release gate. Hosted matrix verification follows on the corrected commit.
