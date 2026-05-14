import csv, math, sys, io
from collections import defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

files = [
    '../data/M2M_Bavelas_Groups_results_2026-04-03T13-34-54.csv',
    '../data/M2M_Bavelas_Groups_results_2026-04-03T19-20-39.csv',
    '../data/M2M_Bavelas_Groups_results_2026-04-03T21-20-41.csv',
    '../data/M2M_Bavelas_Groups_results_2026-04-03T21-56-09.csv',
    '../data/M2M_Bavelas_Groups_results_2026-04-03T23-32-30.csv',
]
rows = []
for f in files:
    with open(f, newline='', encoding='utf-8') as fh:
        for row in csv.DictReader(fh):
            rows.append(row)

def apply_data_corrections(rows):
    """Apply documented data corrections from data/DATA_CORRECTIONS.md.
    Raw CSVs are preserved unchanged; corrections are applied here at load time."""
    n_corrected = 0
    for r in rows:
        # Correction 1 (2026-04-16): Trial 28 circle simple, agent answered "**answer: emery"
        # which scorer regex failed to strip. Manual review confirms correct answer.
        if (r['topology'] == 'circle' and r['task_type'] == 'simple'
            and r['correct'] == '0'
            and 'emery' in (r.get('answer_given') or '').lower()
            and 'emery' in (r.get('answer_correct') or '').lower()):
            r['correct'] = '1'
            n_corrected += 1
    return n_corrected

_n_corr = apply_data_corrections(rows)
sys.stderr.write(f"[data corrections applied: {_n_corr} row(s); see data/DATA_CORRECTIONS.md]\n")

def sf(v):
    try: return float(v) if v not in ('','None',None) else None
    except: return None

# -------------------------------------------------------
# Matrix utilities (pure Python)
# -------------------------------------------------------
def mat_mul(A, B):
    n, m, p = len(A), len(A[0]), len(B[0])
    return [[sum(A[i][k]*B[k][j] for k in range(m)) for j in range(p)] for i in range(n)]

def gauss_solve(A, b):
    """Solve Ax=b via Gaussian elimination with partial pivoting."""
    n = len(b)
    A = [row[:] for row in A]
    b = b[:]
    for col in range(n):
        max_row = max(range(col, n), key=lambda r: abs(A[r][col]))
        A[col], A[max_row] = A[max_row], A[col]
        b[col], b[max_row] = b[max_row], b[col]
        if abs(A[col][col]) < 1e-14: continue
        for row in range(col+1, n):
            f = A[row][col] / A[col][col]
            for j in range(col, n): A[row][j] -= f * A[col][j]
            b[row] -= f * b[col]
    x = [0.0]*n
    for i in range(n-1, -1, -1):
        if abs(A[i][i]) < 1e-14: x[i] = 0.0
        else: x[i] = (b[i] - sum(A[i][j]*x[j] for j in range(i+1, n))) / A[i][i]
    return x

def mat_inv(A):
    n = len(A)
    cols = []
    for j in range(n):
        e = [1.0 if i==j else 0.0 for i in range(n)]
        cols.append(gauss_solve(A, e))
    # cols[j] = j-th column of inverse
    return [[cols[j][i] for j in range(n)] for i in range(n)]

def ols_fit(X_data, y_data):
    """X_data: list of rows, y_data: list of floats.
    Returns coef, se, t_stats, p_vals, R2."""
    n = len(y_data)
    p = len(X_data[0])
    # X^T X
    XtX = [[sum(X_data[i][k]*X_data[i][j] for i in range(n)) for j in range(p)] for k in range(p)]
    Xty = [sum(X_data[i][k]*y_data[i] for i in range(n)) for k in range(p)]
    coef = gauss_solve(XtX, Xty)
    yhat = [sum(X_data[i][k]*coef[k] for k in range(p)) for i in range(n)]
    ss_res = sum((y_data[i]-yhat[i])**2 for i in range(n))
    ss_tot = sum((y_data[i] - sum(y_data)/n)**2 for i in range(n))
    r2 = 1 - ss_res/ss_tot if ss_tot > 0 else 0.0
    s2 = ss_res / (n - p) if n > p else 0.0
    inv = mat_inv(XtX)
    se = [math.sqrt(max(s2 * inv[i][i], 0)) for i in range(p)]
    t_stats = [coef[i]/se[i] if se[i] > 0 else float('inf') for i in range(p)]
    p_vals = [t_pvalue(ts, n-p) for ts in t_stats]
    return coef, se, t_stats, p_vals, r2

def ibeta(x, a, b):
    from math import lgamma, exp, log
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    if x > (a+1)/(a+b+2): return 1.0 - ibeta(1-x, b, a)
    lbeta_ab = lgamma(a)+lgamma(b)-lgamma(a+b)
    front = exp(a*log(x)+b*log(1-x)-lbeta_ab)/a
    TINY=1e-30; f=TINY; C=f; D=0.0
    for m in range(150):
        for parity in [0,1]:
            if m==0 and parity==0: d=1.0
            elif parity==0: d=(m*(b-m)*x)/((a+2*m-1)*(a+2*m))
            else: d=-((a+m)*(a+b+m)*x)/((a+2*m)*(a+2*m+1))
            D=1+d*D
            if abs(D)<TINY: D=TINY
            D=1/D
            C=1+d/C
            if abs(C)<TINY: C=TINY
            delta=C*D; f*=delta
            if abs(delta-1)<1e-10: break
    return min(front*f, 1.0)

def t_pvalue(t, df):
    t = abs(t)
    if df <= 0: return float('nan')
    x = df/(df+t*t)
    return ibeta(x, df/2.0, 0.5)

def star(p):
    if p<.001: return '***'
    if p<.01: return '** '
    if p<.05: return '*  '
    if p<.10: return '.  '
    return 'ns '

def print_reg(labels, coef, se, t_stats, p_vals, r2, n, title):
    print(f'\n{"="*72}')
    print(title)
    print(f'  N={n}  R2={r2:.3f}')
    print(f'  {"Predictor":<30} {"Coef":>8} {"SE":>7} {"t":>7} {"p":>8}')
    for lab, c, e, t, pv in zip(labels, coef, se, t_stats, p_vals):
        print(f'  {lab:<30} {c:>8.3f} {e:>7.3f} {t:>7.2f} {pv:>8.4f} {star(pv)}')

# -------------------------------------------------------
# REGRESSION 1: Topology -> Simple accuracy (linear prob model)
# Reference category: all_channel
# -------------------------------------------------------
topos_ordered = ['wheel','circle','chain','directed_hierarchy','lattice']  # ref=all_channel
simple_base = [r for r in rows if r['task_type']=='simple' and r['authority']=='baseline']

X1, y1 = [], []
for r in simple_base:
    c = sf(r['correct'])
    if c is None: continue
    top = r['topology']
    row = [1.0] + [1.0 if top==t else 0.0 for t in topos_ordered]
    X1.append(row); y1.append(c)

labels1 = ['Intercept (all_channel)'] + topos_ordered
coef1, se1, t1, p1, r2_1 = ols_fit(X1, y1)
print_reg(labels1, coef1, se1, t1, p1, r2_1, len(y1),
    'REG 1: Topology -> Simple Task Accuracy (LPM, ref=all_channel)')
print('  Interpretation: coef = difference in P(correct) vs. all_channel')

# -------------------------------------------------------
# REGRESSION 2: Topology -> Complex quality (OLS)
# Reference: all_channel
# -------------------------------------------------------
complex_base = [r for r in rows if r['task_type']=='complex' and r['authority']=='baseline']

X2, y2 = [], []
for r in complex_base:
    q = sf(r['quality_score'])
    if q is None: continue
    top = r['topology']
    row = [1.0] + [1.0 if top==t else 0.0 for t in topos_ordered]
    X2.append(row); y2.append(q)

coef2, se2, t2, p2, r2_2 = ols_fit(X2, y2)
print_reg(labels2 := labels1, coef2, se2, t2, p2, r2_2, len(y2),
    'REG 2: Topology -> Complex Task Quality (OLS, ref=all_channel)')
print('  Interpretation: coef = difference in quality score (4-20) vs. all_channel')

# -------------------------------------------------------
# REGRESSION 3: Structural fit INTERACTION (H2)
# Pool simple+complex baseline, DV=standardized performance
# Test topology x task_type interaction
# This is the key crossover test
# -------------------------------------------------------
print(f'\n{"="*72}')
print('REG 3: STRUCTURAL FIT INTERACTION (H2)')
print('  DV: standardized performance (z-scored within task type)')
print('  Predictors: topology dummies, task_type, topology x task_type')
print('  Reference: all_channel x complex')

# Z-score within task type
def zscore(vals):
    v = [x for x in vals if x is not None]
    m = sum(v)/len(v)
    s = math.sqrt(sum((x-m)**2 for x in v)/(len(v)-1))
    return m, s

# Simple: accuracy; Complex: quality (standardized)
simple_all = [(r['topology'], sf(r['correct'])) for r in rows
              if r['task_type']=='simple' and r['authority']=='baseline' and r['correct']!='']
complex_all = [(r['topology'], sf(r['quality_score'])) for r in rows
               if r['task_type']=='complex' and r['authority']=='baseline' and r['quality_score']!='']

s_vals = [x[1] for x in simple_all]
c_vals = [x[1] for x in complex_all]
sm, ss = zscore(s_vals)
cm, cs = zscore(c_vals)

pooled = []
for top, v in simple_all:
    if v is not None:
        pooled.append({'topo': top, 'task': 0, 'perf': (v-sm)/ss})  # task=0: simple
for top, v in complex_all:
    if v is not None:
        pooled.append({'topo': top, 'task': 1, 'perf': (v-cm)/cs})  # task=1: complex

print(f'  N={len(pooled)} (pooled)')

# Predictors: intercept, task(simple=0,complex=1), topology dummies, topology x task interactions
# ref = all_channel x complex (task=1, topo=all_channel)
topos_int = ['wheel','circle','chain','directed_hierarchy','lattice']
X3, y3 = [], []
for rec in pooled:
    top = rec['topo']
    task = rec['task']
    topo_dums = [1.0 if top==t else 0.0 for t in topos_int]
    task_x_topo = [task * d for d in topo_dums]
    row = [1.0, float(task)] + topo_dums + task_x_topo
    X3.append(row); y3.append(rec['perf'])

lab3 = (['Intercept(all_ch,complex)', 'task(simple=0)'] +
        [f'topo_{t}' for t in topos_int] +
        [f'task x topo_{t}' for t in topos_int])
coef3, se3, t3, p3, r2_3 = ols_fit(X3, y3)
print_reg(lab3, coef3, se3, t3, p3, r2_3, len(y3),
    'REG 3: Structural Fit Interaction (pooled, z-scored)')

# Key interactions: task x topology — these test whether the topology's
# advantage REVERSES between simple and complex (the crossover prediction)
print('\n  KEY INTERACTION TERMS (topology x task_type):')
print('  Positive = topology gains MORE on simple relative to complex vs. all_channel')
print('  Negative = topology gains MORE on complex relative to simple vs. all_channel')
for i, lab in enumerate(lab3):
    if 'task x topo' in lab:
        print(f'    {lab:<30} coef={coef3[i]:>7.3f} p={p3[i]:.4f} {star(p3[i])}')

# -------------------------------------------------------
# REGRESSION 4: Authority effect on complex quality (pooled wheel+DH)
# -------------------------------------------------------
print(f'\n{"="*72}')
print('REG 4: Authority -> Complex Quality (wheel + DH combined, OLS)')
auth_rows = [r for r in rows
             if r['task_type']=='complex'
             and r['topology'] in ('wheel','directed_hierarchy')]

# Authority dummies: ref=baseline
auths = ['positional','inverted']
X4, y4 = [], []
for r in auth_rows:
    q = sf(r['quality_score'])
    if q is None: continue
    auth = r['authority']
    topo = r['topology']
    row = ([1.0,
            1.0 if topo=='directed_hierarchy' else 0.0] +
           [1.0 if auth==a else 0.0 for a in auths])
    X4.append(row); y4.append(q)

lab4 = ['Intercept(wheel,baseline)', 'directed_hierarchy', 'positional', 'inverted']
coef4, se4, t4, p4, r2_4 = ols_fit(X4, y4)
print_reg(lab4, coef4, se4, t4, p4, r2_4, len(y4),
    'REG 4: Authority -> Complex Quality (wheel+DH pooled)')

# -------------------------------------------------------
# POWER ANALYSIS for potential new runs
# -------------------------------------------------------
print(f'\n{"="*72}')
print('POWER ANALYSIS: HOW MANY MORE TRIALS NEEDED?')
print('  For two-sample Fisher exact, effect h=0.73 (declared vs. implicit):')
for n_per in [10,15,20,25,30]:
    # Approximate power using normal approximation
    # delta = h * sqrt(n/2) ~ z-score under H1
    z = 0.73 * math.sqrt(n_per/2)
    # Power ~ P(Z > 1.96 - delta) (one-tailed, approx for two-tailed at alpha=.05)
    power = 0.5 * math.erfc((1.96 - z) / math.sqrt(2))
    print(f'    N={n_per:>3} per cell: approx power = {power:.2f}')

print()
print('  For Welch t-test, d=0.59 (wheel vs DH complex quality):')
for n_per in [10,15,20,30,40,50]:
    z = 0.59 * math.sqrt(n_per/2)
    power = 0.5 * math.erfc((1.96 - z) / math.sqrt(2))
    print(f'    N={n_per:>3} per cell: approx power = {power:.2f}')

print()
print('  For Welch t-test, d=0.80 (DH positional vs baseline complex):')
for n_per in [10,15,20,25,30]:
    z = 0.80 * math.sqrt(n_per/2)
    power = 0.5 * math.erfc((1.96 - z) / math.sqrt(2))
    print(f'    N={n_per:>3} per cell: approx power = {power:.2f}')
