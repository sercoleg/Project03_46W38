import numpy as np
import pandas as pd
from scipy.stats import weibull_min
from scipy.integrate import trapezoid

class Turbine:
    """Wind turbine defined by its power curve and hub height."""

    def __init__(self, name, power_curve_file, hub_heigth):
        self.name = name
        self.hub_height = hub_heigth

        curve = pd.read_csv(power_curve_file)
        self.curve_speed = curve["Wind Speed [m/s]"].values
        self.curve_power = curve["Power [kW]"].values
        self.rated_power = self.curve_power.max()

    def power_output(self, wind_speed):
        """Power [kW] for given wind speeds. Zero outside cut-in and cut-out."""

        power = np.interp(wind_speed, self.curve_speed, self.curve_power,
                          left=0, right=0)

        return power

    def annual_energy_production(self, shape, scale):
        """AEP [MWh] from a Weibull distribution at hub height.

        Integrates power curve times Weibull PDF between cut-in and cut-out,
        with 8760 hours per year and availability equal to 1."""

        u = np.linspace(self.curve_speed.min(), self.curve_speed.max(), 1000)
        pdf = weibull_min.pdf(u, shape, loc=0, scale=scale)

        mean_power_kw = trapezoid(self.power_output(u) * pdf, u)
        aep_mwh = 8760 * mean_power_kw / 1000

        return aep_mwh
