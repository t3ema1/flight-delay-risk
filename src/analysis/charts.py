"""Shared chart style (matplotlib), following the project's dataviz rules:
fixed categorical order, one hue for magnitude, thin marks, hairline grid, text in ink colors, no dual axes.
"""
from __future__ import annotations

import os
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

FIG_DIR = Path(__file__).resolve().parents[2] / "reports" / "figures"

# Reference palette (validated, light mode). Categorical slots are used in this fixed order, never cycled.
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
BLUE_RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
ORDINAL_4 = ["#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]  # ordered tiers, lightest step >= 250 (2:1 contrast)
INK, INK_2, GRID, AXIS, MUTED = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#c9c9c9"
CRITICAL = "#dc3c3d"

plt.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans", "sans-serif"],
    "font.size": 10,
    "text.color": INK,
    "axes.labelcolor": INK_2,
    "axes.edgecolor": AXIS,
    "axes.linewidth": 0.8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
    "grid.color": GRID,
    "grid.linewidth": 0.8,
    "grid.linestyle": "-",
    "xtick.color": INK_2,
    "ytick.color": INK_2,
    "xtick.major.size": 0,
    "ytick.major.size": 0,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.titlepad": 24,
    "legend.frameon": False,
    "legend.fontsize": 9,
    "lines.linewidth": 2,
    "figure.dpi": 110,
    "savefig.dpi": 160,
    "savefig.bbox": "tight",
    "figure.facecolor": "white",
})


def new_figure(width: float = 8, height: float = 4.2):
    fig, ax = plt.subplots(figsize=(width, height))
    return fig, ax


def subtitle(ax, text: str) -> None:
    """Secondary-ink subtitle under the title."""
    ax.annotate(text, xy=(0, 1), xycoords="axes fraction", xytext=(0, 6), textcoords="offset points",
                color=INK_2, fontsize=9, va="bottom")


def save(fig, name: str, folder: Path = FIG_DIR) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.png"
    tmp = path.with_suffix(".tmp.png")
    fig.savefig(tmp)
    plt.close(fig)
    # On Windows a viewer or virus scan can briefly hold the old PNG open: render to a temp file, then retry the swap.
    for attempt in range(10):
        try:
            os.replace(tmp, path)
            return path
        except OSError:
            if attempt == 9:
                raise
            time.sleep(0.5)
    return path


def hbar(ax, labels, values, color=SERIES[0], highlight=None, fmt="{:.1f}%", label_values=True):
    """Thin horizontal bars, largest at top. `highlight` = set of labels drawn in color, the rest muted."""
    y = range(len(labels))
    colors = [color if (highlight is None or lab in highlight) else MUTED for lab in labels]
    ax.barh(list(y), values, height=0.62, color=colors, edgecolor="white", linewidth=2)
    ax.set_yticks(list(y), labels)
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    if label_values:
        vmax = max(values) if len(values) else 0
        for yi, v in zip(y, values):
            ax.text(v + vmax * 0.01, yi, fmt.format(v), va="center", fontsize=8.5, color=INK_2)
