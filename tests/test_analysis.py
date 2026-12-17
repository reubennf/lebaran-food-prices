import numpy as np
import pandas as pd
import pytest

from lebaran import analysis as a
from lebaran import config


def test_event_index_is_zero_at_baseline_and_tracks_a_step():
    dates = pd.date_range("2024-01-01", "2024-07-01", freq="D")
    lebaran = pd.Timestamp("2024-04-10")
    s = pd.Series(100.0, index=dates)
    s[s.index >= lebaran - pd.Timedelta(days=7)] = 110.0
    idx = a.event_index(s, lebaran)
    assert idx.loc[-60:-46].abs().max() == pytest.approx(0)
    assert np.expm1(a.uplift(idx)) == pytest.approx(0.10)


def test_event_index_needs_a_baseline():
    s = pd.Series(100.0, index=pd.date_range("2024-03-20", "2024-06-01", freq="D"))
    assert a.event_index(s, pd.Timestamp("2024-04-10")) is None


def test_remove_blips_drops_one_day_spikes_but_keeps_level_shifts():
    s = pd.Series(100.0, index=pd.date_range("2024-01-01", periods=60, freq="D"))
    s.iloc[10] = 300.0  # typo-style glitch
    s.iloc[30:] = 130.0  # a real, lasting move
    clean = a.remove_blips(s)
    assert np.isnan(clean.iloc[10])
    assert clean.iloc[40] == 130.0
    assert clean.notna().sum() == 59


def test_placebo_anchors_stay_far_from_lebaran(prices):
    s = a.daily(prices, "Sugar")
    anchors = a.placebo_anchors(s)
    gaps = np.abs((anchors.values[:, None] - config.LEBARAN.values[None, :]).astype("timedelta64[D]").astype(int))
    assert len(anchors) > 100
    assert gaps.min() >= a.PLACEBO_GAP_DAYS


def test_spike_table_finds_a_planted_spike_and_nothing_else(prices):
    t = a.spike_table(prices, n_draws=2000).set_index("food")
    assert t.loc["Chicken", "uplift_mean"] == pytest.approx(0.10, abs=0.02)
    assert t.loc["Chicken", "p_value"] < 0.01
    assert t.loc["Chicken", "uplift_mean"] > t.loc["Chicken", "chance_high"]
    assert t.loc["Sugar", "p_value"] > 0.05


def test_chain_split_shares_add_up():
    from tests.conftest import fake_prices

    df = fake_prices(tiers=("retail", "wholesale", "producer"))
    summary, per_year = a.chain_split(df)
    row = summary.set_index("food").loc["Chicken"]
    assert row["farmer_share"] + row["wholesaler_share"] + row["retailer_share"] == pytest.approx(1)
    assert len(per_year[per_year["food"] == "Chicken"]) == len(config.LEBARAN)


def test_province_uplift_covers_every_region():
    from tests.conftest import fake_prices

    df = fake_prices(regions=("Indonesia", "Aceh", "Bali"))
    p = a.province_uplift(df)
    assert set(p["region"]) == {"Aceh", "Bali"}
    assert (p[p["food"] == "Chicken"]["uplift"] > 0.05).all()
