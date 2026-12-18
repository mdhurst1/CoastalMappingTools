"""
Phase 2: budget-constrained selection of contiguous coastal LiDAR survey blocks.

Dependencies: geopandas, shapely, pandas, numpy, scipy (>=1.9).
Edit settings below, then run: python CoastalLiDAR_Optimisation.py

The optimisation is exact (subject to solver tolerance) over the generated
candidate library, NOT over every possible connected set of coastal cells.
All costs are hypothetical and exclude VAT.
"""
from pathlib import Path
from dataclasses import dataclass
import heapq
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import csc_matrix, vstack

# -------------------------------------------------------------------------
# User settings
# -------------------------------------------------------------------------
DATA_FOLDER = Path(r"C:\Users\mh322u\OneDrive - University of Glasgow\_Scotgov_Fellowship\04_Data")
INPUT_FILE = DATA_FOLDER / "02 CZC LiDAR Index" / "SG_LiDAR_Priority.shp"
OUTPUT_FILE = DATA_FOLDER / "02 CZC LiDAR Index" / "SG_LiDAR_Optimisation.gpkg"
PRIORITY_FIELD = "priority"
ID_FIELD = "SegmentID"

BUDGET = 1_000_000.0
AREA_COST = 700.0                  # GBP/km2, excluding fixed block charge
BLOCK_COST = 5_000.0               # GBP per selected candidate block
MIN_BLOCK_AREA = 5.0               # km2
MAX_BLOCK_AREA = 60.0              # km2; computational/illustrative assumption
TARGET_BLOCK_AREAS = (5, 10, 20, 40, 60)
MIN_SHARED_BOUNDARY_M = 1.0        # point-only touches do not count
SOLVER_TIME_LIMIT_SECONDS = 120.0
SOLVER_RELATIVE_GAP = 0.01
# Two growth strategies: score-only and score plus bonus for multiple
# connections to the growing block (candidate generation only).
COMPACTNESS_BONUS = 0.15

@dataclass(frozen=True)
class Block:
    members: tuple
    area: float
    benefit: float
    cost: float

def generate_blocks(adjacency, area, priority, budget=BUDGET,
                    area_cost=AREA_COST, block_cost=BLOCK_COST,
                    min_area=MIN_BLOCK_AREA, max_area=MAX_BLOCK_AREA,
                    target_areas=TARGET_BLOCK_AREAS,
                    compactness_bonus=COMPACTNESS_BONUS):
    """Grow connected blocks from every seed, sampling several target sizes.

    With two alternative growth rules this creates a diverse but finite
    library. Missing priorities are excluded (not silently filled with zero).
    Zero-priority cells may be included as connectors.
    """
    area = np.asarray(area, dtype=float)
    priority = np.asarray(priority, dtype=float)
    if (not all(np.isfinite([budget, area_cost, block_cost, min_area, max_area]))
        or min(budget, area_cost, block_cost) < 0
        or min_area <= 0 or max_area < min_area):
        raise ValueError("Invalid budget, costs or block areas")
    eligible = np.isfinite(priority) & np.isfinite(area) & (area > 0)
    if np.any((priority[eligible] < 0) | (priority[eligible] > 1)):
        raise ValueError("Priority scores must lie between 0 and 1")
    if len(adjacency) != len(area) or len(priority) != len(area):
        raise ValueError("Input array lengths differ")
    if block_cost > budget:
        return []
    if area_cost > 0:
        max_area = min(max_area, (budget - block_cost) / area_cost)
    if max_area < min_area:
        return []
    targets = sorted({float(t) for t in target_areas
                      if min_area <= t <= max_area} | {min_area, max_area})
    blocks = {}

    def record(members, total_area, total_benefit):
        if min_area - 1e-9 <= total_area <= max_area + 1e-9:
            key = tuple(sorted(members))
            cost = block_cost + area_cost * total_area
            if total_benefit > 0 and cost <= budget + 1e-8:
                blocks.setdefault(key, Block(key, total_area, total_benefit, cost))

    for seed in np.flatnonzero(eligible):
        seed = int(seed)
        if area[seed] > max_area:
            continue
        for bonus in set((0.0, compactness_bonus)):
            members = {seed}
            total_area = area[seed]
            total_benefit = area[seed] * priority[seed]
            frontier = {}
            heap = []
            next_target = 0

            def add_neighbours(node):
                for nbr in adjacency[node]:
                    if eligible[nbr] and nbr not in members:
                        frontier[nbr] = frontier.get(nbr, 0) + 1
                        k = frontier[nbr]
                        heapq.heappush(heap, (-(priority[nbr] + bonus * (k-1)), nbr, k))

            add_neighbours(seed)
            while True:
                while next_target < len(targets) and total_area >= targets[next_target] - 1e-9:
                    record(members, total_area, total_benefit)
                    next_target += 1
                if next_target == len(targets):
                    break
                # A frontier cell too large for the remaining area will
                # never fit later; discard it. Stale heap entries are skipped.
                while heap:
                    _, nbr, k = heapq.heappop(heap)
                    if nbr not in frontier or frontier[nbr] != k:
                        continue
                    del frontier[nbr]
                    if total_area + area[nbr] <= max_area + 1e-9:
                        break
                else:
                    record(members, total_area, total_benefit)
                    break
                members.add(nbr)
                total_area += area[nbr]
                total_benefit += area[nbr] * priority[nbr]
                add_neighbours(nbr)
    return list(blocks.values())

def greedy_select(blocks, budget):
    """Fast feasible reference solution, choosing benefit per pound."""
    used = set()
    chosen = []
    spent = 0.0
    order = sorted(range(len(blocks)), key=lambda j: (
        -(blocks[j].benefit / blocks[j].cost if blocks[j].cost else float("inf")),
        -blocks[j].benefit, j))
    for j in order:
        block = blocks[j]
        if spent + block.cost <= budget + 1e-8 and used.isdisjoint(block.members):
            chosen.append(j)
            used.update(block.members)
            spent += block.cost
    return chosen

def optimise(blocks, n_cells, budget, time_limit=SOLVER_TIME_LIMIT_SECONDS,
             relative_gap=SOLVER_RELATIVE_GAP):
    """Binary set packing: each cell is surveyed at most once; cost <= budget."""
    greedy = greedy_select(blocks, budget)
    if not blocks:
        return [], greedy, {"status": "no candidates", "gap": None, "upper_bound": None}
    n = len(blocks)
    rows = np.fromiter((i for b in blocks for i in b.members), dtype=np.int64)
    cols = np.repeat(np.arange(n), [len(b.members) for b in blocks])
    incidence = csc_matrix((np.ones(len(rows)), (rows, cols)), shape=(n_cells, n))
    # Scale the budget row for numerical conditioning; all zero cost is valid.
    scale = max(budget, 1.0)
    cost = np.array([b.cost for b in blocks])
    benefit = np.array([b.benefit for b in blocks])
    mat = vstack([incidence, csc_matrix((cost / scale).reshape(1, -1))], format="csc")
    constraint = LinearConstraint(mat, np.zeros(n_cells + 1),
                                  np.r_[np.ones(n_cells), budget / scale])
    result = milp(c=-benefit, integrality=np.ones(n, dtype=int),
                  bounds=Bounds(np.zeros(n), np.ones(n)),
                  constraints=constraint,
                  options={"time_limit": time_limit, "mip_rel_gap": relative_gap})
    chosen = list(np.flatnonzero(result.x > 0.5)) if result.x is not None else []
    # A time-limited solve can return an inferior incumbent or none at all.
    # Keep the best verified feasible solution (including the greedy reference).
    def feasible(selection):
        members = [i for j in selection for i in blocks[j].members]
        return (len(set(members)) == len(members)
                and sum(blocks[j].cost for j in selection) <= budget + 1e-7)
    def value(selection):
        return sum(blocks[j].benefit for j in selection)
    use_greedy = not feasible(chosen) or value(greedy) > value(chosen) + 1e-9
    if use_greedy:
        chosen = greedy
    dual = getattr(result, "mip_dual_bound", None)
    upper = -float(dual) if dual is not None and np.isfinite(dual) else None
    gap = (max(0., upper - value(chosen)) / value(chosen)
           if upper is not None and value(chosen) > 0 else None)
    return chosen, greedy, {"status": str(result.message), "used_greedy": use_greedy,
                            "gap": gap, "upper_bound": upper}

def build_adjacency(cells, minimum_shared_boundary=MIN_SHARED_BOUNDARY_M):
    """Rook-style adjacency in EPSG:27700: positive shared boundary."""
    adjacency = [set() for _ in range(len(cells))]
    geoms = cells.geometry
    index = cells.sindex
    for i, geom in enumerate(geoms):
        for j in index.query(geom, predicate="intersects"):
            j = int(j)
            if j <= i:
                continue
            other = geoms.iloc[j]
            if geom.intersection(other).area > 0.01:
                raise ValueError(f"Overlapping coastal cells at rows {i} and {j}")
            if geom.boundary.intersection(other.boundary).length >= minimum_shared_boundary:
                adjacency[i].add(j)
                adjacency[j].add(i)
    return adjacency

def summary(blocks, selected, budget):
    return dict(blocks=len(selected),
                cells=sum(len(blocks[j].members) for j in selected),
                area_km2=sum(blocks[j].area for j in selected),
                benefit=sum(blocks[j].benefit for j in selected),
                cost=sum(blocks[j].cost for j in selected),
                unspent=budget-sum(blocks[j].cost for j in selected))

def main():
    import geopandas as gpd
    import pandas as pd

    cells = gpd.read_file(INPUT_FILE).reset_index(drop=True)
    if cells.crs is None:
        raise ValueError("Input coastal cells must have a defined CRS")
    if PRIORITY_FIELD not in cells or ID_FIELD not in cells:
        raise ValueError(f"Input needs {PRIORITY_FIELD!r} and {ID_FIELD!r} fields")
    if cells[ID_FIELD].isna().any() or cells[ID_FIELD].duplicated().any():
        raise ValueError("Segment IDs must be unique and non-null")
    cells = cells.to_crs(27700)
    if (cells.geometry.isna().any() or cells.geometry.is_empty.any()
        or not cells.geometry.is_valid.all()
        or not cells.geom_type.isin(["Polygon", "MultiPolygon"]).all()):
        raise ValueError("Input contains empty, invalid or non-polygon geometries")
    if (cells.geom_type == "MultiPolygon").any():
        print("WARNING: multipart cells present; graph connectivity does not guarantee a single contiguous flight footprint.")
    area = cells.geometry.area.to_numpy() / 1e6
    priority = pd.to_numeric(cells[PRIORITY_FIELD], errors="raise").to_numpy(dtype=float)
    print(f"Loaded {len(cells):,} cells; {np.isfinite(priority).sum():,} scored")
    print("Building adjacency...")
    adjacency = build_adjacency(cells)
    print(f"Neighbour pairs: {sum(map(len, adjacency))//2:,}")
    print("Generating candidate blocks...")
    blocks = generate_blocks(adjacency, area, priority)
    print(f"Candidate blocks: {len(blocks):,}")
    print("Optimising...")
    chosen, greedy, info = optimise(blocks, len(cells), BUDGET)
    results = [dict(method="greedy", **summary(blocks, greedy, BUDGET)),
               dict(method="optimised", **summary(blocks, chosen, BUDGET))]
    print(pd.DataFrame(results).to_string(index=False))
    print(info)

    # Keep all original data, with explicit selection and cost fields.
    cells["area_km2"] = area
    cells["benefit"] = priority * area
    cells["selected"] = 0
    cells["block_id"] = -1
    records = []
    for block_id, j in enumerate(chosen, 1):
        b = blocks[j]
        members = list(b.members)
        cells.loc[members, "selected"] = 1
        cells.loc[members, "block_id"] = block_id
        geom = cells.geometry.iloc[members].unary_union
        records.append(dict(block_id=block_id, n_cells=len(members),
                            area_km2=b.area, benefit=b.benefit,
                            avg_priority=b.benefit/b.area,
                            area_cost=AREA_COST*b.area, block_cost=BLOCK_COST,
                            est_cost=b.cost, geometry=geom))
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    # Recreate the output, avoiding stale block layers from previous runs.
    if OUTPUT_FILE.resolve() == INPUT_FILE.resolve():
        raise ValueError("Output must differ from input")
    if OUTPUT_FILE.exists():
        OUTPUT_FILE.unlink()
    cells.to_file(OUTPUT_FILE, layer="coastal_cells", driver="GPKG")
    if records:
        gpd.GeoDataFrame(records, geometry="geometry", crs=cells.crs).to_file(
            OUTPUT_FILE, layer="survey_blocks", driver="GPKG", mode="w")
    pd.DataFrame(results).assign(
        budget=BUDGET, area_cost=AREA_COST, fixed_block_cost=BLOCK_COST,
        candidate_count=len(blocks), solver_status=info["status"],
        candidate_library_gap=info.get("gap")
    ).to_csv(OUTPUT_FILE.with_suffix(".csv"), index=False)
    print(f"Saved {OUTPUT_FILE} and companion CSV")

if __name__ == "__main__":
    main()
