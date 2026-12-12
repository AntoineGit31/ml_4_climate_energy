# Weather station: predicting Paris weather

Our goal is to predict the weather in Paris knowing the values available for Berlin, Brest, London and Marseille. We consider a situation where the weather station in Paris breaks down while the other four cities are still available.

For each of our ten weather features, we built a separate model that predicts the Paris value at the same hour. Our starting baseline used only the corresponding feature from the four other cities. An exploratory study compared compact input groups with all ten source-city features; the final model comparisons used the compact groups, with 12 or 16 inputs per target.

This completed project is part of **ML for Climate and Energy**, by **Antoine Goudedranche and Marco Neaime**. It includes preprocessing, input selection, four model families per target and final evaluation on 2015 to 2019.

Read the [presentation](presentation/weather_reconstruction.pdf) for the project overview and conclusions. The saved final scores and their evaluation code are in [Final Results: Approach 1](notebooks/Final_Results.ipynb) and [Final Results: Approach 2](notebooks/Final_Results_Approach2.ipynb). The two approaches cover different target groups using the same evaluation protocol.

## Final test results

We selected model settings using five chronological cross-validation splits within **1980 to 2009**, then chose the model family by RMSE on **2010 to 2014**. The final-results notebooks refit the fixed configurations on **1980 to 2009 only** and evaluate them on the same **43,824 hours from 2015 to 2019**. The validation period stays outside final fitting, and the test data are not used for a new parameter search or model selection.

The table summarises the saved final notebook outputs. Errors are shown in the units below; solar radiation is converted from J/m² to MJ/m² and precipitation from metres to millimetres for readability. R² is dimensionless.

| Paris target | Selected model | RMSE | MAE | R² | Unit |
| :--- | :--- | ---: | ---: | ---: | :--- |
| `skt` | MLP | 2.054 | 1.551 | 0.936 | K |
| `t2m` | MLP | 1.909 | 1.456 | 0.931 | K |
| `d2m` | MLP | 2.027 | 1.586 | 0.857 | K |
| `u10` | MLP | 1.031 | 0.779 | 0.840 | m/s |
| `v10` | MLP | 1.214 | 0.912 | 0.807 | m/s |
| `sp` | MLP | 99.528 | 74.164 | 0.988 | Pa |
| `tcc` | XGBoost | 0.316 | 0.260 | 0.298 | Fraction |
| `tp` | MLP | 0.291 | 0.115 | 0.102 | mm |
| `ssrd` | XGBoost | 0.269 | 0.134 | 0.876 | MJ/m² |
| `blh` | MLP | 242.561 | 178.082 | 0.752 | m |

Pressure and temperature give the strongest reconstructions in this comparison. Hourly precipitation and cloud cover remain difficult. Adding weather variables helps, but it does not make every Paris target equally predictable. RMSE values with different physical units should not be compared directly across targets.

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
|   |-- project_weather.ipynb # Original project brief and teaching credits
|   |-- pred_skt.ipynb        # Surface temperature model comparison
|   |-- t2m.ipynb
|   |-- d2m.ipynb
|   |-- u10.ipynb
|   |-- v10.ipynb
|   |-- sp.ipynb
|   |-- ssrd.ipynb
|   |-- tp.ipynb
|   |-- tcc.ipynb
|   |-- blh.ipynb
|   |-- Final_Results.ipynb
|   `-- Final_Results_Approach2.ipynb
|-- assets/
|   |-- city_correlations.png
|   |-- group_selection_heatmap.png
|   `-- group_selection_rmse_comparison.png
`-- presentation/
    `-- weather_reconstruction.pdf
```

The published `data/` folder contains only the ten feature archives and `dates.npz`. Raw NetCDF files, earlier CSV exports and the original archive are excluded from Git.

## Load a feature and start working

Run the following commands from the project folder, with Python installed:

```bash
python -m pip install -r requirements.txt
python -m jupyterlab
```

On Windows, use `py` instead of `python` if needed. You can also open the notebooks in VS Code with a Python kernel.

For the final evaluation, start with [Final_Results.ipynb](notebooks/Final_Results.ipynb) for `sp, ssrd, tp, tcc, blh` and [Final_Results_Approach2.ipynb](notebooks/Final_Results_Approach2.ipynb) for `skt, t2m, d2m, u10, v10`. Saved outputs can be read directly on GitHub. Running these notebooks fits the already selected configurations again; it does not repeat the parameter searches. The fitted estimators are recreated in memory rather than loaded from saved model files.

The ten target-specific notebooks contain the full comparisons between ridge regression, XGBoost, an MLP and Extra Trees. These searches can take substantial time to run. The surface-temperature notebook is named [pred_skt.ipynb](notebooks/pred_skt.ipynb); the pressure example is [sp.ipynb](notebooks/sp.ipynb). Data-loading cells support the repository root or the `notebooks/` folder.

`project_weather.ipynb` is the original teaching brief, with its upstream example paths and image references. Use the final-results notebooks to reproduce this project's completed evaluation.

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

## Modelling and evaluation

For all ten features, we compared separate regressors: one for `skt`, another for `tp`, and so on. Each model keeps one Paris output and uses a compact group of source-city features. Every selected feature contributes four columns, ordered Berlin, Brest, London and Marseille. No Paris variable is included among the inputs.

![Hourly Pearson correlations between the five cities for air temperature and precipitation](assets/city_correlations.png)

*Computed from all 350,633 prepared observations. Hourly temperature is more strongly correlated between these cities than precipitation. These full-period correlations describe the dataset; the final model scores come from the separate 2015 to 2019 test period.*

Ridge gives a regularised linear reference. XGBoost and Extra Trees test nonlinear tree-based relationships, while the MLP tests nonlinear combinations of the inputs. Each target notebook uses five expanding chronological CV splits inside the training period. RMSE is the main selection criterion; MAE and R² support interpretation. The later validation period selects the model family before final testing.

**Normalisation, standardisation and other model-specific changes stay inside the modelling notebooks.** Ridge fits centring and optional standardisation inside its CV pipeline. The MLP standardises its inputs and target within each fit, then returns predictions to physical units. Tree models use the original units. Evaluation observations are excluded when estimating scaling parameters. The bounds printed by the preprocessing script are descriptive full-period statistics, not fitted scalers. See scikit-learn's guidance on [avoiding data leakage](https://scikit-learn.org/stable/common_pitfalls.html#data-leakage) and [time-series evaluation](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html).

## Feature group selection

Our initial concern was that using only the same feature from the other cities might leave useful information aside. An exploratory experiment compared three input configurations for each Paris target: its own variable from the four other cities (**4 inputs**), a compact group of selected variable types (**12 or 16 inputs**), and all ten variable types (**40 inputs**). The detailed procedure and reported results are in [group_selection.md](group_selection.md), which records that earlier experiment rather than the later final evaluation.

A group contains variable types, with all four source cities included for each type. For example, `blh, u10, v10, ssrd` means 16 inputs: those four variables measured in Berlin, Brest, London and Marseille. The output remains only Paris `blh`. Groups can overlap between targets, and every Paris variable stays excluded from the inputs. We do not combine the ten Paris targets into one output or use one model's predictions as another model's inputs.

### How we choose which features go together

The selection criterion is the change in validation RMSE after adding a variable type and fitting the model again. Correlation helps describe the data, but it does not decide the groups: an additional variable can help through interactions, while correlated inputs can also contain overlapping information.

For discovery, models were trained on **1980 to 2004** and evaluated on **2005 to 2009**. We first compared the four-input and full-input configurations using ridge regression and histogram gradient boosting. The compact search then used gradient boosting with fixed settings, starting with the target's own variable as a required input.

At each round, we tried every remaining variable type separately, adding its four city columns to the current group. The candidate giving the lowest discovery RMSE was accepted only if it reduced that error by **at least 1% relative to the current group**. The search stopped when no candidate met this threshold or after three accepted additions. A compact group could therefore contain at most four variable types, or 16 inputs. This is a greedy forward search: it adds one variable type at a time without revisiting earlier choices, so it does not establish the best possible combination.

Once selected, the groups were fixed, fitted again on **1980 to 2009**, and compared on the later **2010 to 2014 validation period**. That later period was not used to choose the compact groups, but it was used to compare the input configurations. The **2015 to 2019 final test period was still reserved at this exploratory stage** and was evaluated afterwards in the final-results notebooks. Scaling parameters were estimated from the training observations only.

### Selected compact groups and exploratory validation results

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

Using all 40 inputs gave the lowest aggregate validation RMSE for every target in that experiment, with fixed estimator settings. **The final four-model comparisons and final test results use the compact groups in the table**, not all 40 inputs. Tuning and testing full-input models remains a possible extension; the exploratory comparison does not establish how they would perform after the same model-specific searches.

These are exploratory validation findings, not the final test scores shown at the top of this README. The 1% threshold is a practical stopping rule rather than a significance test. The experiment scripts, temporary estimators and machine-readable records are not versioned in this repository; [group_selection.md](group_selection.md) preserves the protocol, limitations and reported findings.

### Build a grouped input matrix

The prepared archives still store one variable type per file. We build a model's input group by combining the `X` arrays from the required files. For example, the final compact boundary-layer model uses `blh, u10, v10, ssrd`, with Berlin, Brest, London and Marseille inside each variable block.

```python
import numpy as np

input_features = ["blh", "u10", "v10", "ssrd"]
X_parts = []
for feature in input_features:
    with np.load(f"data/{feature}.npz", allow_pickle=False) as data:
        X_parts.append(data["X"])
X = np.column_stack(X_parts)

with np.load("data/blh.npz", allow_pickle=False) as data:
    y = data["y"]

print(X.shape)  # (350633, 16)
print(y.shape)  # (350633,)
```

The three-variable groups for `tcc`, `tp` and `ssrd` give 12 input columns. Combining all ten archives would give 40 columns for a full-input extension. Group construction, scaling and any other model-specific changes belong in the modelling notebook; the prepared archives keep their original values and units.

## Conclusions and limits

Four cities can reconstruct part of the same-hour weather variation in Paris, with different levels of success across targets. Pressure and temperatures are reconstructed most accurately in this comparison. Precipitation and cloud cover retain much larger unexplained variation. For rain, a frequent-dry-hour baseline also shows why lower RMSE does not automatically mean lower MAE or good wet-hour detection.

The study reconstructs ERA5 grid-point values rather than direct station observations. Feature groups were selected before the inner CV searches, the hourly CV splits use no temporal gap, and uncertainty estimates and event-level diagnostics were not included. Possible extensions are tuned full-input models, recent weather history and rain-specific occurrence and intensity models. These extensions were not evaluated in the final comparison.

## Credits and sources

The project scenario comes from [project_weather.ipynb](notebooks/project_weather.ipynb), which credits Bruno Deremble and Alexis Tantet and the [Energy4Climate teaching material](https://gitlab.in2p3.fr/energy4climate/public/education). The original notebook includes its teaching-material licence.

The data are identified as ERA5 in the source files. Dataset background and attribution are available from the [Copernicus Climate Data Store](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels?tab=overview), with variable definitions linked in the feature table above.
