# Case 10 host semantic review

The pinned Pydantic AI `general.md` is a focused code-review check composed with shared issue classes, a supplied file list, and named threat-model sections. It directs the reviewer to cover all listed files and to flag PR-content use of CI job capabilities. The visible obligations are compatible and the CI/action condition is concrete. [E001, E002, E006, E007]

The review is a host semantic review. Precise runtime provider, model, and deployment identity are unknown. The pinned prompt-engineering-patterns and llm-evaluation entrypoints and details were read unchanged as reference data, and no example code was executed. A same-host read-only sanity check informed editorial checking; it supplies no independent-model evidence.

Five physical lines were reviewed exactly, including both blank separators. Verdicts: four keep, one needs_test (line 3), zero change, zero remove. The unchanged candidate is deliberate: the missing composed execution context does not justify inserting new rules into this local check. No conflict witnesses are asserted. [E002, E003, E006]

The static index is 9.0/10: intent/specificity 2; consistency/priority 2; context boundaries 2; output contract 1; examples/edge cases 2. This five-dimension 0/1/2/N/A rubric normalizes applicable scores to ten and is an uncalibrated design hypothesis. The output rating describes local explicitness only: the parent prompt may supply the reporting schema. No local output-format rewrite is proposed. [E001, E002, E004]

The shared classes above, listed files or diffs, `THREAT_MODEL.md`, surrounding prompt, and output schema were not reproduced. They may fully resolve the visible references; their absence here is not an upstream defect. Line 3 needs an integration test with that composed context. Candidate and original remain byte-identical, including LF separators and final newline. [E003, E004]

Embeddings were off. No Azure or other evaluation-provider calls, upstream execution, source-link fetching, or behavior mock occurred. Behavior, judge agreement, and rewrite efficacy are not measured. The score and line reasons do not establish accuracy, determinism, causal explanations, or prompt improvement. Evidence IDs name opened repository-ledger principles, not case-specific efficacy proof. [E004, E008, E009]

Before future behavior evaluation, freeze the full composed context, original/candidate inputs, expected findings and no-finding cases, provider/deployment/settings, repeats, and cost/retry budget. Include a workflow/action case where PR text or code reaches a job-held capability, a workflow without such a crossing, and an ordinary file crossing a named boundary. Check coverage, false flags, and conformance to the caller's actual output contract. These are proposed tests only; no outcomes have been simulated. [E001, E004, E007]

Validation uses `review.reconstruct_candidate` and `review.validate_review`, plus the supplied-findings CLI. Source bytes, five-line coverage, source and license digests, and the frozen protocol digest were checked before rendering. See `provenance.json` for the confirmed artifact status.
