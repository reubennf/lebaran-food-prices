import pandas as pd

from lebaran import config, download


def test_build_extract_filters_and_labels(tmp_path):
    price = pd.DataFrame(
        {
            "date": pd.to_datetime(["2020-01-02", "2020-01-02", "2020-01-02", "2017-12-29", "2020-01-03"]),
            "tier": [1, 2, 4, 1, 1],
            "commodity_id": ["com_7", "com_7", "com_7", "com_7", "com_99"],
            "region_id": ["0", "0", "13", "0", "0"],
            "region_level": [0, 0, 1, 0, 0],
            "price_idr": [35000, 36000, 25000, 30000, 1],
            "withdrawn": [False, False, False, False, False],
        }
    )
    regions = pd.DataFrame(
        {
            "region_id": ["0", "13"],
            "region_level": [0, 1],
            "name": ["Semua Provinsi", "DKI Jakarta"],
            "province_id": [None, 13],
        }
    )
    price.to_parquet(tmp_path / "price.parquet")
    regions.to_parquet(tmp_path / "dim_region.parquet")
    out = download.build_extract(tmp_path / "price.parquet", tmp_path / "dim_region.parquet")
    # tier 2 (modern market), dates before START and unknown foods are dropped
    assert len(out) == 2
    assert set(out["tier"].astype(str)) == {"retail", "producer"}
    assert set(out["region"].astype(str)) == {"Indonesia", "DKI Jakarta"}
    assert set(out["food"].astype(str)) == {config.FOODS["com_7"]}
    assert download.digest(out) == download.digest(out.copy())


def test_pinned_extract_matches_config():
    df = pd.read_parquet(config.PRICES)
    assert set(df["food"].astype(str)) == set(config.FOODS.values())
    assert set(df["tier"].astype(str)) == set(config.TIERS.values())
    assert df["region"].nunique() == 35  # Indonesia + 34 provinces
    assert str(df["date"].max().date()) == config.CUTOFF
