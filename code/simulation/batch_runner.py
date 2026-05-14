"""
Batch runner — executes a list of conditions and writes results to CSV + JSON logs.
Shows running cost and progress. Safe to interrupt; partial results are saved.
"""

import os
import csv
import json
import time
from datetime import datetime

import config
from simulation import run_trial
from topologies import TOPOLOGIES

# CSV columns — every row has these fields
CSV_COLUMNS = [
    "run_id", "trial_id", "topology", "task_type", "task_subtype",
    "authority", "n_nodes", "synthesis_node",
    "correct", "answer_given", "answer_correct", "quality_score",
    "n_rounds", "terminated_by", "total_tokens",
    "saturation_index", "deference_index",
    "cost_usd", "cumulative_cost_usd",
    "timestamp",
]


def estimate_run_cost(conditions: list, n_trials: int) -> float:
    """
    Rough pre-run cost estimate based on topology size and model assignments.
    Assumes ~400 tokens per node per round average.
    """
    total = 0.0
    prices = config.COST_PER_MILLION
    avg_rate_haiku  = (prices[config.BASELINE_MODEL]["input"] * 0.6 +
                       prices[config.BASELINE_MODEL]["output"] * 0.4) / 1_000_000
    avg_rate_sonnet = (prices[config.HIGH_CAPABILITY_MODEL]["input"] * 0.6 +
                       prices[config.HIGH_CAPABILITY_MODEL]["output"] * 0.4) / 1_000_000

    for (topology, task_type, authority) in conditions:
        topo       = TOPOLOGIES[topology]
        n_nodes    = topo["node_count"]
        max_rounds = config.MAX_ROUNDS_SIMPLE if task_type == "simple" else config.MAX_ROUNDS_COMPLEX
        avg_rounds = max_rounds * 0.6  # assume ~60% of max rounds used
        tokens_per_trial = n_nodes * avg_rounds * 400  # rough estimate

        # Authority premium: positional/implicit/declared use one Sonnet node
        if authority in ("positional", "inverted", "implicit", "declared"):
            rate = avg_rate_haiku * 0.8 + avg_rate_sonnet * 0.2
        else:
            rate = avg_rate_haiku

        total += tokens_per_trial * rate * n_trials

    return round(total, 4)


def run_batch(conditions: list,
              n_trials: int = None,
              run_id: str = None,
              run_judge: bool = False,
              verbose: bool = False) -> str:
    """
    Run all conditions × n_trials and save results.

    Parameters
    ----------
    conditions : list of (topology, task_type, authority) tuples
    n_trials   : trials per condition (defaults to config.STUDY1_TRIALS_PER_CELL)
    run_id     : string identifier for this batch (auto-generated if None)
    run_judge  : whether to score complex tasks with LLM judge
    verbose    : print per-trial progress

    Returns
    -------
    Path to the results CSV file
    """
    if n_trials is None:
        n_trials = config.STUDY1_TRIALS_PER_CELL

    if run_id is None:
        run_id = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Pre-run cost estimate
    est_cost = estimate_run_cost(conditions, n_trials)
    total_runs = len(conditions) * n_trials
    print(f"\n{'='*60}")
    print(f"  BAVELAS M2M SIMULATION — BATCH RUN")
    print(f"  Run ID:          {run_id}")
    print(f"  Conditions:      {len(conditions)}")
    print(f"  Trials per cell: {n_trials}")
    print(f"  Total runs:      {total_runs}")
    print(f"  Est. cost:       ${est_cost:.4f} USD")
    print(f"{'='*60}")
    confirm = input("  Proceed? [y/n]: ").strip().lower()
    if confirm != "y":
        print("  Aborted.")
        return ""

    # Ensure output directories exist
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    os.makedirs(config.TRIAL_LOGS_DIR, exist_ok=True)

    csv_path = config.RESULTS_CSV
    write_header = not os.path.exists(csv_path)

    cumulative_cost = 0.0
    trial_count     = 0

    with open(csv_path, "a", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        if write_header:
            writer.writeheader()

        for (topology, task_type, authority) in conditions:
            print(f"\n  [{topology} | {task_type} | {authority}]  ({n_trials} trials)")

            for t in range(n_trials):
                trial_count += 1
                trial_id     = f"{run_id}_{trial_count:04d}"
                start_time   = time.time()

                try:
                    record = run_trial(
                        topology_name = topology,
                        task_type     = task_type,
                        authority     = authority,
                        trial_index   = t,
                        run_judge     = run_judge,
                        verbose       = verbose,
                    )
                except Exception as e:
                    print(f"    [ERROR] trial {trial_id}: {e}")
                    continue

                elapsed = round(time.time() - start_time, 2)
                cumulative_cost += record.get("cost_usd", 0)

                # Write CSV row
                row = {
                    "run_id":              run_id,
                    "trial_id":            trial_id,
                    "topology":            record["topology"],
                    "task_type":           record["task_type"],
                    "task_subtype":        record["task_subtype"],
                    "authority":           record["authority"],
                    "n_nodes":             record["n_nodes"],
                    "synthesis_node":      record["synthesis_node"],
                    "correct":             record["correct"],
                    "answer_given":        record["answer_given"],
                    "answer_correct":      record["answer_correct"],
                    "quality_score":       record["quality_score"],
                    "n_rounds":            record["n_rounds"],
                    "terminated_by":       record["terminated_by"],
                    "total_tokens":        record["total_tokens"],
                    "saturation_index":    record["saturation_index"],
                    "deference_index":     record["deference_index"],
                    "cost_usd":            record["cost_usd"],
                    "cumulative_cost_usd": round(cumulative_cost, 6),
                    "timestamp":           datetime.now().isoformat(),
                }
                writer.writerow(row)
                csvfile.flush()  # write immediately — safe against interruption

                # Write full JSON log
                log_path = os.path.join(config.TRIAL_LOGS_DIR, f"{trial_id}.json")
                with open(log_path, "w", encoding="utf-8") as jf:
                    json.dump(record, jf, indent=2, default=str)

                # Per-trial status line
                correct_str = (
                    f"✓" if record["correct"] is True else
                    f"✗" if record["correct"] is False else
                    f"q={record['quality_score']}"
                )
                print(f"    trial {t+1}/{n_trials} | {correct_str} | "
                      f"{record['n_rounds']}rds | {record['total_tokens']}tok | "
                      f"${record['cost_usd']:.4f} | {elapsed}s")

    print(f"\n{'='*60}")
    print(f"  BATCH COMPLETE")
    print(f"  Total trials:    {trial_count}")
    print(f"  Actual cost:     ${cumulative_cost:.4f} USD")
    print(f"  Results CSV:     {csv_path}")
    print(f"  Trial logs:      {config.TRIAL_LOGS_DIR}/")
    print(f"{'='*60}\n")

    return csv_path
