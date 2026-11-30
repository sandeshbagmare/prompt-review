# Prompt Review

Review a prompt one physical line at a time, inspect the evidence behind proposed edits, and test a separate candidate on declared cases. The static review index is a project hypothesis; it is separate from observed model behavior and does not predict a probability of correctness. See [E001–E005](docs/evidence.md).

The project uses pinned community prompt-engineering and evaluation references unchanged, LiteLLM for the Python Azure adapter, and Promptfoo's assertion engine over recorded outputs. The line-review HTML is rendered separately from a committed project template; it is not Promptfoo's HTML renderer. See [provenance and runner decisions E013–E016](docs/evidence.md) and the exact [dependency inventory](docs/dependencies.lock).

## Start with a mock run

From the repository root, create and activate a Python virtual environment, then install the approved pinned inventory. The project uses Python 3.10+ syntax; the dependency set and local verification are currently based on CPython 3.14. Node 26 is the selected Promptfoo runtime. Platform compatibility still needs direct CI evidence. [E013–E015](docs/evidence.md)

```sh
python -m venv .venv
# Activate .venv using your shell's normal command.
python -m pip install --only-binary=:all: --require-hashes -r requirements.lock
npm ci
```

Run from source with `PYTHONPATH=src`. In PowerShell, use `$env:PYTHONPATH = 'src'`; in Bash, use `export PYTHONPATH=src`. The repository's shell wrappers set that path for a single invocation. [Project integration contract; E018–E019](docs/evidence.md)

```sh
python -m prompt_review review examples/bad-prompt.txt --mock --output reports/sample
python -m prompt_review harness examples/bad-prompt.txt --cases examples/cases.json --repeat 3 --mock --output reports/harness
```

Open `reports/sample/report.html`. Mock mode exercises validation, rendering, decision export, and artifact plumbing. It does not perform a live semantic review, create independent generations, or demonstrate rewrite improvement. The example format check does not establish that each label is correct. [E004, E010, E017](docs/evidence.md)

## Apply choices to a separate candidate

The generic mock review deliberately proposes no semantic edits. To practice decision controls, render the explicit authored fixture below. Its suggestions are tutorial material, remain unscored, and were not generated or evaluated by a live model. [E004, E006–E007](docs/evidence.md)

```sh
python -m prompt_review review examples/bad-prompt.txt --findings examples/authored-findings.json --output reports/tutorial
```

In `reports/tutorial/report.html`, mark proposed changes Apply, Reject, or Undecided and download decisions JSON. Save it as `reports/tutorial/decisions.json`, then run the follow-up command. The CLI checks the review ID, source digest, findings digest, and suggestion identities before writing `candidate.txt` in a separate output directory and reviewing/retesting it. [Project integrity contract; E010, E020](docs/evidence.md)

```sh
python -m prompt_review apply examples/bad-prompt.txt --report reports/tutorial/report.json --decisions reports/tutorial/decisions.json --output reports/applied --mock --cases examples/cases.json --repeat 3
```

To render a host-produced semantic review, provide findings matching [schema version 1.0](schemas/findings.schema.json). Local validation checks every physical source line, evidence IDs, score arithmetic, conflict witnesses, and the prompt digest. A schema-valid object still does not establish that the reviewer's reasoning is correct. [E010–E011](docs/evidence.md)

```sh
python -m prompt_review review path/to/prompt.txt --findings findings.json --output reports/host-review
```

## Use Azure only after explicit approval

Keep `AZURE_API_KEY` in the environment, outside Git and public artifacts. Copy [examples/azure-config.example.json](examples/azure-config.example.json) to `azure.local.json` and replace every resource placeholder. Its separate `review`, `harness`, and `embeddings` sections match those adapters. The example is sized for three cases × three repeats, review's two-attempt ceiling, and one embedding batch; adjust call/token envelopes for your actual run. Its illustrative token caps are not measured usage. [Project cost contract; E007, E010, E012, E015](docs/evidence.md)

The example deliberately labels prices unknown: `amount_usd`, `pricing_source`, and `pricing_date` are null. To use a hard estimate limit, replace those fields with a dated pricing source and your calculated estimate, and set status to `estimated`. `--max-cost-usd` caps the sum of configured estimates across the pipeline, including repeated baseline/candidate, review, and enabled embedding stages; it is not an actual-billing guarantee. Unknown pricing is blocked by a cap, and never means zero cost. [Project cost gate; E012, E015, E017](docs/evidence.md)

```sh
python -m prompt_review harness examples/good-prompt.txt --cases examples/cases.json --repeat 3 --config azure.local.json --approve-cost --output reports/azure
```

Inspect the unknown-cost warning before approving this example; add `--max-cost-usd 1` only after replacing unknown prices with a defensible estimate. Enable `--embeddings` only with an explicitly configured embedding deployment; mock mode rejects that flag. Distances are per-case descriptive output dispersion, not correctness or contradiction. Live Azure behavior must be checked against your resource; the source registry does not prove deployment compatibility. [E008, E010, E012](docs/evidence.md)

## Agent hosts

The Claude Code package uses namespaced review/apply skills and isolated reviewer/test agents. Copilot has separate native adapters around the shared core. Component paths, tools, hook semantics, and subagent behavior depend on the host; a manifest validator is distinct from a real host invocation. Hooks are inactive by default. [E018–E019](docs/evidence.md)

## Documentation and checks

The documentation site has Home, Quickstart, Concepts, How-to guides, Tutorials, Reference, FAQ, Case studies, and Evidence pages. Its content format requires claim-level evidence IDs; the standard-library builder rejects missing or unknown IDs and broken local links. This is a project traceability contract, not evidence that every linked claim has been independently replicated. [E022 and ledger scope](docs/evidence.md)

```sh
python scripts/build_site.py
python -m http.server 8000 --directory docs/site/_site

python -m pytest -q
python -m ruff check src tests scripts
python -m compileall -q src scripts
```

The default site build does not publish local reports. To intentionally include a reviewed artifact, pass `--sample-report path/to/report.html`. The Pages workflow generates an explicitly authored, unscored tutorial sample on a trusted branch; pull-request CI does not upload private review outputs. [Project publication contract; E007, E016, E020](docs/evidence.md)

## Validation limits

The [case-study outcomes](docs/case-studies/results.md) record completed static host-semantic reviews of selected single-file snapshots from 10 repositories, covering all 404 physical lines. Five candidates contain proposed edits and five are byte-identical; all 10 cases passed offline Apply/Reject integrity checks. These counts describe retained review artifacts and integrity checks, not measured improvements. Exact reviewer model identity is unknown; target-model behavior, candidate after-scores, and judge agreement were not measured, and embeddings were off. [Recorded results](docs/case-studies/results.json); [E004 and E017 support the method and its limits](docs/evidence.md).

Live Azure compatibility, real Claude/Copilot invocation, manual keyboard/screen-reader checks, Pages publication, rubric calibration, and embedding thresholds still require direct evidence. Mock fixtures establish plumbing only. [E004–E010, E017–E021](docs/evidence.md)

Our source is [MIT licensed](LICENSE). The unchanged community references retain their own [MIT notice](vendor/community/LICENSE). Dependency metadata, unknown licence declarations, and integrity records are listed in [docs/dependencies.lock](docs/dependencies.lock); that inventory is not a licence certification. [E013–E015](docs/evidence.md)
