from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import xarray as xr
from scipy.stats import weibull_min

from src.era5 import (ERA5Data, uv_to_speed_direction,
                      calculate_shear_exponent, power_law,
                      fit_weibull, plot_weibull, plot_wind_rose)

INPUTS = Path(__file__).resolve().parents[1] / "inputs"


@pytest.fixture(scope="module")
def era5():
    """Load ERA5 data once for all tests in this file."""
    return ERA5Data(str(INPUTS))


def test_uv_to_speed_direction_cardinal_points():
    """Wind from N, E, S and W gives 0, 90, 180 and 270 degrees."""
    u = xr.DataArray([0.0, -5.0, 0.0, 5.0])
    v = xr.DataArray([-5.0, 0.0, 5.0, 0.0])
    speed, direction = uv_to_speed_direction(u, v)
    assert np.allclose(speed, 5.0)
    assert np.allclose(direction, [0.0, 90.0, 180.0, 270.0])


def test_power_law_same_height_and_zero_alpha():
    assert power_law(8.0, 100, 100, 0.1) == pytest.approx(8.0)
    assert power_law(8.0, 100, 150, 0.0) == pytest.approx(8.0)


def test_calculate_shear_exponent_known_alpha():
    """A synthetic profile built with alpha = 0.1 returns 0.1."""
    time = pd.date_range("2001-01-01", "2001-12-31 23:00", freq="h")
    speed10 = xr.DataArray(np.full(time.size, 6.0), coords={"time": time})
    speed100 = speed10 * (100 / 10) ** 0.1
    alpha = calculate_shear_exponent(speed10, speed100)
    assert float(alpha) == pytest.approx(0.1)


def test_fit_weibull_recovers_parameters():
    sample = weibull_min.rvs(2.0, loc=0, scale=10.0, size=50000,
                             random_state=1)
    k, A = fit_weibull(xr.DataArray(sample))
    assert k == pytest.approx(2.0, rel=0.02)
    assert A == pytest.approx(10.0, rel=0.02)


def test_plot_weibull_saves_file(tmp_path):
    speed = xr.DataArray(np.array([4.0, 6.0, 8.0, 10.0, 12.0]))
    filename = tmp_path / "weibull.png"
    plot_weibull(speed, 2.0, 9.0, filename=filename)
    assert filename.exists()


def test_plot_wind_rose_frequencies(tmp_path):
    """Directions near north fall in sector 0 and frequencies sum to 1."""
    direction = xr.DataArray(np.array([350.0, 0.0, 10.0, 14.0]))
    freq = plot_wind_rose(direction, filename=tmp_path / "rose.png")
    assert freq.sum() == pytest.approx(1.0)
    assert freq[0] == pytest.approx(1.0)


def test_interpolate_selects_years(era5):
    site = era5.interpolate(55.6, 7.9, start_year=2000, end_year=2002)
    assert site.time.size == 26304


def test_interpolate_rejects_invalid_years(era5):
    with pytest.raises(ValueError):
        era5.interpolate(55.6, 7.9, start_year=2005, end_year=2000)


def test_interpolate_rejects_location_outside_box(era5):
    with pytest.raises(ValueError):
        era5.interpolate(56.0, 7.9)


def test_get_wind_heights(era5):
    """150 m is faster than 100 m, with the same direction."""
    speed100, direction100 = era5.get_wind(55.6, 7.9, 100)
    speed150, direction150 = era5.get_wind(55.6, 7.9, 150)
    assert float(speed150.mean()) > float(speed100.mean())
    assert np.allclose(direction150, direction100)