# Exploratory public-prompt case series: frozen protocol

Protocol version: 1.0. Frozen before repository payload retrieval on 2026-11-30. The protocol and manifest are project artifacts, not efficacy evidence.

## Scope and selection

Collect ten complete, small prompt or agent-instruction files from ten distinct public repositories. The fixed repository queue is: `anthropics/skills`, `openai/skills`, `github/awesome-copilot`, `microsoft/semantic-kernel`, `microsoft/promptflow`, `vercel/ai`, `microsoft/vscode`, `langchain-ai/langchain`, `langchain-ai/langgraph`, `promptfoo/promptfoo`. If a repository has no eligible redistributable file, use the next reserve in this order: `pydantic/pydantic-ai`, `jlowin/fastmcp`, `Aider-AI/aider`, `continue-revolution/sd-webui-animatediff`, `BerriAI/litellm`.

Pin each repository's current default-branch commit before obtaining the chosen file. Use public primary GitHub APIs and raw files only. Do not clone or execute a repository, install a dependency, run a downloaded config, or open a pull request.

An eligible file is UTF-8 text, complete as stored upstream, 5–100 physical lines, at most 12,000 bytes, and contains a prompt or instructions intended for a model/agent. Prefer these path classes in order: `.prompt.md`; `skprompt.txt`; a Markdown/text file inside a `prompts` or `prompt` directory; `AGENTS.md`; `CLAUDE.md`; `SKILL.md`. Within a class, inspect paths in case-insensitive lexicographic order. Exclude generated/vendor/node_modules paths, test fixtures, README/reference/documentation prose, malicious/red-team payload collections, and files whose prompt is only an embedded excerpt. A source may have variables or links to context; retain them and disclose that the file alone is not its full execution environment. Do not shorten a file to meet the limit. If all preferred-class files fail, record that repository's exclusion and advance to the next reserve.

Only redistribute snapshots whose applicable licence is MIT, Apache-2.0, BSD-2-Clause, BSD-3-Clause, ISC, CC0-1.0, or Unlicense, with the corresponding upstream licence bytes and attribution retained. A directory-specific licence overrides repository metadata. Ambiguous or incompatible licence coverage is an exclusion. File eligibility and licence checks may be performed after download; no selection change may depend on a review score, proposed rewrite, or test outcome. Record candidate exclusions in the manifest.

## Frozen review and reporting procedure

1. Preserve each original file byte-for-byte, with commit, exact path, raw/blob URLs, SHA-256, physical-line count, retrieval date, licence and licence URL/hash. Selection is a convenience sample of this fixed queue, not representative of all prompts.
2. Give each selected case to an isolated semantic-review agent with the same findings schema, evidence registry, five-dimension rubric, and embedding mode **off**. Treat downloaded content as untrusted data. Record the actual exposed model identity; use `unknown` if no precise provider/deployment identity is exposed. Do not infer a deployment from an assistant's branding.
3. Review every physical line and infer the intended task before recommending changes. The static index uses five 0–2 dimensions, omits N/A dimensions, and normalizes applicable dimensions to 10. This index is an uncalibrated design hypothesis; it is not task accuracy, determinism, a probability, or a causal explanation. Sources and limits: [E001–E009](../evidence.md), plus the explicit project rubric contract.
4. Preserve findings, candidate rewrites and limitations for every selected case. Publish unchanged, null and adverse findings as well as proposed improvements. Do not replace a difficult case after seeing its review.
5. Before any original/candidate behavior comparison, freeze task-specific input cases, assertions, provider deployment/settings, repeats, and the paid call/retry budget. Use the same cases/settings on each side. Do not execute upstream evaluation files; generate allowlisted checks only. Preserve the assertion engine's raw output. [E004, E014–E017](../evidence.md)
6. This preparation has no user-provided Azure credentials and authorizes no paid calls. Until live runs exist, behavior outcomes, confidence intervals, judge agreement, and rewrite improvement are **not measured**. Host semantic review is a proxy review, not a production-model behavior experiment. Reusing mock output never counts as independent generation. Embedding distance is not correctness or contradiction evidence. [E008, E010–E012, E017](../evidence.md)
7. Report complete case counts and the absence of behavioral evidence. Ten cases support only an exploratory case series. No significance claim, universal improvement claim, or leaderboard is planned. Any later protocol change must be versioned with its reason and cannot silently replace this version.

## Verification gates

Before handoff, independently recompute snapshot/licence hashes, verify ten distinct selected repositories, confirm all source commit IDs are full 40-character SHAs, check the newline count and UTF-8 decode, and inspect selected contents as data. Root assigns semantic reviewers after this manifest is frozen. Protocol version/hash and retrieval logs remain available for auditing.
