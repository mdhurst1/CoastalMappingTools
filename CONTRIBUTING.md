# Contributing to CoastalMappingTools

CMT is a research toolkit. The aim is to make development reliable and reproducible without introducing unnecessary bureaucracy.

## Workflow

1. Pick or create a [GitHub issue](https://github.com/mdhurst1/CoastalMappingTools/issues) describing the problem, expected behaviour and acceptance criteria. Discuss scientific changes with the maintainer first.
2. Start from up-to-date master and create a short-lived branch, e.g. issue-34-monte-carlo-storage.
3. Make focused commits, keeping algorithm changes separate from refactoring. Update relevant documentation and add or adapt tests when the benefit justifies the maintenance cost.
4. Open a pull request linked to the issue (e.g. Fixes #34). Describe the purpose, validation, assumptions and expected output changes.
5. Review CI and inspect relevant scientific outputs. The maintainer decides when to merge. Delete the feature branch after merging.

There is no requirement for a permanent develop branch. Existing public interfaces should remain compatible where practical; discuss breaking changes and provide migration guidance before merging.

## Scientific changes

Document the method, inputs, units, signs, CRS/vertical datum, uncertainty interpretation and any changed defaults. For example, signed cross-shore distance and published erosion/accretion rate can have different sign conventions; verify the relevant API and test the conversion.

For consequential scientific changes, use a simple synthetic case with a known answer where practical and compare relevant representative Montrose results before/after the change. Explicitly distinguish bug fixes, behaviour-preserving refactors and new scientific methods. The maintainer must approve changes to scientific assumptions and numerical methodology. See [AGENTS.md](AGENTS.md) for shared development rules, including AI-assisted changes.

## Proportionate testing

CMT is a small scientific research toolkit, not a project pursuing comprehensive test coverage. Tests should reduce maintenance effort and protect scientific correctness. Prefer durable checks of observable outcomes (for example, a known shoreline change rate) over assertions about private methods or data structures. Reuse existing fixtures and the Montrose integration test rather than creating complex or redundant test infrastructure.

Add focused automated tests for important numerical behaviour, high-impact defects or problems likely to recur when the benefit outweighs the upkeep. For straightforward, low-risk fixes, inspection, a worked example or existing tests may be enough; a new automated test is not compulsory. Avoid freezing changing scientific outputs unless a reference comparison has clear value. Briefly explain the validation chosen in the PR. Existing CI checks and scientific approval requirements remain in place.

## Local checks

From the repository root with the CMT conda environment activated:

```bash
python -m pip install -e .
python tests/Test_CMT.py inputs
python drivers/Test_Driver.py
python tests/Test_CMT.py outputs
```

The Montrose integration test is the existing end-to-end check. Run the fast synthetic unit tests with `python -m pytest tests/unit -q -ra` (install pytest or update the CMT conda environment if needed). See [tests/README.md](tests/README.md) for the scientific testing and reference-output comparison protocol. Use the applicable subset during development and record any tests not run. For reproducibility, record the Git commit, environment and input data versions.

### Targeted linting

Ruff is an optional development tool; it is not a CMT runtime dependency. Install it in the development environment with `python -m pip install ruff==0.11.13`. Run it on the Python files you changed, for example:

```bash
python -m ruff check --select E9,F63,F7,F82 CMT/timeseries/timeseries.py
```

The PR lint workflow checks changed Python files only for syntax/undefined-name and related serious errors. Initially it is advisory (legacy files may already contain findings). Fix new findings, report pre-existing ones separately, and avoid mass formatting or automatic fixes. We can tighten enforcement once the baseline is understood.

## CI and branch protection

Recommended setup for the repository owner to review:

- Protect master from direct pushes and require pull requests.
- Require the Montrose integration check (montrose) to pass before merging; add the fast `unit-tests` check after its first successful run.
- Keep targeted linting advisory initially; promote it to a required check after addressing existing findings.
- Choose review requirements that suit a small research team. Requiring an independent approval may block a sole maintainer from merging their own pull requests; do not enable that rule unless a suitable reviewer is available.

Repository settings are controlled by the maintainer; these recommendations are not an instruction to change permissions or branch protection automatically.

## Data and outputs

Do not commit generated Results, secrets, local environment files or data whose redistribution rights are unclear. Document source data, relevant licences and output schema changes. Keep the existing viewer-facing GeoJSON contract compatible where practical.
