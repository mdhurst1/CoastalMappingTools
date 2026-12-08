# CoastalMappingTools development instructions

These instructions apply to the whole repository. Read [CONTRIBUTING.md](CONTRIBUTING.md) before making changes.

## Scope and authority

- Work on a short-lived branch from current master for one issue or coherent change. Open a pull request for review; do not push to master, merge, change repository settings or close issues on behalf of the maintainer without explicit approval.
- Inspect the actual code, data schemas and existing callers before editing. Keep changes small and avoid unrelated cleanup.
- The maintainer retains scientific and architectural authority. Discuss and obtain explicit approval before changing scientific algorithms, defaults, units, sign conventions, error models, intersection policies or prediction assumptions. Never silently change scientific outputs.
- Separate behaviour-preserving refactors from scientific changes. If a bug fix changes numerical results, state why, demonstrate the fix with proportionate evidence and report the impact; seek scientific review when applicable.

## Code and data

- Retain the Coast / Line / Transect / Node public interfaces and existing import paths where practical. Preserve existing PascalCase public names; use conventional Python naming for new internal helpers unless matching nearby code is clearer.
- Prefer explicit imports, focused functions, pathlib, descriptive exceptions and logging in new code. Avoid wildcard imports, interactive debugger stops and process exits in new library code. Do not reformat unrelated legacy files.
- Keep time-series analysis generic by indicator. Do not combine different observations or automatically enable physical predictions for new indicators.
- Document coordinate reference systems, horizontal/vertical datums, date conventions, units, signed cross-shore distances, rate sign and uncertainty interpretation. Do not assume that rates and signed distances share the same sign convention across legacy APIs. Validate relevant inputs.
- Keep core algorithms separate from file I/O and plotting where practical. Avoid new dependencies unless justified.
- Do not commit generated Results, local environments, credentials, restricted data or large new datasets without approval. Respect data licences.

## Verification

- Keep testing proportionate to scientific risk and maintenance cost. Prioritise simple synthetic tests with known answers and observable scientific behaviour, not exhaustive coverage or internal implementation details.
- Reuse existing tests and fixtures; prefer extending the Montrose integration check where that is simpler than a new unit test. Do not introduce elaborate fixtures or duplicate tests solely to satisfy coverage targets.
- A new automated test is not mandatory for every minor fix. Code inspection, a small worked example or an existing test may provide sufficient evidence for a low-risk change. For consequential scientific changes or subtle recurring defects, prefer a focused regression test where practical. Explain the validation choice briefly in the PR.
- Preserve the existing Montrose integration workflow and run relevant checks. For changes that could affect scientific outputs, compare the relevant representative results against the previous version with justified tolerances as appropriate to the risk; avoid maintaining fixed reference outputs unnecessarily.
- Do not claim tests passed unless actually run and observed. State unrun tests, limitations and assumptions in the pull request.
- Link the relevant issue and use the pull request template. Report any expected output/schema changes, compatibility impacts, and remaining risks. Leave merging to the maintainer.
