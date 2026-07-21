"""
Figure 1 (npj Complexity) -- Communication architecture as an information-routing constraint.

Teaches the EXPERIMENTAL OBJECT, not results. Six architectures as information-routing
schematics, node count explicit, grouped by topology (NOT by outcome) into:
  Built-in convergence   : tiered hierarchy, wheel, lattice  (structurally privileged integrator)
  Distributed peer routing: chain, circle, all-channel       (no privileged integrator)

Accuracy against the simulator adjacency (simulation/topologies.py):
  - Edges bidirectional for tiered hierarchy, wheel, circle, chain, all-channel.
  - LATTICE IS UNIDIRECTIONAL (chain_a -> synthesis, chain_b -> synthesis); drawn with arrows.
  - Privileged integrator (solid node): tiered hierarchy apex, wheel hub, lattice synthesis.
  - Distributed topologies have output_node=None; a node is designated per trial for readout
    (hollow blue ring) and is NOT topologically privileged.
  - All-channel is single-hop all-to-all access, not a single communication round.

No data are read. Outputs fig1.{pdf,png} to the submission figures dir.
Run:  python3 analysis/figure1_information_routing.py
"""
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

OUT_DIR = Path(__file__).parent.parent / "npj_complexity_submission" / "figures"

INTEGRATOR = "#2c5d9b"   # structurally privileged integration node (solid)
DESIGNATED = "#2c5d9b"   # experimentally designated readout node (ring)
NODE_FILL = "white"
EDGE_COLOR = "#333333"
MESH_COLOR = "#9aa7b4"

def node(ax, x, y, readout=None):
    if readout == "integrator":
        ax.add_patch(mpatches.Circle((x, y), 0.10, facecolor=INTEGRATOR,
                                     edgecolor="black", linewidth=1.4, zorder=6))
    elif readout == "designated":
        ax.add_patch(mpatches.Circle((x, y), 0.10, facecolor="white",
                                     edgecolor=DESIGNATED, linewidth=2.8, zorder=6))
    else:
        ax.add_patch(mpatches.Circle((x, y), 0.075, facecolor=NODE_FILL,
                                     edgecolor="black", linewidth=1.2, zorder=4))

def edge(ax, p1, p2, lw=1.3, color=EDGE_COLOR):
    ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=color, lw=lw, zorder=2,
            solid_capstyle="round")

def diredge(ax, p1, p2, lw=1.5, color=EDGE_COLOR):
    ax.annotate("", xy=p2, xytext=p1,
                arrowprops=dict(arrowstyle="-|>", color=color, lw=lw,
                                shrinkA=8, shrinkB=15, mutation_scale=16), zorder=3)

def setup(ax):
    ax.set_xlim(-1.05, 1.05); ax.set_ylim(-1.15, 1.05)
    ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)

def tiered_hierarchy(ax):
    apex = (0.0, 0.8); mids = [(-0.5, 0.05), (0.5, 0.05)]
    bases = [(-0.78, -0.7), (-0.32, -0.7), (0.32, -0.7), (0.78, -0.7)]
    edge(ax, bases[0], mids[0]); edge(ax, bases[1], mids[0])
    edge(ax, bases[2], mids[1]); edge(ax, bases[3], mids[1])
    edge(ax, mids[0], apex); edge(ax, mids[1], apex)
    for p in mids + bases:
        node(ax, *p)
    node(ax, *apex, readout="integrator")

def wheel(ax):
    hub = (0.0, 0.0)
    ang = np.linspace(0, 2 * np.pi, 5)[:-1] + np.pi / 4
    peri = [(0.78 * np.cos(a), 0.78 * np.sin(a)) for a in ang]
    for p in peri:
        edge(ax, hub, p)
    for p in peri:
        node(ax, *p)
    node(ax, *hub, readout="integrator")

def lattice(ax):
    # UNIDIRECTIONAL: chain_a and chain_b feed synthesis (arrows), synthesis is integrator
    a = (-0.6, 0.45); b = (-0.6, -0.45); syn = (0.62, 0.0)
    diredge(ax, a, syn); diredge(ax, b, syn)
    node(ax, *a); node(ax, *b)
    node(ax, *syn, readout="integrator")

def chain(ax):
    xs = np.linspace(-0.82, 0.82, 5)
    pts = [(x, 0.0) for x in xs]
    for i in range(len(pts) - 1):
        edge(ax, pts[i], pts[i + 1])
    for p in pts[:-1]:
        node(ax, *p)
    node(ax, *pts[-1], readout="designated")

def circle(ax):
    ang = np.linspace(np.pi / 2, np.pi / 2 + 2 * np.pi, 6)[:-1]
    pts = [(0.78 * np.cos(a), 0.78 * np.sin(a)) for a in ang]
    for i in range(len(pts)):
        edge(ax, pts[i], pts[(i + 1) % len(pts)])
    for p in pts[1:]:
        node(ax, *p)
    node(ax, *pts[0], readout="designated")

def all_channel(ax):
    ang = np.linspace(np.pi / 2, np.pi / 2 + 2 * np.pi, 6)[:-1]
    pts = [(0.78 * np.cos(a), 0.78 * np.sin(a)) for a in ang]
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            edge(ax, pts[i], pts[j], lw=0.8, color=MESH_COLOR)
    for p in pts[1:]:
        node(ax, *p)
    node(ax, *pts[0], readout="designated")

PANELS = [
    (tiered_hierarchy, "Tiered hierarchy", 7, "tiered aggregation to an apex"),
    (wheel,            "Wheel",            5, "single hub, one hop in"),
    (lattice,          "Lattice",          3, "two branches feed one synthesis"),
    (chain,            "Chain",            5, "sequential line"),
    (circle,           "Circle",           5, "ring, no center"),
    (all_channel,      "All-channel",      5, "full mesh, single-hop all-to-all"),
]

def build():
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Times New Roman", "DejaVu Serif", "Liberation Serif"],
        "font.size": 10,
    })
    fig, axes = plt.subplots(2, 3, figsize=(10.5, 7.4))
    for ax, (drawer, name, n, routing) in zip(axes.flat, PANELS):
        setup(ax)
        drawer(ax)
        ax.set_title(f"{name}  ({n} nodes)", fontsize=12, pad=2, weight="bold")
        ax.text(0.0, -1.0, routing, ha="center", va="center", fontsize=9.5,
                style="italic", color="#333333")

    fig.text(0.5, 0.955, "Built-in convergence",
             ha="center", fontsize=11.5, weight="bold", color="#2c5d9b")
    fig.text(0.5, 0.475, "Distributed peer routing",
             ha="center", fontsize=11.5, weight="bold", color="#333333")

    # Two-entry legend
    leg = fig.add_axes([0.0, 0.0, 1.0, 0.07]); leg.axis("off")
    leg.plot([0.135], [0.62], marker="o", markersize=13, markerfacecolor=INTEGRATOR,
             markeredgecolor="black", markeredgewidth=1.2, transform=leg.transAxes, clip_on=False)
    leg.text(0.152, 0.62, "structurally privileged integration node", transform=leg.transAxes,
             va="center", fontsize=9.5)
    leg.plot([0.135], [0.18], marker="o", markersize=13, markerfacecolor="white",
             markeredgecolor=DESIGNATED, markeredgewidth=2.6, transform=leg.transAxes, clip_on=False)
    leg.text(0.152, 0.18, "experimentally designated readout node (topology has no privileged integrator)",
             transform=leg.transAxes, va="center", fontsize=9.5)

    fig.subplots_adjust(left=0.02, right=0.98, top=0.92, bottom=0.11,
                        hspace=0.42, wspace=0.05)
    return fig

def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fig = build()
    for ext in ("pdf", "png"):
        out = OUT_DIR / f"fig1.{ext}"
        fig.savefig(out, dpi=300, bbox_inches="tight")
        print(f"Wrote: {out}")

if __name__ == "__main__":
    main()
