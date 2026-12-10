"""Driver for assessment of historical and future shoreline change in Scotland.

Bruun Rule approach
Martin Hurst, University of Glasgow, Dynamic Coast 2 Project
Modified by C. MacDonell, Montrose Project 2024
Example configured by MH 3/7/26
"""

from pathlib import Path

# Define input and output folders
ScriptPath = Path(__file__).resolve().parent
DataPath = ScriptPath.parent / "Example_Data" / "Montrose"
ResultsPath = ScriptPath.parent / "Results" / "Montrose"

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

# Indicators and years for future shoreline predictions
PredictionIndicators = ["MHWS", "VEdge", "MSL"]
Decades = [2050, 2100]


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

    # Sample MLWS positions and set MHWS elevation (from POLTIPS)
    MontroseCoast.ExtractMLWS(str(MLWSPath))
    MontroseCoast.SetMHWS(2.14)

    # Sample historical relative sea level change and coastal defences
    MontroseCoast.SampleHistoricalRSLR(
        str(DataPath / "RSL_Bradley_Model" / "Scotland_NEngland_RSLR_Modern_BNG.tif")
    )
    MontroseCoast.SampleDefencesPosition(
        str(DataPath / "Defences" / "Montrose_Defences.shp"), 25.
    )

    # Sample DEMs (OS Terrain 5)
    DEMPath = DataPath / "OS_Terrain_5"
    DEMFileList = [str(File) for File in DEMPath.glob("*.tif")]
    MontroseCoast.ExtractTransectTopography(DEMFileList)

    # "Open" is the standard Bruun Rule; "Inner" is for shallow estuaries
    MontroseCoast.Method = "Open"
    MontroseCoast.SampleFutureRSL(DataPath / "Future_RSL")
    MontroseCoast.GetShorefaceSlopes(str(DataPath / "montrose_bathy.shp"))

    # Predict future shoreline positions for selected indicators
    for Indicator in PredictionIndicators:
        MontroseCoast.PredictFutureShorelines(Timeseries=Indicator)

    # Quantify uncertainty in future shoreline positions
    for Indicator in PredictionIndicators:
        MontroseCoast.PredictFutureShorelinesUncertainty(Timeseries=Indicator)

    # Write transects (including historical time series and topography)
    MontroseCoast.TruncateTransects()
    MontroseCoast.WriteTransects(str(ResultsPath / "Montrose_Transects.geojson"))
    MontroseCoast.WriteFutureTransects(str(ResultsPath / "Montrose_Future_Transects.geojson"))

    # Write future shorelines
    for Indicator in PredictionIndicators:
        MontroseCoast.WriteFutureShorelines(
            str(ResultsPath / "Montrose_Future.geojson"), Timeseries=Indicator, Smooth=True
        )

    # Write future shoreline uncertainty
    for Indicator in PredictionIndicators:
        MontroseCoast.WriteFutureShorelinesUncertainty(
            str(ResultsPath / "Uncertainty"), "Montrose",
            Format="GeoJSON", Timeseries=Indicator, Smooth=True
        )

    # Write cumulative erosion areas and areas between successive prediction years
    for i, Decade in enumerate(Decades):
        for Extension in (".shp", ".geojson"):
            MontroseCoast.WriteErodedArea(
                str(ResultsPath / f"Montrose_ErodedArea_{Decade}{Extension}"), Year=Decade
            )

        # The first prediction year has no preceding year in Decades
        if i > 0:
            StartYear = Decades[i-1]
            for Extension in (".shp", ".geojson"):
                MontroseCoast.WriteErodedArea(
                    str(ResultsPath / f"Montrose_ErodedArea_{StartYear}_{Decade}{Extension}"),
                    StartYear=StartYear, Year=Decade
                )

        # Write erosion influence and vicinity buffers
        for Extension in (".shp", ".geojson"):
            MontroseCoast.WriteErosionBuffer(
                str(ResultsPath / f"Montrose_Influence_{Decade}{Extension}"),
                Year=Decade, BufferDistance=10.
            )
        for Extension in (".shp", ".geojson"):
            MontroseCoast.WriteErosionBuffer(
                str(ResultsPath / f"Montrose_Vicinity_{Decade}{Extension}"),
                Year=Decade, BufferDistance=60.
            )


if __name__ == "__main__":
    main()
