import glob
import xarray as xr
import numpy as np
from scipy.stats import weibull_min
import matplotlib.pyplot as plt

class ERA5Data:
    """ Load and process ERA5 reanalysis data."""

    def __init__(self, data_dir):
        self.data_dir = data_dir

        # extract and sort filenames
        files = sorted(glob.glob(f"{data_dir}/*.nc"))
        # open and save datasets
        datasets = [xr.open_dataset(file) for file in files]
        # concatenate data in datasets using time dimension
        self.data = xr.concat(datasets, dim="time")

    def interpolate(self, latitude, longitude, start_year=1997, end_year=2008):
        """Interpolate ERA5 data at a given location for a period of years."""

        # invalid inputs management
        if start_year > end_year:
            raise ValueError("start_year must be less than or equal to end_year")

        lat_min = float(self.data.latitude.min())
        lat_max = float(self.data.latitude.max())
        lon_min = float(self.data.longitude.min())
        lon_max = float(self.data.longitude.max())

        if not (lat_min <= latitude <= lat_max and lon_min <= longitude <= lon_max):
            raise ValueError("Location is outside the ERA5 data box")
        
        # select period before interpolating
        data_period = self.data.sel(time=slice(str(start_year), str(end_year)))

        point = data_period.interp(latitude=latitude, longitude=longitude)

        return point

    def get_wind(self, latitude, longitude, height, start_year=1997,
                 end_year=2008):
        """Wind speed and direction at a location and height for a period.

        Speed above or below 100 m uses the power law. Direction uses the
        100 m data for heights >= 50 m, according to project instructions"""

        site = self.interpolate(latitude, longitude, start_year, end_year)
        speed10, direction10 = uv_to_speed_direction(site.u10, site.v10)
        speed100, direction100 = uv_to_speed_direction(site.u100, site.v100)

        # ERA5 data are used directly at 10 m
        if height == 10:
            return speed10, direction10

        alpha = calculate_shear_exponent(speed10, speed100)
        speed = power_law(speed100, 100, height, alpha)

        if height >=50:
            direction = direction100
        else:
            direction = direction10

        return speed, direction

def uv_to_speed_direction(u,v):
    """ Convert wind components u and v to wind speed and wind meteorological
    direction."""

    speed = np.sqrt(u**2 + v**2)
    direction = (270 - np.degrees(np.arctan2(v, u))) % 360

    # Fix new variables names and units
    speed.name = "wind_speed"
    speed.attrs["units"] = "m s**-1"

    direction.name = "wind_direction"
    direction.attrs["units"] = "degrees"

    return speed, direction

def calculate_shear_exponent(speed10, speed100, min_speed=3,
                             height_low=10, height_high=100):
    """Calculate a representative long-term wind shear exponent based on
    power law."""

    # Exclude low wind speeds from hourly shear calculation
    valid = speed10 >= min_speed

    alpha_hourly = (np.log(speed100 / speed10) /
                    np.log(height_high / height_low)).where(valid)

    alpha_monthly = (alpha_hourly.groupby("time.month").median(skipna=True))

    alpha_long_term = alpha_monthly.mean()

    return alpha_long_term

def power_law(speed_ref, height_ref, height, alpha):
    """Extrapolate wind speed to a target height using the power law."""

    speed_height = speed_ref * (height / height_ref)**alpha

    return speed_height

def fit_weibull(wind_speed):
    """Fit a two-parameter Weibull distribution to wind speed data."""

    shape, location, scale = weibull_min.fit(wind_speed.values, floc=0)

    return shape, scale

def plot_weibull(wind_speed, shape, scale, filename=None):
    """Plot wind speed histogram and fitted Weibull distribution.

    If filename is given, the figure is saved instead of shown."""

    x = np.linspace(0, wind_speed.max().values, 200)
    pdf = weibull_min.pdf(x, shape, loc=0, scale=scale)

    plt.hist(wind_speed.values, bins=30, density=True, alpha=0.5, label="ERA5")
    plt.plot(x, pdf, label="Weibull fit")
    plt.xlabel("Wind speed [m/s]")
    plt.ylabel("Probability density")
    plt.legend()

    if filename is None:
        plt.show()
    else:
        plt.savefig(filename)
        plt.close()

def plot_wind_rose(direction, n_sectors=12, filename=None):
    """Plot wind rose with frequency per direction sector.

    If filename is given, the figure is saved instead of shown."""

    width = 360 / n_sectors

    # sectors centred on 0, 30, 60... degrees
    sector = ((direction + width /2) % 360 // width).astype(int)
    counts = np.bincount(sector.values, minlength=n_sectors)
    freq = counts / counts.sum()

    centers = np.radians(np.arange(n_sectors) * width)

    ax = plt.subplot(projection="polar")
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    ax.bar(centers, freq * 100, width=np.radians(width), edgecolor="black")
    ax.set_title("Wind rose [%]")

    if filename is None:
        plt.show()
    else:
        plt.savefig(filename)
        plt.close()

    return freq
