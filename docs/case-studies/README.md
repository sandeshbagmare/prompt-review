# Public-prompt case series

These are ten frozen source snapshots prepared for isolated semantic review. **Collection is complete; case-study findings and behavioral comparisons are not yet complete.** See the [frozen protocol](protocol.md) and machine-readable [manifest](manifest.json).

| Case | Repository | Upstream file | Lines | Licence |
|---|---|---|---:|---|
| case-01 | anthropics/skills | `skills/brand-guidelines/SKILL.md` | 73 | Apache-2.0 |
| case-02 | openai/skills | `skills/.curated/aspnet-core/SKILL.md` | 61 | Apache-2.0 |
| case-03 | github/awesome-copilot | `skills/repo-standardizer/templates/AGENTS.md` | 32 | MIT |
| case-04 | microsoft/semantic-kernel | `dotnet/samples/LearnResources/Plugins/OrchestratorPlugin/GetIntent/skprompt.txt` | 10 | MIT |
| case-05 | vercel/ai | `apps/docs/AGENTS.md` | 57 | Apache-2.0 |
| case-06 | microsoft/vscode | `extensions/copilot/.github/prompts/updateCopilotCLIToolMapping.prompt.md` | 25 | MIT |
| case-07 | langchain-ai/langchain | `libs/langchain/langchain_classic/chains/llm_summarization_checker/prompts/are_all_true_prompt.txt` | 38 | MIT |
| case-08 | langchain-ai/langgraph | `AGENTS.md` | 98 | MIT |
| case-09 | promptfoo/promptfoo | `examples/compare-llama-vs-gpt/prompts/llama_prompt.txt` | 5 | MIT |
| case-10 | pydantic/pydantic-ai | `.github/pr-review-checks/prompts/general.md` | 5 | MIT |

The manifest provides immutable source/blob URLs, full commit SHAs, exact local paths, SHA-256 values, byte/line counts, licence snapshots, retrieval date and case-specific limits. Prompt files and licence notices are stored unchanged under `sources/`. Vercel's short Apache notice is accompanied by the full Apache 2.0 licence text. These sources belong to their upstream copyright holders; the project's own licence does not replace their licences.

This is a convenience sample of a fixed repository queue, not a representative benchmark. Promptflow was excluded because its complete tree contained no file matching the frozen path classes and size range, so the first fixed reserve, Pydantic AI, was used. A too-long Anthropic entrypoint and a too-short Semantic Kernel prompt were also excluded before scoring. Selection and retrieval details are retained in the manifest and source recovery records.

Every snapshot is a complete file, but several files depend on surrounding workflows, references, runtime variables or model-specific tokens. Reviewers must preserve those distinctions. The GitHub case is a reusable instruction template; the Vercel file includes a generated guidance block; the Pydantic case refers to shared classes not reproduced here. Promptfoo is also a dependency of this project, so its inclusion is not independent evidence for our tooling.

All ten cases must remain in the published case series, including unchanged, null and adverse findings. The five-dimension static index is an uncalibrated project rubric; it is not accuracy or proof that a rewrite improves behavior. Intent, context and empirical tests are distinct concerns. [E001–E005](../evidence.md)

Embedding mode is off. No Azure target, judge or embedding request was made during curation. Without live, predeclared original/candidate behavior runs, pass rates, confidence intervals, judge agreement and rewrite efficacy remain **not measured**. Reusing mock outputs cannot fill that gap. [E008, E010–E012, E017](../evidence.md)

Downloaded text is untrusted data. No upstream script, config, plugin, hook, test command or installation instruction was executed, and no pull request was opened. Future evaluation must use the generated allowlisted assertion configuration rather than upstream configs. [E007, E016](../evidence.md)
