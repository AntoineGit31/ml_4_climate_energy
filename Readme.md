# Weather station: predicting Paris weather

Our goal is to predict the weather in Paris knowing the values available for Berlin, Brest, London and Marseille. We consider a situation where the weather station in Paris breaks down while the other four cities are still available.

For each of our ten weather features, we want to build a personalised model that predicts the Paris value at the same hour. Our starting baseline uses only the corresponding feature from the four other cities. We have also compared adding selected groups of other features and using all ten features from those cities.

This project is part of **ML for Climate and Energy**. Preprocessing, the feature datasets and an initial input-selection experiment are ready. Final model tuning and evaluation on the reserved test period are the next steps.

## Our dataset

The files contain **ERA5 reanalysis** values extracted at one grid point for each city. ERA5 combines observations and a weather model, so our five locations represent weather stations in the project scenario rather than direct station measurements. The source files identify ECMWF, the Copernicus Climate Change Service and the ESPRI/IPSL data centre. See the [official ERA5 dataset description](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels?tab=overview).

| Property | Prepared dataset |
| :--- | :--- |
| Cities | Berlin, Brest, London, Marseille and Paris |
| Features | 10 surface and atmospheric variables |
| Time resolution | Hourly, using ERA5 UTC timestamps |
| First timestamp | `1980-01-01 07:00:00` |
| Last timestamp | `2019-12-31 23:00:00` |
| Rows per city and per feature | **350,633** |
| Missing values in the prepared arrays | **0** |

### What does each feature represent?

The table uses the variable names and units stored in our NetCDF files. The feature links lead to the ECMWF parameter definitions.

| Feature | Name | What it represents | Original unit |
| :--- | :--- | :--- | :--- |
| [`skt`](https://codes.ecmwf.int/grib/param-db/235) | Skin temperature | Temperature of the uppermost surface layer, linked to the surface energy balance. | K |
| [`u10`](https://codes.ecmwf.int/grib/param-db/165) | 10 m U wind component | Wind along the east-west direction at 10 m above the surface. Positive values point east. | m/s |
| [`v10`](https://codes.ecmwf.int/grib/param-db/166) | 10 m V wind component | Wind along the north-south direction at 10 m above the surface. Positive values point north. | m/s |
| [`t2m`](https://codes.ecmwf.int/grib/param-db/167) | 2 m temperature | Air temperature at 2 m above the surface. | K |
| [`d2m`](https://codes.ecmwf.int/grib/param-db/168) | 2 m dewpoint temperature | Temperature at which the air at 2 m would become saturated when cooled. It gives information about humidity. | K |
| [`tcc`](https://codes.ecmwf.int/grib/param-db/164) | Total cloud cover | Fraction of the grid box covered by cloud: 0 means clear sky and 1 means fully covered. | Fraction, 0 to 1 |
| [`sp`](https://codes.ecmwf.int/grib/param-db/134) | Surface pressure | Air pressure at the Earth's surface. | Pa |
| [`tp`](https://codes.ecmwf.int/grib/param-db/228) | Total precipitation | Accumulated rain and snow, expressed as a depth of liquid water. | m |
| [`ssrd`](https://codes.ecmwf.int/grib/param-db/169) | Surface solar radiation downwards | Accumulated solar energy reaching the surface, including direct and diffuse radiation. | J/m² |
| [`blh`](https://codes.ecmwf.int/grib/param-db/159) | Boundary layer height | Depth of the lowest atmospheric layer directly influenced by the surface and turbulent mixing. | m |

`skt` and `t2m` describe different temperatures: the surface itself and the air above it. Temperatures can be converted to °C by subtracting `273.15`, and precipitation from metres to millimetres by multiplying by `1000`. `ssrd` is stored as energy per area, so it needs the accumulation duration to be converted into a mean power per area. Accumulation conventions are explained in the [ERA5 data documentation](https://confluence.ecmwf.int/spaces/CKB/pages/76414402/ERA5+data+documentation).

## During preprocessing, here's what has been done

```mermaid
flowchart LR
    A["Original archive<br/>5 cities, 10 features each"] --> B["Merge by city<br/>5 NetCDF files"]
    B --> C["Align dates<br/>Remove shared invalid rows"]
    C --> D["Group by feature<br/>10 NPZ files"]
    D --> E["X: four other cities<br/>y: Paris"]
```

### From the original archive to one file per city

The original `weather.tar` archive contains ten NetCDF files per city, one for each feature. These were regrouped into five intermediate NetCDF files, one per city, each containing all ten features. These intermediate files are kept locally; the published `data/` folder contains the prepared NumPy files.

The variables were aligned using their actual timestamps. In the original files, `blh`, `ssrd` and `tp` start and end seven hours after the other variables. Keeping the union of their dates introduced missing values at the beginning and end of each merged dataset. Paris also contained an extra year, so its observations after `2020-01-01 06:00:00` were removed to match the other cities.

### Remove invalid rows from every city

Our condition is simple: **if even one feature in one city is `NaN` at a timestamp, that timestamp must be removed from all five cities**. This keeps each row matched to the same hour everywhere, including the Paris target.

We removed the first seven and last seven rows of the aligned city files: indices `0` to `6` and `350640` to `350646`, using zero-based indexing. This is **14 rows per city**, reducing each dataset from `350,647` to `350,633` rows.

Zero values are kept. For example, zero precipitation or zero solar radiation is a valid observation, not a missing value.

### From five city files to ten feature files

The cleaned city files were reorganised by feature and exported as compressed NumPy archives. For example, `data/skt.npz` contains the skin temperature values from all five cities.

Every feature file uses the same arrangement: **Berlin, Brest, London, Marseille, then Paris**. The first four cities form `X`, and Paris is stored separately as `y`.

| Array or metadata | Shape | Content |
| :--- | :--- | :--- |
| `X` | `(350633, 4)` | Feature values for Berlin, Brest, London and Marseille, in that order |
| `y` | `(350633,)` | The same feature's values for Paris |
| `time` | `(350633,)` | Original hourly timestamps, stored as `datetime64[ns]` |
| `X_cities` | `(4,)` | Names of the four input cities |
| `y_city` | Scalar | `paris` |
| `units` | Scalar | The feature's original unit |

The exported `X` and `y` arrays use `float32` and retain the original values and units. **No normalisation or standardisation is applied during export.** The reusable code is in [notebooks/pre_processing.py](notebooks/pre_processing.py). It can inspect the prepared files or regenerate them from merged city NetCDF inputs, aligning dates and removing shared invalid rows before export. The initial archive merge was performed locally.

## Project files

```text
.
|-- Readme.md
|-- group_selection.md       # Detailed input-selection experiment and results
|-- requirements.txt
|-- .gitignore
|-- data/                     # Ten feature files and their shared dates
|   |-- skt.npz
|   |-- u10.npz
|   |-- v10.npz
|   |-- t2m.npz
|   |-- d2m.npz
|   |-- tcc.npz
|   |-- sp.npz
|   |-- tp.npz
|   |-- ssrd.npz
|   |-- blh.npz
|   `-- dates.npz
|-- notebooks/
|   |-- pre_processing.py     # Inspect or regenerate the prepared files
|   |-- sp.ipynb              # Compare models for the compact pressure group
|   `-- project_weather.ipynb # Original project brief and teaching credits
`-- assets/
    |-- city_correlations.png
    |-- group_selection_heatmap.png
    `-- group_selection_rmse_comparison.png
```

The published `data/` folder contains only the ten feature archives and `dates.npz`. Raw NetCDF files, earlier CSV exports and the original archive are excluded from Git.

## Load a feature and start working

Run the following commands from the project folder, with Python installed:

```bash
python -m pip install -r requirements.txt
python -m jupyterlab
```

On Windows, use `py` instead of `python` if needed. You can also open the notebooks in VS Code with a Python kernel.

The first modelling notebook is [notebooks/sp.ipynb](notebooks/sp.ipynb). It compares ridge regression, XGBoost, an MLP and Extra Trees using the compact pressure group `sp, v10, u10, t2m`, giving 16 inputs. Its loading cell supports running from either the repository root or the `notebooks/` folder. The model comparisons use chronological cross-validation and the 2010 to 2014 validation period, keeping 2015 to 2019 aside for final testing. The notebook includes model searches that can take time to run.

To work directly with one feature, load its prepared file:

```python
import numpy as np

with np.load("data/skt.npz", allow_pickle=False) as data:
    X = data["X"]
    y = data["y"]
    time = data["time"]
    input_cities = data["X_cities"]
    target_city = data["y_city"].item()

print(X.shape)               # (350633, 4)
print(y.shape)               # (350633,)
print(input_cities.tolist()) # ['berlin', 'brest', 'london', 'marseille']
print(target_city)           # paris
```

Changing `skt.npz` to another feature filename gives the same array structure. Keep `time` with the arrays when creating training and evaluation periods.

### Shared dates

`data/dates.npz` contains a single array named `dates`, of shape `(350633,)` and type `datetime64[s]`. Its entries correspond to the rows of every feature file. The first timestamp is `1980-01-01 07:00:00`, because the first seven original rows were removed.

```python
import numpy as np

with np.load("data/dates.npz", allow_pickle=False) as data:
    dates = data["dates"]

print(np.datetime_as_string(dates[1], unit="s").replace("T", " "))
# 1980-01-01 08:00:00
```


To check every prepared file and print each feature's minimum and maximum across the four input cities, run:

```bash
python notebooks/pre_processing.py
```

To regenerate the feature files from your own merged city NetCDF files, pass their folder with `--input-dir`. That folder must contain `berlin.nc`, `brest.nc`, `london.nc`, `marseille.nc` and `paris.nc`. The script keeps shared timestamps, removes rows containing a `NaN` in any city, and writes the feature files and `dates.npz` to `data/`. The NetCDF inputs are local preprocessing inputs and are not included in this repository.

The original `data/weather.tar` archive is kept locally and excluded by `.gitignore`. At approximately 141 MB, it exceeds [GitHub's 100 MiB limit for ordinary Git files](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github). The prepared files are enough to start modelling; sharing the original archive requires a separate download or Git LFS.

## Project guideline

For all ten features, our goal is to find a personalised model that performs well: one model for `skt`, another for `tp`, and so on. We keep one output per model, but the inputs can include several weather features from the four other cities. The four-input models remain our starting baselines. Based on the input-selection experiment described below, the main architecture to develop next uses all 40 source-city inputs for each Paris target.

![Hourly Pearson correlations between the five cities for air temperature and precipitation](assets/city_correlations.png)

*Computed from all 350,633 prepared observations. Hourly temperature is more strongly correlated between these cities than precipitation. These correlations describe the dataset; model performance must be measured on a separate evaluation period.*

The modelling work should start with a simple reference, such as the mean of the four input cities or a linear regression, then compare more complex methods when they improve validation results. Use the same evaluation periods across models so the comparison is meaningful. Report errors such as MAE and RMSE in the feature's physical units, with additional analysis of difficult periods or events when useful.

**Normalisation, standardisation and other model-specific data changes belong in the model's `.ipynb` file.** Split the data into chronological training, validation and test periods before fitting any transformation. Estimate input scaling parameters using only the training inputs from the four other cities, then reuse those parameters for validation and test data. The column bounds printed by the preprocessing script are descriptive statistics over the full period, not training-fitted scaling parameters. See scikit-learn's guidance on [avoiding data leakage](https://scikit-learn.org/stable/common_pitfalls.html#data-leakage) and [time-series evaluation](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html).

## Feature group selection

Our initial concern was that using only the same feature from the other cities might leave useful information aside. We tested this idea by comparing three input configurations for each Paris target: its own variable from the four other cities (**4 inputs**), a compact group of selected variable types (**12 or 16 inputs**), and all ten variable types (**40 inputs**). The detailed procedure and reported results are in [group_selection.md](group_selection.md).

A group contains variable types, with all four source cities included for each type. For example, `blh, u10, v10, ssrd` means 16 inputs: those four variables measured in Berlin, Brest, London and Marseille. The output remains only Paris `blh`. Groups can overlap between targets, and every Paris variable stays excluded from the inputs. We do not combine the ten Paris targets into one output or use one model's predictions as another model's inputs.

### How we choose which features go together

The selection criterion is the change in validation RMSE after adding a variable type and fitting the model again. Correlation helps describe the data, but it does not decide the groups: an additional variable can help through interactions, while correlated inputs can also contain overlapping information.

For discovery, models were trained on **1980 to 2004** and evaluated on **2005 to 2009**. We first compared the four-input and full-input configurations using ridge regression and histogram gradient boosting. The compact search then used gradient boosting with fixed settings, starting with the target's own variable as a required input.

At each round, we tried every remaining variable type separately, adding its four city columns to the current group. The candidate giving the lowest discovery RMSE was accepted only if it reduced that error by **at least 1% relative to the current group**. The search stopped when no candidate met this threshold or after three accepted additions. A compact group could therefore contain at most four variable types, or 16 inputs. This is a greedy forward search: it adds one variable type at a time without revisiting earlier choices, so it does not establish the best possible combination.

Once selected, the groups were fixed, fitted again on **1980 to 2009**, and compared on the later **2010 to 2014 validation period**. That later period was not used to choose the compact groups, but it was used to compare the architectures. The **2015 to 2019 final test period remains unevaluated**, according to the experiment report. Scaling parameters were estimated from the training observations only.

### Selected compact groups and validation results

The variables below are listed in selection order, starting with the required own variable. Every listed variable contributes four columns. Both improvement columns report RMSE reductions against that target's four-input gradient boosting baseline on **2010 to 2014**, using the same training and validation dates.

| Paris target | Selected compact input group | Input columns | Compact RMSE reduction | All 40 inputs: RMSE reduction |
| :--- | :--- | ---: | ---: | ---: |
| `skt` | `skt, v10, u10, d2m` | 16 | 12.3% | 17.1% |
| `t2m` | `t2m, v10, u10, blh` | 16 | 12.5% | 16.6% |
| `d2m` | `d2m, v10, u10, t2m` | 16 | 8.7% | 12.2% |
| `u10` | `u10, v10, sp, skt` | 16 | 19.4% | 20.0% |
| `v10` | `v10, sp, u10, d2m` | 16 | 30.3% | 32.3% |
| `sp` | `sp, v10, u10, t2m` | 16 | 55.1% | 56.0% |
| `tcc` | `tcc, u10, v10` | 12 | 5.4% | 8.2% |
| `tp` | `tp, u10, v10` | 12 | 3.7% | 5.2% |
| `ssrd` | `ssrd, u10, v10` | 12 | 8.0% | 11.1% |
| `blh` | `blh, u10, v10, ssrd` | 16 | 14.2% | 18.4% |

Using all 40 inputs gave the lowest aggregate validation RMSE for every target among these tested configurations. Our main direction is therefore **ten separate regressors, each using all 40 available source-city inputs**. The compact groups remain useful alternatives when reducing the input count matters, especially where they retain most of the observed improvement.

These are validation findings with fixed estimator settings, not final test scores or universally optimal feature sets. The 1% threshold is a practical stopping rule rather than a significance test. Precipitation also remains difficult despite its RMSE improvement; the detailed report discusses its absolute errors and the different conclusions obtained with MAE. The experiment scripts, temporary estimators and machine-readable records are not versioned in this repository; [group_selection.md](group_selection.md) preserves the protocol, limitations and reported findings.

### Build a grouped input matrix

The prepared archives still store one variable type per file. We build a model's input group by combining the `X` arrays from the required files. For the full configuration, the variable order is `skt, u10, v10, t2m, d2m, tcc, sp, tp, ssrd, blh`, with Berlin, Brest, London and Marseille inside each variable block.

```python
import numpy as np

input_features = ["skt", "u10", "v10", "t2m", "d2m", "tcc", "sp", "tp", "ssrd", "blh"]
X_parts = []
for feature in input_features:
    with np.load(f"data/{feature}.npz", allow_pickle=False) as data:
        X_parts.append(data["X"])
X = np.column_stack(X_parts)

with np.load("data/blh.npz", allow_pickle=False) as data:
    y = data["y"]

print(X.shape)  # (350633, 40)
print(y.shape)  # (350633,)
```

For the compact `blh` model, set `input_features = ["blh", "u10", "v10", "ssrd"]` instead. This gives `X` of shape `(350633, 16)` while keeping the same Paris target. Group construction, scaling and any other model-specific changes belong in the modelling notebook; the prepared archives keep their original values and units.

## Credits and sources

The project scenario comes from [project_weather.ipynb](notebooks/project_weather.ipynb), which credits Bruno Deremble and Alexis Tantet and the [Energy4Climate teaching material](https://gitlab.in2p3.fr/energy4climate/public/education). The original notebook includes its teaching-material licence.

The data are identified as ERA5 in the source files. Dataset background and attribution are available from the [Copernicus Climate Data Store](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels?tab=overview), with variable definitions linked in the feature table above.
