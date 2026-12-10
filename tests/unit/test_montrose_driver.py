"""Focused checks for the Montrose driver, without GIS dependencies."""
import sys
from types import ModuleType
from unittest.mock import Mock

import pytest

from drivers import Test_Driver


@pytest.fixture
def coast(monkeypatch):
    # The driver imports Coast inside main(), so this test can run in
    # the lightweight unit-test environment without the GIS dependencies.
    module = ModuleType("CMT.Coast")
    module.Coast = Mock()
    monkeypatch.setitem(sys.modules, "CMT.Coast", module)
    return module.Coast.return_value


def test_full_driver_uses_forward_intervals_and_selected_indicators(monkeypatch, tmp_path, coast):
    monkeypatch.setattr(Test_Driver, "DataPath", tmp_path / "data")
    monkeypatch.setattr(Test_Driver, "ResultsPath", tmp_path / "results")
    Test_Driver.main()

    coast.AnalyseTimeseries.assert_called_once_with()
    for method in (coast.PredictFutureShorelines, coast.PredictFutureShorelinesUncertainty):
        assert [call.kwargs["Timeseries"] for call in method.call_args_list] == ["MHWS", "VEdge", "MSL"]

    calls = coast.WriteErodedArea.call_args_list
    intervals = [call for call in calls if "StartYear" in call.kwargs]
    assert len(calls) == 6
    assert len(intervals) == 2
    for call in intervals:
        assert call.kwargs == {"StartYear": 2050, "Year": 2100}
        assert "2050_2100" in call.args[0]
    assert {call.kwargs["Year"] for call in calls if "StartYear" not in call.kwargs} == {2050, 2100}
    assert coast.WriteErosionBuffer.call_count == 8
