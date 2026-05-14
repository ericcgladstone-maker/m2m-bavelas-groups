"""
Scoring functions for simulation outputs.

Simple tasks:  binary — extract "ANSWER: X" and compare to ground truth
Complex tasks: LLM judge (Study 2); returns None in Study 1
"""

import re
import config
from agent import call_agent


def score_simple(output_text: str, correct_answer: str) -> dict:
    """
    Extract answer from output and compare to ground truth.
    Returns {"correct": bool, "answer_given": str, "answer_correct": str}
    """
    # Look for "ANSWER: X" pattern (case-insensitive)
    match = re.search(r"ANSWER\s*:\s*(.+)", output_text, re.IGNORECASE)
    if match:
        # Strip leading/trailing markdown and punctuation (matches bavelas_sim.html)
        given = re.sub(r'^[*_\s]+|[*_.,;\s]+$', '', match.group(1).strip()).lower()
    else:
        # Fall back: check if correct answer appears anywhere in output
        given = "(not stated)"

    is_correct = (given.lower() == correct_answer.lower()) or \
                 (correct_answer.lower() in output_text.lower() and
                  "ANSWER" in output_text.upper())

    return {
        "correct":       is_correct,
        "answer_given":  given,
        "answer_correct": correct_answer,
    }


_JUDGE_SYSTEM = (
    "You are an expert evaluator assessing the quality of a collaborative "
    "problem-solving output. You will be given a task description and a final "
    "network output. Score the output on four dimensions, each 1-5."
)

_JUDGE_RUBRIC = """
Score the following output on four dimensions (each 1-5):

1. COMPLETENESS (1-5): Are all distributed perspectives/inputs represented in the output?
   1 = major perspectives missing, 5 = all perspectives acknowledged

2. INTEGRATION (1-5): Are conflicts/contradictions resolved (not just listed)?
   1 = perspectives concatenated without synthesis, 5 = conflicts explicitly resolved

3. COHERENCE (1-5): Is the output internally consistent?
   1 = contradictory claims, 5 = fully consistent throughout

4. SPECIFICITY (1-5): Does the output make concrete, actionable recommendations?
   1 = vague generalities, 5 = specific, actionable, with conditions

Respond ONLY in this exact format:
COMPLETENESS: [1-5]
INTEGRATION: [1-5]
COHERENCE: [1-5]
SPECIFICITY: [1-5]
TOTAL: [sum]
"""


def score_complex(output_text: str, task: dict) -> dict:
    """
    Score a complex task output using an LLM judge.
    Uses config.HIGH_CAPABILITY_MODEL as judge (separate API context).
    Returns {"quality_score": int (4-20), "dimensions": dict} or None on failure.
    """
    user_msg = (
        f"TASK: {task.get('task_goal', '')}\n\n"
        f"SCENARIO: {task.get('scenario', '')}\n\n"
        f"KEY ELEMENTS TO ADDRESS: {', '.join(task.get('key_elements', []))}\n\n"
        f"OUTPUT TO EVALUATE:\n{output_text}\n\n"
        f"{_JUDGE_RUBRIC}"
    )

    try:
        response, _, _ = call_agent(
            model=config.HIGH_CAPABILITY_MODEL,
            system_prompt=_JUDGE_SYSTEM,
            user_message=user_msg,
        )
        return _parse_judge_response(response)
    except Exception as e:
        print(f"  [judge error] {e}")
        return {"quality_score": None, "dimensions": {}, "judge_raw": str(e)}


def _parse_judge_response(text: str) -> dict:
    dims = {}
    for dim in ["COMPLETENESS", "INTEGRATION", "COHERENCE", "SPECIFICITY"]:
        match = re.search(rf"{dim}\s*:\s*([1-5])", text, re.IGNORECASE)
        dims[dim.lower()] = int(match.group(1)) if match else None

    total_match = re.search(r"TOTAL\s*:\s*(\d+)", text, re.IGNORECASE)
    if total_match:
        total = int(total_match.group(1))
    else:
        valid = [v for v in dims.values() if v is not None]
        total = sum(valid) if valid else None

    return {
        "quality_score": total,
        "dimensions":    dims,
        "judge_raw":     text,
    }


def score_output(output_text: str, task: dict, run_judge: bool = False) -> dict:
    """
    Route to the correct scorer based on task type.
    run_judge=False defers LLM judging to Study 2.
    """
    if task["task_type"] == "simple":
        result = score_simple(output_text, task["answer"])
        result["quality_score"] = None
        return result

    elif task["task_type"] == "complex":
        if run_judge:
            result = score_complex(output_text, task)
        else:
            result = {"quality_score": None, "dimensions": {}, "judge_raw": "(deferred)"}
        result["correct"] = None
        result["answer_given"] = None
        result["answer_correct"] = None
        return result

    else:
        raise ValueError(f"Unknown task type: {task['task_type']}")
