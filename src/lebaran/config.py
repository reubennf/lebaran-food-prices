"""Fixed choices for the whole study: which foods, which dates, where files go."""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

ROOT = Path(os.environ.get("LEBARAN_HOME", Path(__file__).resolve().parents[2]))
DATA = ROOT / "data"
PRICES = DATA / "prices.parquet"  # the pinned extract, committed to the repo
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
RESULTS = REPORTS / "results.json"
SITE_DATA = ROOT / "site" / "data.json"

SOURCE_URL = "https://github.com/v0rein/harga-pangan/releases/download/data/{name}.parquet"
START = "2018-01-01"
CUTOFF = "2026-11-30"  # last day in the pinned extract

# PIHPS market tiers (Bank Indonesia): what a shopper, a trader and a farmer get.
TIERS = {1: "retail", 3: "wholesale", 4: "producer"}

# One representative product per food, PIHPS commodity id -> English label.
FOODS = {
    "com_3": "Rice (medium)",
    "com_7": "Chicken",
    "com_8": "Beef",
    "com_10": "Eggs",
    "com_11": "Shallots",
    "com_12": "Garlic",
    "com_14": "Red chili",
    "com_16": "Bird's eye chili",
    "com_17": "Cooking oil (bulk)",
    "com_21": "Sugar",
}

# Idul Fitri (1 Syawal) as observed by the Indonesian government.
LEBARAN = pd.to_datetime(
    [
        "2018-06-15",
        "2019-06-05",
        "2020-05-24",
        "2021-05-13",
        "2022-05-02",
        "2023-04-22",
        "2024-04-10",
        "2025-03-31",
        "2026-03-21",
    ]
)
# Years when the government banned the mudik (homecoming) trip because of COVID-19.
MUDIK_BAN_YEARS = (2020, 2021)

# Next Lebaran, from the 2027 joint ministerial decree (SKB 3 Menteri): 10-11 March 2027.
NEXT_LEBARAN = pd.Timestamp("2027-03-10")
