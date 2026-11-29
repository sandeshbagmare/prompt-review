# Prompt Review design

## Goal and boundaries

Prompt Review reviews one prompt file as data, identifies its inferred task intent and constraints, gives every physical line a verdict with an evidence ID, proposes a separate candidate rewrite, and measures candidate behavior on declared tests. The static index and observed behavior remain separate. The plugin does not promise deterministic or correct model output, causal explanations, or universal prompt layouts.

The plugin reuses the pinned community reference skills and Promptfoo's unchanged assertion engine and raw evaluation artifacts. Our code supplies only the gaps identified by the evidence audit: line-level findings with trusted source IDs, versioned findings/decision schemas, the Apply/Reject/retest workflow, host adapters, the Python Azure trial adapter, and the deterministic line-review report renderer. Native Claude `/doctor prompt-audit` and Promptfoo `optimize` are prior art; the product does not claim to invent prompt auditing or optimization.

## Architecture decisions

1. **Review data contract first.** `schemas/findings.schema.json` is a compact, shallow Azure-compatible server schema. Local validation adds line coverage, source registry membership, score arithmetic, digest and edit-range invariants. Malformed, refused or truncated model output receives a bounded retry and a visible failure; it never becomes invented findings.
2. **Model writes data only.** The reviewer receives the prompt and reference excerpts as untrusted data and returns JSON. As a project contract, a deterministic Python renderer inserts escaped values into a committed HTML template; the template is authored once with the installed Impeccable workflow and report runs never ask a model for markup.
3. **Runner choice.** LiteLLM 1.111.1 calls Azure/OpenAI-compatible deployments from Python and records raw responses, model/deployment, settings, seed/fingerprint and cost metadata. Promptfoo 0.126.0 runs its unchanged assertion engine against recorded outputs through a generated allowlisted data-only configuration. This keeps our adapter focused on Azure trial metadata while reusing community checks; it does not claim to reuse Promptfoo’s full provider runner.
4. **Embedding mode is optional.** If configured, the adapter records cosine drift/dispersion and related-line candidates using an explicitly configured Azure embedding deployment. When disabled, no embedding provider or `similar` assertion is created, preventing implicit provider calls. Distances never label contradictions or correctness.
5. **Security boundary.** Public prompt/evaluation files and model outputs are untrusted. The tool never executes a fetched repository’s config, plugin, script or hook. It uses a generated config, minimal child environment, no automatic telemetry/update, and an explicit secret/data preflight. If the user chooses redaction, the report stores original and transmitted digests and states the model saw a derivative; default is to stop for confirmation on likely secrets.
6. **Apply/retest.** A decision file binds to the original prompt digest, review ID, suggestion IDs and non-overlapping ranges. The CLI rejects stale/unknown/overlapping decisions, writes a new candidate, reruns review/tests, and records history. The browser only downloads decisions JSON; it does not silently write local files.
7. **Host packaging.** Claude ships `.claude-plugin` manifests, forked reviewer skill/agent and an inactive literal-file `FileChanged` example. Copilot ships the shared skill plus native adapter docs/agent, with runtime differences called out. No host receives broad shell permissions by default.

## Findings rubric (hypothesis until calibrated)

Five dimensions score 0–2 each and normalize to 10: intent/specificity; consistency and priority; context boundaries; output contract; examples/edge cases. Each line can be Keep, Change, Remove or Needs test. N/A dimensions are excluded from the denominator, and a score with no applicable dimensions is “unscored.” The report labels this as a static review index. Calibration tasks compare rubric judgments with human labels and held-out behavior; no score threshold is presented as accuracy.

## Review protocol

1. Read bytes and split using an explicit newline convention; preserve blank and final lines.
2. Extract intent, obligations, variables, output contract and trust boundaries before line verdicts.
3. Ask the reviewer for one finding per physical line, exact source IDs, applicable dimensions and a replacement only when justified. Check conflict witnesses across lines and keep related lines together.
4. Validate schema and invariants. Resolve source IDs against the immutable evidence registry.
5. Render deterministic HTML/JSON and print a short terminal summary.
6. Optionally run fixed checks and repeated behavior tests. Report per-check pass rates, case count, repeats, raw output variance and model identity; use paired/cluster methods when justified and call sparse results inconclusive.

## Build and validation phases

- Research synthesis (complete): 22 briefs, evidence ledger, audit.
- Dependency confirmation and lock resolution (pending user confirmation): install only the concrete list in `docs/dependencies.lock` and copy pinned community files unchanged.
- Contract and mock core: schema, validators, source registry, mock provider, deterministic renderer.
- Review/apply CLI and host package: line protocol, decisions, history, Claude/Copilot adapters, optional inactive hook.
- Azure harness and Promptfoo bridge: trial calls, cost gate, raw-output assertions, optional embeddings and statistics.
- Docs/site and examples: LangChain-like navigation, evidence links, bad/good prompts, sample report.
- Verification: pytest/ruff, schema fixtures, no-egress mock, browser/download accessibility checks, Claude/Copilot/plugin validators, Azure smoke only with credentials, then local GitHub Pages build.

## Known unverified items

Real Azure structured-output compatibility, logprob availability, judge agreement, rubric calibration, embeddings thresholds, host installation/runtime semantics, browser save/download behavior, manual screen-reader checks, public-repo case-study outcomes, GitHub Pages deployment, and the improvement effect of rewrites all require direct tests. Mock mode proves plumbing only. Every docs-site claim must carry an evidence ID that resolves to `docs/evidence.md`; a docs build check rejects unlinked claims.
