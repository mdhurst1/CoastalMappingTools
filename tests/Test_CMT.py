"""Validate inputs and generated products for the Montrose integration test.

Run before and after drivers/Test_Driver.py. No test data or results are modified.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "Example_Data" / "Montrose"
RESULTS = ROOT / "Results" / "Montrose"
HISTORICAL_RESULTS = ROOT / "Results" / "Montrose_Historical"
INDICATORS = ("MHWS", "MSL", "VEdge")
SATELLITE_INDICATORS = {
    "VEdge_DEA_LS": "landsat_vegetation_edges_masked_naturescot.geojson",
    "VEdge_DEA_Sent": "sentinel2_vegetation_edges_masked_naturescot.geojson",
}


def require_file(path):
    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"Missing or empty file: {path}")
    with path.open("rb") as stream:
        if stream.read(128).startswith(b"version https://git-lfs.github.com/spec/v1"):
            raise ValueError(f"Unresolved Git LFS pointer: {path}")
    return path


def require_matches(directory, pattern):
    paths = sorted(p for p in directory.glob(pattern) if p.is_file())
    if not paths:
        raise ValueError(f"No files matching {directory / pattern}")
    return paths


def require_shapefile(path):
    for extension in (".shp", ".shx", ".dbf", ".prj"):
        require_file(path.with_suffix(extension))
    return path


def check_inputs():
    for name in ("montrose_baseline.shp", "montrose_MLWS.shp",
                 "montrose_bathy.shp", "Defences/Montrose_Defences.shp"):
        require_shapefile(DATA / name)
    for directory in ("MHWS_Lines", "VEdge_Lines"):
        for path in require_matches(DATA / directory, "*.shp"):
            require_shapefile(path)
    for directory, pattern in (("MSL_Lines", "*.geojson"),
                               ("OS_Terrain_5", "*.tif"),
                               ("Future_RSL", "**/*")):
        for path in require_matches(DATA / directory, pattern):
            require_file(path)
    require_file(DATA / "RSL_Bradley_Model/Scotland_NEngland_RSLR_Modern_BNG.tif")
    for filename in SATELLITE_INDICATORS.values():
        require_file(DATA / "DEA_VEdge_Lines" / filename)
    print("Montrose input file checks passed.")


def check_vector(path, expected_types=None):
    import geopandas as gpd

    require_file(path)
    frame = gpd.read_file(path)
    if frame.empty:
        raise ValueError(f"No features: {path}")
    populated = frame.geometry.notna() & ~frame.geometry.is_empty
    if not populated.all():
        raise ValueError(f"Null or empty geometries: {path}")
    if expected_types and not frame.geom_type.isin(expected_types).all():
        raise ValueError(f"Unexpected geometry types in {path}: {frame.geom_type.unique()}")
    print(f"OK: {path.relative_to(ROOT)} ({len(frame)} features)")
    return frame


def check_historical_outputs(results):
    line_types = {"LineString", "MultiLineString"}
    check_vector(require_shapefile(results / "Montrose_Smoothed_Baseline.shp"), line_types)
    check_vector(require_shapefile(results / "Montrose_Raw_Transects.shp"), line_types)
    for name in ("Montrose_Smoothed_Baseline.geojson", "Montrose_Transects.geojson"):
        check_vector(results / name, line_types)
    # Verify both new historical signals have observations and regression results.
    with (results / "Montrose_Transects.geojson").open(encoding="utf-8") as stream:
        features = json.load(stream)["features"]
    analysed = set()
    for feature in features:
        signals = feature["properties"]["Timeseries"]
        if isinstance(signals, str):
            signals = json.loads(signals)
        for name, filename in SATELLITE_INDICATORS.items():
            if name not in signals:
                continue
            signal = signals[name]
            observations = signal["Observations"]
            if any(obs["Source"] != filename for obs in observations):
                raise ValueError(f"Unexpected observation source for {name}")
            if any(obs["Date"][5:10] != "06-30" for obs in observations):
                raise ValueError(f"Expected representative 30 June dates for {name}")
            if len(observations) >= 3 and "TWR" in signal["Results"]:
                analysed.add(name)
    if analysed != set(SATELLITE_INDICATORS):
        raise ValueError(f"Missing analysed satellite signals: {set(SATELLITE_INDICATORS) - analysed}")

    print("Montrose historical output checks passed.")


def check_outputs():
    check_historical_outputs(RESULTS)
    line_types = {"LineString", "MultiLineString"}
    polygon_types = {"Polygon", "MultiPolygon"}

    # Do not assume a geometry type for the future-transect export.
    check_vector(RESULTS / "Montrose_Future_Transects.geojson")

    for indicator in INDICATORS:
        for path in require_matches(RESULTS, f"Montrose_Future_{indicator}_*.geojson"):
            frame = check_vector(path, line_types)
            if "Year" not in frame:
                raise ValueError(f"Missing Year attribute: {path}")
            years = set(frame["Year"].astype(str).str[:4])
            if not {"2050", "2100"}.issubset(years):
                raise ValueError(f"Missing prediction years 2050 or 2100: {path}")

    # Check exported uncertainty products without assuming their filenames.
    for path in require_matches(RESULTS / "Uncertainty", "**/*.geojson"):
        check_vector(path)

    for year in (2050, 2100):
        for product in ("ErodedArea", "Influence", "Vicinity"):
            stem = RESULTS / f"Montrose_{product}_{year}"
            check_vector(require_shapefile(stem.with_suffix(".shp")), polygon_types)
            check_vector(stem.with_suffix(".geojson"), polygon_types)

    # The adjacent-year interval should be forward in time.
    stem = RESULTS / "Montrose_ErodedArea_2050_2100"
    check_vector(require_shapefile(stem.with_suffix(".shp")), polygon_types)
    check_vector(stem.with_suffix(".geojson"), polygon_types)
    for extension in (".shp", ".geojson"):
        if (RESULTS / f"Montrose_ErodedArea_2100_2050{extension}").exists():
            raise ValueError("Unexpected reversed erosion interval output")

    print("Montrose output checks passed.")


def check_historical_only():
    check_historical_outputs(HISTORICAL_RESULTS)
    for pattern in ("Montrose_Future*", "Montrose_ErodedArea*", "Montrose_Influence*", "Montrose_Vicinity*", "Uncertainty"):
        if any(HISTORICAL_RESULTS.glob(pattern)):
            raise ValueError(f"Unexpected prediction output: {pattern}")



if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("inputs", "outputs", "historical-outputs"))
    args = parser.parse_args()
    if args.stage == "inputs":
        check_inputs()
    elif args.stage == "historical-outputs":
        check_historical_only()
    else:
        check_outputs()
