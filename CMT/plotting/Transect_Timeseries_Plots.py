"""Plot coastal indicator observations and existing regression results."""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

LineColours = {
    "VEdge": "#2e8b57",
    "MHWS": "#4169b4",
    "MSL": "#168a9b",
    "VEdge_DEA_LS": "#d18b23",
    "VEdge_DEA_Sent": "#8b5cad",
}

MarkerStyles = {
    "VEdge": "s",
    "MHWS": "o",
    "MSL": "^",
    "VEdge_DEA_LS": "D",
    "VEdge_DEA_Sent": "v",
}

LineStyles = {
    "EPR": ":",
    "OLS": "-",
    "OLS5": (0, (5, 2)),
    "OLS10": (0, (3, 2, 1, 2)),
    "TheilSen": "--",
    "TWR": "-.",
}

AllRegressionMethods = ("EPR", "OLS", "OLS5", "OLS10", "TheilSen", "TWR")


def PlotTimeSeriesSignals(Signals, ax=None, ShowErrors=True, RegressionMethods=("TWR",), Title=None):
    """Plot observations and previously calculated fits; never refit or extrapolate.

    Recent-window OLS fits use their stored ordinal date bounds. Error bars
    are shown only where finite, nonnegative positional errors are available.
    """
    if isinstance(RegressionMethods, str):
        RegressionMethods = AllRegressionMethods if RegressionMethods.lower() == "all" else (RegressionMethods,)
    else:
        RegressionMethods = tuple(RegressionMethods)
    unknown = set(RegressionMethods) - set(AllRegressionMethods)
    if unknown:
        raise ValueError(f"Unknown regression methods: {sorted(unknown)}")

    if ax is None:
        fig, ax = plt.subplots(figsize=(8, 4.5))
    else:
        fig = ax.figure

    locator = mdates.AutoDateLocator()
    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
    ax.set_xlabel("Date")
    ax.set_ylabel("Distance inland (m)")
    ax.grid(True, alpha=0.3)
    if Title is not None:
        ax.set_title(Title)

    for Signal in Signals:
        if not Signal.Dates:
            continue
        PlotDates = mdates.date2num(Signal.Dates)
        Distances = Signal.ValuesArray()
        valid = np.isfinite(PlotDates) & np.isfinite(Distances)
        if not valid.any():
            continue
        Colour = LineColours.get(Signal.Name)
        Marker = MarkerStyles.get(Signal.Name, "o")
        points, = ax.plot(PlotDates[valid], Distances[valid], Marker,
                          linestyle="None", color=Colour,
                          label=f"{Signal.Name} observations")
        Colour = points.get_color()
        Errors = Signal.ErrorsArray()
        if ShowErrors and Errors is not None:
            mask = valid & np.isfinite(Errors) & (Errors >= 0)
            if mask.any():
                ax.errorbar(PlotDates[mask], Distances[mask], yerr=Errors[mask],
                            fmt="none", color=Colour, capsize=3, elinewidth=1)

        for Method in RegressionMethods:
            Result = Signal.Results.get(Method)
            if not Result or Result.get("Rate") is None:
                continue
            if Method == "EPR":
                dates = mdates.date2num([Result["StartDate"], Result["EndDate"]])
                fitted = [Result["StartValue"], Result["EndValue"]]
            else:
                dates = PlotDates
                fitted = np.asarray(Result["Fitted"], dtype=float)
                if Method in ("OLS5", "OLS10"):
                    ordinal = np.array([d.toordinal() for d in Signal.Dates])
                    mask = (ordinal >= Result["StartDate"]) & (ordinal <= Result["EndDate"])
                    dates = PlotDates[mask]
                if len(dates) != len(fitted):
                    raise ValueError(f"{Signal.Name} {Method}: fit and dates differ in length; reanalyse signal")
            ax.plot(dates, fitted, linestyle=LineStyles[Method], linewidth=1.8,
                    color=Colour, label=f"{Signal.Name} {Method}: {Result['Rate']:.2f} m/yr")

    if ax.get_legend_handles_labels()[0]:
        ax.legend(frameon=False)
    fig.tight_layout()
    return fig, ax
