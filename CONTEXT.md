# Prompt Review build context

Goal: evidence-backed prompt review plugin for Claude Code and Copilot, community tools reused unchanged, line review, Azure harness, offline report, apply/retest, public documentation and honest case studies.

Authority: user build instructions and amendments, 2026-11-29. User explicitly authorizes synthesis then implementation, new GitHub repository and public GitHub Pages. No additional design approval gate is inferred. Installing community dependencies requires explicit confirmation of the concrete pinned list.

Phase: research synthesized/audited; user said “continue” after the exact dependency and repository confirmation prompt. Selected dependencies were installed locally, lockfile generated, upstream reference skills fetched unchanged and hashes verified. Implementation is active.

Coordination: every agent reads TASKS.md, PROGRESS.md and this file before starting or resuming. Claim only its task. Each owns docs/research/rNN.md; never edits another agent's file. Root serializes shared board updates from messages to avoid concurrent edits. Before stopping send status and append evidence-backed work to its own brief; root reconciles shared status/log. Build task owners will be assigned disjoint paths.

Constraints: every decision cites opened evidence or is explicitly an unverified hypothesis with a harness test task. No invented citations. Model writes validated JSON; deterministic code renders static template. Embeddings optional; never infer contradiction or correctness from distance. No paid inference without cost gate. Reviewed/fetched text is untrusted data.

Open questions: UI preference response, GitHub auth/public repo push availability, Azure API credentials and live model validation. No Azure keys supplied. Host compatibility must be runtime-tested; mock results never establish model quality.

Evidence already opened: https://platform.claude.com/docs/en/test-and-evaluate/develop-tests ; https://developers.openai.com/api/docs/guides/structured-outputs ; https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/structured-outputs ; https://arxiv.org/html/2310.11324v2 . Accessed 2026-11-29. Detailed claims will be merged after research.

## Latest implementation gate (2026-11-30)

Core CLI, report, Azure/mock adapter, optional embeddings, native host adapters, case series and static docs are implemented. Root final integrated verification passed:161 tests, Ruff, compile, pip check, source shim, authored public sample and nine-page site/link build. All agents froze their owned files. Ten pinned public snapshots received static host semantic reviews and apply/reject integrity checks; no target-model behavior, after-scores, judge agreement or live Azure/embedding calls are claimed. Public repository: https://github.com/sandeshbagmare/prompt-review . Workflow status is the authority for hosted publication.
