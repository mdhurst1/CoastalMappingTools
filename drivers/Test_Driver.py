"""
Driver for assessment of future shoreline change in Scotland
Bruun Rule approach

Martin Hurst
University of Glasgow
Dynamic Coast 2 Project

Modified by C. MacDonell, Montrose Project 2024
Example configured by MH 3/7/26

"""

# import modules needed to run the tools
import sys, pickle
from pathlib import Path

# add src path to find custom modules
sys.path.append("../")

#import custom modules
from CMT.Coast import *

# define file names for analysis
ScriptPath = Path(__file__).resolve().parent
DataPath = ScriptPath.parent / "Example_Data" / "Montrose"
ResultsPath = ScriptPath.parent / "Results" / "Montrose"

if not ResultsPath.exists(): # checks if geometry folder exists, if not create
    ResultsPath.mkdir(parents=True, exist_ok=True)

# define data folder and files
BaselinePath = DataPath / ("montrose_baseline.shp")
MLWSPath = DataPath / ("montrose_MLWS.shp") 
BathyPath = DataPath / ("montrose_bathy.shp") 
MSLPath = DataPath / ("MSL_Lines")
MHWSPath = DataPath / ("MHWS_Lines")
VEdgePath = DataPath / ("VEdge_Lines")
DEAVEdgePath = DataPath / ("DEA_VEdge_Lines")
DEMPath = DataPath / ("OS_Terrain_5")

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

MontroseCoast = Coast(str(BaselinePath), MinLength=MinLength)
    
# may need to think carefully about how much to smooth
MontroseCoast.SmoothCoastLines(WindowSize=31,NoSmooths=200)

# make sure each baseline is correctly orientated with sea on left as you look down the line
MontroseCoast.CheckOrientation(str(BaselinePath),str(MLWSPath))

# write smoothed coast/bathy to file
MontroseCoast.WriteCoast(ResultsPath / "Montrose_Smoothed_Baseline.shp")
MontroseCoast.WriteCoast(ResultsPath / "Montrose_Smoothed_Baseline.geojson")


# create some initial dummy transects extending 500m offshore and inland
MontroseCoast.GenerateTransects(TransectSpacing, 500, 500, CheckTopology=False) # transect lengths

# write initial transects
MontroseCoast.WriteTransectsShp(str(ResultsPath / "Montrose_Raw_Transects.shp"))            

### loop over all shapefiles in MHWS folder to sample MHWS positions
for shp in MHWSPath.glob("*.shp"):
    MontroseCoast.ExtractIndicatorPositions(str(shp), "MHWS", "Date")

### loop over all geojson files in MSL folder to sample MSL positions
for file in MSLPath.glob("*.geojson"):
    MontroseCoast.ExtractIndicatorPositions(str(file), "MSL", "year")

### loop over all shp in a folder to sample VEdge
for shp in VEdgePath.glob("*.shp"):
    MontroseCoast.ExtractIndicatorPositions(str(shp), "VEdge", "SrcDate")

# Sample the two satellite-derived vegetation-edge records independently
MontroseCoast.ExtractIndicatorPositions(
    str(DEAVEdgePath / "landsat_vegetation_edges_masked_naturescot.geojson"),
    "VEdge_DEA_LS", "year")
MontroseCoast.ExtractIndicatorPositions(
    str(DEAVEdgePath / "sentinel2_vegetation_edges_masked_naturescot.geojson"),
    "VEdge_DEA_Sent", "year")

# Analyse all historical signals, including those not used for future predictions
for Line in MontroseCoast.CoastLines:
    for Transect in Line.Transects:
        Transect.AnalyseTimeseries()

# Sample MLWS positions
MontroseCoast.ExtractMLWS(str(MLWSPath))
        
#### get MHWS elevation for each transect
# The commened out line below will work when a distributed dataset of MHWS elevation is available
# For Dynamic Coast 2 this was a raster dataset provided by poltips
# MontroseCoast.SampleMHWSElevation(str(MHWSPath / "scotland_mhws_elev.tif"))
# In small scale examples such as this a single value is appropriate. 
# The value 2.14 has been sample from the poltips dataset for Scotland
MontroseCoast.SetMHWS(2.14)        

#### get historical rate of relative sea level change
MontroseCoast.SampleHistoricalRSLR(str(DataPath / "RSL_Bradley_Model" / "Scotland_NEngland_RSLR_Modern_BNG.tif"))
    
# Sample rock head position if avaialable
# CellCoast.SampleRockHeadPosition(str(DataPath / "UPSM" / "upsm_ncca.tif"))
        
# Sample coastal defences
MontroseCoast.SampleDefencesPosition(str(DataPath / "Defences" / ("Montrose_Defences.shp")), 25.)
        
# Sample DEMs, this has been designed to work with OSTerrain5 under licence
# MontroseCoast.FindDEM(str(NationalDEMPath / "OSTerrain5_fullcoastindex.shp"))
DEMFileList = [str(f) for f in DEMPath.glob("*.tif")]
MontroseCoast.ExtractTransectTopography(DEMFileList)
            
            
# set method for future shoreline predictions "
# Open" is standard Bruun Rule, 
# "Inner" uses a modification for shallow (< 10 m) estuary settings
MontroseCoast.Method = "Open"
            
### get future relative sea level time series from UKCP18 data
MontroseCoast.SampleFutureRSL(DataPath / "Future_RSL")

## predict future shorelines
MontroseCoast.GetShorefaceSlopes(str(BathyPath))
MontroseCoast.PredictFutureShorelines()
MontroseCoast.PredictFutureShorelines(Timeseries="VEdge")
MontroseCoast.PredictFutureShorelines(Timeseries="MSL")

MontroseCoast.PredictFutureShorelinesUncertainty()
MontroseCoast.PredictFutureShorelinesUncertainty(Timeseries="VEdge")
MontroseCoast.PredictFutureShorelinesUncertainty(Timeseries="MSL")

# Write Future Transects
MontroseCoast.TruncateTransects()
MontroseCoast.WriteTransects(str(ResultsPath / ("Montrose_Transects.geojson")))
MontroseCoast.WriteFutureTransects(str(ResultsPath / ("Montrose_Future_Transects.geojson")))

# write future shorelines
# MontroseCoast.WriteFutureShorelines(str(ResultsPath / ("Montrose_Future.shp")), Smooth=True)
MontroseCoast.WriteFutureShorelines(str(ResultsPath / ("Montrose_Future.geojson")), Timeseries="MHWS", Smooth=True)
MontroseCoast.WriteFutureShorelines(str(ResultsPath / ("Montrose_Future.geojson")), Timeseries="VEdge", Smooth=True)
MontroseCoast.WriteFutureShorelines(str(ResultsPath / ("Montrose_Future.geojson")), Timeseries="MSL", Smooth=True)

# write future shorelones uncertainty
#MontroseCoast.WriteFutureShorelinesUncertainty(str(ResultsPath / ("Uncertainty")), "Montrose", Format="shp", Smooth=True)
MontroseCoast.WriteFutureShorelinesUncertainty(str(ResultsPath / ("Uncertainty")), "Montrose", Format="GeoJSON", Timeseries="MHWS", Smooth=True)
MontroseCoast.WriteFutureShorelinesUncertainty(str(ResultsPath / ("Uncertainty")), "Montrose", Format="GeoJSON", Timeseries="VEdge", Smooth=True)
MontroseCoast.WriteFutureShorelinesUncertainty(str(ResultsPath / ("Uncertainty")), "Montrose", Format="GeoJSON", Timeseries="MSL", Smooth=True)

#Loop through decades to write areas eroded
Decades = [2050, 2100]
for i, Decade in enumerate(Decades):

    MontroseCoast.WriteErodedArea(str(ResultsPath / ("Montrose_ErodedArea_" + str(Decade) + ".shp")), Year=Decade)
    MontroseCoast.WriteErodedArea(str(ResultsPath / ("Montrose_ErodedArea_" + str(Decade) + ".geojson")), Year=Decade)
    MontroseCoast.WriteErodedArea(str(ResultsPath / ("Montrose_ErodedArea_" + str(Decades[i-1])+"_"+str(Decade) + ".shp")), StartYear = Decades[i-1], Year=Decade)
    MontroseCoast.WriteErodedArea(str(ResultsPath / ("Montrose_ErodedArea_" + str(Decades[i-1])+"_"+str(Decade) + ".geojson")), StartYear = Decades[i-1], Year=Decade)
    
    MontroseCoast.WriteErosionBuffer(str(ResultsPath / ("Montrose_Influence_" + str(Decade) + ".shp")), Year=Decade, BufferDistance = 10.)
    MontroseCoast.WriteErosionBuffer(str(ResultsPath / ("Montrose_Influence_" + str(Decade) + ".geojson")), Year=Decade, BufferDistance = 10.)
    MontroseCoast.WriteErosionBuffer(str(ResultsPath / ("Montrose_Vicinity_" + str(Decade) + ".shp")), Year=Decade, BufferDistance = 60.)
    MontroseCoast.WriteErosionBuffer(str(ResultsPath / ("Montrose_Vicinity_" + str(Decade) + ".geojson")), Year=Decade, BufferDistance = 60.)
