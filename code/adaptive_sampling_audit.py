"""
Adaptive-sampling audit: discovery vs. holdout reanalysis
=========================================================
Two experimental cells were expanded from an exploratory N=10 sweep:
  - directed_hierarchy / complex / {positional, baseline}: 10 -> 25 (both arms +15)
  - lattice / simple / {declared, implicit, baseline}:      10 -> 30 (each +20)
The published tests POOL original + added and run fixed-sample tests. Because the
expansion was triggered after seeing the exploratory results, the pooled p-values
are not clean confirmation. This script splits each cell by source file
(original = discovery; added = a SUBSEQUENT out-of-sample check -- NOT a
preregistered confirmatory sample, since the expansion decision was informed
by the exploratory result) and reports discovery / holdout / pooled for the
two contrasts. Read the split as a transparency diagnostic, not as proof that
the pooled p-values are or are not valid confirmation.

Provenance (file timestamps):
  ORIGINAL (discovery): ...T13-34-54 (baselines), ...T19-20-39 (authority sweep)
  ADDED (holdout):      ...T21-20-41 (lattice +20), ...T21-56-09 (DH positional +15),
                        ...T23-32-30 (DH baseline +15)

Run from project root:  python3 analysis/adaptive_sampling_audit.py
Requires scipy. Methods match the paper: Welch t + Cohen's d (quality_score);
Fisher exact + Cohen's h (correct). Pooled results reproduce the published
values (DH d=0.60 p=.041; lattice h=0.27 p=.435).
"""
import csv, glob, os, math
from scipy import stats

ORIG = {'13-34-54', '19-20-39'}
def source_tag(basename):
    return 'orig' if basename[-12:-4] in ORIG else 'added'

rows = []
for f in glob.glob('data/*.csv'):
    tag = source_tag(os.path.basename(f))
    for r in csv.DictReader(open(f)):
        r['_src'] = tag
        rows.append(r)

def quality(topo, task, auth, src):
    return [float(r['quality_score']) for r in rows
            if r['topology'] == topo and r['task_type'] == task and r['authority'] == auth
            and (src == 'all' or r['_src'] == src) and r['quality_score'] not in ('', 'NA')]

def accuracy(topo, task, auth, src):
    return [int(r['correct']) for r in rows
            if r['topology'] == topo and r['task_type'] == task and r['authority'] == auth
            and (src == 'all' or r['_src'] == src)]

def cohens_d(a, b):
    na, nb = len(a), len(b)
    sp = math.sqrt(((na-1)*stats.tvar(a) + (nb-1)*stats.tvar(b)) / (na+nb-2))
    return (sum(a)/na - sum(b)/nb) / sp

def cohens_h(p1, p2):
    return 2*math.asin(math.sqrt(p1)) - 2*math.asin(math.sqrt(p2))

print("CONTRAST 1: DH complex positional vs baseline (quality_score, Welch t)")
for label, src in [("Discovery (orig 10v10)", "orig"),
                   ("Holdout   (added 15v15) <- subsequent (out-of-sample)", "added"),
                   ("Pooled    (25v25) [published d=0.60 p=.041]", "all")]:
    p = quality('directed_hierarchy', 'complex', 'positional', src)
    b = quality('directed_hierarchy', 'complex', 'baseline', src)
    t, pv = stats.ttest_ind(p, b, equal_var=False)
    print(f"  {label}: pos {sum(p)/len(p):.2f} (n={len(p)}) vs base {sum(b)/len(b):.2f} "
          f"(n={len(b)})  d={cohens_d(p,b):.2f}  p={pv:.3f}")

print("\nCONTRAST 2: lattice simple declared vs implicit (correct, Fisher exact)")
for label, src in [("Discovery (orig 10v10)", "orig"),
                   ("Holdout   (added 20v20) <- subsequent (out-of-sample)", "added"),
                   ("Pooled    (30v30) [published h=0.27 p=.435]", "all")]:
    d = accuracy('lattice', 'simple', 'declared', src)
    i = accuracy('lattice', 'simple', 'implicit', src)
    sd, si, nd, ni = sum(d), sum(i), len(d), len(i)
    _, pv = stats.fisher_exact([[sd, nd-sd], [si, ni-si]])
    print(f"  {label}: declared {sd}/{nd}={sd/nd:.2f} vs implicit {si}/{ni}={si/ni:.2f}  "
          f"h={cohens_h(sd/nd, si/ni):.2f}  p={pv:.3f}")
