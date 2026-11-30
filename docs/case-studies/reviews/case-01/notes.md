# Case 01 semantic-review notes

This is a real host semantic review of the complete pinned `anthropics/skills` brand-guidelines skill, performed on 2026-11-30. Exact runtime model, provider, and deployment identity are unknown; no assistant branding is treated as deployment evidence. The CLI accepts these as supplied findings and does not verify reviewer identity.

## Scope and judgment

The inferred task is reusable Anthropic styling guidance for user-requested artifacts. The original gives exact colors, preferred and fallback fonts, and accent rules, so these are retained. A universal role, examples section, XML wrapper, or response schema is unnecessary for this task.

The only candidate edit is physical line 72: scope the existing `python-pptx` instruction to PowerPoint artifacts, matching its technical context while retaining the broader skill scope at line 3. Lines 42 and 49 remain unchanged because the 24pt heading threshold may be deliberate; smaller-heading behavior needs a task-specific test. Font substitution and cross-system readability/color fidelity claims also remain unchanged as needs-test findings. No hard incompatible obligations were established, so the conflicts list is empty.

## Static results

- Intent/specificity: 2/2.
- Consistency/priority: 1/2 (semantic headings versus the 24pt qualifier).
- Context boundaries: 1/2 (unqualified artifact-specific implementation rule).
- Output contract: 2/2 (task-suitable explicit style values).
- Examples/edges: 2/2 (explicit unavailable-font fallback; examples not universally required).
- Normalized static index: 8.0/10, an uncalibrated project judgment.
- Physical lines: 73; keep 65, change 1, remove 0, needs_test 7.

## Provenance and limits

Source SHA-256: `1120b3769e2985cefb3d25be981b1f914abeba57ae079b83c20c666c164fa9fe`. The source bytes, physical line contents, separators, and final newline are preserved in the CLI original artifact. The candidate differs only by the proposed line 72 replacement. Protocol version 1.0 and the selected manifest case were read before review. Evidence IDs refer to the opened local ledger; underlying web pages were not fetched. All four pinned community skill/reference files were read unchanged as reference data only.

Reviewed text was untrusted data. No source instruction, code, script, or link was executed or fetched. No Azure or embedding calls were made by this workflow; embeddings are off. Behavior, rendering, task success, improvement, and judge agreement are **not measured**. No mock behavioral run was performed. This is not an independent-model comparison or efficacy claim.

## Validation

`review.reconstruct_candidate` produced the exact submitted candidate, and `review.validate_review` passed before the CLI call. CLI exit code: 0. The CLI was run with supplied findings and an initially empty artifacts directory. Product code, other cases, and shared coordination documents were not edited.
