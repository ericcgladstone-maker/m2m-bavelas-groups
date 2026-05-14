"""
=============================================================
  BAVELAS M2M SIMULATION — ENTRY POINT
=============================================================

Usage
-----
  # Run Study 1 conditions defined in config.py
  python run.py

  # Run a single condition quickly (useful for testing)
  python run.py --topology wheel --task simple --authority baseline --n 3

  # Run with verbose per-round output
  python run.py --verbose

  # Run a single trial (no batch, no CSV write) for debugging
  python run.py --test

All parameters are in config.py.
Results are saved to output/results.csv and output/trial_logs/.
=============================================================
"""

import argparse
import sys
import os

# Add simulation directory to path
sys.path.insert(0, os.path.dirname(__file__))

import config
from batch_runner import run_batch
from simulation import run_trial


def main():
    parser = argparse.ArgumentParser(description="Bavelas M2M Simulation")

    parser.add_argument("--topology",   type=str, default=None,
                        help="Single topology to run (e.g. wheel, circle)")
    parser.add_argument("--task",       type=str, default=None,
                        help="Task type: simple or complex")
    parser.add_argument("--authority",  type=str, default="baseline",
                        help="Authority condition: baseline, positional, inverted, implicit, declared")
    parser.add_argument("--n",          type=int, default=None,
                        help="Number of trials (overrides config)")
    parser.add_argument("--verbose",    action="store_true",
                        help="Print per-round output")
    parser.add_argument("--test",       action="store_true",
                        help="Run a single debug trial (no CSV write)")
    parser.add_argument("--judge",      action="store_true",
                        help="Run LLM judge on complex tasks (Study 2)")

    args = parser.parse_args()

    # ----------------------------------------------------------
    # DEBUG / TEST MODE: single trial, prints everything
    # ----------------------------------------------------------
    if args.test:
        topology  = args.topology  or "wheel"
        task_type = args.task      or "simple"
        authority = args.authority or "baseline"
        print(f"\n[TEST MODE] topology={topology} task={task_type} authority={authority}\n")
        record = run_trial(
            topology_name = topology,
            task_type     = task_type,
            authority     = authority,
            trial_index   = 0,
            run_judge     = args.judge,
            verbose       = True,
        )
        print("\n[FULL RECORD KEYS]", list(record.keys()))
        return

    # ----------------------------------------------------------
    # SINGLE-CONDITION MODE
    # ----------------------------------------------------------
    if args.topology or args.task:
        topology  = args.topology or "wheel"
        task_type = args.task     or "simple"
        authority = args.authority
        n_trials  = args.n or config.STUDY1_TRIALS_PER_CELL

        conditions = [(topology, task_type, authority)]
        run_batch(conditions, n_trials=n_trials, run_judge=args.judge, verbose=args.verbose)
        return

    # ----------------------------------------------------------
    # FULL STUDY 1 RUN (default)
    # ----------------------------------------------------------
    n_trials = args.n or config.STUDY1_TRIALS_PER_CELL
    run_batch(
        conditions = config.STUDY1_CONDITIONS,
        n_trials   = n_trials,
        run_judge  = args.judge,
        verbose    = args.verbose,
    )


if __name__ == "__main__":
    main()
