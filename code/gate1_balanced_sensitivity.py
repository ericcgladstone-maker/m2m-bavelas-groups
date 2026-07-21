"""
Gate 1 sensitivity audit: do the headline topology models hold in the ORIGINAL
balanced baseline sweep (first N=10 per cell), before outcome-informed expansion?

Compares the published expanded-sample models against balanced first-10 models:
  - Simple-task accuracy LPM (topology indicators, all-channel reference); HC3 robust SEs.
  - Complex-task quality OLS (topology indicators).
  - Pooled task x topology interaction on within-task z-standardized performance.

"First 10" = the original baseline sweep: per (topology, task_type) baseline cell,
the 10 chronologically-earliest trials (expansions were collected later).

Run:  python3 analysis/gate1_balanced_sensitivity.py
"""
import csv
from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

DATA = Path(__file__).parent.parent / "data"
CSVS = ["M2M_Bavelas_Groups_results_2026-04-03T13-34-54.csv",
        "M2M_Bavelas_Groups_results_2026-04-03T19-20-39.csv",
        "M2M_Bavelas_Groups_results_2026-04-03T21-20-41.csv",
        "M2M_Bavelas_Groups_results_2026-04-03T21-56-09.csv",
        "M2M_Bavelas_Groups_results_2026-04-03T23-32-30.csv"]
TOPOS = ["all_channel", "chain", "circle", "directed_hierarchy", "lattice", "wheel"]

rows = []
for fi, fn in enumerate(CSVS):
    for j, r in enumerate(csv.DictReader(open(DATA / fn))):
        r["_chrono"] = (fi, int(r.get("trial_index") or j))
        # circle 'emery' normalization (matches figure scripts)
        if (r["topology"] == "circle" and r["task_type"] == "simple" and r["correct"] == "0"
                and "emery" in (r.get("answer_given") or "").lower()
                and "emery" in (r.get("answer_correct") or "").lower()):
            r["correct"] = "1"
        rows.append(r)

def cell(topo, task, first10=False):
    sub = [r for r in rows if r["topology"] == topo and r["task_type"] == task
           and r["authority"] == "baseline"]
    sub.sort(key=lambda r: r["_chrono"])
    return sub[:10] if first10 else sub

def simple_df(first10):
    rec = []
    for t in TOPOS:
        for r in cell(t, "simple", first10):
            if r["correct"] != "":
                rec.append({"topology": t, "correct": int(r["correct"])})
    return pd.DataFrame(rec)

def complex_df(first10):
    rec = []
    for t in TOPOS:
        for r in cell(t, "complex", first10):
            if r["quality_score"] not in ("", "None"):
                rec.append({"topology": t, "quality": float(r["quality_score"])})
    return pd.DataFrame(rec)

def interaction_df(first10):
    s = simple_df(first10).rename(columns={"correct": "perf"}); s["task"] = 0
    c = complex_df(first10).rename(columns={"quality": "perf"}); c["task"] = 1
    for d in (s, c):
        d["perf_z"] = (d["perf"] - d["perf"].mean()) / d["perf"].std(ddof=1)
    return pd.concat([s, c], ignore_index=True)

def run(label, first10):
    print(f"\n{'='*72}\n{label}\n{'='*72}")
    sd = simple_df(first10)
    m = smf.ols("correct ~ C(topology, Treatment('all_channel'))", data=sd).fit(cov_type="HC3")
    print(f"SIMPLE LPM  N={int(m.nobs)}  (HC3 robust SEs)")
    for name in m.params.index:
        if "directed_hierarchy" in name or "circle" in name or "lattice" in name:
            print(f"   {name.split('T.')[-1].rstrip(']'):<20} b={m.params[name]:+.3f}  p={m.pvalues[name]:.4g}")
    cd = complex_df(first10)
    mc = smf.ols("quality ~ C(topology, Treatment('all_channel'))", data=cd).fit()
    print(f"COMPLEX OLS N={int(mc.nobs)}  R2={mc.rsquared:.3f}  (any pairwise topo p<.05? "
          f"{'yes' if (mc.pvalues.drop('Intercept') < .05).any() else 'no'})")
    idf = interaction_df(first10)
    mi = smf.ols("perf_z ~ C(topology, Treatment('all_channel')) * task", data=idf).fit()
    print(f"INTERACTION N={int(mi.nobs)}")
    for name in mi.params.index:
        if ":task" in name and ("directed_hierarchy" in name or "circle" in name):
            who = "DH x task" if "directed_hierarchy" in name else "circle x task"
            print(f"   {who:<14} b={mi.params[name]:+.3f}  p={mi.pvalues[name]:.4g}")

run("BALANCED  (first N=10 per cell)  -- original sweep", first10=True)
run("EXPANDED  (published analyzed samples)", first10=False)
