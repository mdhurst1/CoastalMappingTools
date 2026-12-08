"""Small headless smoke check for current signal plotting."""
from datetime import datetime, timedelta

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from CMT.plotting.Transect_Timeseries_Plots import PlotTimeSeriesSignals
from CMT.timeseries.timeseries import TimeSeriesSignal


def test_plot_current_signals():
    dates = [datetime(2000, 1, 1) + timedelta(days=365 * y) for y in (0, 4, 8, 10)]
    signal = TimeSeriesSignal("VEdge", dates, [0, 5, 7, 12], Errors=[None, 1, 2, None])
    signal.CalcEndPointRate()
    signal.CalcOLSRate()
    signal.CalcOLSRate(Years=5, ResultName="OLS5")
    # TWR with no errors is valid; mixed errors are intentionally not fit.
    satellite = TimeSeriesSignal("VEdge_DEA_LS", dates, [1, 4, 9, 11])
    satellite.CalcTimeWeightedRegression(10)
    fig, ax = PlotTimeSeriesSignals(
        [signal, satellite, TimeSeriesSignal("MSL")], RegressionMethods="all"
    )
    try:
        fig.canvas.draw()
        assert any("OLS5" in line.get_label() and len(line.get_xdata()) == 2
                   for line in ax.lines)
        assert any("TWR" in line.get_label() for line in ax.lines)
        assert any("EPR" in line.get_label() for line in ax.lines)
    finally:
        plt.close(fig)


def test_paired_comparison(tmp_path):
    from drivers.Plot_VEdge_Comparison import collect_pairs, plot_comparison

    dates = [datetime(year, 6, 30) for year in range(2015, 2021)]
    a = TimeSeriesSignal("VEdge", dates, [0, 1, 3, 4, 7, 8])
    b = TimeSeriesSignal("VEdge_DEA_LS", dates[1:], [2, 4, 6, 7, 9])
    a.Analyse()
    b.Analyse()
    feature = {"properties": {"LineID": 0, "TransectID": 1,
               "Timeseries": {"VEdge": a.get_GeoJSONRecord(),
                              "VEdge_DEA_LS": b.get_GeoJSONRecord()}}}
    for period in ("full", "overlap"):
        rows = collect_pairs([feature], "VEdge_DEA_LS", period)
        assert len(rows) == 3
        assert {row["Method"] for row in rows} == {"OLS", "TWR", "TheilSen"}
        assert all(row["VEdgeN"] == (6 if period == "full" else 5) for row in rows)
        output = tmp_path / f"{period}.png"
        plot_comparison(rows, "VEdge_DEA_LS", period, output)
        assert output.stat().st_size > 0
