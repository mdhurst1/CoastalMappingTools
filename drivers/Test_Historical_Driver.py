"""Driver for historical coastal change monitoring at Montrose Bay.

No future shoreline projections or topographic sampling.
"""

from pathlib import Path

# Define input and output folders
ScriptPath = Path(__file__).resolve().parent
DataPath = ScriptPath.parent / "Example_Data" / "Montrose"
ResultsPath = ScriptPath.parent / "Results" / "Montrose_Historical"

# Transect geometry (metres)
MinLength = 50.
TransectSpacing = 10.
TransectLength2Sea = 500
TransectLength2Land = 500

# Historical indicators: (name, input file or glob, date field)
HistoricalIndicators = [
    ("MHWS", "MHWS_Lines/*.shp", "Date"),
    ("MSL", "MSL_Lines/*.geojson", "year"),
    ("VEdge", "VEdge_Lines/*.shp", "SrcDate"),
    ("VEdge_DEA_LS", "DEA_VEdge_Lines/landsat_vegetation_edges_masked_naturescot.geojson", "year"),
    ("VEdge_DEA_Sent", "DEA_VEdge_Lines/sentinel2_vegetation_edges_masked_naturescot.geojson", "year"),
]


def main():
    from CMT.Coast import Coast

    # Define input files and create output folder
    BaselinePath = DataPath / "montrose_baseline.shp"
    MLWSPath = DataPath / "montrose_MLWS.shp"
    ResultsPath.mkdir(parents=True, exist_ok=True)

    # Set up the coast object
    print("Creating New Coast Object")
    print(BaselinePath)
    MontroseCoast = Coast(str(BaselinePath), MinLength=MinLength)
    MontroseCoast.SmoothCoastLines(WindowSize=31, NoSmooths=200)

    # Make sure each baseline has the sea on its left
    MontroseCoast.CheckOrientation(str(BaselinePath), str(MLWSPath))
    MontroseCoast.WriteCoast(ResultsPath / "Montrose_Smoothed_Baseline.shp")
    MontroseCoast.WriteCoast(ResultsPath / "Montrose_Smoothed_Baseline.geojson")

    # Generate shore-normal transects
    MontroseCoast.GenerateTransects(
        TransectSpacing, TransectLength2Sea, TransectLength2Land, CheckTopology=False
    )
    MontroseCoast.WriteTransectsShp(str(ResultsPath / "Montrose_Raw_Transects.shp"))

    # Extract historical indicator positions
    for Indicator, Pattern, DateField in HistoricalIndicators:
        # For a single named file, retain the usual missing-file error.
        Files = DataPath.glob(Pattern) if "*" in Pattern else [DataPath / Pattern]
        for File in Files:
            MontroseCoast.ExtractIndicatorPositions(str(File), Indicator, DateField)

    # Analyse all historical time series
    MontroseCoast.AnalyseTimeseries()

    # Write transects and historical time series to GeoJSON
    MontroseCoast.WriteTransects(str(ResultsPath / "Montrose_Transects.geojson"))


if __name__ == "__main__":
    main()
