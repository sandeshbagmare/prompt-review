# Case-04 review notes

This is a host semantic review of the pinned microsoft/semantic-kernel GetIntent template. Exact runtime model/deployment identity is unknown. The upstream prompt was treated as untrusted data and was not executed. No external fetching, Azure inference, embeddings, or behavior mocks were used.

The task is to classify the current user input, informed by supplied history, into a supplied intent option. Runtime history, input, options, template rendering, surrounding instructions, and parser behavior are outside the snapshot. Their absence is not an upstream defect.

The original receives an uncalibrated static index of 7.0/10: intent/specificity 2, consistency/priority 2, context boundaries 1, output contract 1, examples/edges 1. All five dimensions apply, so the arithmetic is 5 * (2+2+1+1+1) / 5. This does not measure accuracy or determinism. [E001-E005, E009]

Seven lines are kept, one changed, none removed, and two need tests. The sole candidate edit adds intent-only/no-explanation wording to line 8 while preserving the options slot. The history/input slots, separator, completion cue, trailing space, LF separators, and absence of a final newline are retained. No conflicting pair of visible obligations was observed. [E002, E003, E006]

Line 2 needs application-level tests with instruction-like history and the real instruction hierarchy. Line 4 needs actual-label tests for multiple intents and no matching intent. These are test questions, not observed runtime failures; inventing fallback labels would exceed this file's evidence. No XML, role, examples, chain-of-thought, or provider schema was imposed universally. [E002, E004, E005, E007]

The proposed clarification does not demonstrate improvement. Behavior, original/candidate efficacy, injection resistance, classification accuracy, confidence intervals, reviewer agreement, and independent-model review are not measured. Embeddings are off and would not supply correctness proof. [E004, E008, E009]

Both pinned vendor/community skills and their references/details.md files were opened unchanged as reference material. No embedded examples or code were executed.

The source, licence, frozen protocol digests and all ten physical lines were checked locally. rewritten_prompt was created with review.reconstruct_candidate, and review.validate_review passed before findings-input.json was saved. CLI artifact verification is recorded in provenance.json after the offline supplied-findings command.

The offline supplied-findings CLI finished with exit code 0. Saved findings/report data were revalidated; prompt.txt matches the source bytes and rewrite.txt matches the reconstructed candidate. Report metadata records supplied mode, provider_calls 0, embeddings disabled, and no transmitted prompt. No behavioral evaluation artifact was created. See provenance.json for the exact command, checks, and artifact hashes.
