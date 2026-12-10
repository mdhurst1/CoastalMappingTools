"""Focused checks for the Montrose driver, without GIS dependencies."""
from unittest.mock import Mock

from drivers import Test_Driver as driver


def test_historical_mode_does_not_run_predictions(monkeypatch, tmp_path):
    coast = Mock()
    build = Mock(return_value=coast)
    full = Mock()
    monkeypatch.setattr(driver, "build_historical_coast", build)
    monkeypatch.setattr(driver, "run_full", full)
    run_historical = driver.run_historical
    monkeypatch.setattr(driver, "run_historical", lambda: run_historical(driver.DATA, tmp_path))
    driver.main(["--historical-only"])
    build.assert_called_once_with(driver.DATA, tmp_path)
    coast.WriteTransects.assert_called_once_with(str(tmp_path / "Montrose_Transects.geojson"))
    assert [call[0] for call in coast.method_calls] == ["WriteTransects"]
    full.assert_not_called()


def test_erosion_products_use_forward_intervals(tmp_path):
    coast = Mock()
    driver.write_erosion_products(coast, tmp_path)
    calls = coast.WriteErodedArea.call_args_list
    intervals = [call for call in calls if "StartYear" in call.kwargs]
    assert len(calls) == 6
    assert len(intervals) == 2
    for call in intervals:
        assert call.kwargs == {"StartYear": 2050, "Year": 2100}
        assert "2050_2100" in call.args[0]
    assert {call.kwargs["Year"] for call in calls if "StartYear" not in call.kwargs} == {2050, 2100}
    assert coast.WriteErosionBuffer.call_count == 8


def test_default_mode_retains_full_workflow(monkeypatch):
    full = Mock()
    historical = Mock()
    monkeypatch.setattr(driver, "run_full", full)
    monkeypatch.setattr(driver, "run_historical", historical)
    driver.main([])
    full.assert_called_once_with()
    historical.assert_not_called()
