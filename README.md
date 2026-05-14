# M2M Bavelas Groups — Replication Materials

Working paper: *Revisiting Bavelas Groups: Topology, Task Type, and Machine Authority in Machine-to-Machine Problem Solving*.

A simulation-based study applying the classic Bavelas communication network paradigm to networks of large language model (LLM) agents.

---

## Project layout

```
.
├── manuscript/          Working manuscript (V8.docx is the current version)
├── data/                Canonical CSVs from the experiment
│   ├── DATA_CORRECTIONS.md          Documentation of any post-collection corrections
│   ├── M2M_Bavelas_Groups_results_2026-04-03T13-34-54.csv   baseline conditions (120 trials)
│   ├── M2M_Bavelas_Groups_results_2026-04-03T19-20-39.csv   authority conditions (100 trials)
│   ├── M2M_Bavelas_Groups_results_2026-04-03T21-20-41.csv   lattice simple supplement (60 trials, N=30/cell)
│   ├── M2M_Bavelas_Groups_results_2026-04-03T21-56-09.csv   directed hierarchy complex positional supplement (15 trials, N=25)
│   ├── M2M_Bavelas_Groups_results_2026-04-03T23-32-30.csv   directed hierarchy complex baseline supplement (15 trials, N=25)
│   └── _archive_pre_fix/            Pre-fix CSVs from the simulator-bug period; not used by analysis
├── analysis/            Analysis scripts (Python 3, stdlib only)
│   ├── stats_check.py               Reproduces all H1–H8 inferential tests (Welch t, Fisher's exact, Cohen's d/h)
│   ├── regression_analysis.py       Reproduces LPM, OLS, and the structural-fit interaction model
│   └── deprecated/                  Old scripts no longer in use
├── simulation/          The browser-based simulator that produced the canonical CSVs
│   ├── bavelas_sim.html             Self-contained HTML; requires an Anthropic API key entered at runtime
│   └── (Python equivalent files for backend variants)
└── references/          Source PDFs and notes for cited work
```

---

## Reproducing the manuscript's numbers

### Quick path (what most replicators want)

```bash
cd analysis/
python3 stats_check.py            # All H1–H8 inferential statistics
python3 regression_analysis.py    # LPM, OLS, structural-fit interaction model
```

Both scripts:
- Use only the Python standard library (`csv`, `math`, `statistics`, `re`).
- Load the 5 canonical CSVs in `../data/`.
- Apply documented data corrections at load time (see `data/DATA_CORRECTIONS.md`); raw CSVs are not modified.
- Emit a one-line stderr message confirming the correction count: `[data corrections applied: N row(s); see data/DATA_CORRECTIONS.md]`.

The values printed by these scripts match the values reported in `manuscript/M2M Bavelas Groups V8.docx` exactly.

### Independent verification

For independent confirmation, the structural-fit interaction model can be re-run in any standard regression environment (R, statsmodels, Stata) using the same z-standardized pooled-baseline specification described in §9.6 of the manuscript. The 5 canonical CSVs plus the in-script correction in `apply_data_corrections()` define the analytic dataset.

---

## Key dataset summary

| Topology | Authority | Task | N |
|---|---|---|---|
| wheel | baseline / positional / inverted | simple, complex | 10 each cell |
| circle | baseline | simple, complex | 10 each |
| chain | baseline | simple, complex | 10 each |
| all-channel | baseline | simple, complex | 10 each |
| directed hierarchy | baseline | simple | 10 |
| directed hierarchy | baseline | complex | **25** (supplemented) |
| directed hierarchy | positional | simple | 10 |
| directed hierarchy | positional | complex | **25** (supplemented) |
| lattice | baseline / implicit / declared | simple | **30 each** (supplemented) |
| lattice | baseline / implicit / declared | complex | 10 each |

Total: 310 trials.

---

## Running the simulator from scratch

The simulator (`simulation/bavelas_sim.html`) is self-contained. Open it in a browser, paste an Anthropic API key into the input field, configure the run, and execute. Results download as CSV.

LLM outputs are stochastic. The simulator does not pin model temperature, so a fresh run will produce similar distributions to the canonical CSVs but not identical numbers. The canonical CSVs in `data/` are the authoritative record for the manuscript.

---

## Data corrections

See `data/DATA_CORRECTIONS.md` for the full list of post-collection corrections applied at script load time. As of 2026-04-28 there is one correction: a single row in the circle simple baseline cell whose `correct` flag was a false negative due to a markdown-prefix scoring artifact in an earlier version of the simulator. The raw CSV is preserved unchanged; the correction is applied in memory by both analysis scripts.
