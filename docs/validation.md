# Validation record

## Local release gate ?2026-11-30

The final integrated working tree passed161 tests in48.53seconds on Windows with CPython3.14. Ruff, compileall, pip dependency consistency, the source CLI shim, an authored public sample and the evidence-checked site build all exited0. The site has nine documentation pages, its explicit tutorial sample and ten browsable static case reports. Recursive local links passed.

The upstream community files and public case inputs retain exact bytes through `.gitattributes`; staged Git blobs are checked against their recorded hashes before release. See `tests/test_dependencies.py`, `tests/test_cases.py`, and the source manifests.

The report/export/browser/apply/mock-retest check is recorded in [B07](worklogs/B07.md). Native Claude strict validation and Copilot read-only discovery passed; actual host inference/delegation remains untested. The security audit and regressions are recorded in [B09](worklogs/B09-audit.md) and the B04/B05 work logs.

All ten static case outcomes are [published in the case series](case-studies/results.md). These are exploratory, uncalibrated semantic observations with no measured target-model behavior or rewrite efficacy. Mock outputs do not supply that missing evidence.

## Hosted checks

Hosted Linux/Windows CI and Pages deployment run on the published commit. Their live results are recorded in repository Actions rather than inferred from this local gate. Source workflows grant no model credentials and publish only explicitly allowed public artifacts.

## Remaining limits

No live Azure key/deployment was configured: actual Azure structured-output compatibility, real embedding behavior and actual provider billing remain unverified. Caller estimates are not a billing guarantee. The fixed Node guard is not an OS sandbox. Runtime model identity for the ten host reviews is unknown. No manual screen-reader conformance certification is claimed. Four Python and two Node dependencies lack licence declarations in the inspected package metadata; no licence certification is asserted.

References: [evidence ledger](evidence.md), [dependency inventory](dependencies.lock), [frozen protocol](case-studies/protocol.md), [case results](case-studies/results.json).
