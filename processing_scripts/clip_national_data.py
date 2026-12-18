"""
Prepare CMT example data by clipping national datasets
to a specified coastal area of interest.

Martin Hurst
University of Glasgow
"""

from pathlib import Path

import geopandas as gpd
import rasterio
from rasterio.mask import mask
from shapely.geometry import mapping
import os

os.environ["SHAPE_RESTORE_SHX"] = "YES"

# ---------------------------------------------------------
# User settings
# ---------------------------------------------------------

SourcePath = Path("/media/nevis_array/user_homes/mhurst/DC2/")
ResultsPath = Path("/media/nevis_array/user_homes/mhurst/DC2/Cromarty")
ClipPath = Path("/media/nevis_array/user_homes/mhurst/DC2/Cromarty_Clip.shp")

Overwrite = False

VectorExtensions = [".shp", ".geojson", ".gpkg"]
RasterExtensions = [".tif", ".tiff"]


# ---------------------------------------------------------
# Read clipping polygon
# ---------------------------------------------------------

AOI = gpd.read_file(ClipPath)

if AOI.crs is None:
    raise ValueError("Clipping polygon has no defined CRS")

AOI = AOI.dissolve()

ResultsPath.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------
# Function to clip vector data
# ---------------------------------------------------------

def ClipVector(InputFile, OutputFile):

    Data = gpd.read_file(InputFile)

    if Data.crs is None:
        raise ValueError("Input dataset has no defined CRS")

    # Reproject clipping polygon to match input data
    ClipAOI = AOI.to_crs(Data.crs)

    # Clip features
    Clipped = gpd.clip(
        Data,
        ClipAOI,
        keep_geom_type=True
    )

    if Clipped.empty:
        print("  No intersecting features")
        return

    OutputFile.parent.mkdir(parents=True, exist_ok=True)

    Clipped.to_file(OutputFile, index=False)

    print(f"  Saved {len(Clipped)} features")


# ---------------------------------------------------------
# Function to clip raster data
# ---------------------------------------------------------

def ClipRaster(InputFile, OutputFile):

    with rasterio.open(InputFile) as Src:

        if Src.crs is None:
            raise ValueError("Input raster has no defined CRS")

        # Reproject clipping polygon to match raster
        ClipAOI = AOI.to_crs(Src.crs)

        Geometries = [
            mapping(Geom)
            for Geom in ClipAOI.geometry
        ]

        try:
            Clipped, Transform = mask(
                Src,
                Geometries,
                crop=True
            )

        except ValueError as Error:
            if "do not overlap" in str(Error):
                print("  No raster overlap")
                return
            raise

        Metadata = Src.meta.copy()

        Metadata.update({
            "height": Clipped.shape[1],
            "width": Clipped.shape[2],
            "transform": Transform,
            "compress": "lzw"
        })

        OutputFile.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with rasterio.open(
            OutputFile, "w", **Metadata
        ) as Dst:
            Dst.write(Clipped)

        print("  Saved clipped raster")


# ---------------------------------------------------------
# Loop through national datasets
# ---------------------------------------------------------

FailedFiles = []

for InputFile in sorted(SourcePath.rglob("*")):

    if not InputFile.is_file():
        continue

    Extension = InputFile.suffix.lower()

    if Extension not in VectorExtensions + RasterExtensions:
        continue

    # Recreate the relative folder structure
    RelativePath = InputFile.relative_to(SourcePath)

    # Remove existing Scotland prefix, if present
    FileName = InputFile.name

    if FileName.lower().startswith("scotland_"):
        FileName = FileName[len("scotland_"):]

    # Add Cromarty prefix
    if not FileName.lower().startswith("cromarty_"):
        FileName = "cromarty_" + FileName

    # Preserve folder structure
    OutputFile = ResultsPath / RelativePath.parent / FileName

    if OutputFile.exists() and not Overwrite:
        print(f"Skipping existing: {RelativePath}")
        continue

    print(f"Processing: {RelativePath}")

    try:

        if Extension in VectorExtensions:
            ClipVector(InputFile, OutputFile)

        elif Extension in RasterExtensions:
            ClipRaster(InputFile, OutputFile)

    except Exception as Error:

        print(f"  ERROR: {Error}")
        FailedFiles.append((RelativePath, str(Error)))


# ---------------------------------------------------------
# Summary
# ---------------------------------------------------------

print("\nClipping complete")
print(f"Output directory: {ResultsPath}")
print(f"Failed datasets: {len(FailedFiles)}")

for File, Error in FailedFiles:
    print(f"{File}: {Error}")