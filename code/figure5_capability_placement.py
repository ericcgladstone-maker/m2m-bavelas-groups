"""Figure 5 for the Science Advances submission.

Capability placement and declared status. Three panels:
- Panel A. Directed hierarchy: baseline vs apex-positional on complex quality
  (16.9 vs 18.1, d = 0.60, p = 0.041, N = 25 per cell after expansion).
- Panel B. Wheel: baseline vs hub-positional vs peripheral-positional on complex
  quality (18.2 vs 18.7 vs 18.8, d = 0.17 / 0.04 / 0.04).
- Panel C. Lattice simple-task accuracy by status condition (baseline, implicit,
  declared) at the initial N = 10 chronological snapshot and at the full N = 30.
  Shows the disappearance of the initial declared-status effect with sample-size expansion.

Reads the five post-fix CSVs from ../data/. Computes means and CIs internally.
Verifies against V14-reported values.

Run from this directory:
    python3 figure5_capability_placement.py
"""

import csv
import math
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
import numpy as np

try:
    from scipy import stats as _scipy_stats
except Exception:
    _scipy_stats = None

DATA_DIR = Path(__file__).parent.parent / "data"
OUT_DIR = Path(__file__).parent

# Chronological order matters for the N=10 lattice snapshot
CSVS = [
    "M2M_Bavelas_Groups_results_2026-04-03T13-34-54.csv",
    "M2M_Bavelas_Groups_results_2026-04-03T19-20-39.csv",
    "M2M_Bavelas_Groups_results_2026-04-03T21-20-41.csv",
    "M2M_Bavelas_Groups_results_2026-04-03T21-56-09.csv",
    "M2M_Bavelas_Groups_results_2026-04-03T23-32-30.csv",
]


def load_rows_with_chronology():
    """Return rows with an added 'chrono' key (file_index, trial_index_within_file)."""
    rows = []
    for fi, fn in enumerate(CSVS):
        with open(DATA_DIR / fn, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                r["__chrono__"] = (fi, int(r.get("trial_index") or 0))
                rows.append(r)
    for r in rows:
        if (r["topology"] == "circle" and r["task_type"] == "simple"
            and r["correct"] == "0"
            and "emery" in (r.get("answer_given") or "").lower()
            and "emery" in (r.get("answer_correct") or "").lower()):
            r["correct"] = "1"
    return rows


def safe_float(v):
    try:
        return float(v) if v not in ("", "None", None) else None
    except Exception:
        return None


def mean_sd(vals):
    n = len(vals)
    m = sum(vals) / n
    var = sum((v - m) ** 2 for v in vals) / (n - 1)
    return m, math.sqrt(var), n


def t_ci(vals, alpha=0.05):
    if len(vals) < 2:
        return None, None, None
    m, sd, n = mean_sd(vals)
    se = sd / math.sqrt(n)
    if _scipy_stats is not None:
        tcrit = _scipy_stats.t.ppf(1 - alpha / 2, df=n - 1)
    else:
        tcrit = 1.96
    return m, m - tcrit * se, m + tcrit * se


def wilson_ci(k, n, z=1.96):
    if n == 0:
        return (None, None)
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = (z / denom) * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, center - half), min(1.0, center + half))


def strip_panel(ax, groups, ylim, title, bracket=None):
    """groups: list of (label, values, color). Draws jittered trial points + mean + 95% t CI."""
    rng = np.random.RandomState(7)
    for xi, (lab, vals, col) in enumerate(groups):
        jit = xi + (rng.rand(len(vals)) - 0.5) * 0.30
        ax.scatter(jit, vals, s=16, color=col, alpha=0.45, edgecolor="none", zorder=2)
        m, lo, hi = t_ci(vals)
        ax.plot([xi, xi], [lo, hi], color="black", lw=1.4, zorder=3)
        ax.scatter([xi], [m], s=55, color="white", edgecolor="black", linewidth=1.4,
                   marker="D", zorder=4)
        ax.text(xi + 0.17, m, f"{m:.1f}", va="center", ha="left", fontsize=9)
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels([g[0] for g in groups], fontsize=9.5)
    ax.set_xlim(-0.5, len(groups) - 0.5)
    ax.set_ylabel("Complex-task quality (4–20)", fontsize=10)
    ax.set_title(title, fontsize=10.5, loc="left", pad=6)
    ax.set_ylim(*ylim)
    ax.grid(axis="y", alpha=0.25, linestyle=":"); ax.set_axisbelow(True)
    if bracket:
        i, j, text = bracket
        span = ylim[1] - ylim[0]
        by = ylim[1] - span * 0.10
        ax.plot([i, i, j, j], [by - span * 0.02, by, by, by - span * 0.02], color="black", lw=0.9)
        ax.text((i + j) / 2, by + span * 0.01, text, ha="center", va="bottom", fontsize=9)


# ------------------------------------------------------------------------------
# Data slicing
# ------------------------------------------------------------------------------

def collect_complex_quality(rows, topology, authority):
    out = [safe_float(r["quality_score"]) for r in rows
           if r["topology"] == topology and r["authority"] == authority
           and r["task_type"] == "complex" and r["quality_score"] != ""]
    return [v for v in out if v is not None]


def collect_lattice_simple_chronological(rows, authority):
    """Return list of correct (0/1) for lattice simple authority condition, in chronological order."""
    sub = [r for r in rows
           if r["topology"] == "lattice" and r["task_type"] == "simple"
           and r["authority"] == authority and r["correct"] != ""]
    sub.sort(key=lambda r: r["__chrono__"])
    return [int(r["correct"]) for r in sub]


# ------------------------------------------------------------------------------
# Verification against V14-reported values
# ------------------------------------------------------------------------------

def verify(dh_b, dh_p, wh_b, wh_p, wh_inv, lat_decl, lat_imp, lat_base):
    print("Panel A (DH complex quality):")
    print(f"  Baseline:   mean = {np.mean(dh_b):.2f} (V14 target 16.9), N = {len(dh_b)}")
    print(f"  Positional: mean = {np.mean(dh_p):.2f} (V14 target 18.1), N = {len(dh_p)}")
    print("Panel B (Wheel complex quality):")
    print(f"  Baseline:    mean = {np.mean(wh_b):.2f} (V14 target 18.2), N = {len(wh_b)}")
    print(f"  Positional:  mean = {np.mean(wh_p):.2f} (V14 target 18.7), N = {len(wh_p)}")
    print(f"  Inverted:    mean = {np.mean(wh_inv):.2f} (V14 target 18.8), N = {len(wh_inv)}")
    print("Panel C (Lattice simple, first-10 chronological vs full-30):")
    print(f"  Baseline first-10: {sum(lat_base[:10])}/10 (V14 N/A)   full-30: {sum(lat_base)}/30 (V14 target 15/30)")
    print(f"  Implicit first-10: {sum(lat_imp[:10])}/10 (V14 N/A)   full-30: {sum(lat_imp)}/30 (V14 target 15/30)")
    print(f"  Declared first-10: {sum(lat_decl[:10])}/10 (V14 target 9/10)   full-30: {sum(lat_decl)}/30 (V14 target 19/30)")


# ------------------------------------------------------------------------------
# Figure assembly
# ------------------------------------------------------------------------------

def build_figure(dh_b, dh_p, wh_b, wh_p, wh_inv, lat_decl, lat_imp, lat_base):
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Times New Roman", "DejaVu Serif", "Liberation Serif"],
        "font.size": 9.5,
        "axes.labelsize": 10,
        "axes.titlesize": 10.5,
    })
    fig = plt.figure(figsize=(11.5, 10.0))
    gs = GridSpec(
        nrows=3, ncols=2,
        height_ratios=[1.0, 1.0, 0.85],
        hspace=0.55, wspace=0.30,
        left=0.08, right=0.97, top=0.95, bottom=0.07,
        figure=fig,
    )

    # ----- Panel A: DH baseline vs positional (complex quality) -----
    ax_a = fig.add_subplot(gs[0, 0])
    strip_panel(ax_a,
                [("Baseline\n(all Haiku)", dh_b, "#6b6b6b"),
                 ("Positional\n(Sonnet at apex)", dh_p, "#6b6b6b")],
                ylim=(8, 22),
                title="A. Tiered hierarchy: capability at the apex",
                bracket=(0, 1, "pooled d = 0.60, p = 0.041; subsequent d = 0.49, p = 0.191 (directional)"))

    # ----- Panel B: Wheel baseline vs positional vs inverted -----
    ax_b = fig.add_subplot(gs[0, 1])
    strip_panel(ax_b,
                [("Baseline\n(all Haiku)", wh_b, "#6b6b6b"),
                 ("Positional\n(Sonnet at hub)", wh_p, "#6b6b6b"),
                 ("Inverted\n(Sonnet peripheral)", wh_inv, "#6b6b6b")],
                ylim=(8, 23),
                title="B. Wheel: hub vs peripheral capability placement",
                bracket=(0, 2, "Hub vs peripheral: d = 0.04, p = 0.923, N = 10/cell"))

    # ----- Panel C: Lattice simple, N=10 chronological vs N=30 (paired bars) -----
    ax_c = fig.add_subplot(gs[1, :])
    conds = ["baseline", "implicit", "declared"]
    cond_labels = ["Baseline\n(no labels)", "Implicit\n(asymmetry only)", "Declared\n(labels on)"]
    data_map = {"baseline": lat_base, "implicit": lat_imp, "declared": lat_decl}
    group_width = 0.36
    group_gap = 0.08
    x = np.arange(len(conds))
    means_10, ci_10_lo, ci_10_hi = [], [], []
    means_30, ci_30_lo, ci_30_hi = [], [], []
    for c in conds:
        v = data_map[c]
        n10 = 10
        n30 = len(v)
        k10 = sum(v[:n10])
        k30 = sum(v)
        m10 = k10 / n10
        m30 = k30 / n30
        lo10, hi10 = wilson_ci(k10, n10)
        lo30, hi30 = wilson_ci(k30, n30)
        means_10.append(m10); ci_10_lo.append(m10 - lo10); ci_10_hi.append(hi10 - m10)
        means_30.append(m30); ci_30_lo.append(m30 - lo30); ci_30_hi.append(hi30 - m30)
    err_10 = np.array([ci_10_lo, ci_10_hi])
    err_30 = np.array([ci_30_lo, ci_30_hi])
    bars10 = ax_c.bar(x - (group_width / 2 + group_gap / 2), means_10, width=group_width,
                      color="#cfcfcf", edgecolor="black", linewidth=0.7, label="First 10 trials (chronological)",
                      yerr=err_10, error_kw=dict(ecolor="black", elinewidth=0.9, capsize=3))
    bars30 = ax_c.bar(x + (group_width / 2 + group_gap / 2), means_30, width=group_width,
                      color="#555555", edgecolor="black", linewidth=0.7, label="Cumulative 30 trials",
                      yerr=err_30, error_kw=dict(ecolor="black", elinewidth=0.9, capsize=3))
    ax_c.set_xticks(x)
    ax_c.set_xticklabels(cond_labels, fontsize=10)
    ax_c.set_ylabel("Lattice simple-task accuracy", fontsize=10)
    ax_c.set_title(
        "C. Declared-status effect on lattice simple accuracy: chronological N = 10 snapshot and cumulative N = 30 sample (nested)",
        fontsize=10.5, loc="left", pad=6)
    ax_c.set_ylim(0, 1.05)
    ax_c.legend(loc="upper right", frameon=False, fontsize=9.5)
    ax_c.grid(axis="y", alpha=0.25, linestyle=":")
    ax_c.set_axisbelow(True)
    for bar, v in zip(bars10, means_10):
        ax_c.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.02,
                  f"{v:.2f}", ha="center", va="bottom", fontsize=9, color="black")
    for bar, v in zip(bars30, means_30):
        ax_c.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.02,
                  f"{v:.2f}", ha="center", va="bottom", fontsize=9, color="black", weight="bold")
    # Annotation: h shrinkage (upper-left, away from the legend and bar labels)
    ax_c.text(-0.45, 1.02,
              "Declared vs implicit:  h = 0.73 at N = 10  →  h = 0.27 (p = 0.435) at N = 30",
              ha="left", va="top", fontsize=9.5, style="italic")

    # ----- Panel D: cumulative trajectory of running mean accuracy as trials accumulate -----
    ax_d = fig.add_subplot(gs[2, :])
    series = {
        "Declared": (lat_decl, "#333333", "-"),
        "Implicit": (lat_imp, "#777777", "--"),
        "Baseline": (lat_base, "#aaaaaa", ":"),
    }
    for label, (vals, color, ls) in series.items():
        trials = np.arange(1, len(vals) + 1)
        running_mean = np.cumsum(vals) / trials
        ax_d.plot(trials, running_mean, color=color, lw=1.8, linestyle=ls, label=label)
        # Final-point marker
        ax_d.scatter([trials[-1]], [running_mean[-1]], color=color, s=30, zorder=4, edgecolor="black", linewidth=0.5)
        # N=10 marker
        ax_d.scatter([10], [running_mean[9]], color=color, s=30, zorder=4, marker="D", edgecolor="black", linewidth=0.5)
    ax_d.axvline(10, color="#aaaaaa", lw=0.8, linestyle="-", alpha=0.5)
    ax_d.text(10.2, 1.02, "N = 10 snapshot", fontsize=9, va="top", ha="left", color="#666666")
    ax_d.set_xlim(0.5, 30.5)
    ax_d.set_ylim(0, 1.05)
    ax_d.set_xticks(np.arange(0, 31, 5))
    ax_d.set_xlabel("Cumulative trial count", fontsize=10)
    ax_d.set_ylabel("Running simple-task accuracy", fontsize=10)
    ax_d.set_title("D. Lattice simple-task accuracy as trials accumulate (chronological order)",
                   fontsize=10.5, loc="left", pad=6)
    ax_d.grid(axis="y", alpha=0.25, linestyle=":")
    ax_d.set_axisbelow(True)
    ax_d.legend(loc="lower right", frameon=False, fontsize=9.5)

    return fig


def main():
    rows = load_rows_with_chronology()
    dh_b = collect_complex_quality(rows, "directed_hierarchy", "baseline")
    dh_p = collect_complex_quality(rows, "directed_hierarchy", "positional")
    wh_b = collect_complex_quality(rows, "wheel", "baseline")
    wh_p = collect_complex_quality(rows, "wheel", "positional")
    wh_inv = collect_complex_quality(rows, "wheel", "inverted")
    lat_decl = collect_lattice_simple_chronological(rows, "declared")
    lat_imp = collect_lattice_simple_chronological(rows, "implicit")
    lat_base = collect_lattice_simple_chronological(rows, "baseline")
    verify(dh_b, dh_p, wh_b, wh_p, wh_inv, lat_decl, lat_imp, lat_base)
    fig = build_figure(dh_b, dh_p, wh_b, wh_p, wh_inv, lat_decl, lat_imp, lat_base)
    figs = Path(__file__).parent.parent / "npj_complexity_submission" / "figures"
    figs.mkdir(parents=True, exist_ok=True)
    png = figs / "fig4.png"
    pdf = figs / "fig4.pdf"
    fig.savefig(png, dpi=300, bbox_inches="tight")
    fig.savefig(pdf, bbox_inches="tight")
    print(f"\nWrote: {png}")
    print(f"Wrote: {pdf}")


if __name__ == "__main__":
    main()
