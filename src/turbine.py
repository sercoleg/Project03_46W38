import numpy as np
import pandas as pd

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
