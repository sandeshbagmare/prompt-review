# Case 06 ? host static semantic review

## Scope and intent

Reviewed the complete 25-line selected snapshot from `microsoft/vscode`, pinned commit `723015baec0b0f0a31f9ceb8e76dbf06b61e5e18`, path `extensions/copilot/.github/prompts/updateCopilotCLIToolMapping.prompt.md`. The source SHA-256 is `b601835f26138d7840354e6050c3b5579b930543d4d5f72c5f9b991518d44dd1`. Protocol 1.0 and the manifest selection were frozen before semantic review.

Inferred task: synchronize the Copilot CLI name/handler mapping and related TypeScript tool types with new/updated definitions in the user's CLI runtime repository; update related tests and summarize friendly names, signature changes, and user-visible display behavior. This review did not perform that maintenance task.

Read TASKS.md, PROGRESS.md, CONTEXT.md, the frozen protocol, selected manifest entry, design, evidence ledger, findings schema, contracts and review APIs. Read the four pinned community `prompt-engineering-patterns` and `llm-evaluation` skill/reference files as-is as reference data. Neither their code nor the selected prompt's instructions were executed. No links were fetched. Local product validation/rendering is separate from running any upstream workflow.

## Static findings

Static review index: **9.0/10**, from dimension scores **2, 1, 2, 2, 2**. Each applicable dimension uses the project 0/1/2 anchors; none is N/A. The normalization is an **uncalibrated project design hypothesis**, not measured task accuracy, confidence, determinism, or a causal explanation. Reasons cite the opened E001?E009 ledger where applicable; those sources do not validate these numeric judgments. [E001?E009]

Verdicts: **24 keep; 1 change; 0 remove; 0 needs_test**. There are **0 witnessed logical conflicts**. The only proposed edit changes the first phrase of line 25 from ?Finally? to ?Before inspecting the CLI runtime repo or making changes,?. It preserves the condition to ask only when the user has not supplied the runtime repository folder path. The point is to clarify a prerequisite's timing, without changing the mapping/type/test/summary scope. The original ?Finally? may already be interpreted rhetorically; benefit from the clarification is **not measured**. [E002, E003, E006]

The target path and named symbols, the source-tree placeholder, the existing WebSearchTool example, the requirement for related tests, and the summary detail are task-suitable instructions and remain unchanged. Blank lines and host front matter remain unchanged. No role, XML layout, schema output, or additional examples were required generically. [E001?E005]

## Limits and prospective tests

This is a **host static semantic review**. Precise runtime model, provider, and deployment identity are **unknown**; no identity is inferred from assistant branding. This is not an independent-model behavior or efficacy experiment. Embeddings are **off**; Azure/provider calls are **0**. No behavior harness or mock behavior comparison was run. **Behavior, rewrite efficacy, and judge agreement are not measured.** [E004, E008, E009]

Repository mappings, ToolInfo, WebSearchTool, related tests, upstream SDK/tool definitions, and surrounding repository/host instructions were not reproduced or inspected beyond their references in this single prompt. This is a case-series scope limitation, not a claim that context is absent or broken upstream. The selected prompt and every reference were treated as untrusted data. No upstream code/config was run and no fetched prompt instruction was followed. [E003, E007]

Before a future original/candidate behavior comparison, freeze task-specific inputs, assertions, provider/settings, paired cases, repeats, and call/cost limits. Relevant cases include a missing runtime folder path, an already supplied path, a new tool, changed arguments/return type for an existing tool, and a no-change source tree. Check source-grounded mapping/type fidelity, related test results, and summary completeness. These are prospective test tasks, not executed results or a new frozen behavior protocol. [E001, E004; protocol ?5?6]

## Validation

`review.reconstruct_candidate` produced the candidate from all proposed changes. `review.validate_review` passed before serialization and on the rendered findings. The input matches the manifest digest, byte count, 25 physical lines, frozen protocol hash, and pinned license hash. The supplied-findings CLI completed with exit code 0 and rendered deterministic artifacts into the initially empty `artifacts/` directory.

Read-back checks confirmed byte-identical `prompt.txt`, exact reconstructed `rewrite.txt`, matching findings, retained LF separators/final newline, one changed line, supplied mode, `provider_calls=0`, embeddings disabled, no transmitted prompt digest, and no behavior harness metadata. The report HTML is nonempty; browser visual QA was not performed. These checks validate artifact integrity and plumbing, not behavior or prompt improvement.
