# Wind Resource Assessment Based on ERA5 Reanalysis Data

Project 3 - 46W38 Scientific Programming for Wind Energy

Student ID : s243524

Student Name : Sergio Correa

## Project description

In this project, a Python module is developed to perform a wind resource assessment (WRA) at a site using ERA5 reanalysis data.

The module uses hourly wind data from 1997 to 2008 at 10 m and 100 m height, available at four grid points around the Horns Rev 1 offshore wind farm.

From these data, the module estimates wind speed and direction at a given location and height, fits a Weibull distribution, plots the wind rose and calculates the annual energy production (AEP) of the NREL 5 MW and NREL 15 MW reference turbines.

The example site used in `examples/main.py` is Horns Rev 1 (55.5297 °N, 7.9061 °E).

## Model

ERA5 provides the eastward (u) and northward (v) wind components. Wind speed and meteorological wind direction are calculated as:

$$WS = \sqrt{u^2 + v^2}$$

$$WD = (270^\circ - \mathrm{atan2}(v, u)) \bmod 360^\circ$$

WD is the direction the wind comes from, measured clockwise from north.

Wind speed at a height $z$ is calculated with the power law:

$$U(z) = U_{100}\left(\frac{z}{100}\right)^\alpha$$

The wind speed distribution at hub height is described by a two-parameter Weibull distribution with shape $k$ and scale $A$.

The AEP is calculated as:

$$AEP = 8760 \int_{u_{in}}^{u_{out}} P(u)\, f(u)\, du$$

where $P(u)$ is the turbine power curve, $f(u)$ is the Weibull probability density function, and $u_{in}$ and $u_{out}$ are the cut-in and cut-out wind speeds. Availability is assumed equal to 1.

## Inputs

The module uses the input data provided by DTU in the `inputs` folder:

- four NetCDF4 files with ERA5 hourly data from 1997 to 2008: `1997-1999.nc`, `2000-2002.nc`, `2003-2005.nc` and `2006-2008.nc`;
- `NREL_Reference_5MW_126.csv`: power curve of the NREL 5 MW turbine (hub height 90 m);
- `NREL_Reference_15MW_240.csv`: power curve of the NREL 15 MW turbine (hub height 150 m).

The four ERA5 grid points are the corners of a box defined by latitudes 55.50 and 55.75 °N and longitudes 7.75 and 8.00 °E.

## Methodology

The workflow is:

1. Load and concatenate all ERA5 NetCDF4 files in time.
2. Select the period between `start_year` and `end_year` (default 1997-2008).
3. Interpolate u and v bilinearly at the selected location, for each hour.
4. Calculate hourly wind speed and direction at 10 m and 100 m.
5. Calculate a representative shear exponent α:
   - calculate hourly α from the 10 m and 100 m wind speeds;
   - exclude hours with wind speed at 10 m below 3 m/s;
   - calculate the median of the hourly α for each calendar month;
   - calculate the mean of the twelve monthly medians.
6. Extrapolate the hourly 100 m wind speed to hub height with the power law, using the single representative α.
7. Fit a Weibull distribution and plot it against the wind speed histogram.
8. Plot the wind rose.
9. Calculate the AEP for a given year for each turbine.

u and v are interpolated before converting to speed and direction. Interpolating wind direction directly would give wrong results close to north, for example the mean of 350° and 10° is not 180°.

Following the project description, the wind direction around and above 100 m is assumed equal to the direction at 100 m. In this module, the 100 m direction is used for heights from 50 m.

All steps up to the Weibull fit work on the hourly time series. The Weibull distribution is fitted to the hourly wind speed at hub height for the selected period.

## Architecture

```mermaid
flowchart TD
    A[inputs/*.nc<br>ERA5 u10, v10, u100, v100] --> B[ERA5Data<br>src/era5.py]
    B -->|interpolate| C[u, v at the site<br>for selected years]
    C -->|uv_to_speed_direction| D[Speed and direction<br>at 10 m and 100 m]
    D -->|calculate_shear_exponent<br>power_law| E[Speed at hub height]
    E -->|fit_weibull| F[Weibull k, A]
    F --> G[plot_weibull]
    D --> H[plot_wind_rose]
    I[inputs/*.csv<br>power curves] --> J[Turbine<br>src/turbine.py]
    F --> K[annual_energy_production]
    J --> K
    K --> L[AEP and capacity factor]
```

## Classes

### `ERA5Data` (`src/era5.py`)

Loads all ERA5 NetCDF4 files in a folder and stores them as one dataset.

- `interpolate(latitude, longitude, start_year, end_year)`: selects the period and interpolates the data at the location. It raises a `ValueError` if the location is outside the data box or if `start_year` is larger than `end_year`.
- `get_wind(latitude, longitude, height, start_year, end_year)`: returns wind speed and direction at the given height.

The same file contains the functions `uv_to_speed_direction`, `calculate_shear_exponent`, `power_law`, `fit_weibull`, `plot_weibull` and `plot_wind_rose`. They are defined as functions and not as methods because they do not need the ERA5 dataset and can be used with any wind data.

### `Turbine` (`src/turbine.py`)

Represents a wind turbine by its name, hub height and power curve.

- `power_output(wind_speed)`: power in kW by linear interpolation of the power curve. Power is zero below cut-in and above cut-out.
- `annual_energy_production(shape, scale)`: AEP in MWh from the Weibull parameters at hub height.

The two reference turbines are two objects of the same class, with different power curves and hub heights.

## Repository structure

```
Project03_46W38/
├── README.md
├── LICENSE
├── conftest.py
├── inputs/
├── outputs/
├── src/
│   ├── era5.py
│   └── turbine.py
├── tests/
│   ├── test_era5.py
│   └── test_turbine.py
└── examples/
    └── main.py
```

`examples/main.py` runs the complete workflow for one site. The site coordinates, the analysis period and the AEP year are defined as constants at the top of the script.

The `outputs` folder is created by `main.py` and is not included in the repository.

## Running the project

External Python packages used by the project are:

- NumPy
- xarray and netCDF4
- SciPy
- pandas
- Matplotlib
- pytest and pytest-cov (for the tests)

From the repository root, run:

```
python examples/main.py
```

The script prints the results in the console and saves the figures in the `outputs` folder.

To run the tests:

```
pytest --cov=src tests/
```

## Outputs

- Weibull fit vs. histogram at each hub height: `weibull_90m.png` and `weibull_150m.png`.
- Wind rose at each hub height: `wind_rose_90m.png` and `wind_rose_150m.png`.
- Console summary with mean wind speeds, shear exponent, Weibull parameters, AEP and capacity factor.

## Results

Results at Horns Rev 1 for 1997-2008:

- mean wind speed: 7.73 m/s at 10 m and 9.57 m/s at 100 m;
- shear exponent: α = 0.0878.

| | NREL 5 MW | NREL 15 MW |
|---|---|---|
| Hub height | 90 m | 150 m |
| Mean wind speed | 9.49 m/s | 9.92 m/s |
| Weibull k / A | 2.271 / 10.70 m/s | 2.271 / 11.20 m/s |
| Gross AEP 2005 | 24,760 MWh | 81,170 MWh |
| Capacity factor 2005 | 56.5 % | 61.8 % |

## Discussion

The Weibull distribution fits the histogram well at both hub heights.

The Weibull shape parameter k is the same at 90 m and 150 m. This is expected because a single shear exponent multiplies the complete wind speed series by the same factor, so only the scale parameter A changes.

The wind rose is dominated by westerly directions, from south-west to north-west, as expected in the North Sea. A qualitative comparison with the Global Wind Atlas at 100 m showed the same dominant sectors.

The capacity factors are high because the AEP is gross, without wake, electrical or availability losses. The NREL 15 MW turbine has a higher capacity factor than the NREL 5 MW turbine because of its higher hub height and lower specific power.

## Tests

The `tests` folder contains 16 tests. They check the functions with synthetic data with known results, the input validation, both turbines and the integration with the ERA5 data. The test coverage of the `src` folder is 96 %.

## Note on the shear exponent

The project description does not define how to calculate the shear exponent. The method described in the Methodology section is my own choice.

I compared it with two simpler methods: the ratio of the mean wind speeds at 10 m and 100 m, and the mean of all hourly α without filtering. The differences in α are small, and the effect on the wind speed extrapolated to 150 m is around 0.2 %.