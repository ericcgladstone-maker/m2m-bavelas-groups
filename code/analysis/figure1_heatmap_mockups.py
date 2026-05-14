"""Mockups: Option A (2-panel + annotations) vs Option B (3-panel adds tokens).

Rebuilds Figure 1 from the post-fix CSVs and produces two PNGs for Eric to compare
before locking the V13 figure.
"""
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

DATA_DIR = Path(__file__).parent.parent / "data"
OUT_DIR = Path(__file__).parent

CSVS = [
    "M2M_Bavelas_Groups_results_2026-04-03T13-34-54.csv",
    "M2M_Bavelas_Groups_results_2026-04-03T19-20-39.csv",
    "M2M_Bavelas_Groups_results_2026-04-03T21-20-41.csv",
    "M2M_Bavelas_Groups_results_2026-04-03T21-56-09.csv",
    "M2M_Bavelas_Groups_results_2026-04-03T23-32-30.csv",
]

def load_rows():
    rows = []
    for fn in CSVS:
        with open(DATA_DIR / fn, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                rows.append(r)
    # Apply correction from stats_check.py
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

# Topology row order: simple-task baseline accuracy descending (matches V12 Fig 1)
TOPO_ORDER = ["directed_hierarchy", "circle", "lattice", "wheel", "chain", "all_channel"]
TOPO_LABEL = {
    "directed_hierarchy": "Directed Hierarchy",
    "circle": "Circle",
    "lattice": "Lattice",
    "wheel": "Wheel",
    "chain": "Chain",
    "all_channel": "All-channel",
}
STATUS_ORDER = ["baseline", "positional", "inverted", "implicit", "declared"]
STATUS_LABEL = {
    "baseline": "Baseline",
    "positional": "Positional",
    "inverted": "Inverted",
    "implicit": "Implicit",
    "declared": "Declared",
}

def aggregate(rows):
    """Return {(topo, status, task): {'mean_acc', 'mean_qual', 'mean_tokens', 'n'}}."""
    by_cell = defaultdict(list)
    for r in rows:
        topo = r["topology"]
        status = r["authority"]
        task = r["task_type"]
        by_cell[(topo, status, task)].append(r)

    out = {}
    for key, rs in by_cell.items():
        topo, status, task = key
        n = len(rs)
        if task == "simple":
            corrects = [safe_float(x["correct"]) for x in rs if x.get("correct") not in ("", None)]
            mean_acc = sum(corrects) / len(corrects) if corrects else None
        else:
            mean_acc = None
        if task == "complex":
            quals = [safe_float(x["quality_score"]) for x in rs if x.get("quality_score") not in ("", None)]
            mean_qual = sum(quals) / len(quals) if quals else None
        else:
            mean_qual = None
        toks = [safe_float(x["total_tokens"]) for x in rs if x.get("total_tokens") not in ("", None)]
        mean_tokens = sum(toks) / len(toks) if toks else None
        out[key] = dict(mean_acc=mean_acc, mean_qual=mean_qual, mean_tokens=mean_tokens, n=n)
    return out

def matrix_for(cells, dv, task):
    """Return (M, N_M) shape (n_topo, n_status) filled with dv values + N labels."""
    M = np.full((len(TOPO_ORDER), len(STATUS_ORDER)), np.nan)
    Nm = np.full((len(TOPO_ORDER), len(STATUS_ORDER)), np.nan)
    for i, topo in enumerate(TOPO_ORDER):
        for j, status in enumerate(STATUS_ORDER):
            key = (topo, status, task)
            if key in cells:
                v = cells[key].get(dv)
                if v is not None:
                    M[i, j] = v
                    Nm[i, j] = cells[key]["n"]
    return M, Nm

def draw_heatmap(ax, M, Nm, vmin, vmax, cmap, title, value_fmt="{:.2f}",
                 default_n=10):
    """Draw heatmap; show N only when it differs from default_n."""
    n_rows, n_cols = M.shape
    masked = np.ma.masked_invalid(M)
    cmap = plt.cm.get_cmap(cmap).copy()
    cmap.set_bad("#e8e8e8")
    im = ax.imshow(masked, cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto")
    ax.set_xticks(range(n_cols))
    ax.set_xticklabels([STATUS_LABEL[s] for s in STATUS_ORDER], rotation=0, fontsize=8)
    ax.set_yticks(range(n_rows))
    ax.set_yticklabels([TOPO_LABEL[t] for t in TOPO_ORDER], fontsize=8)
    ax.set_title(title, fontsize=10, pad=8)
    ax.set_xlabel("Status Condition", fontsize=9)
    for i in range(n_rows):
        for j in range(n_cols):
            if np.isnan(M[i, j]):
                ax.text(j, i, "n/a", ha="center", va="center",
                        color="#888", fontsize=7, style="italic")
            else:
                rel = (M[i, j] - vmin) / (vmax - vmin) if vmax > vmin else 0.5
                color = "white" if rel > 0.55 else "black"
                n_val = int(Nm[i, j])
                if n_val != default_n:
                    ax.text(j, i - 0.05, value_fmt.format(M[i, j]),
                            ha="center", va="center", color=color, fontsize=8.5,
                            fontweight="bold")
                    ax.text(j, i + 0.30, f"N = {n_val}",
                            ha="center", va="center", color=color, fontsize=6.5,
                            fontweight="bold", style="italic")
                else:
                    ax.text(j, i, value_fmt.format(M[i, j]),
                            ha="center", va="center", color=color, fontsize=9,
                            fontweight="bold")
    for spine in ax.spines.values():
        spine.set_linewidth(0.6)
    return im

def add_bracket(ax, row_a, col_a, row_b, col_b, label, side="right", color="#c00",
                lw=1.6, fontsize=7.5):
    """Draw a bracket connecting two cells with a label.
    side='right' for vertical bracket on the right edge; 'top' for horizontal above."""
    if side == "right":
        x = max(col_a, col_b) + 0.55
        y0, y1 = min(row_a, row_b), max(row_a, row_b)
        ax.plot([x - 0.05, x, x, x - 0.05], [y0, y0, y1, y1], color=color, lw=lw,
                clip_on=False)
        ax.text(x + 0.08, (y0 + y1) / 2, label, color=color,
                ha="left", va="center", fontsize=fontsize, fontweight="bold",
                clip_on=False)
    elif side == "top":
        y = min(row_a, row_b) - 0.55
        x0, x1 = min(col_a, col_b), max(col_a, col_b)
        ax.plot([x0, x0, x1, x1], [y + 0.05, y, y, y + 0.05], color=color, lw=lw,
                clip_on=False)
        ax.text((x0 + x1) / 2, y - 0.18, label, color=color,
                ha="center", va="bottom", fontsize=fontsize, fontweight="bold",
                clip_on=False)

def topo_idx(t): return TOPO_ORDER.index(t)
def stat_idx(s): return STATUS_ORDER.index(s)

# ---------------- Build figures ----------------
rows = load_rows()
cells = aggregate(rows)

# Option A: 2 panels + 2 annotations
def make_option_a():
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), gridspec_kw={"wspace": 0.45})
    plt.rcParams["font.family"] = "serif"
    plt.rcParams["font.serif"] = ["Times New Roman", "DejaVu Serif"]

    M_acc, N_acc = matrix_for(cells, "mean_acc", "simple")
    M_qual, N_qual = matrix_for(cells, "mean_qual", "complex")

    im0 = draw_heatmap(axes[0], M_acc, N_acc, 0, 1, "Blues",
                       "(a) Simple Task — Accuracy", "{:.2f}")
    im1 = draw_heatmap(axes[1], M_qual, N_qual, 15.5, 19, "Blues",
                       "(b) Complex Task — Quality Score", "{:.1f}")

    axes[0].set_ylabel("Topology", fontsize=9)

    # Colorbars
    cb0 = fig.colorbar(im0, ax=axes[0], shrink=0.85, pad=0.02)
    cb0.set_label("Proportion correct", fontsize=8)
    cb0.ax.tick_params(labelsize=7)
    cb1 = fig.colorbar(im1, ax=axes[1], shrink=0.85, pad=0.02)
    cb1.set_label("Mean quality (4–20 scale)", fontsize=8)
    cb1.ax.tick_params(labelsize=7)

    # Annotation 1: H4 bracket on Complex panel — DH Baseline vs Positional
    add_bracket(axes[1], topo_idx("directed_hierarchy"), stat_idx("baseline"),
                topo_idx("directed_hierarchy"), stat_idx("positional"),
                "H4: d=0.60, p=.04", side="top")
    # Annotation 2: H6 bracket on Simple panel — Lattice Implicit vs Declared
    add_bracket(axes[0], topo_idx("lattice"), stat_idx("implicit"),
                topo_idx("lattice"), stat_idx("declared"),
                "H6: h=0.27, ns", side="top")

    fig.suptitle("Figure 1 (Option A, v2). Performance landscape across topology and machine status condition",
                 fontsize=11, y=1.02)
    fig.text(0.5, -0.06,
             "Topologies are ordered by simple-task baseline accuracy (descending). Cell entries show condition means. "
             "N = 10 per cell unless indicated. Cells marked \"n/a\" indicate topology-condition combinations not realized in the partially crossed design. "
             "Brackets highlight H4 (positional status effect, directed hierarchy complex) and H6 (declared vs. implicit, lattice simple). "
             "H1 (token efficiency) and H3 (saturation) appear in Table 2.",
             ha="center", fontsize=7.5, wrap=True)
    out = OUT_DIR / "figure1_option_A_v2.png"
    fig.savefig(out, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return out

# Option B: 3 panels (adds tokens) + annotations
def make_option_b():
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.8), gridspec_kw={"wspace": 0.55})
    plt.rcParams["font.family"] = "serif"
    plt.rcParams["font.serif"] = ["Times New Roman", "DejaVu Serif"]

    M_acc, N_acc = matrix_for(cells, "mean_acc", "simple")
    M_qual, N_qual = matrix_for(cells, "mean_qual", "complex")
    M_tok, N_tok = matrix_for(cells, "mean_tokens", "simple")

    im0 = draw_heatmap(axes[0], M_acc, N_acc, 0, 1, "Blues",
                       "(a) Simple — Accuracy", "{:.2f}")
    im1 = draw_heatmap(axes[1], M_qual, N_qual, 15.5, 19, "Blues",
                       "(b) Complex — Quality", "{:.1f}")
    # Tokens: log color scale; cell labels show raw counts
    M_tok_log = np.log10(np.where(np.isnan(M_tok), np.nan, M_tok))
    # Custom draw for tokens panel — log color, integer cell labels, N-only-when-different
    n_rows, n_cols = M_tok.shape
    cmap_red = plt.cm.get_cmap("Reds").copy()
    cmap_red.set_bad("#e8e8e8")
    vmin_log, vmax_log = np.log10(1500), np.log10(35000)
    im2 = axes[2].imshow(np.ma.masked_invalid(M_tok_log), cmap=cmap_red,
                         vmin=vmin_log, vmax=vmax_log, aspect="auto")
    axes[2].set_xticks(range(n_cols))
    axes[2].set_xticklabels([STATUS_LABEL[s] for s in STATUS_ORDER], fontsize=8)
    axes[2].set_yticks(range(n_rows))
    axes[2].set_yticklabels([TOPO_LABEL[t] for t in TOPO_ORDER], fontsize=8)
    axes[2].set_title("(c) Simple — Communication Tokens (log scale)", fontsize=10, pad=8)
    axes[2].set_xlabel("Status Condition", fontsize=9)
    for i in range(n_rows):
        for j in range(n_cols):
            if np.isnan(M_tok[i, j]):
                axes[2].text(j, i, "n/a", ha="center", va="center",
                             color="#888", fontsize=7, style="italic")
            else:
                rel = (M_tok_log[i, j] - vmin_log) / (vmax_log - vmin_log)
                color = "white" if rel > 0.55 else "black"
                n_val = int(N_tok[i, j])
                if n_val != 10:
                    axes[2].text(j, i - 0.05, f"{int(M_tok[i, j]):,}",
                                 ha="center", va="center", color=color,
                                 fontsize=8, fontweight="bold")
                    axes[2].text(j, i + 0.30, f"N = {n_val}",
                                 ha="center", va="center", color=color,
                                 fontsize=6.5, fontweight="bold", style="italic")
                else:
                    axes[2].text(j, i, f"{int(M_tok[i, j]):,}",
                                 ha="center", va="center", color=color,
                                 fontsize=8.5, fontweight="bold")
    for spine in axes[2].spines.values():
        spine.set_linewidth(0.6)

    axes[0].set_ylabel("Topology", fontsize=9)

    cb0 = fig.colorbar(im0, ax=axes[0], shrink=0.85, pad=0.02)
    cb0.set_label("Proportion correct", fontsize=8); cb0.ax.tick_params(labelsize=7)
    cb1 = fig.colorbar(im1, ax=axes[1], shrink=0.85, pad=0.02)
    cb1.set_label("Mean quality (4–20)", fontsize=8); cb1.ax.tick_params(labelsize=7)
    cb2 = fig.colorbar(im2, ax=axes[2], shrink=0.85, pad=0.02)
    cb2.set_label("Tokens (log10)", fontsize=8); cb2.ax.tick_params(labelsize=7)

    # H1 annotation on tokens panel: DH Baseline (low) vs Circle Baseline (high)
    add_bracket(axes[2], topo_idx("directed_hierarchy"), stat_idx("baseline"),
                topo_idx("circle"), stat_idx("baseline"),
                "H1: d=2.81, p<.001", side="right")
    # H4 on complex panel
    add_bracket(axes[1], topo_idx("directed_hierarchy"), stat_idx("baseline"),
                topo_idx("directed_hierarchy"), stat_idx("positional"),
                "H4: d=0.60, p=.04", side="top")
    # H6 on simple panel
    add_bracket(axes[0], topo_idx("lattice"), stat_idx("implicit"),
                topo_idx("lattice"), stat_idx("declared"),
                "H6: h=0.27, ns", side="top")

    fig.suptitle("Figure 1 (Option B, v2). Performance landscape across topology, machine status, and DV",
                 fontsize=11, y=1.02)
    fig.text(0.5, -0.06,
             "Three DVs across the 22-condition design. (a) Simple-task accuracy. (b) Complex-task mean quality. "
             "(c) Simple-task communication tokens (log color scale; cell labels show raw counts). "
             "N = 10 per cell unless indicated. Brackets highlight H1 (efficiency), H4 (positional status, DH complex), and H6 (declared vs. implicit, lattice simple). "
             "H3 (saturation) reported in Table 2.",
             ha="center", fontsize=7.5, wrap=True)
    out = OUT_DIR / "figure1_option_B_v2.png"
    fig.savefig(out, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return out

def _draw_tokens_panel(ax, M_tok, N_tok, vmin_log, vmax_log, title):
    """Custom tokens panel: log color scale, integer cell labels, N-only-when-different."""
    n_rows, n_cols = M_tok.shape
    cmap_red = plt.cm.get_cmap("Reds").copy()
    cmap_red.set_bad("#e8e8e8")
    M_tok_log = np.log10(np.where(np.isnan(M_tok), np.nan, M_tok))
    im = ax.imshow(np.ma.masked_invalid(M_tok_log), cmap=cmap_red,
                   vmin=vmin_log, vmax=vmax_log, aspect="auto")
    ax.set_xticks(range(n_cols))
    ax.set_xticklabels([STATUS_LABEL[s] for s in STATUS_ORDER], fontsize=8)
    ax.set_yticks(range(n_rows))
    ax.set_yticklabels([TOPO_LABEL[t] for t in TOPO_ORDER], fontsize=8)
    ax.set_title(title, fontsize=10, pad=8)
    ax.set_xlabel("Status Condition", fontsize=9)
    for i in range(n_rows):
        for j in range(n_cols):
            if np.isnan(M_tok[i, j]):
                ax.text(j, i, "n/a", ha="center", va="center",
                        color="#888", fontsize=7, style="italic")
            else:
                rel = (M_tok_log[i, j] - vmin_log) / (vmax_log - vmin_log)
                color = "white" if rel > 0.55 else "black"
                n_val = int(N_tok[i, j])
                if n_val != 10:
                    ax.text(j, i - 0.05, f"{int(M_tok[i, j]):,}",
                            ha="center", va="center", color=color,
                            fontsize=8, fontweight="bold")
                    ax.text(j, i + 0.30, f"N = {n_val}",
                            ha="center", va="center", color=color,
                            fontsize=6.5, fontweight="bold", style="italic")
                else:
                    ax.text(j, i, f"{int(M_tok[i, j]):,}",
                            ha="center", va="center", color=color,
                            fontsize=8.5, fontweight="bold")
    for spine in ax.spines.values():
        spine.set_linewidth(0.6)
    return im

def make_option_c():
    """4-panel honest version: simple-acc, complex-qual, simple-tok, complex-tok."""
    plt.rcParams["font.family"] = "serif"
    plt.rcParams["font.serif"] = ["Times New Roman", "DejaVu Serif"]
    fig, axes = plt.subplots(2, 2, figsize=(13, 9.2),
                             gridspec_kw={"wspace": 0.42, "hspace": 0.35})

    M_acc, N_acc = matrix_for(cells, "mean_acc", "simple")
    M_qual, N_qual = matrix_for(cells, "mean_qual", "complex")
    M_tok_s, N_tok_s = matrix_for(cells, "mean_tokens", "simple")
    M_tok_c, N_tok_c = matrix_for(cells, "mean_tokens", "complex")

    # Unified log range for both tokens panels for direct comparison
    tok_vmin_log = np.log10(1500)
    tok_vmax_log = np.log10(100000)

    im_a = draw_heatmap(axes[0, 0], M_acc, N_acc, 0, 1, "Blues",
                        "(a) Simple — Accuracy", "{:.2f}")
    im_b = draw_heatmap(axes[0, 1], M_qual, N_qual, 15.5, 19, "Blues",
                        "(b) Complex — Quality Score", "{:.1f}")
    im_c = _draw_tokens_panel(axes[1, 0], M_tok_s, N_tok_s,
                              tok_vmin_log, tok_vmax_log,
                              "(c) Simple — Communication Tokens (log scale)")
    im_d = _draw_tokens_panel(axes[1, 1], M_tok_c, N_tok_c,
                              tok_vmin_log, tok_vmax_log,
                              "(d) Complex — Communication Tokens (log scale)")

    axes[0, 0].set_ylabel("Topology", fontsize=9)
    axes[1, 0].set_ylabel("Topology", fontsize=9)

    cb_a = fig.colorbar(im_a, ax=axes[0, 0], shrink=0.85, pad=0.02)
    cb_a.set_label("Proportion correct", fontsize=8); cb_a.ax.tick_params(labelsize=7)
    cb_b = fig.colorbar(im_b, ax=axes[0, 1], shrink=0.85, pad=0.02)
    cb_b.set_label("Mean quality (4–20)", fontsize=8); cb_b.ax.tick_params(labelsize=7)
    cb_c = fig.colorbar(im_c, ax=axes[1, 0], shrink=0.85, pad=0.02)
    cb_c.set_label("Tokens (log10)", fontsize=8); cb_c.ax.tick_params(labelsize=7)
    cb_d = fig.colorbar(im_d, ax=axes[1, 1], shrink=0.85, pad=0.02)
    cb_d.set_label("Tokens (log10)", fontsize=8); cb_d.ax.tick_params(labelsize=7)

    # Annotations
    add_bracket(axes[0, 0], topo_idx("lattice"), stat_idx("implicit"),
                topo_idx("lattice"), stat_idx("declared"),
                "H6: h=0.27, ns", side="top")
    add_bracket(axes[0, 1], topo_idx("directed_hierarchy"), stat_idx("baseline"),
                topo_idx("directed_hierarchy"), stat_idx("positional"),
                "H4: d=0.60, p=.04", side="top")
    add_bracket(axes[1, 0], topo_idx("directed_hierarchy"), stat_idx("baseline"),
                topo_idx("circle"), stat_idx("baseline"),
                "H1: d=2.81, p<.001", side="right")

    fig.suptitle("Figure 1 (Option C, 4-panel). Performance landscape across topology, machine status, and DV",
                 fontsize=11, y=0.995)
    fig.text(0.5, 0.04,
             "All four DVs across the 22-condition design. Top row: outcome metrics (accuracy, quality). "
             "Bottom row: communication cost (tokens, log scale; cell labels show raw counts; unified color scale across (c) and (d) for direct comparison). "
             "N = 10 per cell unless indicated. Brackets highlight H1 (efficiency, simple), H4 (positional status, DH complex), H6 (declared vs. implicit, lattice simple). "
             "H3 (saturation) reported in Table 2.",
             ha="center", fontsize=7.5, wrap=True)
    out = OUT_DIR / "figure1_option_C_4panel.png"
    fig.savefig(out, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return out

if __name__ == "__main__":
    pa = make_option_a()
    pb = make_option_b()
    pc = make_option_c()
    print(f"wrote {pa}")
    print(f"wrote {pb}")
    print(f"wrote {pc}")
