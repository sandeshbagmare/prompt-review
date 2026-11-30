# Task board

Root maintains this shared board serially. Agents claim via message and their owned brief; this implements the user's no-conflicting-edits requirement. All research depends on reading the coordination files; no research task depends on product code.

| Task | Owner | Status | Dependencies | Blockers / owned path |
|---|---|---|---|---|
| R01 Claude guidance | r01_claude | complete | coordination | docs/research/r01.md |
| R02 OpenAI/Azure | r02_openai | complete | coordination | docs/research/r02.md |
| R03 Academic | r03_academic | complete | coordination | docs/research/r03.md |
| R04 Proven skills | r04_skills | complete | coordination | docs/research/r04.md |
| R05 Claude formats | r05_claude_plugin | complete | coordination | docs/research/r05.md |
| R06 Copilot formats | r06_copilot | complete | coordination | docs/research/r06.md |
| R07 Rubric | r07_rubric | complete | coordination | docs/research/r07.md |
| R08 Intent/conflicts | r08_intent | complete | coordination | docs/research/r08.md |
| R09 Harness | r09_harness | complete | coordination | docs/research/r09.md |
| R10 Embeddings | r10_embeddings | complete | coordination | docs/research/r10.md |
| R11 Report UI | r11_report | complete | coordination | docs/research/r11.md |
| R12 Docs/impeccable | r12_docs | complete | coordination | docs/research/r12.md |
| R13 Skill standards | r13_standards | complete | coordination | docs/research/r13.md |
| R14 Hooks/permissions | r14_hooks | complete | coordination | docs/research/r14.md |
| R15 Security | r15_security | complete | coordination | docs/research/r15.md |
| R16 Statistics | r16_statistics | complete | coordination | docs/research/r16.md |
| R17 Tests/CI | r17_ci | complete | coordination | docs/research/r17.md |
| R18 Prior art/tools | r18_prior_art | complete | coordination | docs/research/r18.md |
| R19 Accessibility | r19_accessibility | complete | coordination | docs/research/r19.md |
| R20 Adversarial audit | r20_audit | complete | R01–R22 briefs | docs/research/r20.md |
| R21 Interpretability | r21_interpretability | complete | coordination | docs/research/r21.md |
| R22 Context | r22_context | complete | coordination | docs/research/r22.md |
| S01 Synthesis/design/plan/evidence | root | complete | R01–R22, R20 final audit | docs/evidence.md, docs/design.md and plan committed |
| B00 Dependency installation | root | complete | user confirmation 2026-11-30 | requirements.lock, npm lock, upstream hashes verified |
| B01 Package scaffolding and dependencies | root | complete | B00 | pyproject.toml, src package, dependency lock |
| B02 Findings contract/validation | contract_builder | complete | B01 | src/prompt_review/contracts.py; tests/test_contract.py |
| B03 Offline report template/rendering | report_builder | complete | B01, interactive UI preference | src/prompt_review/render.py; templates/static; tests/test_render.py |
| B04 Azure/mock harness | harness_builder | complete | B01 | src/prompt_review/harness.py; tests/test_harness.py |
| B05 CLI/apply/history | root | complete | B02, B03, B04 | src/prompt_review/cli.py/apply.py/review.py |
| B06 Host packaging | host_package_builder | complete | B05 | Claude/Copilot adapters; hooks off |
| B07 Docs/site/CI | docs_site_builder | complete | B02-B06 | docs/site, workflows, examples |
| B08 Case studies | case_review_manager | complete static; live evaluation unmeasured | B07, frozen licensed inputs | ten reports,404lines,all apply/reject checks; no PRs |

Hypothesis tests to plan: rubric calibration, conflict detection precision/recall, model-specific rewrite regressions, embedding thresholds, judge agreement, schema retry bounds.
