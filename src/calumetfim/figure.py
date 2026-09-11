# Copyright (c) 2026 Martial Systems LLC
"""2x2 fixture panel, plus the live empty-overlap stop schematic."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

import numpy as np

from calumetfim.claims import require_clean
from calumetfim.config import (
    FLOOD_GRIDID,
    GAGE_MUNSTER,
    HUC8_HAND,
    HUC8_LIBRARY,
    P_DEFINITION,
    P_HEADLINE_T,
    SFHA_CODES,
    SIR,
    WET_WET,
)
from calumetfim.errors import GateError

STOP_FIG_NAME = "huc_stop.png"


def write_four_panel(
    dest: Path,
    *,
    wet: np.ndarray,
    usgs: np.ndarray,
    zone: np.ndarray,
    p_cal: np.ndarray,
    drain_to_reach: np.ndarray,
    title: str,
    subtitle: str,
    footer: str,
    hand_caption: str,
    usgs_caption: str,
) -> Path:
    require_clean(title, source="figure_title")
    require_clean(subtitle, source="figure_subtitle")
    require_clean(footer, source="figure_footer")
    require_clean(hand_caption, source="figure_hand")
    require_clean(usgs_caption, source="figure_usgs")
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    drain = np.asarray(drain_to_reach, dtype=bool)
    if not drain.any() or int(drain.sum()) == drain.size:
        raise GateError("figure refuses a HUC-wide reach mask")
    sfha = np.isin(zone, list(SFHA_CODES)).astype(float)
    p = np.asarray(p_cal, dtype=np.float64)
    p_hi = np.where(np.isfinite(p) & (p >= P_HEADLINE_T), 1.0, 0.0)
    hand = (np.asarray(wet) == WET_WET).astype(float)
    lib = (np.asarray(usgs) == WET_WET).astype(float)
    for arr in (sfha, p_hi, hand, lib):
        arr[~drain] = np.nan
    fig, axes = plt.subplots(2, 2, figsize=(9.6, 9.2))
    panels = (
        (axes[0, 0], sfha, "FEMA SFHA: floodway ∪ SFHA", "viridis"),
        (
            axes[0, 1],
            p_hi,
            f"{P_DEFINITION} >= {P_HEADLINE_T}: map-completion",
            "plasma",
        ),
        (axes[1, 0], hand, hand_caption, "cividis"),
        (axes[1, 1], lib, usgs_caption, "cividis"),
    )
    for ax, data, lab, cmap in panels:
        require_clean(lab, source="figure_panel")
        ax.imshow(data, origin="upper", cmap=cmap, vmin=0.0, vmax=1.0)
        ax.set_title(lab, fontsize=8)
        ax.set_xticks([])
        ax.set_yticks([])
    fig.suptitle(title, fontsize=11)
    fig.text(0.5, 0.905, subtitle, ha="center", fontsize=8)
    fig.subplots_adjust(bottom=0.14, top=0.85, hspace=0.18, wspace=0.08)
    fig.text(0.5, 0.055, footer, ha="center", fontsize=7)
    fig.text(0.5, 0.02, f"SIR {SIR}. Not a FIRM.", ha="center", fontsize=7.5)
    dest.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(dest, dpi=120)
    plt.close(fig)
    return dest


def flood_copy(*, iou: float, leftover: str) -> tuple[str, str, str, str, str]:
    del iou
    title = (
        f"{GAGE_MUNSTER} window: HAND vs USGS SIR {SIR} GRIDID {FLOOD_GRIDID}"
    )
    subtitle = (
        "Munster to South Holland clip. USGS is Dunn/Straub/Manaster 2020, "
        "not a FIRM. P is map-completion, not water at 16.32 ft."
    )
    footer = leftover
    hand_cap = "HAND wet: bathtub at published Munster WSE for GRIDID 11"
    usgs_cap = "USGS library polygon GRIDID 11 (South Holland 16.32 ft)"
    require_clean(title, source="flood_title")
    return title, subtitle, footer, hand_cap, usgs_cap


def _n_hand_finite(report: Mapping[str, Any]) -> int:
    window = report.get("window") or {}
    if isinstance(window, Mapping) and "n_hand_finite" in window:
        return int(window["n_hand_finite"])
    return int(report.get("n_hand_finite") or 0)


def stop_copy(report: Mapping[str, Any]) -> tuple[str, str, str, str, str]:
    huc_hand = str(report.get("huc8_hand") or HUC8_HAND)
    huc_lib = str(report.get("huc8_library") or HUC8_LIBRARY)
    n_hand = _n_hand_finite(report)
    title = "Two HUCs do not overlap. Stop."
    hand_lab = f"{huc_hand} HAND"
    lib_lab = f"{huc_lib} library"
    n_line = f"finite HAND cells on window: {n_hand}"
    footer = "Stop. Not a FIRM."
    for source, text in (
        ("stop_title", title),
        ("stop_hand", hand_lab),
        ("stop_lib", lib_lab),
        ("stop_n", n_line),
        ("stop_footer", footer),
    ):
        require_clean(text, source=source)
    return title, hand_lab, lib_lab, n_line, footer


def write_stop_schematic(dest: Path, report: Mapping[str, Any]) -> Path:
    """Boxes only. Needs Stage A JSON. No rasters."""
    n_hand = _n_hand_finite(report)
    empty = bool(report.get("overlap_empty"))
    if not empty and n_hand != 0:
        raise GateError("stop schematic is for empty overlap")
    title, hand_lab, lib_lab, n_line, footer = stop_copy(report)
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.axis("off")
    ax.set_title(title, fontsize=12, pad=8)
    hand_box = FancyBboxPatch(
        (0.5, 1.8),
        3.6,
        2.4,
        boxstyle="round,pad=0.08,rounding_size=0.15",
        facecolor="#c6dbef",
        edgecolor="#08519c",
        linewidth=1.6,
    )
    lib_box = FancyBboxPatch(
        (5.9, 1.8),
        3.6,
        2.4,
        boxstyle="round,pad=0.08,rounding_size=0.15",
        facecolor="#fdd0a2",
        edgecolor="#d94801",
        linewidth=1.6,
    )
    ax.add_patch(hand_box)
    ax.add_patch(lib_box)
    ax.text(2.3, 3.2, hand_lab, ha="center", va="center", fontsize=11)
    ax.text(7.7, 3.2, lib_lab, ha="center", va="center", fontsize=11)
    ax.annotate(
        "",
        xy=(5.8, 3.0),
        xytext=(4.2, 3.0),
        arrowprops={"arrowstyle": "<->", "color": "#333333", "lw": 1.4},
    )
    gap = "no overlap"
    require_clean(gap, source="stop_gap")
    ax.text(5.0, 3.55, gap, ha="center", va="bottom", fontsize=9)
    ax.text(5.0, 1.15, n_line, ha="center", va="center", fontsize=12, fontweight="bold")
    ax.text(5.0, 0.45, footer, ha="center", va="center", fontsize=10)
    dest.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(dest, dpi=120)
    plt.close(fig)
    return dest


def restamp_stop_schematic(
    stage_a_path: Path, dest: Path | None = None
) -> Path:
    report = json.loads(stage_a_path.read_text(encoding="utf-8"))
    out = dest if dest is not None else stage_a_path.parent / STOP_FIG_NAME
    return write_stop_schematic(out, report)
