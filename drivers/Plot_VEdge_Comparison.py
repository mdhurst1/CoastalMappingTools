"""Compare historical VEdge and DEA vegetation-edge rates on matched transects.

Run after Test_Driver.py. Edit the settings below for another site or period.
No coastal geometry or prediction workflow is rerun.
"""

import csv
import json
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from CMT.plotting.Transect_Timeseries_Plots import LineColours
from CMT.timeseries.timeseries import TimeSeriesSignal


ResultsPath = Path(__file__).resolve().parents[1] / "Results" / "Montrose"
InputFile = ResultsPath / "Montrose_Transects.geojson"
OutputPath = ResultsPath / "VEdge_Comparison"
Methods = ("OLS", "TWR", "TheilSen")
Sensors = ("VEdge_DEA_LS", "VEdge_DEA_Sent")
Periods = ("full", "overlap")
TauYears = 10  # Used for overlap-period refits only.
Bins = 35


def dates_and_observations(record):
    return sorted(
        [(datetime.fromisoformat(obs["Date"]), obs) for obs in record["Observations"]
         if obs.get("Distance") is not None and np.isfinite(obs["Distance"])],
        key=lambda item: item[0],
    )


def refit(name, observations, start, end):
    selected = [(d, obs) for d, obs in observations if start <= d <= end]
    if len({d.toordinal() for d, _ in selected}) < 3:
        return {}, selected
    signal = TimeSeriesSignal(
        name, Dates=[d for d, _ in selected],
        Values=[obs["Distance"] for _, obs in selected],
        Errors=[obs.get("Error") for _, obs in selected],
        Sources=[obs.get("Source") for _, obs in selected],
    )
    signal.CalcOLSRate()
    signal.CalcTimeWeightedRegression(TauYears)
    signal.CalcTheilSenRate()
    return signal.Results, selected


def collect_pairs(features, sensor, period):
    """Keep only paired finite rates, using the same transects across methods."""
    rows = []
    for feature in features:
        props = feature["properties"]
        signals = props["Timeseries"]
        if isinstance(signals, str):
            signals = json.loads(signals)
        if not all(name in signals for name in ("VEdge", sensor)):
            continue
        a, b = signals["VEdge"], signals[sensor]
        obs_a, obs_b = dates_and_observations(a), dates_and_observations(b)
        if not obs_a or not obs_b:
            continue

        if period == "overlap":
            start = max(obs_a[0][0], obs_b[0][0])
            end = min(obs_a[-1][0], obs_b[-1][0])
            if start >= end:
                continue
            rates_a, obs_a = refit("VEdge", obs_a, start, end)
            rates_b, obs_b = refit(sensor, obs_b, start, end)
        elif period == "full":
            rates_a, rates_b = a["Results"], b["Results"]
        else:
            raise ValueError(f"Unknown comparison period: {period}")

        pairs = [(rates_a.get(m, {}).get("Rate"), rates_b.get(m, {}).get("Rate"))
                 for m in Methods]
        if not all(v is not None and np.isfinite(v) for pair in pairs for v in pair):
            continue

        for method, (x, y) in zip(Methods, pairs):
            rows.append({
                "LineID": props["LineID"], "TransectID": props["TransectID"],
                "Sensor": sensor, "Period": period, "Method": method,
                "VEdgeRate": x, "DEARate": y, "Difference": y - x,
                "VEdgeN": len(obs_a), "DEAN": len(obs_b),
                "VEdgeStart": obs_a[0][0].isoformat(), "VEdgeEnd": obs_a[-1][0].isoformat(),
                "DEAStart": obs_b[0][0].isoformat(), "DEAEnd": obs_b[-1][0].isoformat(),
            })
    return rows


def plot_comparison(rows, sensor, period, output):
    """Three rows (OLS, TWR, Theil–Sen), with common axes and histogram bins."""
    if not rows:
        print(f"{sensor} / {period}: no eligible matched transects")
        return

    rates = np.array([[row["VEdgeRate"], row["DEARate"]] for row in rows])
    limit = max(0.1, float(np.max(np.abs(rates)))) * 1.05
    bins = np.linspace(-limit, limit, Bins + 1)
    fig, axes = plt.subplots(len(Methods), 2, figsize=(11, 3.6 * len(Methods)),
                             layout="constrained")
    for method, (scatter, hist) in zip(Methods, axes):
        xy = np.array([[row["VEdgeRate"], row["DEARate"]]
                       for row in rows if row["Method"] == method])
        x, y = xy.T
        difference = y - x
        r = np.corrcoef(x, y)[0, 1] if len(x) > 1 and np.ptp(x) > 0 and np.ptp(y) > 0 else np.nan
        scatter.scatter(x, y, s=12, alpha=0.45, color=LineColours[sensor], edgecolors="none")
        scatter.plot([-limit, limit], [-limit, limit], "k--", linewidth=1, label="1:1")
        scatter.axhline(0, color="0.7", linewidth=0.7)
        scatter.axvline(0, color="0.7", linewidth=0.7)
        scatter.set(xlim=(-limit, limit), ylim=(-limit, limit), aspect="equal",
                    xlabel="VEdge rate (m/yr)", ylabel=f"{sensor} rate (m/yr)",
                    title=f"{method} | paired rates")
        scatter.text(0.03, 0.97,
                     f"N = {len(x)}\nr = {r:.2f}\nMedian bias = {np.median(difference):+.2f} m/yr\nRMSE = {np.sqrt(np.mean(difference**2)):.2f} m/yr",
                     transform=scatter.transAxes, va="top", fontsize=9,
                     bbox={"facecolor": "white", "alpha": 0.85, "edgecolor": "none"})
        hist.hist(x, bins=bins, color=LineColours["VEdge"], alpha=0.5, label="VEdge")
        hist.hist(y, bins=bins, color=LineColours[sensor], alpha=0.5, label=sensor)
        hist.axvline(0, color="0.5", linewidth=0.8)
        hist.set(xlim=(-limit, limit), xlabel="Rate (m/yr)", ylabel="Transect count",
                 title=f"{method} | matched distributions")
        hist.legend(frameon=False)
    fig.suptitle(f"VEdge vs {sensor} — {period} records\nPositive rates = landward change (retreat)")
    fig.savefig(output, dpi=200)
    plt.close(fig)


def main():
    with InputFile.open(encoding="utf-8") as stream:
        features = json.load(stream)["features"]
    OutputPath.mkdir(parents=True, exist_ok=True)
    for period in Periods:
        for sensor in Sensors:
            rows = collect_pairs(features, sensor, period)
            stem = OutputPath / f"VEdge_vs_{sensor}_{period}"
            if not rows:
                print(f"{sensor} / {period}: no eligible matched transects; no new output (any existing files are unchanged)")
                continue
            with stem.with_suffix(".csv").open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
            plot_comparison(rows, sensor, period, stem.with_suffix(".png"))
            print(f"{sensor} / {period}: {len(rows)//len(Methods)} matched transects")


if __name__ == "__main__":
    main()
