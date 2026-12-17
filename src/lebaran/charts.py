"""Static charts for the README (PNG). The website draws its own interactive versions."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

INK = "#191919"
INK2 = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
RED = "#dc3c3d"
MUTED = "#c9c9c9"
DIVERGING = LinearSegmentedColormap.from_list("blue_gray_red", ["#1757ac", "#84b9f3", "#efefef", "#f3a3a3", "#c62828"])

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "text.color": INK,
        "axes.edgecolor": AXIS,
        "axes.labelcolor": INK2,
        "axes.titlecolor": INK,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.color": INK2,
        "ytick.color": INK2,
        "axes.grid": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "savefig.dpi": 200,
        "savefig.bbox": "tight",
        "savefig.facecolor": "white",
    }
)


def pct(x: float, signed: bool = True) -> str:
    return f"{x * 100:+.0f}%" if signed else f"{x * 100:.0f}%"


def spike_vs_placebo(spikes: pd.DataFrame, path) -> None:
    """Dot = average Lebaran rise; gray bar = what the average of nine ordinary
    7-week windows does 90% of the time (the permutation null)."""
    d = spikes.sort_values("uplift_mean").reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(8, 5.2))
    y = np.arange(len(d))
    ax.hlines(
        y,
        d["chance_low"],
        d["chance_high"],
        color=MUTED,
        lw=8,
        capstyle="round",
        zorder=1,
        label="Expected by chance (90% range)",
    )
    sig = (d["p_value"] < 0.05).to_numpy()
    ax.scatter(
        d.loc[~sig, "uplift_mean"],
        y[~sig],
        s=64,
        color="white",
        edgecolor=INK2,
        lw=1.6,
        zorder=3,
        label="Lebaran average, within chance",
    )
    ax.scatter(
        d.loc[sig, "uplift_mean"],
        y[sig],
        s=64,
        color=RED,
        edgecolor="white",
        lw=1.5,
        zorder=3,
        label="Lebaran average, beyond chance (p < 0.05)",
    )
    for yi, r in d.iterrows():
        ax.text(max(r["chance_high"], r["uplift_mean"]) + 0.006, yi, pct(r["uplift_mean"]), va="center", fontsize=9)
    ax.set_yticks(y, d["food"])
    ax.axvline(0, color=AXIS, lw=1)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v * 100:+.0f}%")
    ax.set_xlabel(
        "Retail price in the last week before Lebaran vs. 2 months earlier\n(average of 9 Lebarans, 2018-2026)"
    )
    ax.grid(axis="y", visible=False)
    ax.set_title("Which foods really get pricier before Lebaran?")
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.2), ncol=3, frameon=False, fontsize=8)
    fig.savefig(path)
    plt.close(fig)


def event_small_multiples(curves: pd.DataFrame, foods: list[str], path) -> None:
    """Thin gray line per year, bold line for the median, for each food."""
    fig, axes = plt.subplots(1, len(foods), figsize=(3.2 * len(foods), 3.4), sharey=True)
    for ax, food in zip(axes, foods, strict=True):
        g = curves[curves["food"] == food]
        for _, yr in g.groupby("year"):
            ax.plot(yr["day"], np.expm1(yr["index"]), color=MUTED, lw=0.9)
        med = g.groupby("day")["index"].median()
        ax.plot(med.index, np.expm1(med), color=RED, lw=2.2)
        ax.axvline(0, color=INK2, lw=1, ls=(0, (3, 3)))
        ax.axhline(0, color=AXIS, lw=1)
        ax.set_title(food, fontsize=11)
        ax.set_xlim(-60, 30)
        ax.set_ylim(-0.15, 0.3)
        ax.yaxis.set_major_formatter(lambda v, _: f"{v * 100:+.0f}%")
        ax.set_xticks([-60, -30, 0, 30])
        ax.set_xlabel("Days from Lebaran")
    axes[0].text(-58, 0.26, "each year", color=INK2, fontsize=8.5)
    axes[0].text(-58, 0.22, "median year", color=RED, fontsize=8.5)
    fig.suptitle(
        "Price vs. 2 months before Lebaran, national retail markets", x=0.01, ha="left", fontsize=12, weight="bold"
    )
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


TITLE_CHAIN = "Where the extra rupiah goes: rise per kg at each step from farm to market"


def chain_bars(chain: pd.DataFrame, foods: list[str], path) -> None:
    """Rupiah per kg added in the last week, at each step of the chain."""
    d = chain.set_index("food").loc[foods]
    fig, ax = plt.subplots(figsize=(10, 4.4))
    x = np.arange(len(d))
    w = 0.26
    for i, (col, label, color) in enumerate(
        [
            ("d_producer", "Farm gate (producer)", AQUA),
            ("d_wholesale", "Wholesale", ORANGE),
            ("d_retail", "Retail market", BLUE),
        ]
    ):
        bars = ax.bar(x + (i - 1) * w, d[col], w - 0.03, color=color, label=label, zorder=2)
        for b, v in zip(bars, d[col], strict=True):
            ax.text(
                b.get_x() + b.get_width() / 2,
                v + (60 if v >= 0 else -60),
                f"{v:,.0f}",
                ha="center",
                va="bottom" if v >= 0 else "top",
                fontsize=7.5,
                color=INK,
            )
    ax.set_xticks(x, [f.split(" (")[0] for f in d.index])
    ax.axhline(0, color=AXIS, lw=1)
    ax.yaxis.set_major_formatter(lambda v, _: f"Rp{v:,.0f}")
    ax.set_ylabel("Extra rupiah per kg, last week vs. 2 months before")
    ax.grid(axis="x", visible=False)
    ax.legend(frameon=False, fontsize=8.5, loc="upper right")
    ax.set_title(TITLE_CHAIN)
    fig.savefig(path)
    plt.close(fig)


def province_heatmap(prov: pd.DataFrame, foods: list[str], path) -> None:
    t = prov.pivot(index="region", columns="food", values="uplift")[foods]
    t = t.sort_values(foods[0], ascending=True)
    fig, ax = plt.subplots(figsize=(6, 10))
    lim = 0.16
    im = ax.imshow(t.to_numpy(), cmap=DIVERGING, vmin=-lim, vmax=lim, aspect="auto")
    ax.set_xticks(range(len(foods)), foods)
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(t)), t.index, fontsize=8.5)
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    for i in range(t.shape[0]):
        for j in range(t.shape[1]):
            v = t.iat[i, j]
            if np.isfinite(v):
                ax.text(
                    j,
                    i,
                    f"{v * 100:+.0f}",
                    ha="center",
                    va="center",
                    fontsize=7.5,
                    color="white" if abs(v) > 0.11 else INK,
                )
    cb = fig.colorbar(im, ax=ax, shrink=0.4, pad=0.02, format=lambda v, _: f"{v * 100:+.0f}%")
    cb.outline.set_visible(False)
    ax.set_title("Last-week retail price rise by province\n(%, average of 9 Lebarans)", pad=36)
    fig.savefig(path)
    plt.close(fig)
