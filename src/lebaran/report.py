"""Run the whole study: numbers -> reports/results.json, charts -> reports/figures,
data for the website -> site/data.json.

    python -m lebaran.report
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from . import analysis as a
from . import charts, config

SPIKE_FOODS = ["Chicken", "Beef", "Eggs"]
CHAIN_FOODS = ["Chicken", "Beef", "Eggs", "Shallots", "Cooking oil (bulk)", "Rice (medium)"]
HEATMAP_FOODS = ["Chicken", "Beef", "Eggs"]


def rounded(obj, nd=4):
    if isinstance(obj, float):
        return None if not np.isfinite(obj) else round(obj, nd)
    if isinstance(obj, dict):
        return {k: rounded(v, nd) for k, v in obj.items()}
    if isinstance(obj, list):
        return [rounded(v, nd) for v in obj]
    if isinstance(obj, (np.floating, np.integer)):
        return rounded(obj.item(), nd)
    return obj


def records(df: pd.DataFrame) -> list[dict]:
    return rounded(df.to_dict(orient="records"))


def main() -> int:
    df = a.load()
    spikes = a.spike_table(df)
    curves = a.event_curves(df)
    yearly = a.yearly_uplift(df)
    chain, chain_years = a.chain_split(df)
    prov = a.province_uplift(df)
    mudik = a.mudik_ban_comparison(df)
    stock = a.stock_up(df)
    beyond_chance = set(spikes.loc[spikes["p_value"] < 0.05, "food"])
    stock["lebaran_effect"] = stock["food"].isin(beyond_chance)
    tier_curves = {t: a.median_curves(df, tier=t) for t in ("retail", "wholesale", "producer")}

    config.FIGURES.mkdir(parents=True, exist_ok=True)
    charts.spike_vs_placebo(spikes, config.FIGURES / "spike_vs_placebo.png")
    charts.event_small_multiples(curves, SPIKE_FOODS, config.FIGURES / "event_curves.png")
    charts.chain_bars(chain, CHAIN_FOODS, config.FIGURES / "who_gets_the_money.png")
    charts.province_heatmap(prov, HEATMAP_FOODS, config.FIGURES / "provinces.png")

    results = {
        "data": {
            "rows": int(len(df)),
            "first_date": f"{df['date'].min():%Y-%m-%d}",
            "last_date": f"{df['date'].max():%Y-%m-%d}",
            "provinces": int(df["region"].nunique() - 1),
            "lebarans": [f"{d:%Y-%m-%d}" for d in config.LEBARAN],
        },
        "spikes": records(spikes),
        "yearly_uplift": rounded({food: row.dropna().to_dict() for food, row in yearly.iterrows()}),
        "chain": records(chain),
        "mudik_ban": records(mudik),
        "stock_up": records(stock),
        "provinces_rising": {
            food: {
                "provinces": int((g["uplift"] > 0).sum()),
                "of": int(g["uplift"].notna().sum()),
                "top": g.nlargest(3, "uplift")["region"].tolist(),
            }
            for food, g in prov.groupby("food")
            if food in HEATMAP_FOODS
        },
    }
    config.RESULTS.parent.mkdir(parents=True, exist_ok=True)
    config.RESULTS.write_text(json.dumps(rounded(results), indent=2, default=str) + "\n")

    # The website gets everything it draws, already aggregated (a few hundred KB).
    site = {
        **results,
        "next_lebaran": f"{config.NEXT_LEBARAN:%Y-%m-%d}",
        "foods": list(config.FOODS.values()),
        "curves": {
            food: {str(y): np.round(np.expm1(g["index"].to_numpy()), 4).tolist() for y, g in fg.groupby("year")}
            for food, fg in curves.groupby("food")
        },
        "curve_days": sorted(curves["day"].unique().tolist()),
        "tier_medians": {
            t: {food: np.round(g.sort_values("day")["median"].to_numpy(), 4).tolist() for food, g in c.groupby("food")}
            for t, c in tier_curves.items()
        },
        "provinces": records(prov),
    }
    config.SITE_DATA.parent.mkdir(parents=True, exist_ok=True)
    config.SITE_DATA.write_text(json.dumps(rounded(site), separators=(",", ":"), default=str))
    print(f"wrote {config.RESULTS}, {config.SITE_DATA} and {len(list(config.FIGURES.glob('*.png')))} figures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
