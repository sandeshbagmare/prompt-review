# B05 CLI integration

Implemented explicit mock, supplied-findings and configured Azure workflows for review, apply, harness and CI. The CLI preserves original bytes, refuses existing output artifacts, writes separate candidates and review history, and binds decisions to the exact findings digest. Apply uses a validated line reconstruction rather than accepting arbitrary freeform rewrites.

A review raw artifact is retained on validated or failed provider attempts; screened output is labeled when redacted. Harness trials are saved before optional embeddings or the assertion subprocess. Failures preserve artifacts and never become fabricated findings or success. Azure keys are read only from the configured environment and are not serialized.

The unchanged pinned Promptfoo engine supplies authoritative assertion verdicts; local checks are retained only as prechecks. Its raw artifact bytes and hash are preserved. The fixed Node guard and generated allowlisted config are deliberately narrower than an OS sandbox.

Embedding mode is explicit, off by default, and rejected in mock mode. It uses only the configured Azure adapter after cost consent and secret preflight. Dispersion is computed within cases, not as a correctness or contradiction label. The cost limit compares summed caller-supplied estimates, not account-side billing.

Verification: new CLI tests were first observed failing for missing commands, provider-artifact retention and explicit embeddings. Current focused CLI/case integrity run: 12 passed; root final integrated verification is recorded separately. A real browser-download/apply/mock-retest round trip is documented in B07. Live Azure remains untested because no key/deployment configuration was supplied.

References: E004, E007, E010?E017, E020; B09-audit.md; src/prompt_review/cli.py; tests/test_cli.py.
