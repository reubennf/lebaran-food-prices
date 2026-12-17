import numpy as np
import pandas as pd
import pytest

from lebaran import config


def fake_prices(spike_food="Chicken", spike=0.10, seed=0, regions=("Indonesia",), tiers=("retail",)):
    """Business-day prices with small noise; `spike_food` jumps by `spike` in the
    two weeks before every Lebaran, other foods never do."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(config.START, config.CUTOFF)
    rows = []
    for food in ("Chicken", "Sugar"):
        for tier in tiers:
            for region in regions:
                logp = np.log(30000) + np.cumsum(rng.normal(0, 0.002, len(dates)))
                if food == spike_food:
                    for lebaran in config.LEBARAN:
                        days = (dates - lebaran).days
                        logp = logp + np.where((days >= -14) & (days <= 3), np.log1p(spike), 0)
                rows.append(
                    pd.DataFrame(
                        {
                            "date": dates,
                            "food": food,
                            "tier": tier,
                            "region": region,
                            "price_idr": np.exp(logp).round().astype("int32"),
                        }
                    )
                )
    return pd.concat(rows, ignore_index=True)


@pytest.fixture
def prices():
    return fake_prices()
