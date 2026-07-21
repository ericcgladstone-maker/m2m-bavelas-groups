# Communication topology shapes collective problem solving in networks of machine agents — Data and Code

Replication materials for Gladstone, E. & Brashears, M. E., *Communication topology shapes collective problem solving in networks of machine agents*.

A study applying the classic Bavelas communication-network paradigm to networks of stateless large language model (LLM) agents. Six communication architectures are crossed with two task types, with additional manipulations of model capability, structural placement, and capability disclosure, across 310 trials.

> **Naming note.** The architecture called the **tiered hierarchy** in the paper is labeled **`directed_hierarchy`** in the data and code, which retain the original development names.

---

## Contents

```
.
├── README.md
├── DATA_CORRECTIONS.md              Post-collection corrections applied at analysis load time
├── data/                            The five final analysis CSVs (310 trials total)
│   ├── ...T13-34-54.csv             Baseline conditions (120 trials)
│   ├── ...T19-20-39.csv             Status/capability conditions (100 trials)
│   ├── ...T21-20-41.csv             Lattice simple-task expansion (60 trials, N = 30/cell)
│   ├── ...T21-56-09.csv             Tiered-hierarchy complex positional expansion (15 trials)
│   └── ...T23-32-30.csv             Tiered-hierarchy complex baseline expansion (15 trials)
├── code/
│   ├── stats_check.py               Pairwise inferential tests (Welch t, Fisher exact, Cohen's d/h)
│   ├── regression_analysis.py       LPM, OLS, and the pooled standardized topology-by-task interaction
│   ├── gate1_balanced_sensitivity.py  Balanced first-10-per-cell sensitivity models (HC3 robust SEs)
│   ├── adaptive_sampling_audit.py   Pooled vs. subsequent-sample comparison for the expanded contrasts
│   ├── figure1_information_routing.py   Figure 1 (architecture schematic)
│   ├── figure2_baseline_landscape.py    Figure 2 (baseline performance landscape)
│   ├── figure3_inferential_contrasts.py Figure 3 (communication cost + interaction forest)
│   ├── figure5_capability_placement.py  Figure 4 (capability placement + declared status)
│   └── bavelas_sim.html             The browser-based simulator that produced the canonical CSVs
└── figures/                         Rendered figures (fig1–fig4, PDF and PNG)
```

---

## Reproducing the reported numbers

The core analysis scripts use only the Python standard library (`csv`, `math`, `statistics`, `re`):

```bash
cd code/
python3 stats_check.py            # pairwise inferential statistics
python3 regression_analysis.py    # LPM, OLS, topology-by-task interaction
```

Both scripts load the five CSVs from `../data/` and apply the documented corrections at load time (see `DATA_CORRECTIONS.md`); the raw CSVs are never modified. Each emits a one-line stderr message confirming the correction count.

Two auxiliary scripts reproduce the robustness analyses reported in the Methods:

```bash
python3 gate1_balanced_sensitivity.py   # balanced first-10-per-cell models with HC3 robust SEs
python3 adaptive_sampling_audit.py      # discovery vs. subsequent-sample comparison
```

The figure-generation scripts reproduce the data-bearing content of Figures 1 through 4 from the deposited data.

---

## Dataset summary

| Architecture | Condition | Task | N |
|---|---|---|---|
| Wheel | baseline / positional / inverted | simple, complex | 10 each cell |
| Circle | baseline | simple, complex | 10 each |
| Chain | baseline | simple, complex | 10 each |
| All-channel | baseline | simple, complex | 10 each |
| Tiered hierarchy (`directed_hierarchy`) | baseline | simple | 10 |
| Tiered hierarchy (`directed_hierarchy`) | baseline | complex | **25** (expanded) |
| Tiered hierarchy (`directed_hierarchy`) | positional | simple | 10 |
| Tiered hierarchy (`directed_hierarchy`) | positional | complex | **25** (expanded) |
| Lattice | baseline / implicit / declared | simple | **30 each** (expanded) |
| Lattice | baseline / implicit / declared | complex | 10 each |

Total: **310 trials** (220 initial-sweep + 90 adaptive follow-up).

---

## Running the simulator

`code/bavelas_sim.html` is self-contained. Open it in a browser, paste a user-supplied Anthropic API key into the input field, configure the run, and execute; results download as CSV. **No API keys or other credentials are included in these materials.**

LLM outputs are stochastic and the simulator does not pin model temperature, so a fresh run produces similar distributions to the canonical CSVs but not identical numbers. The CSVs in `data/` are the authoritative record for the paper.

---

## Data corrections

See `DATA_CORRECTIONS.md` for the full list of post-collection corrections applied in memory at analysis load time. The raw CSVs are preserved unchanged.
