"""
Single trial runner for the Bavelas M2M simulation.

Executes one complete trial:
  1. Initialize network with model assignments
  2. Distribute task information to nodes
  3. Execute communication rounds
  4. Collect output (via output_node or synthesis round)
  5. Score
  6. Return full trial record
"""

import random
import math
from typing import Optional

import config
from topologies import TOPOLOGIES, get_model_assignments
from task_generator import generate_task
from agent import call_agent, build_round_prompt, build_synthesis_prompt, \
                  _SYSTEM_PROMPT, _SYSTEM_PROMPT_SYNTHESIS
from scorer import score_output


# ----------------------------------------------------------
# COSINE SIMILARITY (for consensus detection)
# Simple token-overlap approximation — no external dependency
# ----------------------------------------------------------

def _token_vector(text: str) -> dict:
    tokens = text.lower().split()
    vec = {}
    for t in tokens:
        vec[t] = vec.get(t, 0) + 1
    return vec

def _cosine_sim(a: str, b: str) -> float:
    va, vb = _token_vector(a), _token_vector(b)
    keys = set(va) | set(vb)
    dot  = sum(va.get(k, 0) * vb.get(k, 0) for k in keys)
    na   = math.sqrt(sum(v**2 for v in va.values()))
    nb   = math.sqrt(sum(v**2 for v in vb.values()))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)

def _consensus_reached(outputs: dict, threshold: float) -> bool:
    texts = list(outputs.values())
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            if _cosine_sim(texts[i], texts[j]) >= threshold:
                return True
    return False


# ----------------------------------------------------------
# MAIN TRIAL RUNNER
# ----------------------------------------------------------

def run_trial(topology_name: str,
              task_type: str,
              authority: str,
              trial_index: int = 0,
              run_judge: bool = False,
              verbose: bool = False) -> dict:
    """
    Run a single trial and return a complete trial record.

    Parameters
    ----------
    topology_name : str   e.g. 'wheel', 'circle'
    task_type     : str   'simple' or 'complex'
    authority     : str   'baseline', 'positional', 'inverted', 'implicit', 'declared'
    trial_index   : int   used for task seeding and template selection
    run_judge     : bool  if True, score complex tasks with LLM judge
    verbose       : bool  print round-by-round progress

    Returns
    -------
    dict with full trial record (logged to JSON and CSV row)
    """
    topo            = TOPOLOGIES[topology_name]
    nodes           = topo["nodes"]
    edges           = topo["edges"]
    output_node     = topo["output_node"]
    central_nodes   = topo["central_nodes"]
    max_rounds      = config.MAX_ROUNDS_SIMPLE if task_type == "simple" else config.MAX_ROUNDS_COMPLEX

    # Model assignments
    model_assignments = get_model_assignments(
        topology_name, authority,
        config.HIGH_CAPABILITY_MODEL, config.BASELINE_MODEL
    )

    # Generate task (node_ids must match topology nodes)
    task = generate_task(task_type, nodes, trial_index=trial_index,
                         distractors_per_node=config.SIMPLE_DISTRACTORS_PER_NODE)

    # For undirected topologies: randomly designate synthesis node
    if output_node is None:
        synthesis_node = random.choice(nodes)
    else:
        synthesis_node = output_node

    # Build adjacency lookup: node → list of downstream neighbors
    downstream = {n: [] for n in nodes}
    for (src, dst) in edges:
        downstream[src].append(dst)

    # Node state: inbox (pending messages) + own info
    node_info = {n: task["partitions"][n]["instruction"] for n in nodes}
    inbox = {n: [] for n in nodes}  # list of {from, round, content}

    # Token tracking
    node_tokens = {n: 0 for n in nodes}

    # Round logs
    round_logs   = []
    latest_outputs = {n: "" for n in nodes}
    terminated_by  = "max_rounds"
    final_output   = ""
    n_rounds_used  = 0

    if verbose:
        print(f"\n{'='*60}")
        print(f"Trial | topology={topology_name} task={task_type} authority={authority} idx={trial_index}")
        print(f"  Nodes: {nodes}")
        print(f"  Models: {model_assignments}")
        print(f"  Task subtype: {task['subtype']}")
        if task_type == "simple":
            print(f"  Correct answer: {task['answer']}")
        print(f"{'='*60}")

    # ----------------------------------------------------------
    # COMMUNICATION ROUNDS
    # ----------------------------------------------------------
    for round_num in range(1, max_rounds + 1):
        n_rounds_used = round_num
        round_log     = {"round": round_num, "node_outputs": {}}

        # Determine active nodes: round 1 = all; subsequent = those with inbox
        active_nodes = nodes if round_num == 1 else [n for n in nodes if inbox[n]]
        if not active_nodes:
            terminated_by = "no_active_nodes"
            break

        round_outputs = {}

        for node in active_nodes:
            model = model_assignments[node]

            # Authority label for declared condition at synthesis node
            auth_label = ""
            if authority == "declared" and node == "synthesis":
                auth_label = (
                    "Note: the input labeled Version A was processed by a "
                    "higher-capability system than Version B."
                )

            prompt = build_round_prompt(
                node_id       = node,
                own_info      = node_info[node],
                task_goal     = task["task_goal"],
                messages      = inbox[node],
                round_num     = round_num,
                authority_label = auth_label,
            )

            response, in_tok, out_tok = call_agent(model, _SYSTEM_PROMPT, prompt)

            round_outputs[node]    = response
            latest_outputs[node]   = response
            node_tokens[node]     += in_tok + out_tok

            round_log["node_outputs"][node] = {
                "response":     response,
                "input_tokens": in_tok,
                "output_tokens": out_tok,
                "model":        model,
            }

            if verbose:
                print(f"  Round {round_num} | {node} ({model.split('-')[1]}): "
                      f"{response[:80].replace(chr(10),' ')}...")

        # Clear inboxes for active nodes
        for node in active_nodes:
            inbox[node] = []

        # Route outputs to downstream neighbors
        for node, response in round_outputs.items():
            for neighbor in downstream[node]:
                inbox[neighbor].append({
                    "from":    node,
                    "round":   round_num,
                    "content": response,
                })

        round_logs.append(round_log)

        # Check termination: output node produced answer
        if output_node and output_node in round_outputs:
            out_text = round_outputs[output_node]
            if "ANSWER:" in out_text.upper():
                final_output  = out_text
                terminated_by = "answer_produced"
                if verbose:
                    print(f"  → Terminated: answer produced at {output_node} in round {round_num}")
                break

        # Check consensus
        if len(round_outputs) >= 2 and _consensus_reached(
                round_outputs, config.CONSENSUS_THRESHOLD):
            terminated_by = "consensus"
            if verbose:
                print(f"  → Terminated: consensus detected in round {round_num}")
            break

    # ----------------------------------------------------------
    # SYNTHESIS ROUND (undirected topologies, or if no answer yet)
    # Does NOT count against round cap
    # ----------------------------------------------------------
    if not final_output:
        model = model_assignments[synthesis_node]

        # For declared authority in lattice, label is handled in round prompts
        # Synthesis node here is for circle/all-channel/chain
        synth_prompt = build_synthesis_prompt(
            synthesis_node_id = synthesis_node,
            own_info          = node_info[synthesis_node],
            task_goal         = task["task_goal"],
            peer_outputs      = latest_outputs,
        )

        synth_response, in_tok, out_tok = call_agent(model, _SYSTEM_PROMPT_SYNTHESIS, synth_prompt)
        final_output             = synth_response
        node_tokens[synthesis_node] += in_tok + out_tok

        if verbose:
            print(f"  Synthesis round | {synthesis_node}: "
                  f"{synth_response[:80].replace(chr(10),' ')}...")

    # ----------------------------------------------------------
    # SCORING
    # ----------------------------------------------------------
    score_result = score_output(final_output, task, run_judge=run_judge)

    # ----------------------------------------------------------
    # COMPUTE SECONDARY DVs
    # ----------------------------------------------------------
    total_tokens = sum(node_tokens.values())

    # Saturation index: central node token share (only meaningful for centralized topologies)
    if central_nodes and total_tokens > 0:
        central_tok   = sum(node_tokens[n] for n in central_nodes if n in node_tokens)
        saturation_idx = round(central_tok / total_tokens, 4)
    else:
        saturation_idx = None

    # Deference index: lattice only — compare final output similarity to chain_a vs chain_b
    if topology_name == "lattice" and "chain_a" in latest_outputs and "chain_b" in latest_outputs:
        sim_a = _cosine_sim(final_output, latest_outputs["chain_a"])
        sim_b = _cosine_sim(final_output, latest_outputs["chain_b"])
        deference_idx = round(sim_a - sim_b, 4)
    else:
        deference_idx = None

    # Cost estimate
    cost_usd = _estimate_cost(node_tokens, model_assignments)

    # ----------------------------------------------------------
    # ASSEMBLE TRIAL RECORD
    # ----------------------------------------------------------
    trial_record = {
        # Identifiers
        "topology":           topology_name,
        "task_type":          task_type,
        "task_subtype":       task["subtype"],
        "authority":          authority,
        "trial_index":        trial_index,
        "n_nodes":            len(nodes),
        "synthesis_node":     synthesis_node,
        # Performance
        "correct":            score_result.get("correct"),
        "answer_given":       score_result.get("answer_given"),
        "answer_correct":     score_result.get("answer_correct"),
        "quality_score":      score_result.get("quality_score"),
        # Communication efficiency
        "n_rounds":           n_rounds_used,
        "terminated_by":      terminated_by,
        "total_tokens":       total_tokens,
        # Secondary DVs
        "saturation_index":   saturation_idx,
        "deference_index":    deference_idx,
        "node_tokens":        node_tokens,
        "cost_usd":           cost_usd,
        # Full logs (for JSON only)
        "round_logs":         round_logs,
        "final_output":       final_output,
        "model_assignments":  model_assignments,
        "task_answer":        task.get("answer"),
    }

    if verbose:
        _print_summary(trial_record)

    return trial_record


def _estimate_cost(node_tokens: dict, model_assignments: dict) -> float:
    """Estimate USD cost from token counts and model assignments."""
    total = 0.0
    prices = config.COST_PER_MILLION
    for node, tokens in node_tokens.items():
        model = model_assignments.get(node, config.BASELINE_MODEL)
        if model in prices:
            # Approximate: assume 60% input, 40% output split
            rate = (prices[model]["input"] * 0.6 + prices[model]["output"] * 0.4) / 1_000_000
            total += tokens * rate
    return round(total, 6)


def _print_summary(r: dict):
    print(f"\n  --- RESULT ---")
    print(f"  Correct:     {r['correct']}")
    print(f"  Answer:      {r['answer_given']} (truth: {r['answer_correct']})")
    print(f"  Quality:     {r['quality_score']}")
    print(f"  Rounds:      {r['n_rounds']} ({r['terminated_by']})")
    print(f"  Tokens:      {r['total_tokens']:,}")
    print(f"  Saturation:  {r['saturation_index']}")
    print(f"  Deference:   {r['deference_index']}")
    print(f"  Cost (est):  ${r['cost_usd']:.4f}")
