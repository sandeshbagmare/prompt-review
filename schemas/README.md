# Versioned JSON contracts

`findings.schema.json` version 1.0 is the structured response contract for a review. It intentionally uses a compact object/array/string/number/enum/nullable subset: Azure Structured Outputs imposes a restricted JSON Schema subset, so full invariants are checked locally after parsing. The reviewer output must not supply HTML, CSS, script, source URLs, or file paths.

The local validator additionally requires one line record for every physical line in the source, byte-for-byte line text correspondence after the documented newline split, non-empty known evidence IDs on judgments, distinct dimension IDs, valid score anchors, score arithmetic, known conflict line numbers, and the local prompt digest. A refusal or incomplete response is an error state, not a finding object.

`decisions.schema.json` binds exported Apply/Reject choices to a review and source digest. The CLI performs stricter identity, range, overlap, uniqueness, and freshness checks before writing a separate candidate file.

Evidence: Azure provider schema constraints and post-parse validation [E010–E011](../docs/evidence.md). Score weights and local invariants are product contracts to validate, not research-proven universal standards.
