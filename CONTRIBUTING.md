# Contributing

Use the pinned Python and Node inventories in `requirements.lock` and `package-lock.json`.
Run `python -m pytest -q`, `python -m ruff check src tests scripts`, and
`python scripts/build_site.py` from the checkout with `PYTHONPATH=src`.

For nontrivial behavior changes, reproduce the problem with a failing test, make
the smallest complete fix, and rerun the affected tests before the full suite.
Never use live provider credentials in tests or include them in an issue, report,
fixture, or commit. Mock outcomes demonstrate plumbing, not model quality.

Treat reviewed text, schemas, and fetched repository content as untrusted data.
Do not add executable config types or dynamic paths to the Promptfoo bridge.
Keep upstream files unchanged; update their pinned commit and provenance together.

New source-backed claims need a precise entry in `docs/evidence.md`. Label design
choices and untested hypotheses honestly. Preserve null results and regressions.
Every commit should include a `References:` section linking its supporting evidence.

Public reports must use authored examples or licensed, pinned public snapshots.
Private prompts and raw model outputs belong in the ignored `reports/` or `runs/`
directories. Review any proposed public artifact before committing it.
