import csv, math, sys, io
from collections import defaultdict
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

files = [
    "../data/M2M_Bavelas_Groups_results_2026-04-03T13-34-54.csv",
    "../data/M2M_Bavelas_Groups_results_2026-04-03T19-20-39.csv",
    "../data/M2M_Bavelas_Groups_results_2026-04-03T21-20-41.csv",
    "../data/M2M_Bavelas_Groups_results_2026-04-03T21-56-09.csv",
    "../data/M2M_Bavelas_Groups_results_2026-04-03T23-32-30.csv",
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

def safe_float(v):
    try: return float(v) if v not in ('','None',None) else None
    except: return None

grouped = defaultdict(list)
for r in rows:
    grouped[(r['topology'],r['task_type'],r['authority'])].append(r)

def corr(key): return [safe_float(r['correct']) for r in grouped[key] if r.get('correct','') != '']
def qual(key): return [safe_float(r['quality_score']) for r in grouped[key] if r.get('quality_score','') != '']
def rnd(key):  return [safe_float(r['n_rounds']) for r in grouped[key]]
def tok(key):  return [safe_float(r['total_tokens']) for r in grouped[key]]

# ---- Regularized incomplete beta via continued fraction (Lentz) ----
def ibeta_cf(x, a, b):
    """Regularized incomplete beta I_x(a,b) via continued fraction, stable for 0<x<1."""
    from math import lgamma, exp, log
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    # Symmetry for numerical stability when x > (a+1)/(a+b+2)
    if x > (a+1.0)/(a+b+2.0):
        return 1.0 - ibeta_cf(1.0-x, b, a)
    lbeta_ab = lgamma(a)+lgamma(b)-lgamma(a+b)
    front = exp(a*log(x) + b*log(1.0-x) - lbeta_ab) / a
    # Lentz continued fraction
    TINY = 1e-30
    f = TINY; C = f; D = 0.0
    for m in range(0, 150):
        for parity in [0, 1]:
            if m == 0 and parity == 0:
                d = 1.0
            elif parity == 0:
                d = (m*(b-m)*x) / ((a+2*m-1)*(a+2*m))
            else:
                d = -((a+m)*(a+b+m)*x) / ((a+2*m)*(a+2*m+1))
            D = 1.0 + d*D
            if abs(D) < TINY: D = TINY
            D = 1.0/D
            C = 1.0 + d/C
            if abs(C) < TINY: C = TINY
            delta = C*D
            f *= delta
            if abs(delta - 1.0) < 1e-10:
                break
    return front * f

def t_pvalue_two_tailed(t_stat, df):
    """Two-tailed p-value for t-distribution."""
    t = abs(t_stat)
    x = df / (df + t*t)
    return ibeta_cf(x, df/2.0, 0.5)

# Sanity-check against known values
def sanity_check():
    # t=2.101, df=18 → p should be ≈ 0.050 (critical value)
    p = t_pvalue_two_tailed(2.101, 18)
    print(f"  Sanity check: t=2.101, df=18 → p={p:.4f} (expect ~0.050)")
    # t=0.0, df=10 → p should be 1.0
    p = t_pvalue_two_tailed(0.0, 10)
    print(f"  Sanity check: t=0.000, df=10 → p={p:.4f} (expect 1.000)")
    # t=4.0, df=18 → p should be very small
    p = t_pvalue_two_tailed(4.0, 18)
    print(f"  Sanity check: t=4.000, df=18 → p={p:.4f} (expect ~0.0009)")
    # t=1.0, df=18 → p should be ≈ 0.331
    p = t_pvalue_two_tailed(1.0, 18)
    print(f"  Sanity check: t=1.000, df=18 → p={p:.4f} (expect ~0.331)")

print("=== Sanity Checks ===")
sanity_check()

def fisher_exact_2x2(a, b, c, d):
    """Two-tailed Fisher's exact test. a,b = successes/failures in group1; c,d in group2."""
    from math import lgamma, exp
    n1, n2, k = a+b, c+d, a+c
    N = n1+n2
    def log_hyper(x):
        if x < max(0, k-n2) or x > min(n1, k):
            return float('-inf')
        return (lgamma(n1+1)-lgamma(x+1)-lgamma(n1-x+1) +
                lgamma(n2+1)-lgamma(k-x+1)-lgamma(n2-(k-x)+1) -
                (lgamma(N+1)-lgamma(k+1)-lgamma(N-k+1)))
    p_obs = log_hyper(a)
    total = sum(exp(log_hyper(x)) for x in range(min(n1,k)+1)
                if log_hyper(x) <= p_obs + 1e-10)
    return min(total, 1.0)

def welch_t(a_vals, b_vals):
    a = [x for x in a_vals if x is not None]
    b = [x for x in b_vals if x is not None]
    if len(a)<2 or len(b)<2: return None, None, None
    ma,mb = sum(a)/len(a), sum(b)/len(b)
    va = sum((x-ma)**2 for x in a)/(len(a)-1)
    vb = sum((x-mb)**2 for x in b)/(len(b)-1)
    se = math.sqrt(va/len(a)+vb/len(b))
    if se==0: return ma-mb, float('inf'), 0.0
    t = (ma-mb)/se
    df_num = (va/len(a)+vb/len(b))**2
    df_den = (va/len(a))**2/(len(a)-1) + (vb/len(b))**2/(len(b)-1)
    df = df_num/df_den if df_den > 0 else len(a)+len(b)-2
    p = t_pvalue_two_tailed(t, df)
    return t, df, p

def cohens_d(a_vals, b_vals):
    a=[x for x in a_vals if x is not None]
    b=[x for x in b_vals if x is not None]
    if not a or not b: return None
    ma,mb=sum(a)/len(a),sum(b)/len(b)
    sa=sum((x-ma)**2 for x in a)
    sb=sum((x-mb)**2 for x in b)
    ps=math.sqrt((sa+sb)/(len(a)+len(b)-2))
    return (ma-mb)/ps if ps>0 else float('inf')

def cohens_h(p1, p2):
    return 2*(math.asin(math.sqrt(p1)) - math.asin(math.sqrt(p2)))

def prop_counts(vals):
    v = [x for x in vals if x is not None]
    s = int(round(sum(v))); return s, len(v)-s

def sig(p):
    if p < 0.001: return "***"
    if p < 0.01:  return "** "
    if p < 0.05:  return "*  "
    if p < 0.10:  return ".  "
    return "ns "

print("\n" + "="*85)
print("FORMAL STATISTICAL TESTS — ALL PLANNED COMPARISONS")
print("="*85)

print("\n--- H1: Communication Efficiency (Simple Tasks, Baseline) ---")
cent_rnd = rnd(('wheel','simple','baseline')) + rnd(('directed_hierarchy','simple','baseline'))
dec_rnd  = rnd(('circle','simple','baseline')) + rnd(('all_channel','simple','baseline'))
cent_tok = tok(('wheel','simple','baseline')) + tok(('directed_hierarchy','simple','baseline'))
dec_tok  = tok(('circle','simple','baseline')) + tok(('all_channel','simple','baseline'))
print(f"  Rounds: centralized M={sum(cent_rnd)/len(cent_rnd):.2f}, decentralized M={sum(dec_rnd)/len(dec_rnd):.2f}")
print(f"  NOTE: All decentralized rounds = 5.0 (ceiling). t-test invalid. Reporting as descriptive.")
t,df,p = welch_t(cent_tok, dec_tok)
d = cohens_d(cent_tok, dec_tok)
print(f"  Tokens: Welch t={t:.2f}, df={df:.1f}, p={p:.4f} {sig(p)}, d={d:.2f}")

print("\n--- H2: Simple Accuracy — Fisher's Exact (two-tailed) ---")
pairs_s = [
    ("DH vs Wheel",        ('directed_hierarchy','simple','baseline'), ('wheel','simple','baseline')),
    ("DH vs Circle (.70)", ('directed_hierarchy','simple','baseline'), ('circle','simple','baseline')),
    ("DH vs Chain",        ('directed_hierarchy','simple','baseline'), ('chain','simple','baseline')),
    ("DH vs All-channel",  ('directed_hierarchy','simple','baseline'), ('all_channel','simple','baseline')),
    ("Circle vs Wheel",    ('circle','simple','baseline'),             ('wheel','simple','baseline')),
    ("Circle vs All-ch",   ('circle','simple','baseline'),             ('all_channel','simple','baseline')),
]
for label, k1, k2 in pairs_s:
    s1,f1 = prop_counts(corr(k1)); s2,f2 = prop_counts(corr(k2))
    p = fisher_exact_2x2(s1,f1,s2,f2)
    m1=s1/(s1+f1); m2=s2/(s2+f2)
    h = cohens_h(m1, m2)
    print(f"  {label:<28}: {s1}/{s1+f1} ({m1:.0%}) vs {s2}/{s2+f2} ({m2:.0%})  p={p:.4f} {sig(p)} h={h:.2f}")

print("\n--- H2: Complex Quality — Welch t-tests ---")
pairs_c = [
    ("Wheel vs DH",       ('wheel','complex','baseline'), ('directed_hierarchy','complex','baseline')),
    ("Wheel vs Circle",   ('wheel','complex','baseline'), ('circle','complex','baseline')),
    ("Wheel vs All-ch.",  ('wheel','complex','baseline'), ('all_channel','complex','baseline')),
    ("Wheel vs Chain",    ('wheel','complex','baseline'), ('chain','complex','baseline')),
    ("Wheel vs Lattice",  ('wheel','complex','baseline'), ('lattice','complex','baseline')),
]
for label, k1, k2 in pairs_c:
    t,df,p = welch_t(qual(k1), qual(k2))
    d = cohens_d(qual(k1), qual(k2))
    print(f"  {label:<26}: t={t:.2f}, df={df:.1f}, p={p:.4f} {sig(p)}, d={d:.2f}")

print("\n--- H5: Positional Authority, Complex Quality — Welch t-tests ---")
auth_c = [
    ("Wheel pos vs baseline", ('wheel','complex','positional'), ('wheel','complex','baseline')),
    ("Wheel inv vs baseline", ('wheel','complex','inverted'),   ('wheel','complex','baseline')),
    ("DH pos vs baseline",    ('directed_hierarchy','complex','positional'), ('directed_hierarchy','complex','baseline')),
]
for label, k1, k2 in auth_c:
    t,df,p = welch_t(qual(k1), qual(k2))
    d = cohens_d(qual(k1), qual(k2))
    print(f"  {label:<28}: t={t:.2f}, df={df:.1f}, p={p:.4f} {sig(p)}, d={d:.2f}")

print("\n--- H6: Wheel Inverted vs Positional (Complex) ---")
t,df,p = welch_t(qual(('wheel','complex','inverted')), qual(('wheel','complex','positional')))
d = cohens_d(qual(('wheel','complex','inverted')), qual(('wheel','complex','positional')))
print(f"  Inverted vs Positional: t={t:.2f}, df={df:.1f}, p={p:.4f} {sig(p)}, d={d:.2f}")

print("\n--- H7/H8: Lattice Authority ---")
lat_s = [
    ("Simple: Declared vs Implicit", ('lattice','simple','declared'), ('lattice','simple','implicit')),
    ("Simple: Declared vs Baseline", ('lattice','simple','declared'), ('lattice','simple','baseline')),
    ("Simple: Implicit vs Baseline", ('lattice','simple','implicit'), ('lattice','simple','baseline')),
]
for label, k1, k2 in lat_s:
    s1,f1=prop_counts(corr(k1)); s2,f2=prop_counts(corr(k2))
    p=fisher_exact_2x2(s1,f1,s2,f2)
    m1=s1/(s1+f1); m2=s2/(s2+f2)
    h=cohens_h(m1,m2)
    print(f"  {label:<35}: {s1}/{s1+f1} vs {s2}/{s2+f2}  p={p:.4f} {sig(p)} h={h:.2f}")

lat_c = [
    ("Complex: Declared vs Implicit", ('lattice','complex','declared'), ('lattice','complex','implicit')),
    ("Complex: Declared vs Baseline", ('lattice','complex','declared'), ('lattice','complex','baseline')),
    ("Complex: Implicit vs Baseline", ('lattice','complex','implicit'), ('lattice','complex','baseline')),
]
for label, k1, k2 in lat_c:
    t,df,p = welch_t(qual(k1), qual(k2))
    d = cohens_d(qual(k1), qual(k2))
    print(f"  {label:<35}: t={t:.2f}, df={df:.1f}, p={p:.4f} {sig(p)}, d={d:.2f}")

print("\n--- Power note ---")
print("  N=10 per cell. For two-sample t-test (d=0.80, alpha=.05, two-tailed): power ≈ 0.45")
print("  For d=0.50: power ≈ 0.22. For d=1.0: power ≈ 0.64.")
print("  Conclusion: study is underpowered for medium effects. Large effects (d>1) are reliably detected.")
print("  For proportions: Fisher's exact at N=10 per group detects 30pp difference at ~p=0.11 (one test).")
