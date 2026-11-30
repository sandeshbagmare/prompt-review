# Case 03 host semantic review

Reviewed `github/awesome-copilot` at the pinned commit as a reusable AGENTS.md template. This is not evidence of that repository's own deployed instructions. Repository/install/language placeholders are intentional and remain intact. The complete 32 physical lines each have an exact-source record.

The static index is **9.0/10**, an uncalibrated design hypothesis: intent 2, consistency/priority 1, context boundaries 2, output contract 2, examples/edge cases 2. Evidence IDs describe criteria and limits, not measured line effects. There are 30 keep and 2 needs_test verdicts, with no change/remove edits and no demonstrated cross-line conflict. The candidate is byte-identical to the original.

Line 17 requires reading a complete affected module plus owners, callers, tests and docs before any fix. A future test should compare a large-module localized fix with a broader change to establish whether that breadth is appropriate. Line 18 prohibits the reported provider/error text in production without qualifying legitimate provider-specific implementations. A future test should include both an overfitted reproduction patch and a valid provider-specific repair. These are prospective checks; no behavioral test was run and no substantive rewrite is justified from the file alone.

The pinned prompt-engineering-patterns and llm-evaluation skills and detail files were read AS-IS as reference data. No contained code was run. The protocol, design, evidence ledger, findings schema and review API were inspected. Only the owned case directory is written.

Precise runtime model identity is **unknown**. This is host semantic review; it is not an independent-model experiment or a measured production-model evaluation. Behavior, judge agreement and rewrite improvement are **not measured**. Embeddings are off. There were no Azure calls, paid inference, mock behavioral runs, fetched links, upstream script executions, commits or installs.

Direct `review.validate_review` and `review.reconstruct_candidate` checks passed before artifact generation. Source, licence and frozen-protocol hashes matched the manifest. CLI output and final artifact checks are recorded separately after execution.

CLI review completed with exit code 0 in supplied mode: `9.0/10 (static index); 32 lines; mode=supplied`. Final read-back validated saved findings, exact input equality, all 32 original records, candidate reconstruction, unchanged prompt/rewrite bytes, source digest/history identity, zero provider calls, disabled embeddings and absence of behavioral artifacts. The HTML includes the static score, measurement limits and template placeholders. `validation.json` records artifact hashes; no behavioral or visual-quality claim is inferred from these artifact checks.
