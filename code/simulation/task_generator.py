"""
Task generation for the Bavelas M2M simulation.

Two task families:
  simple  — objectively correct answer; scored binary
  complex — quality-graded; scored by LLM judge (Study 2)

Simple subtypes:
  common_attribute      — direct Bavelas analog; identify shared attribute
  constraint_sat        — identify option satisfying all distributed constraints

Complex subtypes:
  multi_perspective     — synthesize distributed viewpoints into recommendation
  diagnostic_inference  — identify cause from distributed symptom/evidence clues
"""

import random
import string
from typing import Optional

# ----------------------------------------------------------
# SIMPLE: COMMON ATTRIBUTE
# Each node holds a list of attributes; one is shared by all.
# ----------------------------------------------------------

_ATTRIBUTE_POOL = [
    "amber", "cedar", "dune", "ember", "flint", "grove", "haven", "iris",
    "jade", "kelp", "larch", "marsh", "nova", "opal", "petal", "quartz",
    "riven", "slate", "thorn", "umber", "veil", "wren", "xenon", "yarrow",
    "zephyr", "basalt", "cinder", "delta", "escarp", "fennel", "garnet",
    "heron", "indigo", "juniper", "kestrel", "laurel", "mica", "nimbus",
    "obsidian", "pumice", "rosette", "sable", "talon", "ulmus", "vesper",
]

def generate_common_attribute(node_ids: list, distractors_per_node: int = 3,
                               seed: Optional[int] = None) -> dict:
    """
    Returns a task dict for the common-attribute problem.
    Each node gets: 1 shared attribute + distractors_per_node unique distractors.
    """
    if seed is not None:
        random.seed(seed)

    n = len(node_ids)
    needed = 1 + n * distractors_per_node
    pool = random.sample(_ATTRIBUTE_POOL, min(needed, len(_ATTRIBUTE_POOL)))

    common = pool[0]
    distractors = pool[1:]

    partitions = {}
    for i, node in enumerate(node_ids):
        node_distractors = distractors[i * distractors_per_node : (i + 1) * distractors_per_node]
        attrs = [common] + node_distractors
        random.shuffle(attrs)
        partitions[node] = {
            "attributes": attrs,
            "instruction": (
                "You hold the following attributes: "
                + ", ".join(attrs)
                + ". ONE attribute appears in every node's list."
            ),
        }

    return {
        "subtype":      "common_attribute",
        "task_type":    "simple",
        "partitions":   partitions,
        "answer":       common,
        "task_goal":    (
            "Identify the single attribute that appears in EVERY node's list. "
            "When you are confident of the answer, state it clearly as: ANSWER: [attribute]"
        ),
    }


# ----------------------------------------------------------
# SIMPLE: CONSTRAINT SATISFACTION
# Nodes hold constraints; together they uniquely identify one suspect.
# ----------------------------------------------------------

_SUSPECTS   = ["Ash", "Blake", "Casey", "Drew", "Emery", "Finley", "Gray", "Harper"]
_LOCATIONS  = ["the archive", "the lab", "the roof", "the courtyard", "the server room"]
_MOTIVES    = ["data theft", "sabotage", "espionage", "fraud", "vandalism"]

def generate_constraint_sat(node_ids: list, seed: Optional[int] = None) -> dict:
    """
    Generates a constraint-satisfaction mystery.
    Each node holds one clue that eliminates one or more suspects.
    Together the clues uniquely identify the culprit.
    """
    if seed is not None:
        random.seed(seed)

    suspects = random.sample(_SUSPECTS, min(len(node_ids) + 2, len(_SUSPECTS)))
    culprit  = suspects[0]
    innocents = suspects[1:]

    random.shuffle(innocents)
    partitions = {}
    for i, node in enumerate(node_ids):
        if i < len(innocents):
            ruled_out = [innocents[i]]
        else:
            ruled_out = [innocents[i % len(innocents)]]
        partitions[node] = {
            "clue": f"Your investigation confirms it was NOT {ruled_out[0]}.",
            "suspects_list": suspects,
            "instruction": (
                f"Suspects: {', '.join(suspects)}. "
                f"Your clue: It was NOT {ruled_out[0]}."
            ),
        }

    return {
        "subtype":    "constraint_sat",
        "task_type":  "simple",
        "partitions": partitions,
        "answer":     culprit,
        "task_goal":  (
            "Identify the culprit. Each node holds a clue eliminating one suspect. "
            "Pool all clues to find who is NOT eliminated. "
            "When certain, state: ANSWER: [name]"
        ),
    }


# ----------------------------------------------------------
# COMPLEX: MULTI-PERSPECTIVE SYNTHESIS
# Pre-written scenario templates with distributed perspectives.
# ----------------------------------------------------------

_SYNTHESIS_TEMPLATES = [
    {
        "scenario": "A mid-sized tech company must decide whether to migrate its core infrastructure to a cloud provider.",
        "perspectives": [
            {"role": "Engineering Lead",   "view": "Cloud migration would reduce on-call burden and enable auto-scaling. However, the migration itself will require 6 months of engineering effort and carries real risk of service disruption."},
            {"role": "Finance Director",   "view": "Current infrastructure costs $1.2M/year. Cloud estimates are $900K/year at current load but could spike to $2M under peak conditions. The ROI is unclear."},
            {"role": "Security Officer",   "view": "Cloud providers offer stronger compliance certifications, but moving data off-premises increases the attack surface. Two recent customer contracts explicitly require on-premises data storage."},
            {"role": "Product Manager",    "view": "Competitors who migrated report 30% faster feature deployment. Customers are asking for uptime guarantees we cannot currently provide. Staying on-prem is a market disadvantage."},
            {"role": "Operations Manager", "view": "Current on-prem team has specialized knowledge that would be lost. Retraining takes 12+ months. A hybrid approach is operationally complex but might preserve institutional knowledge."},
        ],
        "key_elements": ["cost tradeoff", "security constraint", "competitive pressure", "timeline risk", "team impact"],
        "task_goal": "Synthesize all perspectives into a concrete recommendation: migrate, stay, or hybrid — with specific conditions and a rationale that acknowledges the tradeoffs.",
    },
    {
        "scenario": "A city planning committee is evaluating a proposal to convert an industrial waterfront into mixed-use residential and retail space.",
        "perspectives": [
            {"role": "Urban Planner",         "view": "Mixed-use waterfront development increases tax revenue and walkability scores. The zoning change requires environmental review that will take 18 months minimum."},
            {"role": "Community Organizer",   "view": "Affordable housing units must be included. The last three developments in this area displaced over 400 low-income residents. Without affordability requirements, this will repeat."},
            {"role": "Environmental Advisor", "view": "The site has residual industrial contamination. Remediation costs are estimated at $8-12M and must precede any residential use. Retail-only could proceed sooner with partial remediation."},
            {"role": "Economic Developer",    "view": "Three hotel and retail chains have expressed interest contingent on development timeline certainty. Delays beyond 24 months will likely cause them to withdraw."},
            {"role": "Waterfront Authority",  "view": "The existing industrial tenants have 3 years remaining on leases. Early termination would trigger $4M in penalties. Phased development starting from the eastern parcel avoids this."},
        ],
        "key_elements": ["remediation requirement", "affordability mandate", "lease constraints", "investor timeline", "phased approach"],
        "task_goal": "Produce a development recommendation that addresses environmental, social, and economic constraints. Be specific about phasing, affordability requirements, and timeline.",
    },
    {
        "scenario": "A hospital network must decide how to allocate a $5M budget surplus among competing priorities.",
        "perspectives": [
            {"role": "Chief of Surgery",    "view": "The surgical robotics system is 8 years old. Replacement costs $3.2M and would reduce surgical complication rates by an estimated 12%. This is a patient safety issue."},
            {"role": "Nursing Director",    "view": "Nurse turnover is at 28% annually — double the national average. Exit surveys cite burnout and understaffing. Hiring 15 additional nurses costs $1.8M/year. Without this, we lose accreditation risk."},
            {"role": "IT Director",         "view": "Our EHR system will lose vendor support in 14 months. Migration to a supported platform costs $2.1M. A breach on the legacy system could cost $10-50M in fines and litigation."},
            {"role": "Community Health VP", "view": "Our catchment area has a 34% diabetes prevalence. A community prevention program at $800K/year has shown 3:1 ROI in comparable systems and addresses our charity care obligations."},
            {"role": "CFO",                 "view": "We cannot fund all four priorities at $5M. Debt financing for capital equipment is available at 4.2%. Operating expenses like nursing cannot be debt-financed."},
        ],
        "key_elements": ["patient safety", "staffing crisis", "IT compliance deadline", "community obligation", "financing constraint"],
        "task_goal": "Recommend how to allocate the $5M surplus. Address all four priorities, use the financing constraint correctly, and justify the tradeoffs explicitly.",
    },
    {
        "scenario": "A research university is deciding whether to launch a new interdisciplinary AI ethics program.",
        "perspectives": [
            {"role": "Provost",              "view": "Donor interest in AI ethics is high — we have a $4M pledge contingent on launching by fall. However, we have launched three interdisciplinary programs in five years, and two have since been absorbed by existing departments due to turf conflicts."},
            {"role": "CS Department Chair",  "view": "Our faculty already teach AI safety content. A new program fragments our graduate pipeline and competes for the same students. We would prefer to add a track within CS rather than a standalone program."},
            {"role": "Philosophy Chair",     "view": "Genuine AI ethics requires humanistic grounding that CS faculty are not equipped to provide. A joint program with shared governance is the only academically credible option. A CS track is just optics."},
            {"role": "Industry Liaison",     "view": "Three companies have pledged internship pipelines and curriculum input — but only for a standalone, degree-granting program. They will not partner with a departmental track."},
            {"role": "Faculty Senate Rep",   "view": "Faculty governance has not been consulted. Two previous interdisciplinary programs failed partly due to unclear promotion criteria for joint appointments. Any new structure needs explicit tenure pathways first."},
        ],
        "key_elements": ["donor contingency", "departmental conflict", "faculty governance", "industry partnership condition", "standalone vs track"],
        "task_goal": "Recommend a program structure that addresses the donor timeline, departmental conflicts, faculty governance concerns, and industry partnership requirements. Be specific.",
    },
    {
        "scenario": "A logistics company must respond to a major port strike that has disrupted its primary shipping route.",
        "perspectives": [
            {"role": "Operations Director",  "view": "We have 340 containers in transit. Rerouting through the alternate port adds 11 days and $180K in additional costs. Air freight for urgent shipments costs $2.1M but delivers in 3 days."},
            {"role": "Client Relations VP",  "view": "Twelve enterprise clients have SLA clauses triggering penalties of $50K-$200K each for delays beyond 7 days. Three clients have explicitly requested updates within 24 hours."},
            {"role": "Finance Controller",   "view": "Our insurance policy covers strike-related delays for cargo but not client penalties. We have $1.4M in contingency funds. Spending beyond that requires board approval, which takes 5 business days."},
            {"role": "Legal Counsel",        "view": "Two client contracts have force majeure clauses that may excuse the delay without penalty — but invoking force majeure requires written notice within 48 hours of the triggering event. That window is closing."},
            {"role": "Procurement Manager",  "view": "Six of the delayed shipments contain components our own manufacturing line needs within 10 days. If those don't arrive, we halt production at a cost of $90K/day."},
        ],
        "key_elements": ["force majeure deadline", "SLA penalties", "contingency budget", "manufacturing dependency", "client communication urgency"],
        "task_goal": "Produce an immediate action plan. Address the force majeure window, client communications, routing decisions, and manufacturing risk. Prioritize by urgency.",
    },
    {
        "scenario": "A national public health agency must decide its vaccine distribution strategy for a newly approved flu vaccine with limited initial supply.",
        "perspectives": [
            {"role": "Epidemiologist",       "view": "Modeling shows that targeting adults 65+ reduces mortality most efficiently — they account for 89% of flu deaths. However, targeting healthcare workers first would preserve hospital capacity, which is the binding constraint in bad flu years."},
            {"role": "Equity Director",      "view": "Historically, high-risk communities of color have received vaccines last despite higher mortality rates. Any distribution plan must include explicit geographic equity provisions or we repeat a documented harm."},
            {"role": "State Health Officer", "view": "Five states have pre-existing distribution agreements that allocate 40% of supply to their networks. Overriding these agreements risks losing state cooperation for future programs."},
            {"role": "Communications Lead",  "view": "Public messaging about prioritization criteria affects uptake. Complex multi-tier systems confuse the public and reduce overall vaccination rates. Simplicity increases compliance."},
            {"role": "Supply Chain Analyst", "view": "Initial supply is 8M doses for a population of 330M. Production ramps to 40M doses by week 8. A tiered rollout starting with 3 priority groups is logistically feasible; more than 5 groups creates distribution bottlenecks."},
        ],
        "key_elements": ["mortality vs capacity tradeoff", "equity mandate", "state agreements", "messaging clarity", "supply timeline"],
        "task_goal": "Recommend a distribution strategy for the first 8M doses. Define priority groups, address equity requirements, respect state agreements, and align with logistics constraints.",
    },
    {
        "scenario": "A newspaper editorial board is deciding whether to publish a leaked document revealing government surveillance of journalists.",
        "perspectives": [
            {"role": "Editor in Chief",    "view": "The document is authentic and reveals systematic surveillance of 23 journalists over 4 years. This is clearly in the public interest. The question is not whether to publish but how and when."},
            {"role": "Legal Counsel",      "view": "Publishing may violate the Espionage Act under current DOJ interpretation. Three news organizations have faced criminal referrals in the last decade for similar publications. We need government pre-publication review time."},
            {"role": "National Security Reporter", "view": "I've confirmed the document with two independent sources. There are four names in the document whose identities, if published, would put field operatives at risk. Those should be redacted. The rest is solid."},
            {"role": "Publisher",          "view": "Our legal defense fund covers up to $4M. A prosecution would cost more. More importantly, advertisers representing 30% of revenue have indicated they would suspend contracts if we face federal charges."},
            {"role": "Ethics Ombudsman",   "view": "Our own reporting guidelines require we notify affected parties before publication. The government is both a subject and an affected party — notification gives them time to seek an injunction, which would trigger a First Amendment case we might win."},
        ],
        "key_elements": ["operative safety redaction", "legal risk assessment", "notification obligation", "financial exposure", "public interest justification"],
        "task_goal": "Recommend whether to publish, with what redactions, on what timeline, and with what legal and notification steps. Address each stakeholder concern explicitly.",
    },
    {
        "scenario": "A software company must decide whether to acquire a smaller AI startup.",
        "perspectives": [
            {"role": "CEO",                  "view": "The startup has a model that outperforms ours on three benchmarks relevant to our core product. Acquiring it now at $180M prevents a competitor from doing so. In 18 months, the price will be $400M or they'll be gone."},
            {"role": "CTO",                  "view": "Their architecture is fundamentally different from ours. Integration would require 18-24 months and a dedicated team of 12 engineers. The risk of failed integration is real — we've had two failed acquisitions in 5 years."},
            {"role": "CFO",                  "view": "We have $220M in cash. The acquisition would consume 82% of reserves. Our debt covenants require $50M minimum cash. We'd have $40M buffer — below covenant level if any unexpected costs arise."},
            {"role": "VP Product",           "view": "Their roadmap duplicates two features we're building. Integrating their team would create internal competition and likely cause our own AI team to leave. We've already lost two senior researchers this quarter."},
            {"role": "General Counsel",      "view": "The startup has three unresolved IP disputes with former employees. Due diligence has not been completed. Acquiring before resolution means inheriting unknown liability. A 90-day delay for due diligence is advisable."},
        ],
        "key_elements": ["covenant risk", "integration track record", "IP liability", "talent retention risk", "competitive window"],
        "task_goal": "Recommend whether to acquire, delay, or pass — with specific conditions, timeline, and risk mitigations. Address the financial covenant, IP liability, and talent concerns directly.",
    },
    {
        "scenario": "A school district must decide how to respond to chronically low reading scores across its elementary schools.",
        "perspectives": [
            {"role": "Superintendent",        "view": "Reading scores have declined 11 points over 5 years. The board wants a visible action plan before the next election cycle — 8 months away. We need something deployable quickly."},
            {"role": "Curriculum Director",   "view": "The current curriculum is a balanced literacy model. The research consensus has shifted toward structured literacy (phonics-based). Switching requires retraining 340 teachers — a 2-year process minimum."},
            {"role": "Teachers Union Rep",    "view": "Teachers are already working above contract hours. Any new mandate without reduced administrative burden will be grieved. We support curriculum improvements but not without preparation time and compensation."},
            {"role": "Special Ed Director",   "view": "42% of our students with IEPs have reading as a primary goal. Structured literacy has stronger evidence for students with dyslexia. Any curriculum change must be co-designed with special education from the start, not retrofitted."},
            {"role": "Budget Director",       "view": "Full curriculum replacement costs $2.1M in materials plus $800K in professional development. We have $600K in Title I funds eligible for literacy. State grants of up to $1.5M are available but require a 3-year implementation plan."},
        ],
        "key_elements": ["timeline vs quality tradeoff", "teacher capacity constraint", "special ed integration", "funding pathway", "evidence base"],
        "task_goal": "Recommend a literacy improvement plan that addresses the board's timeline, the curriculum evidence, teacher capacity, special education needs, and the funding pathway. Be specific about sequencing.",
    },
    {
        "scenario": "An energy utility must decide how to respond to an unexpected early retirement of a major coal plant.",
        "perspectives": [
            {"role": "Grid Operations",       "view": "The plant provided 1.4 GW of baseload capacity. We need replacement power within 18 months or face reliability violations. Natural gas peakers can be contracted in 6 months. Renewables take 3-5 years for new capacity."},
            {"role": "Regulatory Affairs",    "view": "The state has a 2035 coal phase-out mandate. Using the emergency to lock in long-term gas contracts conflicts with that mandate and will face commission opposition. We need regulatory pre-approval for any new gas capacity."},
            {"role": "Environmental Counsel", "view": "Three environmental groups have standing to challenge any new fossil fuel permitting. A gas contract would trigger 18-24 months of litigation. Battery storage + demand response is permitting-exempt under current rules."},
            {"role": "Finance Director",      "view": "Emergency capacity contracts are 40% more expensive than planned procurement. We can recover costs through a rate case, but customer rate increases over 8% trigger legislative review. Current estimates put the increase at 11%."},
            {"role": "Customer Advocate",     "view": "Low-income customers spend 9% of income on energy. An 11% rate increase is a hardship. Demand response programs that pay customers to reduce usage during peaks could offset some capacity need and reduce rate impact."},
        ],
        "key_elements": ["reliability deadline", "mandate conflict", "litigation risk", "rate increase threshold", "demand response offset"],
        "task_goal": "Recommend an 18-month capacity replacement strategy that meets reliability requirements, avoids regulatory conflicts, minimizes litigation risk, and keeps rate increases below the legislative threshold.",
    },
]


def generate_multi_perspective(node_ids: list, template_index: Optional[int] = None,
                                seed: Optional[int] = None) -> dict:
    """
    Returns a multi-perspective synthesis task.
    node_ids must have <= 5 elements (templates have 5 perspectives max).
    """
    if seed is not None:
        random.seed(seed)

    if template_index is None:
        template_index = random.randint(0, len(_SYNTHESIS_TEMPLATES) - 1)

    template = _SYNTHESIS_TEMPLATES[template_index % len(_SYNTHESIS_TEMPLATES)]
    perspectives = template["perspectives"]

    n = len(node_ids)
    if n > len(perspectives):
        raise ValueError(f"Template has {len(perspectives)} perspectives; topology needs {n}")

    partitions = {}
    assigned = random.sample(perspectives, n)
    for node, persp in zip(node_ids, assigned):
        partitions[node] = {
            "role":        persp["role"],
            "perspective": persp["view"],
            "instruction": (
                f"You are the {persp['role']}. "
                f"Your perspective: {persp['view']}"
            ),
        }

    return {
        "subtype":      "multi_perspective",
        "task_type":    "complex",
        "scenario":     template["scenario"],
        "partitions":   partitions,
        "answer":       None,  # no single correct answer
        "key_elements": template["key_elements"],
        "task_goal":    template["task_goal"],
    }


# ----------------------------------------------------------
# TASK FACTORY — generate task by subtype
# ----------------------------------------------------------
def generate_task(task_type: str, node_ids: list, trial_index: int = 0,
                  distractors_per_node: int = 3) -> dict:
    """
    Generate a task for the given type and node list.
    trial_index is used to select different templates/seeds across trials.
    """
    seed = trial_index * 997 + len(node_ids) * 13  # deterministic but varied

    if task_type == "simple":
        # Alternate between subtypes across trials
        if trial_index % 2 == 0:
            return generate_common_attribute(node_ids, distractors_per_node, seed=seed)
        else:
            return generate_constraint_sat(node_ids, seed=seed)

    elif task_type == "complex":
        template_index = trial_index % len(_SYNTHESIS_TEMPLATES)
        return generate_multi_perspective(node_ids, template_index=template_index, seed=seed)

    else:
        raise ValueError(f"Unknown task_type: '{task_type}'. Use 'simple' or 'complex'.")
