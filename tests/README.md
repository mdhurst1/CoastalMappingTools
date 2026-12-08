# Testing CoastalMappingTools

## Unit tests (fast)

With the CMT environment active, run from the repository root:

```bash
python -m pytest tests/unit -q -ra
```

The initial synthetic time-series suite requires NumPy, SciPy and pytest
only. It tests known rates, irregular dates, recent windows, observation
storage and serialisation. The existing Montrose integration workflow
is unchanged. Add synthetic geometry or raster fixtures only where they provide clear
scientific value relative to maintenance cost; no external data are necessary
for the initial time-series suite. See [proportionate testing](../CONTRIBUTING.md#proportionate-testing).
New automated tests are not required for every minor fix.

Tests should compare independently known quantities and use explicit
absolute or relative tolerances. Do not freeze implementation-specific
floating-point values unnecessarily. Signed time-series slopes describe
the stored landward-positive distance, rather than a sign-reversed
erosion/accretion convention in prediction outputs.

A strict expected-failure test documents the existing cache issue #35.
When fixing it, remove the expected-failure marker and ensure the test
passes. Tests of the TWR weighting and uncertainty on nonlinear/noisy
records require agreement on the scientific objective (#33); the current
suite does not endorse the current weighting formula. Constant-signal
R² is undefined and is not asserted in the initial tests.

## Montrose end-to-end checks

```bash
python tests/Test_CMT.py inputs
python drivers/Test_Driver.py
python tests/Test_CMT.py outputs
```

## Reference-output comparison protocol

For a behaviour-preserving change that poses a meaningful risk to scientific
outputs, compare the base commit and proposed branch with identical input
versions, environment, settings and seed policy,
using separate working directories so results cannot overwrite one another.
Record the commit IDs and compare results by stable matching keys (e.g.
LineID + TransectID for unchanged geometry, indicator, observation date,
scenario and prediction year). If geometry generation changes, establish
spatial correspondence first rather than assuming IDs refer to the same location.

Suggested comparisons:

| Quantity | Comparison |
| --- | --- |
| Transects, observations and scenario coverage | Exact counts and matched keys |
| Indicator rates and selected reference transects | Numeric differences in m/year |
| Predicted position / retreat and uncertainty width | Numeric differences in m |
| Erosion polygon area | Numeric differences in m² in an appropriate projected CRS |

Choose absolute and/or relative tolerances before comparison based on
units, floating-point precision and scientific relevance. Use exact
comparisons for identifiers and counts; for example, near-exact numerical
refactoring might initially use 1e-8 m/year for synthetic rates, but
real-data tolerances must be justified and agreed. Treat missing/nonfinite
results separately rather than letting them disappear from a summary.
Report counts, representative values, maximum differences and spatial
outliers. Do not compare raw GeoJSON bytes, which can differ due to
ordering and serialisation.

For an intentional scientific change, explain expected differences,
compare relevant outputs as appropriate and obtain maintainer approval rather than
automatically updating reference values. A validated Montrose reference
manifest is a follow-up under #46; no numerical baseline is asserted
until results have been generated and reviewed.
