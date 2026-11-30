# Exploratory case series: static review results

All ten frozen cases were reviewed in separate host-agent task contexts. Every one of the 404 physical lines is retained in validated findings. The series contains 375 Keep, 5 Change, 0 Remove and 24 Needs test verdicts. Five proposed candidates differ from their originals; five remain byte-identical. These are static observations, not measured rewrite improvements. [E004](../evidence.md)

Each case has one review. Precise runtime model, provider and deployment were not exposed and are recorded as **unknown**. These are not claimed to be different models or statistically independent samples. The configured CLI made zero Azure evaluation calls; host review billing and token usage are unknown. Embeddings were off. No mock behavior outputs were used. [E004, E017](../evidence.md)

The five-dimension static index is an **uncalibrated project hypothesis**. Scores assess visible instructions under different task scopes and should not be compared as a leaderboard, task accuracy or probability. There are no candidate after-scores, score-gain claims, target-model behavior results, confidence intervals or judge-agreement estimates. [E001, E004, E017](../evidence.md)

## Complete outcomes

| Case | Repository | Lines | Static index / 10 | Keep | Change | Remove | Needs test | Candidate | Artifacts |
|---|---|---:|---:|---:|---:|---:|---:|---|---|
| case-01 | `anthropics/skills` | 73 | 8.0 | 65 | 1 | 0 | 7 | Proposed edit | [Report](reviews/case-01/artifacts/report.html), [findings](reviews/case-01/findings-input.json), [notes](reviews/case-01/notes.md) |
| case-02 | `openai/skills` | 61 | 8.8 | 59 | 1 | 0 | 1 | Proposed edit | [Report](reviews/case-02/artifacts/report.html), [findings](reviews/case-02/findings-input.json), [notes](reviews/case-02/notes.md) |
| case-03 | `github/awesome-copilot` | 32 | 9.0 | 30 | 0 | 0 | 2 | Unchanged | [Report](reviews/case-03/artifacts/report.html), [findings](reviews/case-03/findings-input.json), [notes](reviews/case-03/notes.md) |
| case-04 | `microsoft/semantic-kernel` | 10 | 7.0 | 7 | 1 | 0 | 2 | Proposed edit | [Report](reviews/case-04/artifacts/report.html), [findings](reviews/case-04/findings-input.json), [notes](reviews/case-04/notes.md) |
| case-05 | `vercel/ai` | 57 | 10.0 | 53 | 0 | 0 | 4 | Unchanged | [Report](reviews/case-05/artifacts/report.html), [findings](reviews/case-05/findings-input.json), [notes](reviews/case-05/notes.md) |
| case-06 | `microsoft/vscode` | 25 | 9.0 | 24 | 1 | 0 | 0 | Proposed edit | [Report](reviews/case-06/artifacts/report.html), [findings](reviews/case-06/findings-input.json), [notes](reviews/case-06/notes.md) |
| case-07 | `langchain-ai/langchain` | 38 | 9.0 | 36 | 1 | 0 | 1 | Proposed edit | [Report](reviews/case-07/artifacts/report.html), [findings](reviews/case-07/findings-input.json), [notes](reviews/case-07/notes.md) |
| case-08 | `langchain-ai/langgraph` | 98 | 9.0 | 94 | 0 | 0 | 4 | Unchanged | [Report](reviews/case-08/artifacts/report.html), [findings](reviews/case-08/findings-input.json), [notes](reviews/case-08/notes.md) |
| case-09 | `promptfoo/promptfoo` | 5 | 8.3 | 3 | 0 | 0 | 2 | Unchanged | [Report](reviews/case-09/artifacts/report.html), [findings](reviews/case-09/findings-input.json), [notes](reviews/case-09/notes.md) |
| case-10 | `pydantic/pydantic-ai` | 5 | 9.0 | 4 | 0 | 0 | 1 | Unchanged | [Report](reviews/case-10/artifacts/report.html), [findings](reviews/case-10/findings-input.json), [notes](reviews/case-10/notes.md) |

The table follows frozen case-ID order. Every selected outcome is published, including unchanged candidates and unresolved test questions. One task-scope tension has line witnesses in case-02; none is claimed as an observed target-model failure. [E006](../evidence.md)

## Offline workflow verification

For every case, validation recomputed snapshot and licence hashes, exact physical-line coverage, score arithmetic, evidence IDs, candidate reconstruction, findings/HTML binding and saved history identity. Synthetic All-Apply decisions produced the exact proposed candidate; All-Reject decisions reproduced the exact original bytes. Choices were bound to the original digest, review ID and findings digest. Sources remained unchanged. These checks establish artifact and workflow integrity only; they do not establish semantic correctness or improved behavior. [E004, E010, E020](../evidence.md)

Frozen protocol SHA-256: `a7cd349c8f5cd56bd2dfe033367d955993364d498d68f566279d6d328acf7d51`.

Input manifest SHA-256 at aggregate verification: `ada0c6bfa0333687c3cd6549df964228445959bf63e85f583baaf7433f9bcf43`.

The complete per-case hashes and verification booleans are in [results.json](results.json). Each case links its original review history there. No follow-up semantic review or behavioral retest was fabricated.

## Scope limits

- Fixed-queue convenience sample, not representative of prompts or repositories.
- One host semantic review per case; exact model/provider/deployment is unknown. Neither inter-rater agreement nor model diversity was established.
- The five-dimension static index is an uncalibrated project hypothesis; heterogeneous-task scores are not a leaderboard or comparable accuracy measurements.
- No original/candidate behavior cases were run or target-model generations collected; improvement, regression rate, determinism and statistical significance are not measured.
- All five edited and five unchanged candidates are retained, along with Needs test findings. There are no candidate after-scores or semantic score deltas.
- Synthetic All-Apply and All-Reject choices test workflow integrity only; they are not user acceptance or efficacy evidence.
- These are complete single-file snapshots. Surrounding guides, runtime tools, applications and model-specific template interpretation were not reproduced.
- Promptfoo is both a project dependency and one sampled repository; this overlap offers no independent tool-efficacy evidence.

The [frozen protocol](protocol.md), [manifest](manifest.json), byte-preserved sources and accompanying licences document selection. The source snapshots were not executed. Case-09 samples Promptfoo, also a project dependency; that disclosed overlap provides no independent tool-efficacy evidence. [E007, E013, E016](../evidence.md)
