"""Build the pinned price extract that the whole study runs on.

Source: Bank Indonesia's PIHPS (Pusat Informasi Harga Pangan Strategis),
https://www.bi.go.id/hargapangan, via the community archive at
https://github.com/v0rein/harga-pangan which republishes the full daily
history as Parquet files on a rolling GitHub Release.

That release is rewritten every day, so this script cuts it down to the
foods, tiers and dates in ``config.py`` and writes ``data/prices.parquet``,
which is committed. Re-running it later reproduces the same file unless
Bank Indonesia has revised an old price (the archive logs revisions).
"""

from __future__ import annotations

import argparse
import hashlib
import tempfile
import urllib.request
from pathlib import Path

import pandas as pd

from . import config

FILES = ("price", "dim_commodity", "dim_region")


def fetch(dest: Path) -> dict[str, Path]:
    paths = {}
    for name in FILES:
        path = dest / f"{name}.parquet"
        urllib.request.urlretrieve(config.SOURCE_URL.format(name=name), path)
        paths[name] = path
    return paths


def build_extract(price_path: Path, region_path: Path) -> pd.DataFrame:
    df = pd.read_parquet(
        price_path,
        columns=["date", "tier", "commodity_id", "region_id", "region_level", "price_idr", "withdrawn"],
        filters=[
            ("region_level", "in", [0, 1]),
            ("tier", "in", list(config.TIERS)),
            ("commodity_id", "in", list(config.FOODS)),
        ],
    )
    df["date"] = pd.to_datetime(df["date"])
    df = df[(df["date"] >= config.START) & (df["date"] <= config.CUTOFF) & ~df["withdrawn"].astype(bool)]
    regions = pd.read_parquet(region_path)
    names = regions[regions["region_level"] <= 1].set_index("region_id")["name"]
    out = pd.DataFrame(
        {
            "date": df["date"].dt.date.astype("datetime64[s]"),
            "food": df["commodity_id"].map(config.FOODS),
            "tier": df["tier"].map(config.TIERS),
            "region": df["region_id"].map(names).replace({"Semua Provinsi": "Indonesia"}),
            "price_idr": df["price_idr"].astype("int32"),
        }
    )
    for col in ("food", "tier", "region"):
        out[col] = out[col].astype("category")
    return out.sort_values(["food", "tier", "region", "date"]).reset_index(drop=True)


def digest(df: pd.DataFrame) -> str:
    """Content hash that does not depend on the Parquet writer version."""
    rows = pd.util.hash_pandas_object(df.astype({c: str for c in ("food", "tier", "region")}), index=False)
    return hashlib.sha256(rows.to_numpy().tobytes()).hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Download PIHPS prices and write the pinned extract.")
    parser.add_argument("--from", dest="source", type=Path, help="folder that already holds the release files")
    args = parser.parse_args(argv)
    with tempfile.TemporaryDirectory() as tmp:
        folder = args.source or Path(tmp)
        if not args.source:
            fetch(folder)
        df = build_extract(folder / "price.parquet", folder / "dim_region.parquet")
    config.PRICES.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(config.PRICES, index=False, compression="zstd")
    print(f"wrote {len(df):,} rows to {config.PRICES}")
    print(f"content sha256 {digest(df)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
