"""
Figure 2 (npj Complexity) -- Baseline performance landscape.

Rehouses the accuracy + quality landscape that previously sat in Figure 1, and fixes the
bare-bar issue: binary simple-task accuracy is shown as a proportion with a 95% Wilson
interval (appropriate for a binomial), while continuous complex-task quality is shown as
trial-level observations (jittered points) with a mean and 95% t interval overlaid -- not
a bare bar. Topologies are ordered by the Figure 1 structural grouping (built-in
convergence, then distributed peer routing), NOT by observed accuracy.

Reads the five post-fix CSVs, baseline conditions only. Outputs fig2.{pdf,png}.
Run:  python3 analysis/figure2_baseline_landscape.py
"""
import csv, math
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
try:
    from scipy import stats as _stats
except Exception:
    _stats = None

DATA_DIR = Path(__file__).parent.parent / "data"
OUT_DIR = Path(__file__).parent.parent / "npj_complexity_submission" / "figures"
CSVS = [
    "M2M_Bavelas_Groups_results_2026-04-03T13-34-54.csv",
    "M2M_Bavelas_Groups_results_2026-04-03T19-20-39.csv",
    "M2M_Bavelas_Groups_results_2026-04-03T21-20-41.csv",
    "M2M_Bavelas_Groups_results_2026-04-03T21-56-09.csv",
    "M2M_Bavelas_Groups_results_2026-04-03T23-32-30.csv",
]
# Figure 1 grouping order (built-in convergence, then distributed peer routing)
ORDER = ["directed_hierarchy", "wheel", "lattice", "chain", "circle", "all_channel"]
LABEL = {"directed_hierarchy": "Tiered hierarchy", "wheel": "Wheel", "lattice": "Lattice",
         "chain": "Chain", "circle": "Circle", "all_channel": "All-channel"}
CONV = {"directed_hierarchy", "wheel", "lattice"}  # built-in convergence group

def load_rows():
    rows = []
    for fi, fn in enumerate(CSVS):
        with open(DATA_DIR / fn, newline="", encoding="utf-8") as fh:
            for j, r in enumerate(csv.DictReader(fh)):
                r["_chrono"] = (fi, int(r.get("trial_index") or j))
                rows.append(r)
    for r in rows:
        if (r["topology"] == "circle" and r["task_type"] == "simple" and r["correct"] == "0"
                and "emery" in (r.get("answer_given") or "").lower()
                and "emery" in (r.get("answer_correct") or "").lower()):
            r["correct"] = "1"
    return rows

def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = (z / d) * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0, c - h), min(1, c + h)

def t_ci(vals, a=0.05):
    n = len(vals); m = sum(vals) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in vals) / (n - 1))
    se = sd / math.sqrt(n)
    tc = _stats.t.ppf(1 - a / 2, df=n - 1) if _stats else 1.96
    return m, m - tc * se, m + tc * se

def build():
    rows = load_rows()
    # Balanced landscape: original baseline sweep, first 10 trials per cell (chronological).
    def first10(topo, task, col, cast):
        sub = [r for r in rows if r["topology"] == topo and r["task_type"] == task
               and r["authority"] == "baseline" and r.get(col) not in ("", "None", None)]
        sub.sort(key=lambda r: r["_chrono"])
        return [cast(r[col]) for r in sub[:10]]
    acc, qual = {}, {}
    for t in ORDER:
        s = first10(t, "simple", "correct", int)
        acc[t] = (sum(s), len(s))
        qual[t] = first10(t, "complex", "quality_score", float)

    plt.rcParams.update({"font.family": "serif",
                         "font.serif": ["Times New Roman", "DejaVu Serif", "Liberation Serif"],
                         "font.size": 10})
    fig = plt.figure(figsize=(11.5, 5.2))
    gs = GridSpec(1, 2, wspace=0.42, left=0.14, right=0.97, top=0.86, bottom=0.14, figure=fig)
    y = np.arange(len(ORDER))[::-1]  # first topology at top
    ycol = ["#2c5d9b" if t in CONV else "#6b6b6b" for t in ORDER]

    # Panel A: simple-task accuracy (proportion + Wilson CI)
    axA = fig.add_subplot(gs[0, 0])
    pvals = [acc[t][0] / acc[t][1] for t in ORDER]
    los = [p - wilson(*acc[t])[0] for p, t in zip(pvals, ORDER)]
    his = [wilson(*acc[t])[1] - p for p, t in zip(pvals, ORDER)]
    axA.barh(y, pvals, color=ycol, edgecolor="black", linewidth=0.6, height=0.62,
             xerr=np.array([los, his]), error_kw=dict(ecolor="black", elinewidth=0.9, capsize=2.5))
    axA.set_yticks(y); axA.set_yticklabels([LABEL[t] for t in ORDER])
    axA.set_xlim(0, 1.06); axA.set_xlabel("Simple-task accuracy (proportion, 95% Wilson CI)")
    axA.set_title("A. Simple-task accuracy", loc="left", fontsize=11, pad=6)
    axA.grid(axis="x", alpha=0.25, linestyle=":"); axA.set_axisbelow(True)
    for yi, p, t in zip(y, pvals, ORDER):
        axA.text(min(p + 0.02, 0.9) if p < 0.15 else p - 0.02, yi, f"{p:.2f}",
                 va="center", ha="left" if p < 0.15 else "right",
                 color="black" if p < 0.15 else "white",
                 weight="bold", fontsize=9)

    # Panel B: complex-task quality (trial-level points + mean + 95% t CI)
    axB = fig.add_subplot(gs[0, 1])
    rng = np.random.RandomState(7)  # fixed jitter for reproducibility
    for yi, t in zip(y, ORDER):
        v = qual[t]
        jit = yi + (rng.rand(len(v)) - 0.5) * 0.34
        axB.scatter(v, jit, s=16, color=ycol[list(y).index(yi)], alpha=0.45,
                    edgecolor="none", zorder=2)
        m, lo, hi = t_ci(v)
        axB.plot([lo, hi], [yi, yi], color="black", lw=1.4, zorder=3)
        axB.scatter([m], [yi], s=55, color="white", edgecolor="black", linewidth=1.4,
                    marker="D", zorder=4)
    axB.set_yticks(y); axB.set_yticklabels([LABEL[t] for t in ORDER])
    axB.set_xlim(8, 20); axB.set_xlabel("Complex-task quality (4–20 composite)")
    axB.set_title("B. Complex-task quality (trials, mean, 95% CI)", loc="left", fontsize=11, pad=6)
    axB.grid(axis="x", alpha=0.25, linestyle=":"); axB.set_axisbelow(True)

    fig.text(0.5, 0.965, "Baseline performance landscape, first 10 trials per cell (blue = built-in convergence, grey = distributed peer routing)",
             ha="center", fontsize=9.5, style="italic", color="#444444")
    return fig

def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fig = build()
    for ext in ("pdf", "png"):
        out = OUT_DIR / f"fig2.{ext}"
        fig.savefig(out, dpi=300, bbox_inches="tight")
        print(f"Wrote: {out}")

if __name__ == "__main__":
    main()
