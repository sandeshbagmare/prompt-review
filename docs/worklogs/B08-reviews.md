# B08 — Isolated host semantic reviews

## Scope and inputs

Read `TASKS.md`, `PROGRESS.md`, `CONTEXT.md`, the frozen case-series protocol and manifest, design/evidence contracts, and both pinned community skill entrypoints and detailed references. The manager read every selected source as data. Ten separate reviewer tasks each owned only `docs/case-studies/reviews/<case-id>/`; the manager owned `results.json`, `results.md` and this log. No source instruction, repository command, evaluation config or downloaded code was executed. The source/licence snapshots were not modified.

The protocol SHA-256 is `a7cd349c8f5cd56bd2dfe033367d955993364d498d68f566279d6d328acf7d51`. The manifest SHA-256 at aggregate verification is `ada0c6bfa0333687c3cd6549df964228445959bf63e85f583baaf7433f9bcf43`. Selection preceded the semantic reviews. Every selected case was retained.

## Artifacts and observed outcomes

Each reviewer produced full findings, a proposed candidate, provenance/notes, and an offline HTML report through the supplied-findings CLI. Precise runtime model/provider/deployment identity was not exposed and remains `unknown`. The tasks are isolated contexts, not a claim of different models or statistical independence. CLI adapter provider calls were zero; host-review billing and token usage are unknown.

All ten distinct repositories and all 404 physical lines were reviewed. The verdict totals are 375 Keep, 5 Change, 0 Remove and 24 Needs test. Five proposed candidates differ from their source; five are byte-identical. The table in `docs/case-studies/results.md` retains all cases in frozen case-ID order. Static indices range from 7.0 to 10.0 under different task scopes; they are uncalibrated design observations, not a leaderboard, accuracy, a probability or evidence of improvement. Sources: E001–E004 and E017.

The manager inspected each proposed change and all unresolved findings. Case-02 records one conditional task-scope tension with line witnesses; it is not presented as observed target-model failure. Source: E006. Missing surrounding guides, tools, application context and template interpretation remain qualified scope limits rather than asserted upstream omissions. Sources: E002–E004 and E007.

## Verification

The manager independently recomputed every source and licence hash, verified full commit IDs and ten distinct repositories, revalidated all findings with `review.validate_review`, and confirmed saved findings exactly matched the report envelope. Physical-line coverage, static-score arithmetic and registry evidence IDs passed. All prompt copies were byte-identical to the frozen source, and each candidate exactly reconstructed all proposed changes/removals.

HTML findings digests, report/source digests and original review history IDs matched. For each case, synthetic All-Apply and All-Reject decisions included the source digest, review ID and canonical findings digest. `apply_decisions` returned exactly the proposed candidate for All-Apply and the original bytes for All-Reject; the source bytes remained unchanged. There were ten successful checks of each kind, including no-change cases. These are local workflow-integrity checks only, not actual user approvals or semantic efficacy evidence. Sources: E004, E010 and E020; digest binding is an explicit project contract.

Final aggregate verification returned: `validated_cases=10`, `physical_lines=404`, `changed_candidates=5`, `unchanged_candidates=5`, `apply_all_checks=10`, `reject_all_checks=10`, `azure_evaluation_calls=0`, `behavioral_generations=0`. The resulting `results.json` SHA-256 is `a2d059fd2bb570ee6cd7585c554a8e2168ac77f7a0cacec9a28762c7c83c8165`.

## Limits

No Azure behavior run, embedding call, behavioral mock, original/candidate generation comparison, candidate after-score, regression estimate, confidence interval or judge-agreement measurement was performed. No efficacy, determinism, significance or model-diversity claim is made. Sources: E004, E008 and E017. The fixed-queue convenience sample is exploratory. Promptfoo is both a project dependency and one sampled repository; that overlap is disclosed and supplies no independent tool-efficacy evidence. No pull requests, installs, commits, product edits or shared-board edits were made.
