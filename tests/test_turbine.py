from pathlib import Path

import pytest

from src.turbine import Turbine

INPUTS = Path(__file__).resolve().parents[1] / "inputs"


@pytest.fixture
def nrel15():
    return Turbine("NREL 15 MW", INPUTS / "NREL_Reference_15MW_240.csv", 150)


def test_turbine_attributes(nrel15):
    assert nrel15.hub_height == 150
    assert nrel15.rated_power == pytest.approx(15000)


def test_power_output_outside_operating_range(nrel15):
    """Zero below cut-in and above cut-out."""
    power = nrel15.power_output([2.0, 26.0])
    assert power[0] == 0
    assert power[1] == 0


def test_power_output_interpolation(nrel15):
    """3.5 m/s lies halfway between 0 kW (3 m/s) and 720 kW (4 m/s)."""
    assert nrel15.power_output(3.5) == pytest.approx(360.0)


def test_aep_within_physical_limits(nrel15):
    aep = nrel15.annual_energy_production(2.0, 10.0)
    assert 0 < aep < 8760 * nrel15.rated_power / 1000

@pytest.mark.parametrize("csv_file, hub_height, rated_power", [
    ("NREL_Reference_5MW_126.csv", 90, 5000),
    ("NREL_Reference_15MW_240.csv", 150, 15000),
])
def test_both_turbines(csv_file, hub_height, rated_power):
    """Both power curves load and stop outside the operating range."""
    turbine = Turbine("test", INPUTS / csv_file, hub_height)

    assert turbine.rated_power == pytest.approx(rated_power, rel=0.001)
    assert turbine.power_output(2.0) == 0
    assert turbine.power_output(26.0) == 0