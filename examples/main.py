import sys
from pathlib import Path

# project root = folder above examples/
ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))

from src.era5 import (ERA5Data, uv_to_speed_direction,
                      calculate_shear_exponent, fit_weibull,
                      plot_weibull, plot_wind_rose)
from src.turbine import Turbine

INPUTS = ROOT / "inputs"
OUTPUTS = ROOT / "outputs"
OUTPUTS.mkdir(exist_ok=True)

# Site and analysis settings
LATITUDE = 55.5297  # Horns Rev 1 (55°31'47''N)
LONGITUDE = 7.9061  # Horns Rev 1 (7°54'22"E)
START_YEAR = 1997
END_YEAR = 2008
AEP_YEAR = 2005

# 1. Load ERA5 data
era5 = ERA5Data(str(INPUTS))
print(f"ERA5 data loaded: {era5.data.time.size} hours")

# 2. Interpolate at the site for the selected period
point = era5.interpolate(LATITUDE, LONGITUDE, START_YEAR, END_YEAR)
print(f"Site: {LATITUDE} N, {LONGITUDE} E, period {START_YEAR}-{END_YEAR}")

# 3. Wind speed and direction at 10 m and 100 m
speed10, direction10 = uv_to_speed_direction(point.u10, point.v10)
speed100, direction100 = uv_to_speed_direction(point.u100, point.v100)
print(f"Mean wind speed: {speed10.mean().values:.2f} m/s at 10 m, "
      f"{speed100.mean().values:.2f} m/s at 100 m")

# 4. Shear exponent for the power law
alpha = calculate_shear_exponent(speed10, speed100)
print(f"Shear exponent alpha: {alpha.values:.4f}")

# 5. Turbines
turbines = [
    Turbine("NREL 5 MW", INPUTS / "NREL_Reference_5MW_126.csv", 90),
    Turbine("NREL 15 MW", INPUTS / "NREL_Reference_15MW_240.csv", 150)
]

# 6. Weibull distribution and wind rose at each hub height
for turbine in turbines:
    speed_hub, direction_hub = era5.get_wind(LATITUDE, LONGITUDE,
                                             turbine.hub_height,
                                             START_YEAR, END_YEAR
                                             )
    k, A = fit_weibull(speed_hub)
    print(f"{turbine.name} at {turbine.hub_height} m: "
          f"mean {speed_hub.mean().values:.2f} m/s, k = {k:.3f}, A = {A:.2f} m/s")
    plot_weibull(speed_hub, k, A,
                 filename=OUTPUTS / f"weibull_{turbine.hub_height}m.png")
    plot_wind_rose(direction_hub,
                   filename=OUTPUTS / f"wind_rose_{turbine.hub_height}m.png")

# 7. AEP for a given year
print(f"\nAEP for {AEP_YEAR} (gross, availability = 1):")
for turbine in turbines:
    speed_hub, _ = era5.get_wind(
        LATITUDE, LONGITUDE, turbine.hub_height, AEP_YEAR, AEP_YEAR
        )
    k, A = fit_weibull(speed_hub)
    aep = turbine.annual_energy_production(k, A)
    capacity_factor = aep / (8760 * turbine.rated_power / 1000)
    print(f"{turbine.name}: AEP = {aep:,.0f} MWh, "
          f"capacity factor = {capacity_factor:.1%}")

print(f"\nFigures saved in {OUTPUTS}")
