"""
=============================================================
  BAVELAS M2M SIMULATION — CONFIGURATION
  All parameters live here. Change anything you need.
=============================================================
"""

# ----------------------------------------------------------
# MODELS
# ----------------------------------------------------------
HIGH_CAPABILITY_MODEL  = "claude-sonnet-4-6"
BASELINE_MODEL         = "claude-haiku-4-5-20251001"

# ----------------------------------------------------------
# TRIAL COUNTS
# ----------------------------------------------------------
STUDY1_TRIALS_PER_CELL = 5   # exploratory sweep — keep low
STUDY2_TRIALS_PER_CELL = 30  # confirmatory — set after Study 1

# ----------------------------------------------------------
# ROUND LIMITS  (synthesis round is NOT counted against cap)
# ----------------------------------------------------------
MAX_ROUNDS_SIMPLE  = 5
MAX_ROUNDS_COMPLEX = 8

# ----------------------------------------------------------
# CONSENSUS DETECTION
# Terminate early if any two nodes produce outputs with
# pairwise cosine similarity >= this threshold
# ----------------------------------------------------------
CONSENSUS_THRESHOLD = 0.95

# ----------------------------------------------------------
# TASK DIFFICULTY
# Simple tasks: number of distractor attributes per node
# Complex tasks: degree of inter-node inconsistency (0–1)
# ----------------------------------------------------------
SIMPLE_DISTRACTORS_PER_NODE = 3   # higher = harder to eyeball
COMPLEX_INCONSISTENCY_LEVEL = 0.4 # proportion of perspectives that conflict

# ----------------------------------------------------------
# AGENT SETTINGS
# ----------------------------------------------------------
MAX_TOKENS_PER_RESPONSE = 512
TEMPERATURE             = 0.0   # deterministic for reproducibility
API_RETRY_ATTEMPTS      = 3
API_RETRY_DELAY_SECONDS = 5

# ----------------------------------------------------------
# COST ESTIMATES  (USD per million tokens, approximate)
# Used for pre-run cost projection only — not billed here
# ----------------------------------------------------------
COST_PER_MILLION = {
    "claude-haiku-4-5-20251001": {"input": 0.80,  "output": 4.00},
    "claude-sonnet-4-6":         {"input": 3.00,  "output": 15.00},
}

# ----------------------------------------------------------
# OUTPUT
# ----------------------------------------------------------
OUTPUT_DIR      = "output"
RESULTS_CSV     = "output/results.csv"
TRIAL_LOGS_DIR  = "output/trial_logs"

# ----------------------------------------------------------
# STUDY 1 CONDITIONS
# Edit this list to control exactly what gets run.
# Each entry: (topology, task_type, authority_condition)
# ----------------------------------------------------------
STUDY1_CONDITIONS = [
    # --- Wheel vs Circle baseline, both task types (first run) ---
    ("wheel",   "simple",  "baseline"),
    ("wheel",   "complex", "baseline"),
    ("circle",  "simple",  "baseline"),
    ("circle",  "complex", "baseline"),

    # --- Uncomment to expand after first run shows variance ---
    # ("all_channel",         "simple",  "baseline"),
    # ("all_channel",         "complex", "baseline"),
    # ("chain",               "simple",  "baseline"),
    # ("chain",               "complex", "baseline"),
    # ("directed_hierarchy",  "simple",  "baseline"),
    # ("directed_hierarchy",  "complex", "baseline"),
    # ("lattice",             "simple",  "baseline"),
    # ("lattice",             "complex", "baseline"),
    # ("wheel",               "simple",  "positional"),
    # ("wheel",               "complex", "positional"),
    # ("wheel",               "simple",  "inverted"),
    # ("wheel",               "complex", "inverted"),
    # ("lattice",             "simple",  "implicit"),
    # ("lattice",             "complex", "implicit"),
    # ("lattice",             "simple",  "declared"),
    # ("lattice",             "complex", "declared"),
]
