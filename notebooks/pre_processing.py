"""Inspect the prepared datasets or export them from merged city NetCDF files."""

import argparse
from pathlib import Path

import numpy as np
import xarray as xr


PROJECT_DIR = Path(__file__).resolve().parents[1]
CITIES = ["berlin", "brest", "london", "marseille", "paris"]
FEATURES = ["skt", "u10", "v10", "t2m", "d2m", "tcc", "sp", "tp", "ssrd", "blh"]


def export_features(input_dir, output_dir):
    """Align the cities, remove shared invalid rows and export X, y and dates."""
    city_datasets = {}
    for city in CITIES:
        with xr.open_dataset(input_dir / f"{city}.nc") as ds:
            if set(ds.data_vars) != set(FEATURES):
                raise ValueError(f"Unexpected features for {city}.")
            if not ds.time.to_index().is_unique:
                raise ValueError(f"Duplicate timestamps for {city}.")
            city_datasets[city] = ds[FEATURES].squeeze(
                dim=["latitude", "longitude"], drop=True
            ).load()

    dates = city_datasets[CITIES[0]].time.to_numpy()
    for city in CITIES[1:]:
        dates = np.intersect1d(dates, city_datasets[city].time.to_numpy())
    if len(dates) == 0:
        raise ValueError("The cities have no shared timestamps.")

    city_values = {}
    valid_rows = np.ones(len(dates), dtype=bool)
    for city in CITIES:
        values = city_datasets[city].sel(time=dates).to_array().transpose("time", "variable").to_numpy()
        city_values[city] = values
        valid_rows &= ~np.isnan(values).any(axis=1)

    invalid_rows = np.flatnonzero(~valid_rows).tolist()
    print("Invalid row indices removed from every city:", invalid_rows)
    dates = dates[valid_rows]
    if len(dates) == 0:
        raise ValueError("No complete timestamps remain after removing missing values.")

    output_dir.mkdir(parents=True, exist_ok=True)
    for column, feature in enumerate(FEATURES):
        values = np.column_stack([
            city_values[city][valid_rows, column] for city in CITIES
        ])
        np.savez_compressed(
            output_dir / f"{feature}.npz",
            X=values[:, :-1],
            y=values[:, -1],
            time=dates,
            X_cities=np.array(CITIES[:-1]),
            y_city=np.array(CITIES[-1]),
            units=np.array(city_datasets["paris"][feature].attrs.get("units", "")),
        )
    np.savez_compressed(output_dir / "dates.npz", dates=dates.astype("datetime64[s]"))


def inspect_features(folder):
    """Check the array shapes and dates, then print bounds across the four inputs."""
    with np.load(folder / "dates.npz", allow_pickle=False) as data:
        dates = data["dates"]
    if dates.ndim != 1 or len(dates) == 0:
        raise ValueError("dates.npz must contain a nonempty one-dimensional dates array.")

    for feature in FEATURES:
        with np.load(folder / f"{feature}.npz", allow_pickle=False) as data:
            X, y = data["X"], data["y"]
            if X.shape != (len(dates), 4) or y.shape != (len(dates),):
                raise ValueError(f"Unexpected array shapes for {feature}.")
            if data["X_cities"].tolist() != CITIES[:-1] or data["y_city"].item() != "paris":
                raise ValueError(f"Unexpected city order for {feature}.")
            if not np.array_equal(data["time"], dates):
                raise ValueError(f"The timestamps for {feature} do not match dates.npz.")
            if not np.isfinite(X).all() or not np.isfinite(y).all():
                raise ValueError(f"Missing or nonfinite values in {feature}.")
            print(f"{feature}: X {X.shape}, y {y.shape}, Min {X.min()}, Max {X.max()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input-dir", type=Path,
        help="Optional directory containing the five merged city NetCDF files.",
    )
    parser.add_argument(
        "--output-dir", type=Path, default=PROJECT_DIR / "data",
        help="Directory containing the prepared NPZ files (default: project data/).",
    )
    args = parser.parse_args()
    if args.input_dir is not None:
        export_features(args.input_dir, args.output_dir)
    inspect_features(args.output_dir)


if __name__ == "__main__":
    main()
