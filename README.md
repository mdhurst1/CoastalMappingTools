# CoastalMappingTools (CMT)

CoastalMappingTools is a Python toolkit for mapping coastal morphology, quantifying historical coastal change and exploring future shoreline positions under scenarios of relative sea-level rise.

Originally developed at the University of Glasgow for the [Dynamic Coast](https://www.dynamiccoast.com/) project, the toolkit provides a transect-based framework for integrating shoreline observations, topographic data and sea-level projections. It can be used for individual sites or adapted for regional and national-scale coastal assessments.

## Capabilities

- **Coastal geometry:** construct, smooth and orient coastal baselines and generate shore-normal transects at user-defined spacing.
- **Historical coastal change:** extract dated coastal indicator positions along transects, construct time series and estimate rates of erosion and accretion.
- **Coastal morphology:** sample digital elevation models (DEMs) to generate cross-shore profiles, estimate coastal slopes and investigate cliff and barrier morphology.
- **Multiple coastal indicators:** analyse Mean High Water Springs (MHWS), Mean Sea Level (MSL) and the coastal vegetation edge (`VEdge`), including independent satellite-derived vegetation-edge records (`VEdge_DEA_LS` and `VEdge_DEA_Sent`), as indicators of change.
- **Future coastal change:** combine historical change and relative sea-level rise using a modified Bruun-rule framework, incorporating available information on coastal defences, substrate erodibility and other constraints.
- **Uncertainty:** propagate uncertainty in historical change rates and future sea-level projections through Monte Carlo simulations.
- **GIS outputs:** export coastal lines, transects, future shoreline positions, uncertainty envelopes, erosion areas and proximity buffers. Shapefile and GeoJSON are supported by many of the export routines.

## Installation

### 1. Install conda and Git

Install a Python environment manager such as [Miniforge](https://github.com/conda-forge/miniforge) (recommended) or [Anaconda](https://www.anaconda.com/download). Install [Git](https://git-scm.com/downloads) if you intend to clone the repository.

On Windows, use the Miniforge or Anaconda Prompt, or a terminal in which conda has been initialised (e.g. Windows Subsystem for Linux). On Linux and macOS, use a terminal.

### 2. Download the repository

Navigate to the directory where you want to keep the code and run:

```bash
git clone https://github.com/mdhurst1/CoastalMappingTools.git
cd CoastalMappingTools
```

Alternatively, select **Code > Download ZIP** on GitHub, extract the archive and navigate to the extracted repository directory.

### 3. Create the conda environment

From the repository root, run:

```bash
conda env create -f conda_env/environment.yml
conda activate CMT
```

The supplied environment file creates an environment named `CMT` with Python 3.12 and the scientific and geospatial dependencies required by the toolkit. These include NumPy, SciPy, pandas, Matplotlib, GeoPandas, Rasterio, Shapely and scikit-learn, together with the Python packaging tools and pytest for development.

The environment uses the `conda-forge` channel. Creating the environment may take some time while conda resolves and installs the dependencies.

### 4. Install CoastalMappingTools

With the `CMT` environment activated, and while still in the repository root (the directory containing `pyproject.toml`), run:

```bash
python -m pip install -e .
```

The `-e` option installs CMT in **editable mode**. The package can then be imported from Python scripts, notebooks or interactive sessions located outside the repository, and changes to the existing Python source files take effect without reinstalling the package (restart any running Python session to pick up changes).

The distribution is named `Coastal-Mapping-Tools`, but the Python import name is `CMT`.

> **Important:** Create the conda environment before installing CMT. CMT uses a conda-first installation: the scientific and GIS dependencies are specified in `conda_env/environment.yml` to keep the geospatial binary stack consistent. The Python package metadata intentionally does not duplicate that dependency list. Do not use `pip install CMT`, which may install an unrelated package from PyPI.

If pip is not available in the environment, install it with:

```bash
conda install -n CMT -c conda-forge pip
```

Then repeat the editable installation command.

### 5. Check the installation

```bash
python -c "from CMT.Coast import Coast; print('CMT installed successfully')"
```

To check which copy of the toolkit Python is importing:

```bash
python -c "import CMT; print(CMT.__file__)"
```

For an editable installation, the path should point to the `CMT` directory in your local clone of the repository.

## Quick start

The main entry point is the `Coast` class. The following example reads a coastal baseline, checks its orientation against an offshore contour and generates shore-normal transects for Montrose Bay.

Run this example from the repository root with the `CMT` environment activated:

```python
from pathlib import Path
from CMT.Coast import Coast

# Input and output directories
data = Path("Example_Data/Montrose")
results = Path("Results/Montrose")
results.mkdir(parents=True, exist_ok=True)

baseline = data / "montrose_baseline.shp"
offshore = data / "montrose_MLWS.shp"

# Build a coast object and check baseline orientation
coast = Coast(str(baseline), MinLength=50.0)
coast.CheckOrientation(str(baseline), str(offshore))

# Generate transects every 10 m, extending 500 m in both directions
coast.GenerateTransects(10.0, 500.0, 500.0)

# Export transects for inspection in GIS
coast.WriteTransectsShp(str(results / "Quickstart_Transects.shp"))
```

The example assumes the Montrose baseline and offshore contour shapefiles are present, including their associated `.shx`, `.dbf` and `.prj` files. Transect spacing and lengths are expressed in the coordinate units of the baseline; use a suitable projected coordinate reference system with metre units.

## Worked example: Montrose Bay

The [Montrose example driver](drivers/Test_Driver.py) demonstrates a more complete coastal change assessment using data from Montrose Bay, Scotland.

### Running the example

From the repository root:

```bash
conda activate CMT
python drivers/Test_Driver.py
```

Or, from within the `drivers` directory:

```bash
conda activate CMT
python Test_Driver.py
```

The driver constructs its input and output paths relative to the location of the script, rather than the terminal's working directory. The editable installation allows its imports to work in either case.

### Historical-only monitoring

To analyse the five historical indicators without running future shoreline
predictions, run the separate [historical driver](drivers/Test_Historical_Driver.py):

```bash
python drivers/Test_Historical_Driver.py
```

Only the baseline, offshore orientation line (MLWS), and historical
indicator files are needed. Bathymetry, DEM tiles, defence data and historical
or future sea-level inputs are not used. Outputs are written to
`Results/Montrose_Historical/`, independently of the full example, with the
same historical filenames and time-series schema. Transects retain their
initial length and the topography arrays are empty because no DEM is sampled.
To compare vegetation-edge rates from this export, point
`drivers/Plot_VEdge_Comparison.py` at its `Montrose_Transects.geojson`.

For a custom monitoring workflow, after extracting observations into a Coast
object, call `coast.AnalyseTimeseries()` (or pass `TauYears` to adjust the
existing TWR decay timescale) and `coast.WriteTransects(...)`. No projection
data are required. Both drivers have editable settings at the top and a single
main() workflow; importing either driver does not execute the analysis.

### Input data

The driver expects the following inputs under `Example_Data/Montrose/`:

| Input | Purpose |
| --- | --- |
| `montrose_baseline.shp` | Reference coastal geometry for constructing transects |
| `montrose_MLWS.shp` | Mean Low Water Springs (MLWS) line for orientation and morphology |
| `montrose_bathy.shp` | Bathymetric contour data for shoreface slope estimation |
| `MHWS_Lines/` | Historical MHWS observations (shapefiles; `Date` field) |
| `MSL_Lines/` | Historical MSL observations (GeoJSON; `year` field) |
| `VEdge_Lines/` | Historical vegetation-edge observations (shapefiles; `SrcDate` field) |
| `DEA_VEdge_Lines/landsat_vegetation_edges_masked_naturescot.geojson` | Landsat vegetation-edge observations (`year` field; `VEdge_DEA_LS`) |
| `DEA_VEdge_Lines/sentinel2_vegetation_edges_masked_naturescot.geojson` | Sentinel-2 vegetation-edge observations (`year` field; `VEdge_DEA_Sent`) |
| `OS_Terrain_5/` | Elevation raster tiles (`.tif`) |
| `RSL_Bradley_Model/` | Historical relative sea-level change raster |
| `Defences/` | Coastal defence geometry |
| `Future_RSL/` | UKCP18 future relative sea-level projections |

Check that the required datasets are available before running the full example. Some source datasets, including OS Terrain 5, may be subject to separate licensing or access restrictions. The inclusion of a dataset path in the example does not imply that the dataset is distributed with the software.

### Workflow

1. Read and prepare the baseline, including smoothing and orientation checks.
2. Generate shore-normal transects.
3. Intersect historical MHWS, MSL, vegetation edge, and the separate Landsat and Sentinel-2 vegetation edges with the transects. Analyse all five historical indicator time series.
4. Sample MLWS, elevation data, historical relative sea-level change and coastal defences, and calculate shoreface slopes.
5. Load future relative sea-level projections and estimate future positions for MHWS, MSL and the existing `VEdge` indicator. The two DEA vegetation-edge records are analysed historically only in this example.
6. Run Monte Carlo uncertainty estimation for future shoreline positions.
7. Export the results for further analysis and visualisation in GIS.

### Outputs

The driver writes results to `Results/Montrose/`. Outputs include:

- Smoothed baseline and initial shore-normal transects.
- Historical transects (`Montrose_Transects.geojson`) containing the five indicator time series and available rate results.
- Future transects and predicted shoreline lines for the three prediction indicators (the current future-transect GeoJSON contains MHWS and VEdge; MSL future shoreline lines are exported separately).
- Future shoreline uncertainty outputs in the `Uncertainty/` subdirectory.
- Erosion-area polygons and proximity buffers for selected future years.

The example uses a mixture of ESRI Shapefile (`.shp`) and GeoJSON (`.geojson`) outputs. The `Results/` directory is excluded from Git so that generated results do not become part of the source repository.

## Using CMT with your own data

The Montrose driver is a starting point for developing site-specific workflows. Copy the driver and adapt the input paths, indicator date fields, transect spacing, sampling parameters and prediction settings to your study area.

### Historical shoreline change

Dated shoreline or vegetation-edge observations can be intersected with a common set of transects using `ExtractIndicatorPositions`. Maintaining the same transects across surveys allows indicator positions to be compared through time.

The Montrose example uses `VEdge_DEA_LS` and `VEdge_DEA_Sent` for independent satellite-derived vegetation-edge observations. Both use the `year` field. Year-only values in `ExtractIndicatorPositions` (including MSL and the two DEA vegetation-edge records) are assigned 30 June of the supplied year as a representative date; explicitly supplied dates are preserved. Rebuild previously extracted annual time series to apply this convention rather than appending the same annual observations with different dates. The existing date-based positional uncertainty defaults are not sensor-specific calibrations (see issue #37).

CMT provides different methods for estimating change rates, including end-point rates, ordinary least squares, Theil–Sen regression and time-weighted regression (TWR). TWR is the default rate method in the future shoreline prediction interface.

TWR minimises weighted squared residuals with weights proportional to
`exp(-age / TauYears) / Error**2`, where age is in years relative to the
most recent observation, TauYears defaults to 10, and Error is interpreted
as a positional standard deviation in metres. If all errors are absent,
only recency weighting is used. Mixed missing or nonpositive/nonfinite
errors produce a warning and no TWR result rather than inventing precision.

`RateSE` (m/year) is the larger of the HC3 robust standard error and the
propagated measurement-error standard error (where available). This is a
pragmatic uncertainty floor, not a calibrated confidence procedure.
`ResidualSE` (m) describes recency-weighted aggregate scatter about the
trend, corrected for the fitted regression under a working common-variance
assumption; it does not isolate natural variability. `RateUncertainty`
is an approximate 95% half-width using Student's t with N-2 degrees of
freedom, where N is the actual observation count. Rate uncertainty can be
unavailable for near-unit leverage. The calculations assume independent
observations and do not quantify temporal autocorrelation, regime shifts,
or model structural uncertainty. The downstream Monte Carlo currently
continues to sample normally using RateSE and ResidualSE (#39).

### Compare historical and satellite vegetation edges

After running the Montrose example, run from the repository root:

```bash
python drivers/Plot_VEdge_Comparison.py
```

The script reads `Results/Montrose/Montrose_Transects.geojson` and saves paired scatter plots (with a 1:1 line), overlapping count histograms and matched-rate CSVs in `Results/Montrose/VEdge_Comparison/`. Landsat and Sentinel-2 are compared separately against `VEdge`, using OLS, TWR and Theil–Sen. Positive stored rates indicate landward movement/retreat. Each figure uses the same matched transects across all three methods, shared plot ranges and histogram bins; no significance tests are inferred from spatially correlated transects.

The `full` comparison uses exported fits over each record's own dates. The `overlap` comparison refits both records within their shared date interval on each transect, requiring at least three distinct observation days per record. It does not interpolate or synchronise survey dates; TWR is relative to each record's latest retained observation. Overlap refits use the configurable `TauYears` (10 by default); regenerate exports with the same setting for a like-for-like full-record comparison. CSVs include dates and observation counts. Edit the settings at the top of the script to select a different export or period. The common-period sample can be smaller than the full-record sample, particularly for Sentinel-2.

### Future shoreline predictions

Once the necessary historical time series, coastal morphology and sea-level inputs have been prepared, the prediction and uncertainty routines can be run for a selected indicator, for example:

```python
coast.PredictFutureShorelines(Timeseries="MHWS", RateMethod="TWR")
coast.PredictFutureShorelinesUncertainty(Timeseries="MHWS", RateMethod="TWR")
```

Use `Timeseries="MSL"` or `Timeseries="VEdge"` to select another indicator, where the required data are available. These calls are part of a prepared workflow, not a standalone example; see `drivers/Test_Driver.py` for the preceding data preparation steps.

### Data preparation and interpretation

- Use consistent projected coordinate systems for spatial analysis; British National Grid (EPSG:27700) is appropriate for many UK applications. Check vertical datums separately.
- Keep indicator definitions consistent through time and ensure dates and associated measurement uncertainties are appropriate for the analysis.
- Inspect the orientation, spacing and length of transects, particularly along curved shorelines and in complex coastal settings.
- Review assumptions about sediment availability, geological constraints, defences and coastal morphology before applying future change models.
- Treat predicted shorelines as scenario-dependent estimates, not precise forecasts. Modelled uncertainty does not necessarily capture all sources of uncertainty or future changes in coastal behaviour.

## Repository structure

```text
CoastalMappingTools/
├── CMT/                 # Core Python package
├── Example_Data/
│   └── Montrose/        # Example study area and data directory
├── drivers/             # Scripts that configure and run analyses
│   └── Test_Driver.py   # Worked Montrose example
├── conda_env/
│   └── environment.yml  # Python environment specification
├── analysis/            # Analysis scripts
├── processing_scripts/  # Data processing scripts
├── utils/               # Supporting utilities
├── archive/             # Older scripts and workflows
├── pyproject.toml       # Python package configuration
└── README.md
```

The core package is organised around the `Coast` object, which contains coastal `Line` objects and their associated transects. This provides a common spatial framework for associating observations, morphology and change predictions along a coast.

## Updating CMT

If you cloned the repository using Git, update your local copy from the repository root:

```bash
git pull
conda activate CMT
```

An editable installation uses the updated source automatically in new Python sessions. If the package metadata changes, reinstall it with `python -m pip install -e .`.

If the environment specification changes, update the environment and refresh the installation:

```bash
conda env update -n CMT -f conda_env/environment.yml
conda activate CMT
python -m pip install -e .
```

## Troubleshooting

| Problem | Suggested solution |
| --- | --- |
| `ModuleNotFoundError: No module named 'CMT'` | Activate the `CMT` environment and run `python -m pip install -e .` from the repository root. |
| `conda` is not recognised | Open the Miniforge/Anaconda Prompt or initialise conda for the shell you use. |
| GIS library or DLL import errors | Check that the supplied conda environment is active and avoid mixing incompatible geospatial binaries from different environments. |
| Input files cannot be found | Check that the expected data exist and that path spelling and capitalisation are correct. For your own scripts, remember that relative paths normally resolve from the working directory, not the script directory. |
| Imports work in a terminal but not in VS Code or Jupyter | Select the Python interpreter or kernel associated with the `CMT` environment. |
| Code changes do not appear | Check `CMT.__file__` and restart the Python session or notebook kernel. |

For portable drivers, use paths relative to the driver file rather than relying on the current working directory:

```python
from pathlib import Path

repo_root = Path(__file__).resolve().parent.parent  # script in drivers/
data_path = repo_root / "Example_Data" / "Montrose"
```

With CMT installed in editable mode, there is no need to add the repository to `sys.path` manually for normal package imports.

## Development and contributions

See [CONTRIBUTING.md](CONTRIBUTING.md) for the development workflow, testing and review conventions, and [AGENTS.md](AGENTS.md) for repository-wide development instructions.

CMT is an actively developed research toolkit. Interfaces, data requirements and outputs may change. For reproducible research, record the Git commit used in an analysis (`git rev-parse HEAD`), the environment configuration and the input data versions.

Questions, bug reports and suggested improvements are welcome via [GitHub Issues](https://github.com/mdhurst1/CoastalMappingTools/issues). When reporting a problem, include the Git commit, operating system, relevant script and traceback where possible.

## Citation and acknowledgements

CoastalMappingTools was originally developed by Martin D. Hurst at the University of Glasgow for the Dynamic Coast project, with subsequent development and contributions from collaborators, including work on Montrose Bay.

If you use the toolkit in your research, please acknowledge the software and cite the relevant methodological publications for your application. Machine-readable citation metadata is available in [CITATION.cff](CITATION.cff). A suggested software citation is:

> Hurst, M. D. and contributors. CoastalMappingTools (CMT) [Python software]. https://github.com/mdhurst1/CoastalMappingTools (include the version or Git commit used).

Further information about the original project is available from [Dynamic Coast](https://www.dynamiccoast.com/).

## Licence

The CoastalMappingTools software is made available under the [MIT Licence](LICENSE).

Third-party datasets, including example datasets, are not covered by the software licence merely because they are referenced or included in this repository. Check the relevant data providers' terms of use and redistribution conditions separately. Third-party software and other materials retain their applicable licences and notices.
