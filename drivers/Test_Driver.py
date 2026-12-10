"""Montrose example: historical coastal monitoring and optional prediction.

Martin Hurst, University of Glasgow, Dynamic Coast 2 Project.
Modified by C. MacDonell, Montrose Project 2024.
Example configured by MH 3/7/26.
"""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "Example_Data" / "Montrose"
RESULTS = ROOT / "Results" / "Montrose"
HISTORICAL_RESULTS = ROOT / "Results" / "Montrose_Historical"

# Indicator, input path (relative to DATA), date field.
# Keep historical observations distinct, even when they represent the
# same physical indicator measured using different sensors.
HISTORICAL_INDICATORS = (
    ("MHWS", "MHWS_Lines/*.shp", "Date"),
    ("MSL", "MSL_Lines/*.geojson", "year"),
    ("VEdge", "VEdge_Lines/*.shp", "SrcDate"),
    ("VEdge_DEA_LS", "DEA_VEdge_Lines/landsat_vegetation_edges_masked_naturescot.geojson", "year"),
    ("VEdge_DEA_Sent", "DEA_VEdge_Lines/sentinel2_vegetation_edges_masked_naturescot.geojson", "year"),
)
PREDICTION_INDICATORS = ("MHWS", "VEdge", "MSL")
PREDICTION_YEARS = (2050, 2100)


def build_historical_coast(data, results):
    """Build transects and analyse observations without prediction inputs."""
    from CMT.Coast import Coast

    data, results = Path(data), Path(results)
    results.mkdir(parents=True, exist_ok=True)
    baseline = data / "montrose_baseline.shp"
    offshore = data / "montrose_MLWS.shp"

    print("Creating New Coast Object")
    print(baseline)
    coast = Coast(str(baseline), MinLength=50.)
    coast.SmoothCoastLines(WindowSize=31, NoSmooths=200)
    coast.CheckOrientation(str(baseline), str(offshore))
    coast.WriteCoast(results / "Montrose_Smoothed_Baseline.shp")
    coast.WriteCoast(results / "Montrose_Smoothed_Baseline.geojson")

    coast.GenerateTransects(10., 500, 500, CheckTopology=False)
    coast.WriteTransectsShp(str(results / "Montrose_Raw_Transects.shp"))

    for indicator, pattern, date_field in HISTORICAL_INDICATORS:
        # Explicit files should still fail if missing, as in the original
        # driver. Preserve the existing glob order for survey collections.
        paths = data.glob(pattern) if "*" in pattern else (data / pattern,)
        for path in paths:
            coast.ExtractIndicatorPositions(str(path), indicator, date_field)

    coast.AnalyseTimeseries()
    return coast


def run_historical(data=DATA, results=HISTORICAL_RESULTS):
    """Export historical rates on the original, untruncated transects."""
    coast = build_historical_coast(data, results)
    coast.WriteTransects(str(Path(results) / "Montrose_Transects.geojson"))
    return coast


def write_erosion_products(coast, results, years=PREDICTION_YEARS):
    """Write cumulative erosion areas, successive intervals and buffers."""
    results = Path(results)
    for i, year in enumerate(years):
        for extension in (".shp", ".geojson"):
            coast.WriteErodedArea(
                str(results / f"Montrose_ErodedArea_{year}{extension}"),
                Year=year,
            )

        # The first year has no preceding requested prediction year.
        if i > 0:
            start = years[i - 1]
            for extension in (".shp", ".geojson"):
                coast.WriteErodedArea(
                    str(results / f"Montrose_ErodedArea_{start}_{year}{extension}"),
                    StartYear=start, Year=year,
                )

        for label, distance in (("Influence", 10.), ("Vicinity", 60.)):
            for extension in (".shp", ".geojson"):
                coast.WriteErosionBuffer(
                    str(results / f"Montrose_{label}_{year}{extension}"),
                    Year=year, BufferDistance=distance,
                )


def run_full(data=DATA, results=RESULTS):
    """Run the established Montrose historical and future workflow."""
    data, results = Path(data), Path(results)
    coast = build_historical_coast(data, results)

    # Additional inputs are needed only for physical predictions.
    coast.ExtractMLWS(str(data / "montrose_MLWS.shp"))
    # Site-specific MHWS elevation from the POLTIPS dataset.
    coast.SetMHWS(2.14)
    coast.SampleHistoricalRSLR(
        str(data / "RSL_Bradley_Model" / "Scotland_NEngland_RSLR_Modern_BNG.tif")
    )
    coast.SampleDefencesPosition(str(data / "Defences" / "Montrose_Defences.shp"), 25.)
    dem_files = [str(path) for path in (data / "OS_Terrain_5").glob("*.tif")]
    coast.ExtractTransectTopography(dem_files)

    # Open: standard Bruun rule; Inner: shallow estuarine modification.
    coast.Method = "Open"
    coast.SampleFutureRSL(data / "Future_RSL")
    coast.GetShorefaceSlopes(str(data / "montrose_bathy.shp"))

    for indicator in PREDICTION_INDICATORS:
        coast.PredictFutureShorelines(Timeseries=indicator)
    for indicator in PREDICTION_INDICATORS:
        coast.PredictFutureShorelinesUncertainty(Timeseries=indicator)

    # Keep the original full-run transect truncation and output names.
    coast.TruncateTransects()
    coast.WriteTransects(str(results / "Montrose_Transects.geojson"))
    coast.WriteFutureTransects(str(results / "Montrose_Future_Transects.geojson"))

    for indicator in PREDICTION_INDICATORS:
        coast.WriteFutureShorelines(
            str(results / "Montrose_Future.geojson"), Timeseries=indicator, Smooth=True
        )
    for indicator in PREDICTION_INDICATORS:
        coast.WriteFutureShorelinesUncertainty(
            str(results / "Uncertainty"), "Montrose",
            Format="GeoJSON", Timeseries=indicator, Smooth=True,
        )

    write_erosion_products(coast, results)
    return coast


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--historical-only", action="store_true",
        help="Analyse observations without future projection inputs.",
    )
    args = parser.parse_args(argv)
    if args.historical_only:
        run_historical()
    else:
        run_full()


if __name__ == "__main__":
    main()
