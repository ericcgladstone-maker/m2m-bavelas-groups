# Data Corrections Log

All corrections to raw CSV data are documented here with date, file, field, old value, new value, and rationale.

---

## Correction 1 — 2026-04-16

**File:** `M2M_Bavelas_Groups_results_2026-04-03T13-34-54.csv`
**Row:** Trial 28 (line 29 of CSV)
**Condition:** circle, simple, constraint_sat, baseline, trial_index 8

**Field changed:** `correct`
**Old value:** `0`
**New value:** `1`

**Rationale:** The agent's answer was `**answer: emery` and the correct answer was `Emery`. The answer is correct but the automated scorer failed to strip the leading markdown formatting (`**answer: `), causing a false negative. Manual review confirms the agent produced the correct answer. This scoring error was first identified during the Session 8 data integrity check (2026-04-03) and the manuscript narrative was corrected to .70 at that time, but the underlying CSV was not updated until now.

**Impact on reported statistics:**
- Circle simple baseline accuracy: .60 (6/10) -> .70 (7/10)
- LPM circle coefficient: +.50 (p = .017) -> +.60 (p = .004)
- LPM R²: .220 -> .235
- Topology × task type interaction (z-standardized OLS, N = 155): circle × task coef shifts from -1.04 (p = .089, marginal) to -1.23 (p = .043, significant). DH × task interaction is essentially unchanged (-1.82, p = .001). Circle × task, previously marginal, becomes a confirmed crossover finding alongside DH.
- Overall simple-task accuracy total: .54 (91/170) -> .54 (92/170)
- No other coefficients, p-values, or inferential conclusions change. No H1-H8 outcome changes.

**How analysis scripts handle this:**
Both `analysis/stats_check.py` and `analysis/regression_analysis.py` apply this correction in memory at CSV load time. The raw CSV is preserved unchanged. To verify the correction is being applied, look for the `apply_data_corrections()` call near the top of each script.
