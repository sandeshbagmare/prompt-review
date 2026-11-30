# Case 02 semantic review notes

This is a host semantic review of the complete `openai/skills` ASP.NET Core skill entrypoint at commit `49f948faa9258a0c61caceaf225e179651397431`. Precise runtime reviewer model, provider, and deployment identity are unknown. No independent-model comparison was performed.

## Intended task and context

The entrypoint routes an agent building, reviewing, refactoring, architecting, or upgrading ASP.NET Core applications. It asks the agent to identify framework/SDK/app-model context, load focused references, prefer framework defaults, preserve repository conventions, and verify freshness-sensitive features using official sources. It is not a single-turn answer-generation template. A fixed JSON format, universal role, XML wrapper, or few-shot examples are not requirements for this task. [E001, E002, E003, E005]

The case intentionally contains only the complete entrypoint. Its linked guides were not included or opened; their availability and contents remain outside the evidence. Detailed testing instructions, examples, security rules, and other surrounding guidance may live there. This review does not claim those are absent upstream or score their unseen contents as either good or deficient.

## Static findings

- Static review index: **8.8/10**, using intent/specificity 2, consistency/priority 1, context boundaries 2, output contract N/A, examples/edge cases 2. The applicable-score calculation is `5 * (2 + 1 + 2 + 2) / 4 = 8.75`, rounded half-up to 8.8. This uncalibrated project index is not task accuracy, determinism, a correctness probability, or an improvement estimate. [E004]
- All **61 physical lines** have exact-source records: **59 keep, 1 change, 0 remove, 1 needs test**. Blank lines and the final newline are preserved.
- **Line 19: change.** `Open exactly one primary app-model reference` is unconditional. An isolated cross-cutting task can need no app-model guide; a task spanning models can need more than one. The single proposed replacement is `4. Open only the app-model references needed for the task:`. It aligns reference selection with line 12's minimum-relevant-context rule. The conflict record cites lines 12 and 19 as a task-scope tension, not an observed failed execution. [E002, E003, E006]
- **Line 35: needs test, unchanged.** The rule expressly dates its version preference to March 2026. Its interaction with line 34's latest-stable default should be checked at a later release date. No present-day .NET release status was fetched or asserted, and no version substitution is justified by this review alone. [E002, E004]
- Existing target-pin precedence, migration exceptions, repository conventions, progressive reference selection, and official-source freshness checks are retained. The reasons describe observable wording and routing, not hidden model causes. [E002, E003, E009]

## Validation and generated artifacts

The original byte SHA-256 is `1f487ef3565e5ac1ee6c93cbeb9ac666292b30285877c82ddb0a77c9777fe92f` (5,544 bytes, 61 physical lines). It matches the frozen manifest. The local license and frozen protocol hashes were also matched to the manifest before artifact generation.

`prompt_review.review.validate_review` passed for the input and saved findings. `review.reconstruct_candidate` exactly reproduces both `rewritten_prompt` and `artifacts/rewrite.txt`; only line 19 changes. The saved original is byte-identical to the frozen source. This checks schema, line coverage/order, exact original text, evidence-ID membership, normalized score, digest, conflict witnesses, and edit/candidate integrity.

Executed from the repository root:

```text
.venv/Scripts/python.exe scripts/prompt-review.py review docs/case-studies/sources/openai--skills/original.txt --findings docs/case-studies/reviews/case-02/findings-input.json --output docs/case-studies/reviews/case-02/artifacts
```

The output directory was empty before execution. The CLI exited 0 and generated `prompt.txt`, `rewrite.txt`, `findings.json`, `report.json`, `history.json`, and `report.html`. Its metadata records supplied mode, zero provider calls, and embeddings disabled. `provenance.json` records local input/reference/artifact hashes. The supplied-mode CLI does not independently verify reviewer identity.

## Limits and unrun checks

Behavior is **not measured**. There were no Azure, embedding, paid provider, mock behavioral, upstream task-execution, or external-link calls. The original and pinned vendor code examples were read as untrusted data and never executed. The pinned prompt-engineering and evaluation files were read as-is as reference material; their example scripts and broad prescriptions do not override the task-specific rubric or frozen protocol. [E007, E008]

Before any behavioral comparison, freeze task cases, assertions, provider/settings, repeats, and cost budget as required by the protocol. Useful proposed cases are isolated middleware/logging work, an existing app spanning MVC and APIs, an ordinary single-app-model task, a repository-pinned older target, and a later-date new-project request. These are suggestions only: no such comparison, regression check, judge agreement estimate, confidence interval, or candidate benefit was measured. The candidate can regress behavior and remains unvalidated empirically. [E004]
