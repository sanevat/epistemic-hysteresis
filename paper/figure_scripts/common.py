"""Shared helpers for the paper figures (style, data loading, saving).

Principles enforced here:
* The unit of inference is the FAMILY (H4-H6) or the ITEM (H1/H2). Every CI on
  a figure is a 95% bootstrap over families/items (10,000 resamples, seed 0,
  the same routine as the frozen analyses: ``rich.h1_analysis._boot``).
  Probes, roles, replicates and cells are never treated as independent.
* Contrast estimates, CIs and p-values that the pre-registered analyses report
  are READ from their JSON outputs, never recomputed differently.
* Metric definitions come from ``rich.h5_analysis`` (family_metric), unchanged.
* Missing results are never filled in: a figure that needs data that do not
  exist is skipped and says so.
"""

from __future__ import annotations

import csv
import os
import json
import statistics
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib                                    # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt                      # noqa: E402

from epistemic_hysteresis.rich.h1_analysis import _boot   # noqa: E402

FIG = Path(os.environ.get("EH_FIG_DIR", ROOT / "paper" / "figures"))        # override only for dry tests
DATA = Path(os.environ.get("EH_FIGDATA_DIR", ROOT / "paper" / "figure_data"))
RES = ROOT / "results"

# ACL/TACL page geometry (inches)
COL = 3.25        # single column
FULL = 6.75       # full width

# Okabe-Ito colour-blind-safe palette
OI = {"black": "#000000", "orange": "#E69F00", "sky": "#56B4E9", "green": "#009E73",
      "yellow": "#F0E442", "blue": "#0072B2", "vermillion": "#D55E00", "purple": "#CC79A7",
      "grey": "#8C8C8C"}
METHOD_COLOR = {"S0": OI["grey"], "U": OI["sky"], "C": OI["blue"], "E": OI["purple"],
                "A1": OI["orange"], "A2": OI["yellow"], "A3": OI["green"], "A4": OI["vermillion"],
                "PAER": OI["black"]}
METHOD_LABEL = {"S0": "S0 standard", "U": "U uncertainty", "C": "C checklist", "E": "E hint",
                "A1": "A1 no ledger", "A2": "A2 no histories", "A3": "A3 no flags", "A4": "A4 ledger only",
                "PAER": "PAER"}
MODEL_COLOR = {"claude": OI["orange"], "gpt_astra": OI["blue"]}
MODEL_LABEL = {"claude": "Claude Sonnet 5.5", "gpt_astra": "GPT-6 Astra"}


def style() -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8,
        "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7, "legend.frameon": False,
        "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6,
        "xtick.major.width": 0.6, "ytick.major.width": 0.6, "lines.linewidth": 1.0,
        "errorbar.capsize": 2, "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
        "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none", "figure.dpi": 100})


def save(fig, name: str) -> List[str]:
    FIG.mkdir(parents=True, exist_ok=True)
    out = []
    rel = lambda p: str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p)
    for ext, kw in (("pdf", {}), ("svg", {}), ("png", {"dpi": 400})):
        p = FIG / f"{name}.{ext}"
        fig.savefig(p, metadata={"Date": None} if ext == "svg" else ({"CreationDate": None} if ext == "pdf" else None),
                    **kw)
        out.append(rel(p))
    plt.close(fig)
    return out


def write_csv(name: str, rows: Sequence[dict]) -> str:
    DATA.mkdir(parents=True, exist_ok=True)
    p = DATA / f"{name}.csv"
    keys: List[str] = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with open(p, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in keys})
    return str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p)


def jload(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def jsonl(paths: Iterable[str]) -> List[dict]:
    out = []
    for p in paths:
        fp = ROOT / p
        if fp.exists():
            out += [json.loads(l) for l in fp.read_text(encoding="utf-8").splitlines() if l.strip()]
    return out


def exists(*paths: str) -> bool:
    return all((ROOT / p).exists() for p in paths)


def mean_ci(xs: Sequence[Optional[float]]) -> dict:
    """Family-level mean and 95% family bootstrap CI (frozen routine)."""
    v = [x for x in xs if x is not None]
    if not v:
        return {"n": 0, "mean": None, "lo": None, "hi": None}
    lo, hi = _boot(v)
    return {"n": len(v), "mean": statistics.fmean(v), "lo": lo, "hi": hi}


def contrast_row(label: str, s: dict, **extra) -> dict:
    """Row from a frozen-analysis summary dict (mean, ci95_item_bootstrap, p)."""
    lo, hi = s["ci95_item_bootstrap"]
    return {"contrast": label, "mean": s["mean"], "lo": lo, "hi": hi, "n_units": s["n_items"],
            "p_signflip_two_sided": s.get("p_signflip_two_sided"), **extra}


def errbar_h(ax, y, row, color, marker="o", ms=4, label=None):
    m, lo, hi = row["mean"], row["lo"], row["hi"]
    ax.errorbar([m], [y], xerr=[[m - lo], [hi - m]], fmt=marker, color=color, ms=ms, lw=1.0,
                capsize=2, label=label, zorder=3)


def panel_label(ax, s: str) -> None:
    """Move the panel title to the left and prefix it with a bold-free '(s)' letter."""
    t = ax.get_title()
    ax.set_title("")
    ax.set_title(f"({s}) {t}", loc="left")
