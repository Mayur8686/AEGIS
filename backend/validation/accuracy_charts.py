"""Accuracy charts for the AEGIS flood-scoring model.

Every number here is transcribed from ``backend/validation/RESULTS.md`` (which is
itself produced by ``backtest.py --spatial --tune``). Nothing is invented and
nothing is smoothed: the charts are chosen to show *where the model fails*, not
to flatter it.

Usage:
    cd backend && .venv/bin/python validation/accuracy_charts.py
    -> writes docs/accuracy/*.png

Requires matplotlib (dev-only dependency; not in requirements.txt because the
server never imports it).
"""

from __future__ import annotations

import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parents[2] / "docs" / "accuracy"
OUT.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------------------------------- #
# Data — RESULTS.md §3 (Bangladesh, shipped weights 0.35/0.25/0.20/0.20, 70/30)
# --------------------------------------------------------------------------- #

EVENTS = ["1998-07", "2004-09", "2011-08", "1997-06", "2005-08", "1956-06", "2009-10"]
SHORT = [
    "1998-07\nGreat Flood",
    "2004-09",
    "2011-08",
    "1997-06\nlocalized",
    "2005-08",
    "1956-06",
    "2009-10\ndry control",
]
ZONES = [32, 32, 33, 32, 32, 16, 33]
FLOODED = [29, 28, 30, 9, 19, 14, 1]
PRECISION = [1.000, 0.800, 1.000, 0.600, 1.000, 1.000, 0.000]
RECALL = [0.172, 0.143, 0.167, 0.333, 0.263, 0.357, 0.000]
SPEARMAN = [0.168, 0.276, 0.421, 0.335, 0.541, 0.205, 0.056]

# §3 spatial variant (same weights, per-zone forcing)
PRECISION_SPATIAL = [1.000, 1.000, 1.000, 0.800, 1.000, 1.000, 0.000]
SPEARMAN_SPATIAL = [0.284, 0.327, 0.498, 0.440, 0.686, 0.410, 0.111]

# §4 weight tuning (in-sample)
TUNE = [
    ("shipped\n0.30/0.25/0.20", 0.771, 0.205, 0.286),
    ("0.40 hist\n0.35 prox", 0.800, 0.348, 0.415),
    ("0.50 hist\n0.25 prox", 0.800, 0.348, 0.388),
    ("0.50 hist\n0.35 prox", 0.800, 0.348, 0.427),
]

# Palette from the app's own tokens
INK = "#EDEDE6"
MUTED = "#8A8A85"
RED = "#E8542A"
AMBER = "#f8b11e"
GREEN = "#22c55e"
PANEL = "#111110"

plt.rcParams.update(
    {
        "figure.facecolor": "#0A0A0A",
        "axes.facecolor": PANEL,
        "axes.edgecolor": "#2A2A26",
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "font.family": "DejaVu Sans",
        "font.size": 9,
        "axes.grid": True,
        "grid.color": "#222220",
        "grid.linewidth": 0.6,
    }
)


def _title(ax, main: str, sub: str | None = None) -> None:
    """Title above the axes, subtitle (if any) directly under the title.

    The two are separated in *points*, not axes-fraction: using y=1.02 for the
    subtitle put it on top of the title, which is what made the first render
    unreadable.
    """
    if sub:
        ax.set_title(main, color=INK, fontsize=11, fontweight="bold", loc="left", pad=24)
        ax.text(
            0.0, 1.008, sub, transform=ax.transAxes,
            color=MUTED, fontsize=7.5, va="bottom", ha="left",
        )
    else:
        ax.set_title(main, color=INK, fontsize=11, fontweight="bold", loc="left", pad=10)


def chart_precision_recall() -> pathlib.Path:
    """The core problem: precision is high, recall is ~20%."""
    fig, ax = plt.subplots(figsize=(10, 5.2))
    x = range(len(EVENTS))
    w = 0.38
    bars_p = ax.bar([i - w / 2 for i in x], PRECISION, w, label="precision@5", color=RED)
    bars_r = ax.bar([i - w / 2 + w for i in x], RECALL, w, label="recall@5", color=AMBER)

    for bars in (bars_p, bars_r):
        for b in bars:
            h = b.get_height()
            ax.text(
                b.get_x() + b.get_width() / 2, h + 0.015, f"{h:.2f}",
                ha="center", va="bottom", fontsize=7.5, color=INK,
            )

    ax.axhline(0.771, color=RED, ls="--", lw=1, alpha=0.55)
    ax.text(len(EVENTS) - 0.45, 0.80, "mean precision 0.771", color=RED, fontsize=7.5, ha="right")
    ax.axhline(0.205, color=AMBER, ls="--", lw=1, alpha=0.55)
    ax.text(len(EVENTS) - 0.4, 0.225, "mean recall 0.205", color=AMBER, fontsize=7.5, ha="right")

    ax.set_xticks(list(x))
    ax.set_xticklabels(SHORT, fontsize=7.5)
    ax.set_ylim(0, 1.30)
    ax.set_ylabel("score")
    _title(
        ax,
        "Precision is flattering; recall is the honest number",
        "Bangladesh stations, shipped weights — mean recall 0.205: it finds ~1 in 5 of the zones that actually flooded",
    )
    ax.legend(
        frameon=False, loc="upper center", ncol=2, fontsize=8.5,
        bbox_to_anchor=(0.5, 1.02),
    )
    fig.text(
        0.005, 0.005,
        "Source: backend/validation/RESULTS.md §3. High precision on 29–30/33-zone floods is near-trivial — almost any pick is a hit.",
        color=MUTED, fontsize=6.5,
    )
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    p = OUT / "01_precision_vs_recall.png"
    fig.savefig(p, dpi=160, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def chart_static_ranking() -> pathlib.Path:
    """The failure that explains everything: the top-5 barely changes."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.6), width_ratios=[1, 1.1])

    # Left: how many zones flooded per event — context for the right panel.
    colors = [RED if f / z > 0.5 else (AMBER if f / z > 0.2 else GREEN)
              for f, z in zip(FLOODED, ZONES)]
    ax1.bar(range(len(EVENTS)), [f / z for f, z in zip(FLOODED, ZONES)], color=colors)
    for i, (f, z) in enumerate(zip(FLOODED, ZONES)):
        ax1.text(i, f / z + 0.02, f"{f}/{z}", ha="center", fontsize=7.5, color=INK)
    ax1.set_xticks(range(len(EVENTS)))
    ax1.set_xticklabels(EVENTS, fontsize=7.5)
    ax1.set_ylim(0, 1.05)
    ax1.set_ylabel("fraction of stations flooded")
    _title(ax1, "How much actually flooded", "2009-10 is the control: 1 of 33")

    # Right: precision on the same events, with the control called out.
    prec_colors = [GREEN if p >= 0.99 else (AMBER if p > 0 else RED) for p in PRECISION]
    ax2.bar(range(len(EVENTS)), PRECISION, color=prec_colors)
    # Headroom so the callout sits above the bars instead of across them.
    ax2.set_ylim(0, 1.48)
    ax2.annotate(
        "0.00 — called a quiet month 'at risk'\nas confidently as a real flood",
        xy=(6, 0.05), xytext=(3.0, 1.16),
        color=RED, fontsize=7.8, ha="left",
        arrowprops=dict(arrowstyle="->", color=RED, lw=1.1,
                        connectionstyle="arc3,rad=-0.18"),
    )
    ax2.set_xticks(range(len(EVENTS)))
    ax2.set_xticklabels([e for e in EVENTS], fontsize=7.5)
    ax2.set_ylabel("precision@5")
    _title(ax2, "…but the prediction barely reacts", "Same top-5 in 6 of 7 events")

    fig.suptitle(
        "The model has no flood/no-flood threshold — ranking is fixed by terrain + history",
        color=INK, fontsize=11, fontweight="bold", x=0.006, ha="left", y=0.99,
    )
    fig.text(
        0.005, 0.005,
        "Source: RESULTS.md §3. Mitigation: prompt 14's validation is disclosed in LIMITATIONS.md, and AEGIS ships a mandatory human approval gate.",
        color=MUTED, fontsize=6.5,
    )
    fig.tight_layout(rect=(0, 0.03, 1, 0.94))
    p = OUT / "02_static_ranking_failure.png"
    fig.savefig(p, dpi=160, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def chart_spatial_lift() -> pathlib.Path:
    """The cheapest real improvement: per-zone forcing."""
    fig, ax = plt.subplots(figsize=(9, 4.8))
    x = range(len(EVENTS))
    w = 0.38
    ax.bar([i - w / 2 for i in x], PRECISION, w, label="precision@5 — shipped (uniform)", color=MUTED)
    ax.bar([i - w / 2 + w for i in x], PRECISION_SPATIAL, w, label="precision@5 — per-zone forcing", color=GREEN)

    for i in x:
        d = PRECISION_SPATIAL[i] - PRECISION[i]
        if d > 0:
            ax.text(i, max(PRECISION[i], PRECISION_SPATIAL[i]) + 0.03, f"+{d:.1f}",
                    ha="center", color=GREEN, fontsize=8, fontweight="bold")

    ax.set_xticks(list(x))
    ax.set_xticklabels(SHORT, fontsize=7)
    ax.set_ylim(0, 1.28)
    ax.set_ylabel("precision@5")
    _title(
        ax,
        "Feeding per-zone rainfall/river values is worth more than any reweighting",
        "mean precision 0.771 → 0.829, mean Spearman 0.286 → 0.394 (same weights)",
    )
    ax.legend(frameon=False, fontsize=8.5, loc="upper center", ncol=2,
              bbox_to_anchor=(0.5, 1.02))
    fig.text(
        0.005, 0.005,
        "Source: RESULTS.md §3 spatial variant. Note the dry control stays at 0.00 — spatial inputs do not fix the missing threshold.",
        color=MUTED, fontsize=6.5,
    )
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    p = OUT / "03_spatial_lift.png"
    fig.savefig(p, dpi=160, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def chart_tuning_ceiling() -> pathlib.Path:
    """Why weight tuning was deliberately not adopted."""
    fig, ax = plt.subplots(figsize=(9, 4.4))
    labels = [t[0] for t in TUNE]
    prec = [t[1] for t in TUNE]
    rec = [t[2] for t in TUNE]
    x = range(len(TUNE))
    w = 0.36
    ax.bar([i - w / 2 for i in x], prec, w, color=RED, label="mean precision@5")
    ax.bar([i - w / 2 + w for i in x], rec, w, color=AMBER, label="mean recall@5")
    for i in x:
        ax.text(i - w / 2, prec[i] + 0.015, f"{prec[i]:.3f}", ha="center", fontsize=7.5, color=INK)
        ax.text(i - w / 2 + w, rec[i] + 0.015, f"{rec[i]:.3f}", ha="center", fontsize=7.5, color=INK)
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, fontsize=7.5)
    ax.set_ylim(0, 1.0)
    ax.set_ylabel("mean score")
    _title(ax,
           "Tuning buys +0.03 precision and nothing structural",
           "IN-SAMPLE — overfits these 7 events; control event stays 0.00 under every config")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.text(0.005, 0.005,
             "Source: RESULTS.md §4. Deliberate decision: the weight change was NOT shipped.",
             color=MUTED, fontsize=6.5)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    p = OUT / "04_tuning_ceiling.png"
    fig.savefig(p, dpi=160, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def chart_spearman() -> pathlib.Path:
    """Rank correlation — the weakest, most honest single metric."""
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.plot(EVENTS, SPEARMAN, "o-", color=RED, lw=1.6, ms=7, label="shipped (uniform)")
    ax.plot(EVENTS, SPEARMAN_SPATIAL, "s--", color=GREEN, lw=1.4, ms=6, label="per-zone forcing")
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.axhline(0.286, color=RED, ls=":", lw=1, alpha=0.6)
    ax.text(6.02, 0.30, "mean 0.286", color=RED, fontsize=7.5, ha="right")
    ax.set_ylim(-0.05, 0.75)
    ax.set_ylabel("Spearman ρ (predicted vs actual)")
    ax.set_xticks(range(len(EVENTS)))
    ax.set_xticklabels(EVENTS, fontsize=7.5)
    _title(ax, "Rank correlation with the actual outcome is weak everywhere",
           "mean ρ 0.286 — 'weak positive'; 0.541 is the best single event")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    fig.text(0.005, 0.005,
             "Source: RESULTS.md §3. ρ < 0.3 is conventionally 'weak' association.",
             color=MUTED, fontsize=6.5)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    p = OUT / "05_spearman.png"
    fig.savefig(p, dpi=160, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def chart_summary_card() -> pathlib.Path:
    """One-panel summary: what the model is and is not good for."""
    fig = plt.figure(figsize=(12, 5.6))
    gs = fig.add_gridspec(
        2, 3, height_ratios=[0.16, 0.84], width_ratios=[1, 1, 1.35],
        hspace=0.42, wspace=0.26,
    )

    # Header row spanning all columns: title + subtitle, on their own lines so
    # they cannot collide with the panel titles.
    header = fig.add_subplot(gs[0, :])
    header.axis("off")
    header.text(0.0, 0.72, "AEGIS flood model — measured accuracy, not claimed accuracy",
                color=INK, fontsize=14, fontweight="bold", va="center")
    header.text(0.0, 0.18,
                "Bangladesh stations, 1948–2013 · 20,544 monthly records · 33 real stations · 7 flood events",
                color=MUTED, fontsize=8.5, va="center")

    # 1. Means
    ax = fig.add_subplot(gs[1, 0])
    metrics = ["precision@5", "recall@5", "Spearman ρ"]
    values = [0.771, 0.205, 0.286]
    ax.bar(metrics, values, color=[GREEN, RED, AMBER])
    for i, v in enumerate(values):
        ax.text(i, v + 0.025, f"{v:.3f}", ha="center", fontsize=10, color=INK, fontweight="bold")
    ax.set_ylim(0, 1.0)
    _title(ax, "Means across 7 events")
    ax.tick_params(axis="x", labelsize=8, rotation=18)

    # 2. Recall per event — a histogram of 7 numbers hides which events were bad.
    ax2 = fig.add_subplot(gs[1, 1])
    order = sorted(range(len(RECALL)), key=lambda i: RECALL[i])
    ax2.barh([EVENTS[i] for i in order], [RECALL[i] for i in order], color=AMBER, height=0.62)
    for y, i in enumerate(order):
        ax2.text(RECALL[i] + 0.012, y, f"{RECALL[i]:.2f}", va="center", fontsize=8, color=INK)
    ax2.axvline(0.205, color=RED, ls="--", lw=1.1)
    ax2.set_xlim(0, 0.46)
    ax2.tick_params(axis="y", labelsize=7.5)
    ax2.set_xlabel("recall@5", fontsize=8)
    _title(ax2, "Best recall is 0.36")

    # 3. Verdict
    ax3 = fig.add_subplot(gs[1, 2])
    ax3.axis("off")
    ax3.text(0.0, 1.0, "What the numbers license you to say", color=INK,
             fontsize=10.5, fontweight="bold", va="top")
    rows = [
        (GREEN, "✔", "Relative ranking of historically flood-prone zones"),
        (GREEN, "✔", "Explainable, deterministic, reproducible"),
        (RED, "✘", "Which specific zones flood this event (recall 0.21)"),
        (RED, "✘", "Flood vs no-flood (control event: precision 0.00)"),
        (RED, "✘", "Highland/reservoir flooding (Idukki 6th, Wayanad 14th)"),
        (RED, "✘", "Calibrated absolute probability (floor 0.315)"),
    ]
    y = 0.82
    for color, mark, text in rows:
        ax3.text(0.0, y, mark, color=color, fontsize=10, fontweight="bold", va="top")
        ax3.text(0.055, y, text, color=INK if mark == "✔" else MUTED, fontsize=8.2, va="top")
        y -= 0.145

    fig.text(0.005, 0.012,
             "Source: backend/validation/RESULTS.md §3 (Bangladesh) and §5 (Kerala 2018). "
             "Reproduce: python3 backend/validation/backtest.py --spatial --tune",
             color=MUTED, fontsize=6.8)
    p = OUT / "00_summary_card.png"
    fig.savefig(p, dpi=160, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)
    return p


def main() -> None:
    made = [
        chart_summary_card(),
        chart_precision_recall(),
        chart_static_ranking(),
        chart_spatial_lift(),
        chart_tuning_ceiling(),
        chart_spearman(),
    ]
    for p in made:
        print(f"wrote {p.relative_to(OUT.parents[1])}  ({p.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
