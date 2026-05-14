"""
Topology definitions for the Bavelas M2M simulation.

Each topology is a dict with:
  name          — string identifier
  nodes         — ordered list of node IDs
  edges         — list of (from, to) directed edge tuples
  output_node   — node that produces the final answer, or None
                  (None = synthesis round used; node selected randomly per trial)
  central_nodes — nodes used to compute saturation index
  topology_type — 'centralized' | 'decentralized' | 'intermediate' | 'parallel'
  node_count    — total nodes

Node counts match Bavelas (5) where possible:
  wheel, circle, all_channel, chain      → 5 nodes
  directed_hierarchy                     → 7 nodes (1 + 2 + 4)
  lattice                                → 3 nodes (A + B + synthesis)
"""

def _all_pairs(nodes):
    """Return all bidirectional edges for a fully connected set of nodes."""
    edges = []
    for i, a in enumerate(nodes):
        for b in nodes[i+1:]:
            edges.append((a, b))
            edges.append((b, a))
    return edges


def _ring(nodes):
    """Return bidirectional ring edges."""
    edges = []
    n = len(nodes)
    for i in range(n):
        edges.append((nodes[i], nodes[(i + 1) % n]))
        edges.append((nodes[(i + 1) % n], nodes[i]))
    return edges


def _chain(nodes):
    """Return bidirectional chain edges."""
    edges = []
    for i in range(len(nodes) - 1):
        edges.append((nodes[i], nodes[i + 1]))
        edges.append((nodes[i + 1], nodes[i]))
    return edges


# ----------------------------------------------------------
# WHEEL  (5 nodes: 1 hub + 4 peripherals)
# Hub is output node; bidirectional hub ↔ peripherals
# ----------------------------------------------------------
_wheel_nodes = ["hub", "p1", "p2", "p3", "p4"]
_wheel_edges = []
for _p in ["p1", "p2", "p3", "p4"]:
    _wheel_edges.append(("hub", _p))
    _wheel_edges.append((_p, "hub"))

WHEEL = {
    "name":          "wheel",
    "nodes":         _wheel_nodes,
    "edges":         _wheel_edges,
    "output_node":   "hub",
    "central_nodes": ["hub"],
    "topology_type": "centralized",
    "node_count":    5,
}

# ----------------------------------------------------------
# CIRCLE  (5 nodes: bidirectional ring)
# No natural output node — synthesis round used
# ----------------------------------------------------------
_circle_nodes = ["n0", "n1", "n2", "n3", "n4"]

CIRCLE = {
    "name":          "circle",
    "nodes":         _circle_nodes,
    "edges":         _ring(_circle_nodes),
    "output_node":   None,
    "central_nodes": [],
    "topology_type": "decentralized",
    "node_count":    5,
}

# ----------------------------------------------------------
# ALL-CHANNEL  (5 nodes: fully connected)
# No natural output node — synthesis round used
# ----------------------------------------------------------
_allchannel_nodes = ["n0", "n1", "n2", "n3", "n4"]

ALL_CHANNEL = {
    "name":          "all_channel",
    "nodes":         _allchannel_nodes,
    "edges":         _all_pairs(_allchannel_nodes),
    "output_node":   None,
    "central_nodes": [],
    "topology_type": "decentralized",
    "node_count":    5,
}

# ----------------------------------------------------------
# CHAIN  (5 nodes: bidirectional linear sequence)
# No natural output node — synthesis round used
# ----------------------------------------------------------
_chain_nodes = ["n0", "n1", "n2", "n3", "n4"]

CHAIN = {
    "name":          "chain",
    "nodes":         _chain_nodes,
    "edges":         _chain(_chain_nodes),
    "output_node":   None,
    "central_nodes": [],
    "topology_type": "intermediate",
    "node_count":    5,
}

# ----------------------------------------------------------
# DIRECTED HIERARCHY  (7 nodes: 1 top + 2 middle + 4 bottom)
# Bidirectional between tiers; top is output node
# ----------------------------------------------------------
DIRECTED_HIERARCHY = {
    "name":  "directed_hierarchy",
    "nodes": ["top", "m1", "m2", "b1", "b2", "b3", "b4"],
    "edges": [
        # bottom → middle
        ("b1", "m1"), ("b2", "m1"), ("b3", "m2"), ("b4", "m2"),
        # middle → top
        ("m1", "top"), ("m2", "top"),
        # top → middle (feedback)
        ("top", "m1"), ("top", "m2"),
        # middle → bottom (feedback)
        ("m1", "b1"), ("m1", "b2"), ("m2", "b3"), ("m2", "b4"),
    ],
    "output_node":   "top",
    "central_nodes": ["top"],
    "topology_type": "centralized",
    "node_count":    7,
}

# ----------------------------------------------------------
# LATTICE  (3 nodes: chain_a + chain_b + synthesis)
# One-directional: chain nodes feed synthesis
# synthesis is output node
# ----------------------------------------------------------
LATTICE = {
    "name":  "lattice",
    "nodes": ["chain_a", "chain_b", "synthesis"],
    "edges": [
        ("chain_a", "synthesis"),
        ("chain_b", "synthesis"),
    ],
    "output_node":   "synthesis",
    "central_nodes": ["synthesis"],
    "topology_type": "parallel",
    "node_count":    3,
}

# ----------------------------------------------------------
# REGISTRY — look up topology by name
# ----------------------------------------------------------
TOPOLOGIES = {
    "wheel":               WHEEL,
    "circle":              CIRCLE,
    "all_channel":         ALL_CHANNEL,
    "chain":               CHAIN,
    "directed_hierarchy":  DIRECTED_HIERARCHY,
    "lattice":             LATTICE,
}

# ----------------------------------------------------------
# AUTHORITY → MODEL ASSIGNMENT FACTORIES
# Returns dict of node_id → model_string
# ----------------------------------------------------------
def get_model_assignments(topology_name: str, authority: str,
                          high_model: str, base_model: str) -> dict:
    """
    Returns {node_id: model_name} for a given topology + authority condition.

    authority options:
      'baseline'   — all nodes use base_model
      'positional' — central/output node uses high_model (wheel hub, hierarchy top)
      'inverted'   — hub uses base_model; one peripheral uses high_model (wheel only)
      'implicit'   — chain_a uses high_model; chain_b + synthesis use base_model (lattice only)
      'declared'   — same as implicit (prompt difference handled in simulation.py)
    """
    topo = TOPOLOGIES[topology_name]
    nodes = topo["nodes"]

    # Default: everyone is baseline
    assignments = {n: base_model for n in nodes}

    if authority == "baseline":
        pass  # already done

    elif authority == "positional":
        if topology_name == "wheel":
            assignments["hub"] = high_model
        elif topology_name == "directed_hierarchy":
            assignments["top"] = high_model
        else:
            raise ValueError(f"'positional' authority not defined for topology '{topology_name}'")

    elif authority == "inverted":
        if topology_name == "wheel":
            assignments["hub"] = base_model   # already base, explicit for clarity
            assignments["p1"] = high_model    # one peripheral gets high model
        else:
            raise ValueError(f"'inverted' authority only defined for 'wheel'")

    elif authority in ("implicit", "declared"):
        if topology_name == "lattice":
            assignments["chain_a"] = high_model
            # chain_b and synthesis remain base_model
        else:
            raise ValueError(f"'{authority}' authority only defined for 'lattice'")

    else:
        raise ValueError(f"Unknown authority condition: '{authority}'")

    return assignments
