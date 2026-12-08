"""Synthetic tests for historical coastal-indicator time series.

Distances are positive landward; rates here are derivatives of the stored
distance, NOT the sign-reversed rates used by some shoreline prediction APIs.
The tests use the existing 365.25-day year convention.
"""
import json
from datetime import datetime, timedelta

import numpy as np
import pytest

from CMT.timeseries.timeseries import TimeSeriesSignal


METHODS = ("EPR", "OLS", "OLS5", "OLS10", "TheilSen", "TWR")
START = datetime(2000, 1, 1)


@pytest.fixture
def make_signal():
    """Build a signal via the public insertion interface; no external data."""
    def build(days, values, errors=None, name="VEdge_DEA_LS"):
        signal = TimeSeriesSignal(name)
        if errors is None:
            errors = [None] * len(days)
        for day, value, error in zip(days, values, errors, strict=True):
            signal.AddObservation(
                START + timedelta(days=int(day)), float(value), error, "synthetic"
            )
        return signal
    return build


@pytest.mark.parametrize("rate", [-2.0, 2.0])
@pytest.mark.parametrize("errors", [None, [1.0, 2.0, 0.5, 3.0, 1.0]])
def test_known_linear_rates_on_irregular_dates(make_signal, rate, errors):
    # Exact linear position in elapsed years, with irregular observation gaps.
    days = np.array([0, 365, 920, 1460, 2100])
    values = 100.0 + rate * days / 365.25
    signal = make_signal(days, values, errors)

    signal.Analyse()

    assert set(signal.Results) == set(METHODS)
    for method in METHODS:
        assert signal.Results[method]["Rate"] == pytest.approx(rate, abs=1e-8)
    # Known measurement errors must still imply nonzero rate uncertainty
    # for a perfectly linear signal.
    if errors is not None:
        assert signal.Results["TWR"]["RateSE"] > 0


def test_constant_positions_have_zero_rate(make_signal):
    signal = make_signal([0, 365, 730, 1095], [50.0] * 4, [1.0] * 4)

    # R² is undefined for a constant response. The existing implementation
    # divides by zero when calculating it; that statistic is not tested here.
    with np.errstate(divide="ignore", invalid="ignore"):
        signal.Analyse()

    for method in METHODS:
        assert signal.Results[method]["Rate"] == pytest.approx(0.0, abs=1e-8)


@pytest.mark.parametrize("count", [0, 1])
def test_insufficient_observations(make_signal, count):
    signal = make_signal([0] * count, [10.0] * count)
    signal.Analyse()
    assert signal.Results == {}


def test_two_observations_only_produce_end_point_rate(make_signal):
    signal = make_signal([0, 730], [10.0, 14.0])
    signal.Analyse()

    assert set(signal.Results) == {"EPR"}
    assert signal.Results["EPR"]["Rate"] == pytest.approx(4.0 / (730 / 365.25))
    assert signal.Results["EPR"]["RateUncertainty"] is None


def test_end_point_rate_uncertainty(make_signal):
    # Independent endpoint errors of 3 m and 4 m give a 5 m displacement error.
    signal = make_signal([0, 365, 730], [10.0, 12.0, 14.0], [3.0, 7.0, 4.0])
    signal.CalcEndPointRate()

    assert signal.Results["EPR"]["RateUncertainty"] == pytest.approx(
        5.0 / (730 / 365.25)
    )


def test_recent_ols_windows(make_signal):
    # An initial 1 m per 365 days, then 2 m per 365 days.
    days = np.array([0, 1, 4, 8, 11, 12]) * 365
    signal = make_signal(days, [0, 1, 4, 8, 14, 16])
    signal.Analyse()

    assert signal.Results["OLS"]["N"] == 6
    assert signal.Results["OLS5"]["N"] == 3
    assert signal.Results["OLS10"]["N"] == 4
    assert signal.Results["OLS5"]["StartDate"] == (START + timedelta(days=2920)).toordinal()
    assert signal.Results["OLS10"]["StartDate"] == (START + timedelta(days=1460)).toordinal()
    assert signal.Results["OLS5"]["Rate"] == pytest.approx(2 * 365.25 / 365)
    # Independent OLS slope for x=[4,8,11,12], y=[4,8,14,16]:
    x = np.array([4, 8, 11, 12], dtype=float)
    y = np.array([4, 8, 14, 16], dtype=float)
    expected = np.sum((x - x.mean()) * (y - y.mean())) / np.sum((x - x.mean()) ** 2)
    assert signal.Results["OLS10"]["Rate"] == pytest.approx(expected * 365.25 / 365)


def test_recent_windows_with_insufficient_coverage(make_signal):
    signal = make_signal([0, 365, 20 * 365], [0, 1, 20])
    signal.Analyse()
    assert "OLS" in signal.Results
    assert "OLS5" not in signal.Results
    assert "OLS10" not in signal.Results


def test_observation_insertion_and_duplicate_date(make_signal):
    signal = make_signal([730, 0, 365], [12, 10, 11], [3, 1, 2])
    replacement = START + timedelta(days=365)
    signal.AddObservation(replacement, 11.5, 0.5, "replacement")

    assert signal.Dates == [START, replacement, START + timedelta(days=730)]
    assert signal.Values == [10.0, 11.5, 12.0]
    assert signal.Errors == [1, 0.5, 3]
    assert signal.Sources == ["synthetic", "replacement", "synthetic"]


def test_json_record_round_trip():
    # Constructor input may omit optional metadata and arrive out of order.
    signal = TimeSeriesSignal(
        "VEdge_DEA_LS",
        Dates=[START + timedelta(days=730), START, START + timedelta(days=365)],
        Values=[14, 10, 12],
    )
    signal.Analyse()
    record = json.loads(json.dumps(signal.get_GeoJSONRecord(), allow_nan=False))

    assert record["Name"] == "VEdge_DEA_LS"
    assert len(record["Observations"]) == 3
    assert record["Observations"][0] == {
        "Date": START.isoformat(),
        "Distance": 10.0,
        "Error": None,
        "Source": None,
    }
    assert [obs["Distance"] for obs in record["Observations"]] == [10, 12, 14]
    assert all(obs["Error"] is None and obs["Source"] is None
               for obs in record["Observations"])
    assert set(record["Results"]) == set(METHODS)
    assert record["Results"]["EPR"]["Rate"] == pytest.approx(4 / (730 / 365.25))
    assert len(record["Results"]["TWR"]["Fitted"]) == 3


@pytest.mark.parametrize("day", [365, 1095])
def test_reanalysis_after_adding_observation(make_signal, day):
    signal = make_signal([0, 365, 730], [0, 1, 2])
    signal.Analyse()
    signal.AddObservation(START + timedelta(days=day), 9.0, None, "synthetic")
    assert signal.Results == {}
    signal.Analyse()

    if day == 365:
        fresh = make_signal([0, 365, 730], [0, 9, 2])
    else:
        fresh = make_signal([0, 365, 730, 1095], [0, 1, 2, 9])
    fresh.Analyse()
    for method in METHODS:
        assert signal.Results[method]["Rate"] == pytest.approx(fresh.Results[method]["Rate"])

@pytest.mark.parametrize("metadata", [{"Errors": [1]}, {"Sources": ["survey"]}, {"Values": [10]}])
def test_constructor_rejects_misaligned_observations(metadata):
    inputs = {"Dates": [START, START + timedelta(days=365)], "Values": [10, 12]}
    inputs.update(metadata)
    with pytest.raises(ValueError, match="same length"):
        TimeSeriesSignal("VEdge", **inputs)


def test_twr_weighted_fit_and_uncertainty(make_signal):
    """Compare a noisy, heteroskedastic signal with direct matrix WLS."""
    days = np.array([0, 365, 920, 1460, 2100, 4000])
    values = np.array([0, 3, 4, 15, 12, 28], dtype=float)
    errors = np.array([5, 3, 1, 2, 1, 2], dtype=float)
    signal = make_signal(days, values, errors)
    signal.CalcTimeWeightedRegression(10)
    result = signal.Results["TWR"]

    from scipy.stats import t

    x = (days - days.max()) / 365.25
    design = np.column_stack((np.ones(len(days)), x))
    recency = np.exp(x / 10)
    w = np.diag(recency / errors**2)
    a = np.linalg.solve(design.T @ w @ design, design.T @ w)
    beta = a @ values
    h = design @ a
    residuals = values - design @ beta
    hc3 = a @ np.diag((residuals / (1 - np.diag(h)))**2) @ a.T
    measurement = a @ np.diag(errors**2) @ a.T
    rate_se = np.sqrt(max(hc3[1, 1], measurement[1, 1]))
    residual_maker = np.eye(len(days)) - h
    df = np.trace(residual_maker.T @ np.diag(recency) @ residual_maker)
    residual_se = np.sqrt(np.sum(recency * residuals**2) / df)

    assert result["Rate"] == pytest.approx(beta[1])
    assert result["RateSE"] == pytest.approx(rate_se)
    assert result["ResidualSE"] == pytest.approx(residual_se)
    assert result["RateUncertainty"] == pytest.approx(t.ppf(0.975, len(days)-2) * rate_se)
    assert result["Fitted"] == pytest.approx(design @ beta)
    assert result["N"] == len(days)


def test_twr_missing_uncertainties(make_signal):
    signal = make_signal([0, 365, 730], [0, 2, 5], [1, None, 2])
    with pytest.warns(RuntimeWarning, match="TWR requires all positional errors"):
        signal.CalcTimeWeightedRegression(10)
    assert "TWR" not in signal.Results
