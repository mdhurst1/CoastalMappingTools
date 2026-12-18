"""
Driver for assessment of future shoreline change in Scotland
Bruun Rule approach

Martin Hurst
University of Glasgow
Dynamic Coast 2 Project

Example configured by MH 18/12/26

"""

# import modules needed to run the tools
from pathlib import Path
from CMT.Coast import Coast
import geopandas as gpd

# define file names for analysis
Site = "Cromarty"
ScriptPath = Path(__file__).resolve().parent
DataPath = Path("/media/nevis_array/user_homes/mhurst/DC2/Cromarty")
ResultsPath = ScriptPath.parent / "Results" / Site

if not ResultsPath.exists(): # checks if geometry folder exists, if not create
    ResultsPath.mkdir(parents=True, exist_ok=True)

# define data folder and files
BaselinePath = DataPath / (Site + "_baseline.shp")
MLWSPath = DataPath / (Site + "_OS_MLWS_2025.shp") 
BathyPath = DataPath / (Site + "_bathy.shp") 
MSLPath = DataPath / ("MSL_Lines")
MHWSPath = DataPath / ("MHWS_Lines")
VEdgePath = DataPath / ("VEdge_Lines")

# set up output folders
GeometryPath = ResultsPath/("Geometry")
if not GeometryPath.exists(): # checks if geometry folder exists, if not create
    GeometryPath.mkdir(parents=True, exist_ok=True)
        
# set the minimum coastal segment length
MinLength = 50.

# set the transect spacing (in m)
TransectSpacing = 10.

print("Creating New Coast Object") # if saved geometry not exist

# SET UP THE COAST FROM -10m Contour
print(BaselinePath)

ThisCoast = Coast(str(BaselinePath), MinLength=MinLength)
    
# may need to think carefully about how much to smooth
ThisCoast.SmoothCoastLines(WindowSize=51,NoSmooths=400)

# make sure each baseline is correctly orientated with sea on left as you look down the line
ThisCoast.CheckOrientation(str(BaselinePath),str(MLWSPath))

# write smoothed coast/bathy to file
ThisCoast.WriteCoast(ResultsPath / (Site + "_Smoothed_Baseline.shp"))
ThisCoast.WriteCoast(ResultsPath / (Site + "_Smoothed_Baseline.geojson"))


# create some initial dummy transects extending 500m offshore and inland
ThisCoast.GenerateTransects(TransectSpacing, 500, 500, CheckTopology=False) # transect lengths

# write initial transects
ThisCoast.WriteTransectsShp(str(ResultsPath / (Site + "_Raw_Transects.shp")))            

for Folder, Pattern in [
    (MHWSPath, "*.shp"),
    (VEdgePath, "*.shp")
]:
    print(Folder)
    print("Directory exists:", Folder.exists())
    print("Files found with glob:", len(list(Folder.glob(Pattern))))
    print("Files found with rglob:", len(list(Folder.rglob(Pattern))))

### loop over all shapefiles in MHWS folder to sample MHWS positions
for shp in sorted(MHWSPath.rglob("*.shp")):

    Fields = gpd.read_file(shp, rows=1).columns

    if "Date" in Fields:
        DateField = "Date"
    elif "Surv_End_A" in Fields:
        DateField = "Surv_End_A"
    elif "Surv_End_B" in Fields:
            DateField = "Surv_End_B"
    elif "Surv_End_C" in Fields:
            DateField = "Surv_End_C"
    elif "Surv_End_D" in Fields:
            DateField = "Surv_End_D"
    elif "versiondat" in Fields:
            DateField = "versiondat"
    else:
        raise ValueError(f"No recognised date field in {shp}")
    
    ThisCoast.ExtractIndicatorPositions(str(shp), "MHWS", DateField)

### loop over all shp in a folder to sample VEdge
for shp in sorted(VEdgePath.rglob("*.shp")):
    ThisCoast.ExtractIndicatorPositions(str(shp), "VEdge", "SrcDate")

# Analyse all historical signals, including those not used for future predictions
for Line in ThisCoast.CoastLines:
    for Transect in Line.Transects:
        Transect.AnalyseTimeseries()

# Sample MLWS positions
ThisCoast.ExtractMLWS(str(MLWSPath))
        
#### get MHWS elevation for each transect
# The commened out line below will work when a distributed dataset of MHWS elevation is available
# For Dynamic Coast 2 this was a raster dataset provided by poltips
# ThisCoast.SampleMHWSElevation(str(MHWSPath / "scotland_mhws_elev.tif"))
# In small scale examples such as this a single value is appropriate. 
# The value 2.14 has been sample from the poltips dataset for Scotland
ThisCoast.SetMHWS(2.11)

#### get historical rate of relative sea level change
ThisCoast.SampleHistoricalRSLR(str(DataPath / "RSL_Bradley_Model" / "Scotland_NEngland_RSLR_Modern_BNG.tif"))
    
# Sample rock head position if avaialable
# CellCoast.SampleRockHeadPosition(str(DataPath / "UPSM" / "upsm_ncca.tif"))
        
# Sample coastal defences
ThisCoast.SampleDefencesPosition(str(DataPath / (Site + "_Defences.shp")), 25.)
        
# Sample DEMs, this has been designed to work with OSTerrain5 under licence
# ThisCoast.FindDEM(str(NationalDEMPath / "OSTerrain5_fullcoastindex.shp"))
#DEMFileList = [str(f) for f in DEMPath.glob("*.tif")]
#ThisCoast.ExtractTransectTopography(DEMFileList)
            
            
# set method for future shoreline predictions "
# Open" is standard Bruun Rule, 
# "Inner" uses a modification for shallow (< 10 m) estuary settings
ThisCoast.Method = "Open"
            
### get future relative sea level time series from UKCP18 data
ThisCoast.SampleFutureRSL(DataPath / "Future_RSL")

## predict future shorelines
ThisCoast.GetShorefaceSlopes(str(BathyPath))
ThisCoast.PredictFutureShorelines()
ThisCoast.PredictFutureShorelines(Timeseries="VEdge")

ThisCoast.PredictFutureShorelinesUncertainty()
ThisCoast.PredictFutureShorelinesUncertainty(Timeseries="VEdge")

# Write Future Transects
ThisCoast.TruncateTransects()
ThisCoast.WriteTransects(str(ResultsPath / (Site + "_Transects.geojson")))
ThisCoast.WriteFutureTransects(str(ResultsPath / (Site + "_Future_Transects.geojson")))

# write future shorelines
# ThisCoast.WriteFutureShorelines(str(ResultsPath / (Site + "_Future.shp")), Smooth=True)
ThisCoast.WriteFutureShorelines(str(ResultsPath / (Site + "_Future.geojson")), Timeseries="MHWS", Smooth=True)
ThisCoast.WriteFutureShorelines(str(ResultsPath / (Site + "_Future.geojson")), Timeseries="VEdge", Smooth=True)


# write future shorelones uncertainty
#ThisCoast.WriteFutureShorelinesUncertainty(str(ResultsPath / ("Uncertainty")), Site, Format="shp", Smooth=True)
ThisCoast.WriteFutureShorelinesUncertainty(str(ResultsPath / ("Uncertainty")), Site, Format="GeoJSON", Timeseries="MHWS", Smooth=True)
ThisCoast.WriteFutureShorelinesUncertainty(str(ResultsPath / ("Uncertainty")), Site, Format="GeoJSON", Timeseries="VEdge", Smooth=True)

#Loop through decades to write areas eroded
Decades = [2050, 2100]
for i, Decade in enumerate(Decades):

    ThisCoast.WriteErodedArea(str(ResultsPath / (Site + "_ErodedArea_" + str(Decade) + ".shp")), Year=Decade)
    ThisCoast.WriteErodedArea(str(ResultsPath / (Site + "_ErodedArea_" + str(Decade) + ".geojson")), Year=Decade)
    ThisCoast.WriteErodedArea(str(ResultsPath / (Site + "_ErodedArea_" + str(Decades[i-1])+"_"+str(Decade) + ".shp")), StartYear = Decades[i-1], Year=Decade)
    ThisCoast.WriteErodedArea(str(ResultsPath / (Site + "_ErodedArea_" + str(Decades[i-1])+"_"+str(Decade) + ".geojson")), StartYear = Decades[i-1], Year=Decade)
    
    ThisCoast.WriteErosionBuffer(str(ResultsPath / (Site + "_Influence_" + str(Decade) + ".shp")), Year=Decade, BufferDistance = 10.)
    ThisCoast.WriteErosionBuffer(str(ResultsPath / (Site + "_Influence_" + str(Decade) + ".geojson")), Year=Decade, BufferDistance = 10.)
    ThisCoast.WriteErosionBuffer(str(ResultsPath / (Site + "_Vicinity_" + str(Decade) + ".shp")), Year=Decade, BufferDistance = 60.)
    ThisCoast.WriteErosionBuffer(str(ResultsPath / (Site + "_Vicinity_" + str(Decade) + ".geojson")), Year=Decade, BufferDistance = 60.)
