"""Event study of food prices around Lebaran (Idul Fitri).

Lebaran moves about 11 days earlier every year, so across 2018-2026 it falls
anywhere from mid-March to mid-June. That lets us line up nine Lebarans on a
common clock ("days before Lebaran") and separate the holiday from the
calendar season.

Vocabulary used everywhere in this package:

* **index**: price on a given day relative to the *baseline*, the average
  price 60 to 46 days before Lebaran (two weeks before Ramadan starts). Stored
  as a log ratio; shown as a percentage.
* **uplift**: the average index over the last shopping week, 7 to 1 days
  before Lebaran.
* **placebo**: the same uplift measured at ordinary dates far (100+ days)
  from any Lebaran. It tells us how much prices drift over a random seven
  weeks, so a Lebaran uplift only counts if it beats that.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config

BASELINE = (-60, -46)
LAST_WEEK = (-7, -1)
AFTER = (14, 30)
WINDOW = (-60, 30)
PLACEBO_GAP_DAYS = 100
STORABLE = [
    "Rice (medium)",
    "Sugar",
    "Cooking oil (bulk)",
    "Garlic",
    "Shallots",
    "Eggs",
    "Chicken",
    "Beef",
]  # meat if frozen


def load(path=config.PRICES) -> pd.DataFrame:
    df = pd.read_parquet(path)
    for col in ("food", "tier", "region"):
        df[col] = df[col].astype(str)
    return df


BLIP = 0.15  # a one-off jump this far (in log terms) from the 9-day median is treated as a data glitch


def remove_blips(s: pd.Series, threshold: float = BLIP) -> pd.Series:
    """Drop isolated spikes, e.g. one day where a province reports a typo.
    A real price move lasts, so the rolling median follows it and it is kept."""
    logp = np.log(s)
    med = logp.rolling(9, center=True, min_periods=3).median()
    return s.where((logp - med).abs() <= threshold)


def daily(df: pd.DataFrame, food: str, tier: str = "retail", region: str = "Indonesia") -> pd.Series:
    """One daily price series. Glitches are removed, then the gaps (PIHPS skips
    weekends and holidays) are carried forward from the last good price for
    up to a week."""
    s = df[(df["food"] == food) & (df["tier"] == tier) & (df["region"] == region)].set_index("date")["price_idr"]
    s = s.sort_index().astype(float)
    if s.empty:
        return s
    return remove_blips(s).asfreq("D").ffill(limit=7)


def event_index(s: pd.Series, anchor: pd.Timestamp, window=WINDOW) -> pd.Series | None:
    """Log price relative to the baseline, indexed by days from `anchor`."""
    days = np.arange(window[0], window[1] + 1)
    dates = anchor + pd.to_timedelta(days, unit="D")
    logp = np.log(s.reindex(dates).to_numpy())
    base_mask = (days >= BASELINE[0]) & (days <= BASELINE[1])
    base = np.nanmean(logp[base_mask]) if np.isfinite(logp[base_mask]).sum() >= 5 else np.nan
    if not np.isfinite(base):
        return None
    return pd.Series(logp - base, index=days)


def uplift(idx: pd.Series, span=LAST_WEEK) -> float:
    return float(idx.loc[span[0] : span[1]].mean())


def event_curves(df: pd.DataFrame, tier: str = "retail", region: str = "Indonesia") -> pd.DataFrame:
    """Long table: food, year, day (relative to Lebaran), index."""
    rows = []
    for food in config.FOODS.values():
        s = daily(df, food, tier, region)
        if s.empty:
            continue
        for lebaran in config.LEBARAN:
            idx = event_index(s, lebaran)
            if idx is not None:
                rows.append(
                    pd.DataFrame({"food": food, "year": lebaran.year, "day": idx.index, "index": idx.to_numpy()})
                )
    return pd.concat(rows, ignore_index=True)


def placebo_anchors(s: pd.Series) -> pd.DatetimeIndex:
    """Weekly dates whose whole event window has data and sits far from Lebaran."""
    first = s.first_valid_index() - pd.Timedelta(days=WINDOW[0])
    last = s.last_valid_index() - pd.Timedelta(days=LAST_WEEK[1])
    anchors = pd.date_range(first, last, freq="7D")
    gap = np.min(
        np.abs((anchors.to_numpy()[:, None] - config.LEBARAN.to_numpy()[None, :]).astype("timedelta64[D]").astype(int)),
        axis=1,
    )
    return anchors[gap >= PLACEBO_GAP_DAYS]


def placebo_uplifts(s: pd.Series) -> np.ndarray:
    out = []
    for anchor in placebo_anchors(s):
        idx = event_index(s, anchor, window=(BASELINE[0], LAST_WEEK[1]))
        if idx is not None and np.isfinite(idx.loc[LAST_WEEK[0] : LAST_WEEK[1]]).all():
            out.append(uplift(idx))
    return np.array(out)


def spike_table(df: pd.DataFrame, n_draws: int = 20000, seed: int = 0) -> pd.DataFrame:
    """Per food: typical pre-Lebaran uplift vs. the placebo, with a permutation p-value.

    The p-value is the chance that the average of nine ordinary seven-week
    windows rises at least as much as the average of the nine Lebarans."""
    rng = np.random.default_rng(seed)
    curves = event_curves(df)
    rows = []
    for food, g in curves.groupby("food", sort=False):
        per_year = g[g["day"].between(*LAST_WEEK)].groupby("year")["index"].mean()
        after = g[g["day"].between(*AFTER)].groupby("year")["index"].mean()
        s = daily(df, food)
        null = placebo_uplifts(s)
        draws = rng.choice(null, size=(n_draws, len(per_year)), replace=True).mean(axis=1)
        observed = per_year.mean()
        rows.append(
            {
                "food": food,
                "uplift_mean": float(np.expm1(observed)),
                "uplift_median": float(np.expm1(per_year.median())),
                "years_up_5pct": int((np.expm1(per_year) >= 0.05).sum()),
                "years": int(len(per_year)),
                "placebo_mean": float(np.expm1(null.mean())),
                "placebo_p10": float(np.expm1(np.quantile(null, 0.1))),
                "placebo_p90": float(np.expm1(np.quantile(null, 0.9))),
                "excess": float(np.expm1(observed) - np.expm1(null.mean())),
                "chance_low": float(np.expm1(np.quantile(draws, 0.05))),
                "chance_high": float(np.expm1(np.quantile(draws, 0.95))),
                "p_value": float((np.sum(draws >= observed) + 1) / (n_draws + 1)),
                "after_mean": float(np.expm1(after.mean())),
                "worst_year": int(per_year.idxmax()),
                "worst_year_uplift": float(np.expm1(per_year.max())),
            }
        )
    return pd.DataFrame(rows).sort_values("uplift_mean", ascending=False).reset_index(drop=True)


def yearly_uplift(df: pd.DataFrame) -> pd.DataFrame:
    """Food x year table of last-week uplift (as a fraction)."""
    c = event_curves(df)
    t = c[c["day"].between(*LAST_WEEK)].groupby(["food", "year"])["index"].mean().unstack()
    return np.expm1(t)


def mudik_ban_comparison(df: pd.DataFrame) -> pd.DataFrame:
    """Average uplift in the two COVID mudik-ban years vs. the other seven."""
    t = yearly_uplift(df)
    ban = [y for y in t.columns if y in config.MUDIK_BAN_YEARS]
    other = [y for y in t.columns if y not in config.MUDIK_BAN_YEARS]
    return pd.DataFrame({"ban_years": t[ban].mean(axis=1), "normal_years": t[other].mean(axis=1)}).reset_index()


def chain_split(df: pd.DataFrame) -> pd.DataFrame:
    """Where does the extra rupiah a shopper pays in the last week go?

    For each food and year, compare the last-week price with the baseline at
    each tier (producer, wholesale, retail), in rupiah per kg. The retail
    increase is split into the part matched by producers (farm gate), by
    wholesalers on top of that, and by retailers on top of that. This is an
    accounting split of price changes, not of profit: traders' own costs
    (transport, labour) also rise before Lebaran."""
    rows = []
    for food in config.FOODS.values():
        series = {tier: daily(df, food, tier) for tier in ("producer", "wholesale", "retail")}
        for lebaran in config.LEBARAN:
            d = {}
            for tier, s in series.items():
                dates = lebaran + pd.to_timedelta(np.arange(WINDOW[0], 1), unit="D")
                v = s.reindex(dates)
                days = np.arange(WINDOW[0], 1)
                base = v[(days >= BASELINE[0]) & (days <= BASELINE[1])].mean()
                last = v[(days >= LAST_WEEK[0]) & (days <= LAST_WEEK[1])].mean()
                d[tier] = (base, last)
            if any(np.isnan(x) for pair in d.values() for x in pair):
                continue
            rows.append(
                {
                    "food": food,
                    "year": lebaran.year,
                    "retail_base": d["retail"][0],
                    "d_retail": d["retail"][1] - d["retail"][0],
                    "d_wholesale": d["wholesale"][1] - d["wholesale"][0],
                    "d_producer": d["producer"][1] - d["producer"][0],
                    "margin_base": d["retail"][0] - d["producer"][0],
                    "margin_last": d["retail"][1] - d["producer"][1],
                }
            )
    t = pd.DataFrame(rows)
    g = t.groupby("food").agg(
        years=("year", "size"),
        retail_base=("retail_base", "mean"),
        d_retail=("d_retail", "mean"),
        d_wholesale=("d_wholesale", "mean"),
        d_producer=("d_producer", "mean"),
        margin_base=("margin_base", "mean"),
        margin_last=("margin_last", "mean"),
    )
    g["farmer_share"] = g["d_producer"] / g["d_retail"]
    g["wholesaler_share"] = (g["d_wholesale"] - g["d_producer"]) / g["d_retail"]
    g["retailer_share"] = (g["d_retail"] - g["d_wholesale"]) / g["d_retail"]
    g["margin_change"] = g["margin_last"] / g["margin_base"] - 1
    return g.reset_index(), t


def province_uplift(df: pd.DataFrame) -> pd.DataFrame:
    """Province x food: average last-week retail uplift over all Lebarans."""
    regions = sorted(r for r in df["region"].unique() if r != "Indonesia")
    rows = []
    for region in regions:
        for food in config.FOODS.values():
            s = daily(df, food, "retail", region)
            if s.empty:
                continue
            ups = [uplift(i) for lebaran in config.LEBARAN if (i := event_index(s, lebaran)) is not None]
            if ups:
                rows.append(
                    {"region": region, "food": food, "uplift": float(np.expm1(np.nanmean(ups))), "years": len(ups)}
                )
    return pd.DataFrame(rows)


def stock_up(df: pd.DataFrame, foods=STORABLE) -> pd.DataFrame:
    """For foods that keep, when is the typical cheapest day to buy before
    Lebaran, and how much cheaper is it than buying in the last week?

    General inflation also makes "earlier" look cheaper, so only foods whose
    Lebaran rise beats chance (see `spike_table`) get a buy-early suggestion."""
    c = event_curves(df)
    rows = []
    for food in foods:
        g = c[(c["food"] == food) & (c["day"] < 0)]
        med = g.groupby("day")["index"].median()
        best_day = int(med.idxmin())
        last_week = med.loc[LAST_WEEK[0] : LAST_WEEK[1]].mean()
        rows.append(
            {
                "food": food,
                "best_day": best_day,
                "saving_vs_last_week": float(1 - np.exp(med.loc[best_day] - last_week)),
                "saving_d30_vs_last_week": float(1 - np.exp(med.loc[-30] - last_week)),
            }
        )
    return pd.DataFrame(rows)


def median_curves(df: pd.DataFrame, tier: str = "retail") -> pd.DataFrame:
    c = event_curves(df, tier=tier)
    g = c.groupby(["food", "day"])["index"]
    out = pd.DataFrame({"median": g.median(), "low": g.quantile(0.25), "high": g.quantile(0.75)})
    return np.expm1(out).reset_index()
