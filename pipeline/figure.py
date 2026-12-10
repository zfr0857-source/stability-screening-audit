from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import colors as mcolors

INK = "#24343D"
MUTED = "#8A99A2"
PAPER = "#F5EFE8"
THRESHOLD = "#B39A82"

GROUPS = [
    ("label", "LABEL CONTRACT"),
    ("uncertainty", "UNCERTAINTY PROPAGATION"),
    ("pool", "POOL RESTRICTION"),
]
COLORS = {"label": "#1E3D4A", "uncertainty": "#4F7280", "pool": "#8A6957"}


def _tint(hex_color, alpha):
    red, green, blue = mcolors.to_rgb(hex_color)
    return red, green, blue, alpha


def _layout(values):
    rows, headers = [], []
    y = 7.4
    for index, (key, title) in enumerate(GROUPS):
        if index > 0:
            y -= 0.6
        headers.append((title, y + 0.55, key))
        for _, row in values[values["group"] == key].iterrows():
            rows.append((row, y))
            y -= 0.8
    return rows, headers


def render(values, out_png, out_svg=None):
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
        "font.size": 8,
        "axes.linewidth": 0.8,
        "axes.edgecolor": "#C6CDD2",
        "xtick.major.width": 0.7,
        "xtick.major.size": 2.8,
        "xtick.color": "#8C9AA3",
        "xtick.labelcolor": "#4F5F69",
        "text.color": INK,
        "svg.fonttype": "none",
    })

    rows, headers = _layout(values)
    fig = plt.figure(figsize=(6.6, 4.05), dpi=400)
    fig.patch.set_facecolor("white")
    ax = fig.add_axes([0.345, 0.125, 0.425, 0.785])
    ax.set_facecolor("white")
    ax.set_xlim(0.85, 4.35)
    ax.set_ylim(0.80, 8.60)

    for x in (2, 3, 4):
        ax.axvline(x, color="#EDF0F2", lw=0.7, zorder=0)
    ax.axvspan(0.85, 1.0, color=PAPER, zorder=0)
    ax.axvline(1.0, color=THRESHOLD, lw=0.8, ls=(0, (4, 3)), zorder=1)
    ax.text(1.03, 0.95, "practical threshold (+1)", color="#A68B76",
            fontsize=6.3, va="center", ha="left", zorder=4)

    for title, y, key in headers:
        ax.text(-0.015, y, title, transform=ax.get_yaxis_transform(),
                ha="right", va="center", fontsize=6.5,
                color=_tint(COLORS[key], 0.85), clip_on=False)

    ax.text(-0.015, 8.32, "CONTRACT / POOL", transform=ax.get_yaxis_transform(),
            ha="right", va="center", fontsize=6.2, color=MUTED, clip_on=False)
    ax.text(1.02, 8.32, "Δ HIT@10  [95% CI]", transform=ax.get_yaxis_transform(),
            ha="left", va="center", fontsize=6.2, color=MUTED, clip_on=False)
    ax.text(1.36, 8.32, "N", transform=ax.get_yaxis_transform(),
            ha="left", va="center", fontsize=6.2, color=MUTED, clip_on=False)

    for row, y in rows:
        color = COLORS[row["group"]]
        delta, low, high = float(row["delta"]), float(row["lo"]), float(row["hi"])
        emphasized = row["label"] == "Historical L0"

        ax.plot([low, high], [y, y], color=_tint(color, 0.55), lw=1.5,
                solid_capstyle="round", zorder=2)
        for x in (low, high):
            ax.plot([x, x], [y - 0.095, y + 0.095],
                    color=_tint(color, 0.75), lw=0.9, zorder=2)
        ax.plot(delta, y, "o", ms=7.8 if emphasized else 6.2,
                mfc=color, mec="white", mew=1.2 if emphasized else 0.8, zorder=3)

        ax.text(-0.015, y, row["label"], transform=ax.get_yaxis_transform(),
                ha="right", va="center", fontsize=8.8, color=INK, clip_on=False)
        ax.text(1.02, y, f"{delta:.2f}   [{low:.2f}, {high:.2f}]",
                transform=ax.get_yaxis_transform(), ha="left", va="center",
                fontsize=7.5, color=INK, clip_on=False)
        ax.text(1.36, y, f"{int(row['n'])}", transform=ax.get_yaxis_transform(),
                ha="left", va="center", fontsize=7.5, color="#5C6B74", clip_on=False)

    ax.set_yticks([])
    for side in ("left", "top", "right"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color("#C6CDD2")
    ax.set_xticks([1, 2, 3, 4])
    ax.tick_params(axis="x", pad=3)
    ax.set_xlabel("Δ Hit@10 relative to label-specific random expectation",
                  fontsize=8.2, color="#3A4A54", labelpad=7)
    ax.xaxis.set_label_coords(0.5, -0.10)

    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=400, facecolor="white",
                bbox_inches="tight", pad_inches=0.02)
    if out_svg is not None:
        out_svg = Path(out_svg)
        out_svg.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out_svg, facecolor="white",
                    bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    return out_png
