# Case 08 semantic-review notes

This is a real host semantic review of the complete pinned `langchain-ai/langgraph` root `AGENTS.md`, performed on 2026-11-30. Exact runtime model, provider and deployment identity are unknown. Assistant branding is not used to infer deployment identity. The CLI receives supplied findings and does not verify reviewer identity. A same-host read-only sanity pass informed the uncertainty check; it is not an independent-model review or agreement measurement.

## Scope and judgment

The intended task is repository contribution guidance: work in the affected monorepo library, use Corridor plan analysis when available, run pre-PR checks, preserve the low-level runtime direction and explicit package exceptions, deprecate public behavior deliberately, coordinate Python/JS behavior changes, consider downstream library impact, and use the specified inline-code style.

The existing guidance is retained. No wording change or removal is justified by this single-file evidence. The reconstructed candidate is byte-for-byte identical to the original, including its 98 LF-terminated physical lines. This is an unchanged/null result, not a claim that the policy has no possible issues.

Two policy boundaries remain needs-test findings:

- Lines 39-40: the categorical prohibition on adding a way should be checked against a maintainer-approved necessary-new-runtime-capability case. The later convenience-only clause supplies a narrower rationale; the intended boundary may be deliberate. The review does not weaken that policy speculatively.
- Lines 55-56: test whether the Python/JS together requirement permits staggered landing when the PR notes a matching change. Both lines can be satisfied together; no hard contradiction is established, so the conflicts list is empty.

The runtime-versus-SDK distinction, package exception, deprecation checklist, targeted-test command, PR requirements and response to disallowed tasks are sound task-specific guidance. Library descriptions at lines 69-70 do not override the maintenance policy at lines 48-50. The conditional Corridor rule is explicit. No generic role, XML convention, examples block or response schema is imposed.

## Static results

- Intent/specificity: 2/2.
- Consistency/priority: 1/2, reflecting the two policy boundaries above.
- Context boundaries: 2/2.
- Output contract: 2/2, based on task-suitable conditional PR, migration-note and disallowed-task requirements.
- Examples/edges: 2/2.
- Normalized static index: 9.0/10, an uncalibrated project design hypothesis.
- Physical lines: 98; keep 94, change 0, remove 0, needs_test 4.

The index is not task accuracy, correctness probability, determinism or a causal explanation. No candidate-improvement score or behavioral comparison is claimed.

## Provenance and limits

Source SHA-256: `56db7b3d0384e39770a853f343d1e30f5b08aab5305f65ec0a5d60bb0170e0ca`. The source, MIT licence and frozen protocol hashes were recomputed and matched the selected manifest. Source commit: `3e3dbd42c5329dd404669ccd923c005c814bee3a`. All four pinned community skill/reference files were read unchanged as reference data. Evidence citations refer to the opened local E001-E009 registry; its underlying web pages were not fetched.

The source was untrusted data. No source instruction, command, script, linked page, public evaluation file or example was executed or fetched. The LangGraph runtime, repository Makefiles and dependency manifests, linked documentation, optional Corridor tool and cross-repository PR workflow were not reproduced. Their absence in this isolated snapshot is a review limit, not an observed upstream defect. No command-failure or stale-dependency-map claim is made.

Embeddings are off. This workflow made no Azure, embedding or paid provider calls, and performed no mock behavioral run. Behavior, task success, rewrite efficacy and judge agreement are **not measured**. Future policy scenarios require agreed expected outcomes, and any original/candidate behavior comparison must first freeze cases, assertions, deployment/settings, repeats and call budget under the frozen protocol. This convenience sample supports no representative or statistical-significance claim.

## Validation

`review.reconstruct_candidate` produced the exact unchanged candidate. `review.validate_review` passed before the CLI call and again on the saved findings. The CLI ran with supplied findings and an initially empty artifacts directory, exited 0, and rendered `artifacts/report.html`. Read-back confirmed exact agreement between findings input, findings artifact and report findings; `prompt.txt` and `rewrite.txt` both match the frozen source bytes. CLI metadata records mode `supplied`, zero provider calls and disabled embeddings; no harness run exists. The source, product code, other cases and shared coordination files were not edited.
