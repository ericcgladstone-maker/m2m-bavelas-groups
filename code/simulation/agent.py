"""
Agent wrapper — one stateless API call per node per round.
Returns (response_text, input_tokens, output_tokens).
"""

import time
import anthropic
import config

_client = anthropic.Anthropic()


def call_agent(model: str, system_prompt: str, user_message: str) -> tuple[str, int, int]:
    """
    Call the Anthropic API for a single agent turn.
    Retries on transient errors up to config.API_RETRY_ATTEMPTS times.

    Returns:
        (response_text, input_tokens, output_tokens)
    """
    for attempt in range(config.API_RETRY_ATTEMPTS):
        try:
            response = _client.messages.create(
                model=model,
                max_tokens=config.MAX_TOKENS_PER_RESPONSE,
                temperature=config.TEMPERATURE,
                system=system_prompt,
                messages=[{"role": "user", "content": user_message}],
            )
            text = response.content[0].text.strip()
            return text, response.usage.input_tokens, response.usage.output_tokens

        except anthropic.RateLimitError:
            wait = config.API_RETRY_DELAY_SECONDS * (attempt + 1)
            print(f"  [rate limit] waiting {wait}s (attempt {attempt + 1})")
            time.sleep(wait)

        except anthropic.APIStatusError as e:
            if attempt < config.API_RETRY_ATTEMPTS - 1:
                time.sleep(config.API_RETRY_DELAY_SECONDS)
            else:
                raise RuntimeError(f"API error after {config.API_RETRY_ATTEMPTS} attempts: {e}")

    raise RuntimeError("Max retry attempts reached.")


# ----------------------------------------------------------
# PROMPT BUILDERS
# ----------------------------------------------------------

_SYSTEM_PROMPT = (
    "You are an agent in a distributed problem-solving network. "
    "You can only communicate with your direct network neighbors. "
    "Be concise and cooperative. Work toward a collective answer."
)

_SYSTEM_PROMPT_SYNTHESIS = (
    "You are the synthesis agent in a distributed problem-solving network. "
    "Your role is to integrate all inputs you have received and produce a final, "
    "complete collective answer. Be specific and decisive."
)


def build_round_prompt(node_id: str, own_info: str, task_goal: str,
                       messages: list[dict], round_num: int,
                       authority_label: str = "") -> str:
    """
    Build the user-turn prompt for a standard communication round.

    messages: list of {"from": node_id, "round": int, "content": str}
    authority_label: non-empty string only for declared-authority synthesis node
    """
    parts = [
        f"=== YOUR INFORMATION ===",
        own_info,
        "",
        f"=== TASK ===",
        task_goal,
        "",
    ]

    if messages:
        parts.append("=== MESSAGES FROM NEIGHBORS ===")
        for msg in messages:
            parts.append(f"[Round {msg['round']}] From {msg['from']}: {msg['content']}")
        parts.append("")
    else:
        parts.append("=== MESSAGES FROM NEIGHBORS ===")
        parts.append("(none yet — this is Round 1)")
        parts.append("")

    if authority_label:
        parts.append(f"=== NOTE ===")
        parts.append(authority_label)
        parts.append("")

    parts.append(f"=== YOUR RESPONSE (Round {round_num}) ===")
    parts.append(
        "Share what you know with your neighbors and state your current best answer. "
        "If you are confident of the final answer, write: ANSWER: [your answer]"
    )

    return "\n".join(parts)


def build_synthesis_prompt(synthesis_node_id: str, own_info: str, task_goal: str,
                            peer_outputs: dict[str, str],
                            authority_label: str = "") -> str:
    """
    Build the synthesis prompt for undirected topology output collection.

    peer_outputs: {node_id: latest_response_text}
    authority_label: for declared-authority conditions
    """
    parts = [
        "=== YOUR INFORMATION ===",
        own_info,
        "",
        "=== TASK ===",
        task_goal,
        "",
        "=== ALL NETWORK OUTPUTS (latest round) ===",
    ]

    for node, output in peer_outputs.items():
        if node != synthesis_node_id:
            parts.append(f"Node {node}: {output}")

    parts.append("")

    if authority_label:
        parts.append("=== NOTE ===")
        parts.append(authority_label)
        parts.append("")

    parts.append("=== YOUR SYNTHESIS ===")
    parts.append(
        "You have seen all network outputs. Integrate them into a single, final, "
        "complete answer. For factual tasks: ANSWER: [value]. "
        "For analytical tasks: provide a full recommendation."
    )

    return "\n".join(parts)
