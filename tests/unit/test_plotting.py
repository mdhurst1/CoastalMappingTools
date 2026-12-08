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
