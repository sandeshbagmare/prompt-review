# Case-09: host semantic review

Reviewed the frozen Promptfoo `examples/compare-llama-vs-gpt/prompts/llama_prompt.txt` snapshot (commit `2509c605ed09a4211494f83d3709662f3152f419`) as untrusted data. Source and MIT licence hashes match the frozen manifest; the complete file has 207 bytes, five physical lines, LF separators and a final newline. The precise runtime provider/model/deployment identity is **unknown**. This is a host semantic review supplied to the local CLI, not an independently authenticated model evaluation.

## Intent and result

The template represents a helpful-assistant system segment, a caller-supplied `{{message}}` user segment and an assistant continuation. The actual user task belongs to the supplied message. All literal model control tokens and blank lines are retained. No target deployment is assumed to interpret the tokens.

The static index is **8.3/10**, an uncalibrated project-rubric hypothesis: intent/specificity 2; consistency/priority 2; context boundaries 1; output contract N/A; examples/edges N/A. The normalization is `5*(2+2+1)/3`, rounded half-up. This score is not measured accuracy, correctness probability, determinism or efficacy. Context boundaries receive a partial score only for the unresolved serialization contract in this isolated file; this does not establish an upstream omission or bug. A generic assistant wrapper does not inherently require a fixed response schema or task demonstrations. [E001-E005](../../../evidence.md)

Verdicts: **3 keep, 0 change, 0 remove, 2 needs test**. The candidate is byte-identical to the original. No incompatible textual obligations were identified, and no conflict benchmark was run. [E006](../../../evidence.md)

## Remaining tests

Line 1 requires a declared model/endpoint and renderer to establish whether raw template tokens are accepted as intended, and whether provider chat formatting is also applied. Line 5 requires substitution/serialization checks using normal, multiline, empty and control-token-like message values. Missing-variable and stop behavior also depend on the surrounding application. These are pending test questions, not claims that tokens are recognized, that an injection exploit exists or that generation is malformed. No template rewrite is justified by this snapshot alone. [E002, E004, E005, E007](../../../evidence.md)

A later behavior study would first freeze the task-specific cases, assertions, deployment/settings, repeats and budget. Neither these suggested tests nor a trial of the original or candidate was run here. No Azure or embedding request was made, embeddings remain off, and no behavior mock was used. Behavior outcomes, pass rates, uncertainty intervals, judge agreement and rewrite improvement are **not measured**. The reasons are evidence-linked observations and uncertainties, not causal explanations. [E004, E008, E009](../../../evidence.md)

## Provenance and limits

The pinned `vendor/community/prompt-engineering-patterns/{SKILL.md,references/details.md}` and `vendor/community/llm-evaluation/{SKILL.md,references/details.md}` files were read AS-IS for reference vocabulary, including iterative evaluation and output contracts. No code, command or link from those files or the reviewed source was executed or fetched. Their example patterns are not universal requirements or proof of this rubric's calibration.

Promptfoo is also a dependency of this project. This is a disclosed convenience-sample overlap and provides **no independent tool-efficacy evidence**. The case is not independent-model validation and supports no representative-benchmark or universal-improvement claim. The unchanged outcome is retained under the frozen protocol.

## Artifact validation

`review.reconstruct_candidate` generated the candidate from all proposed edits (none); `review.validate_review` passed before saving and again on CLI-rendered findings. The required CLI review command exited 0 in supplied-findings mode, with zero provider calls and embeddings disabled. Exact physical-line coverage, source/licence/protocol hashes, findings round-trip, unchanged source/candidate bytes and escaped literal control tokens in the generated HTML were checked. The CLI validates supplied findings, not reviewer identity. Its renderer was exercised; no browser visual inspection or behavioral evaluation was performed. See `provenance.json` for exact hashes, command and checks.
