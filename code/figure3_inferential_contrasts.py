"""Figure 3 for the Science Advances submission.

Inferential contrasts. Two panels:
- Panel A. Centralized versus decentralized token cost on simple tasks.
  Two bars with 95% CIs, effect-size annotation (d = 2.81, Welch t).
- Panel B. Forest plot of topology x task-type interaction coefficients from
  the pooled OLS on z-standardized performance (N = 155, all-channel x complex
  as reference). DH x task is the headline (coef = -1.822, p = 0.001).

Reads the five post-fix CSVs from ../data/, computes both contrasts internally,
verifies against V14-reported values, then renders the figure as PNG and PDF.

Run from this directory:
    python3 figure3_inferential_contrasts.py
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

CSVS = [
    "M2M_Bavelas_Groups_results_2026-04-03T13-34-54.csv",
    "M2M_Bavelas_Groups_results_2026-04-03T19-20-39.csv",
    "M2M_Bavelas_Groups_results_2026-04-03T21-20-41.csv",
    "M2M_Bavelas_Groups_results_2026-04-03T21-56-09.csv",
    "M2M_Bavelas_Groups_results_2026-04-03T23-32-30.csv",
]

CENTRALIZED = {"wheel", "directed_hierarchy"}
DECENTRALIZED = {"circle", "all_channel"}

INTERACTION_TOPOS = ["directed_hierarchy", "circle", "lattice", "chain", "wheel"]
INTERACTION_LABEL = {
    "directed_hierarchy": "Tiered hierarchy",
    "circle": "Circle",
    "lattice": "Lattice",
    "chain": "Chain",
    "wheel": "Wheel",
}


# ------------------------------------------------------------------------------
# Data loading (matches figure1_topologies_and_landscape.py)
# ------------------------------------------------------------------------------

def load_rows():
    rows = []
    for fn in CSVS:
        with open(DATA_DIR / fn, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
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


# ------------------------------------------------------------------------------
# Panel A: centralized vs decentralized simple-task tokens
# ------------------------------------------------------------------------------

def compute_token_contrast(rows):
    centralized_tokens, decentralized_tokens = [], []
    for r in rows:
        if r["task_type"] != "simple" or r["authority"] != "baseline":
            continue
        topo = r["topology"]
        tok = safe_float(r["total_tokens"])
        if tok is None:
            continue
        if topo in CENTRALIZED:
            centralized_tokens.append(tok)
        elif topo in DECENTRALIZED:
            decentralized_tokens.append(tok)
    return centralized_tokens, decentralized_tokens


def mean_sd(vals):
    n = len(vals)
    m = sum(vals) / n
    var = sum((v - m) ** 2 for v in vals) / (n - 1)
    return m, math.sqrt(var), n


def t_ci(vals, alpha=0.05):
    m, sd, n = mean_sd(vals)
    se = sd / math.sqrt(n)
    if _scipy_stats is not None:
        tcrit = _scipy_stats.t.ppf(1 - alpha / 2, df=n - 1)
    else:
        tcrit = 1.96
    return m, m - tcrit * se, m + tcrit * se


def welch_t(a, b):
    ma, sa, na = mean_sd(a)
    mb, sb, nb = mean_sd(b)
    se_diff = math.sqrt(sa * sa / na + sb * sb / nb)
    t = (ma - mb) / se_diff
    df_num = (sa * sa / na + sb * sb / nb) ** 2
    df_den = (sa * sa / na) ** 2 / (na - 1) + (sb * sb / nb) ** 2 / (nb - 1)
    df = df_num / df_den
    # Cohen's d using pooled SD
    sp = math.sqrt(((na - 1) * sa * sa + (nb - 1) * sb * sb) / (na + nb - 2))
    d = (mb - ma) / sp  # signed so positive = decentralized > centralized
    if _scipy_stats is not None:
        p = 2 * (1 - _scipy_stats.t.cdf(abs(t), df=df))
    else:
        p = None
    return dict(t=t, df=df, d=d, p=p, mean_a=ma, mean_b=mb)


# ------------------------------------------------------------------------------
# Panel B: pooled z-scored regression with topology x task interactions
# (port from analysis/regression_analysis.py REG 3)
# ------------------------------------------------------------------------------

def gauss_solve(A, b):
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for i in range(n):
        piv = max(range(i, n), key=lambda r: abs(M[r][i]))
        M[i], M[piv] = M[piv], M[i]
        if abs(M[i][i]) < 1e-12:
            raise ValueError("singular matrix")
        for j in range(i + 1, n):
            f = M[j][i] / M[i][i]
            for k in range(i, n + 1):
                M[j][k] -= f * M[i][k]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        s = M[i][n] - sum(M[i][j] * x[j] for j in range(i + 1, n))
        x[i] = s / M[i][i]
    return x


def mat_inv(A):
    n = len(A)
    out = []
    for col in range(n):
        e = [1.0 if i == col else 0.0 for i in range(n)]
        x = gauss_solve([row[:] for row in A], e)
        out.append(x)
    # transpose: out[col][row]
    return [[out[c][r] for c in range(n)] for r in range(n)]


def ols_fit(X, y):
    n = len(y)
    k = len(X[0])
    XtX = [[sum(X[r][i] * X[r][j] for r in range(n)) for j in range(k)] for i in range(k)]
    Xty = [sum(X[r][i] * y[r] for r in range(n)) for i in range(k)]
    beta = gauss_solve([row[:] for row in XtX], Xty[:])
    yhat = [sum(X[r][j] * beta[j] for j in range(k)) for r in range(n)]
    resid = [y[r] - yhat[r] for r in range(n)]
    rss = sum(e * e for e in resid)
    df = n - k
    sigma2 = rss / df
    invXtX = mat_inv([row[:] for row in XtX])
    se = [math.sqrt(sigma2 * invXtX[i][i]) for i in range(k)]
    return beta, se, df, n


def interaction_model(rows):
    """Reproduce REG 3 from regression_analysis.py. Returns dict per topology."""
    simple_all = [(r["topology"], safe_float(r["correct"])) for r in rows
                  if r["task_type"] == "simple" and r["authority"] == "baseline"
                  and r["correct"] != ""]
    complex_all = [(r["topology"], safe_float(r["quality_score"])) for r in rows
                   if r["task_type"] == "complex" and r["authority"] == "baseline"
                   and r["quality_score"] != ""]
    s_vals = [x[1] for x in simple_all if x[1] is not None]
    c_vals = [x[1] for x in complex_all if x[1] is not None]
    sm = sum(s_vals) / len(s_vals)
    ss = math.sqrt(sum((x - sm) ** 2 for x in s_vals) / (len(s_vals) - 1))
    cm = sum(c_vals) / len(c_vals)
    cs = math.sqrt(sum((x - cm) ** 2 for x in c_vals) / (len(c_vals) - 1))

    pooled = []
    for top, v in simple_all:
        if v is not None:
            pooled.append((top, 0, (v - sm) / ss))
    for top, v in complex_all:
        if v is not None:
            pooled.append((top, 1, (v - cm) / cs))

    topos_int = ["wheel", "circle", "chain", "directed_hierarchy", "lattice"]
    X, y = [], []
    for top, task, perf in pooled:
        topo_dums = [1.0 if top == t else 0.0 for t in topos_int]
        task_x_topo = [task * d for d in topo_dums]
        X.append([1.0, float(task)] + topo_dums + task_x_topo)
        y.append(perf)

    beta, se, df, n = ols_fit(X, y)
    # Indices: 0=intercept, 1=task, 2..6=topo_dums (topos_int order), 7..11=task_x_topo
    out = {}
    for i, t in enumerate(topos_int):
        idx = 7 + i
        coef = beta[idx]
        std = se[idx]
        if _scipy_stats is not None:
            tcrit = _scipy_stats.t.ppf(0.975, df=df)
            pval = 2 * (1 - _scipy_stats.t.cdf(abs(coef / std), df=df))
        else:
            tcrit, pval = 1.96, None
        out[t] = dict(coef=coef, se=std, lo=coef - tcrit * std, hi=coef + tcrit * std,
                      p=pval)
    out["__N__"] = n
    out["__df__"] = df
    return out


# ------------------------------------------------------------------------------
# Verification against V14-reported values
# ------------------------------------------------------------------------------

def verify(token_stats, ix):
    print("Panel A (centralized vs decentralized simple-task tokens):")
    print(f"  Centralized:   mean = {token_stats['mean_a']:>9.1f}  (V14 target ~10,220)")
    print(f"  Decentralized: mean = {token_stats['mean_b']:>9.1f}  (V14 target ~23,411)")
    print(f"  Welch t = {token_stats['t']:.2f}, df = {token_stats['df']:.1f}, "
          f"d = {token_stats['d']:.2f}, p = {token_stats['p']:.4g}")
    print(f"  V14 target: Welch t = 8.88, df = 24.2, d = 2.81, p < 0.001")
    print()
    print("Panel B (topology x task interaction coefficients):")
    print(f"  N = {ix['__N__']}, df = {ix['__df__']}")
    for t in INTERACTION_TOPOS:
        d = ix[t]
        print(f"  task x {t:<22}  coef = {d['coef']:>7.3f}  SE = {d['se']:.3f}  "
              f"95% CI [{d['lo']:>7.3f}, {d['hi']:>7.3f}]  p = {d['p']:.4f}")
    print(f"  V14 target (DH x task): coef = -1.82, p = 0.001")


# ------------------------------------------------------------------------------
# Figure assembly
# ------------------------------------------------------------------------------

def build_figure(token_stats, ix, centralized, decentralized):
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Times New Roman", "DejaVu Serif", "Liberation Serif"],
        "font.size": 9.5,
        "axes.labelsize": 10,
        "axes.titlesize": 10.5,
    })

    fig = plt.figure(figsize=(11.5, 4.8))
    gs = GridSpec(1, 2, wspace=0.40, left=0.10, right=0.97, top=0.86, bottom=0.18, figure=fig)

    # ----- Panel A: centralized vs decentralized -----
    ax_a = fig.add_subplot(gs[0, 0])
    groups = [("Centralized\n(wheel + tiered hier.)", centralized, "#2c5d9b"),
              ("Decentralized\n(circle + all-channel)", decentralized, "#6b6b6b")]
    rng = np.random.RandomState(7)
    all_kt = [v / 1000.0 for v in centralized + decentralized]
    y_top = max(all_kt) * 1.18
    for xi, (lab, vals, col) in enumerate(groups):
        vk = [v / 1000.0 for v in vals]
        jit = xi + (rng.rand(len(vk)) - 0.5) * 0.30
        ax_a.scatter(jit, vk, s=16, color=col, alpha=0.45, edgecolor="none", zorder=2)
        m, lo, hi = t_ci(vals)
        ax_a.plot([xi, xi], [lo / 1000.0, hi / 1000.0], color="black", lw=1.4, zorder=3)
        ax_a.scatter([xi], [m / 1000.0], s=55, color="white", edgecolor="black",
                     linewidth=1.4, marker="D", zorder=4)
        ax_a.text(xi + 0.15, m / 1000.0, f"{m:,.0f}", va="center", ha="left", fontsize=9)
    ax_a.set_xticks([0, 1])
    ax_a.set_xticklabels([g[0] for g in groups], fontsize=9.5)
    ax_a.set_xlim(-0.5, 1.5)
    ax_a.set_ylabel("Total tokens per trial (thousands)", fontsize=10)
    ax_a.set_title("A. Communication cost on simple tasks", fontsize=10.5, loc="left", pad=6)
    ax_a.set_ylim(0, y_top)
    ax_a.grid(axis="y", alpha=0.25, linestyle=":")
    ax_a.set_axisbelow(True)
    # Effect-size annotation
    bracket_y = max(all_kt) * 1.05
    ax_a.plot([0, 0, 1, 1],
              [bracket_y - y_top * 0.012, bracket_y, bracket_y, bracket_y - y_top * 0.012],
              color="black", lw=0.9)
    ax_a.text(0.5, bracket_y + y_top * 0.01,
              f"Welch t = {abs(token_stats['t']):.2f}, df = {token_stats['df']:.1f}, "
              f"d = {token_stats['d']:.2f}, p < 0.001",
              ha="center", va="bottom", fontsize=9.5)

    # ----- Panel B: forest plot of interaction coefficients -----
    ax_b = fig.add_subplot(gs[0, 1])
    y = np.arange(len(INTERACTION_TOPOS))[::-1]  # DH at top
    coefs = [ix[t]["coef"] for t in INTERACTION_TOPOS]
    los = [ix[t]["lo"] for t in INTERACTION_TOPOS]
    his = [ix[t]["hi"] for t in INTERACTION_TOPOS]
    pvals = [ix[t]["p"] for t in INTERACTION_TOPOS]
    labels = [INTERACTION_LABEL[t] for t in INTERACTION_TOPOS]
    xerr = np.array([[c - lo for c, lo in zip(coefs, los)],
                     [hi - c for c, hi in zip(coefs, his)]])

    # Color/weight by inferential tier (Bonferroni over the 5 interactions -> per-test alpha .01)
    def _tier(p):
        if p is None: return "ns"
        if p < 0.01: return "robust"
        if p < 0.05: return "nominal"
        return "ns"
    _tcol = {"robust": "#222222", "nominal": "#6b6b6b", "ns": "#b0b0b0"}
    colors = [_tcol[_tier(p)] for p in pvals]
    weights = [1.7 if _tier(p) == "robust" else 1.1 if _tier(p) == "nominal" else 1.0 for p in pvals]

    ax_b.axvline(0, color="black", lw=1.0, linestyle="-")
    for yi, c, lo, hi, col, w in zip(y, coefs, los, his, colors, weights):
        ax_b.plot([lo, hi], [yi, yi], color=col, lw=w + 0.2, zorder=2)
        ax_b.plot([lo, lo], [yi - 0.12, yi + 0.12], color=col, lw=w, zorder=2)
        ax_b.plot([hi, hi], [yi - 0.12, yi + 0.12], color=col, lw=w, zorder=2)
        ax_b.scatter([c], [yi], s=48, color=col, edgecolor="black", linewidth=0.5, zorder=3)
    ax_b.set_yticks(y)
    ax_b.set_yticklabels(labels)
    ax_b.set_xlabel("Interaction coefficient (z-units)", fontsize=10)
    ax_b.set_title("B. Topology × task-type interaction (N = 155)", fontsize=10.5, loc="left", pad=6)
    ax_b.grid(axis="x", alpha=0.25, linestyle=":")
    ax_b.set_axisbelow(True)
    # Annotate coefficient and inferential tier to the right
    xr = ax_b.get_xlim()
    pad = (xr[1] - xr[0]) * 0.04
    _mark = {"robust": "survives Bonferroni", "nominal": "nominal p<.05", "ns": "ns"}
    for yi, c, p in zip(y, coefs, pvals):
        ax_b.text(max(his) + pad, yi, f"{c:+.2f}  ({_mark[_tier(p)]})",
                  va="center", ha="left", fontsize=8.3)
    ax_b.set_xlim(xr[0], max(his) + pad * 9.0)

    return fig


def main():
    rows = load_rows()
    centralized, decentralized = compute_token_contrast(rows)
    token_stats = welch_t(centralized, decentralized)
    ix = interaction_model(rows)
    verify(token_stats, ix)
    fig = build_figure(token_stats, ix, centralized, decentralized)
    figs = Path(__file__).parent.parent / "npj_complexity_submission" / "figures"
    figs.mkdir(parents=True, exist_ok=True)
    png = figs / "fig3.png"
    pdf = figs / "fig3.pdf"
    fig.savefig(png, dpi=300, bbox_inches="tight")
    fig.savefig(pdf, bbox_inches="tight")
    print(f"\nWrote: {png}")
    print(f"Wrote: {pdf}")


if __name__ == "__main__":
    main()
