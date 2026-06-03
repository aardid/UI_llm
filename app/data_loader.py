"""Load and serve fire projection data from viewer_data.csv."""

from pathlib import Path
import pandas as pd

DATA_PATH = Path(__file__).parent.parent.parent / "scion_ale_projection" / "viewer_data.csv"

_df: pd.DataFrame | None = None


def get_df() -> pd.DataFrame:
    global _df
    if _df is None:
        _df = pd.read_csv(DATA_PATH)
    return _df


def get_regions() -> list[str]:
    return sorted(get_df()["region"].unique().tolist())


def get_grid_data(ssp: str, period: str, season: str, threshold: str, driver: str) -> list[dict]:
    df = get_df()
    mask = (
        (df["ssp"] == ssp)
        & (df["period"] == period)
        & (df["season"] == season)
        & (df["fire_size_threshold"] == threshold)
        & (df["driver"] == driver)
        & (df["model"] == "Ensemble")
    )
    subset = df[mask][["cell_id", "lat", "lon", "region", "probability_change_pp"]].copy()
    subset["lat"] = subset["lat"].astype(float)
    subset["lon"] = subset["lon"].astype(float)
    subset["probability_change_pp"] = subset["probability_change_pp"].astype(float)
    return subset.to_dict(orient="records")


def get_region_stats(region: str, ssp: str, period: str, season: str, threshold: str) -> dict:
    df = get_df()
    mask = (
        (df["region"] == region)
        & (df["ssp"] == ssp)
        & (df["period"] == period)
        & (df["season"] == season)
        & (df["fire_size_threshold"] == threshold)
        & (df["model"] == "Ensemble")
    )
    subset = df[mask]

    total = subset[subset["driver"] == "Total"]["probability_change_pp"]
    drivers = subset[subset["driver"] != "Total"].groupby("driver")["probability_change_pp"].mean()

    n_cells = len(total)
    mean_change = float(round(total.mean(), 4)) if n_cells > 0 else 0.0
    max_change = float(round(total.max(), 4)) if n_cells > 0 else 0.0
    min_change = float(round(total.min(), 4)) if n_cells > 0 else 0.0

    high_risk_cells = int((total > 2.0).sum())

    driver_contributions = {k: float(round(v, 4)) for k, v in drivers.to_dict().items()}

    return {
        "region": region,
        "ssp": ssp,
        "period": period,
        "season": season,
        "n_cells": n_cells,
        "mean_change_pp": mean_change,
        "max_change_pp": max_change,
        "min_change_pp": min_change,
        "high_risk_cells": high_risk_cells,
        "driver_contributions": driver_contributions,
    }


def get_filters() -> dict:
    df = get_df()
    return {
        "regions": sorted(df["region"].unique().tolist()),
        "ssps": sorted(df["ssp"].unique().tolist()),
        "periods": ["Near-term", "Mid-century", "End-century"],
        "seasons": sorted(df["season"].unique().tolist()),
        "thresholds": sorted(df["fire_size_threshold"].unique().tolist()),
        "drivers": sorted(df["driver"].unique().tolist()),
    }
