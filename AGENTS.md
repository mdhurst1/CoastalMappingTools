# CoastalMappingTools development instructions

These instructions apply to the whole repository. Read [CONTRIBUTING.md](CONTRIBUTING.md) before making changes.

## Scope and authority

- Work on a short-lived branch from current master for one issue or coherent change. Open a pull request for review; do not push to master, merge, change repository settings or close issues on behalf of the maintainer without explicit approval.
- Inspect the actual code, data schemas and existing callers before editing. Keep changes small and avoid unrelated cleanup.
- The maintainer retains scientific and architectural authority. Discuss and obtain explicit approval before changing scientific algorithms, defaults, units, sign conventions, error models, intersection policies or prediction assumptions. Never silently change scientific outputs.
- Separate behaviour-preserving refactors from scientific changes. If a bug fix changes numerical results, state why, add a reproducing test and report the impact; seek scientific review when applicable.

## Code and data

- Retain the Coast / Line / Transect / Node public interfaces and existing import paths where practical. Preserve existing PascalCase public names; use conventional Python naming for new internal helpers unless matching nearby code is clearer.
- Prefer explicit imports, focused functions, pathlib, descriptive exceptions and logging in new code. Avoid wildcard imports, interactive debugger stops and process exits in new library code. Do not reformat unrelated legacy files.
- Keep time-series analysis generic by indicator. Do not combine different observations or automatically enable physical predictions for new indicators.
- Document coordinate reference systems, horizontal/vertical datums, date conventions, units, signed cross-shore distances, rate sign and uncertainty interpretation. Do not assume that rates and signed distances share the same sign convention across legacy APIs. Validate relevant inputs.
- Keep core algorithms separate from file I/O and plotting where practical. Avoid new dependencies unless justified.
- Do not commit generated Results, local environments, credentials, restricted data or large new datasets without approval. Respect data licences.

## Verification

- Add focused tests for new behaviour and bug fixes; prefer synthetic cases with known answers. Preserve the existing Montrose integration workflow. Run the relevant tests and the targeted lint check described in CONTRIBUTING.md.
- For changed scientific outputs, compare representative rates, geometry, uncertainty and predictions against the previous version with documented tolerances.
- Do not claim tests passed unless actually run and observed. State unrun tests, limitations and assumptions in the pull request.
- Link the relevant issue and use the pull request template. Report any expected output/schema changes, compatibility impacts, and remaining risks. Leave merging to the maintainer.
