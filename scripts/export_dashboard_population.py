"""Create a static population snapshot for the read-only dashboard."""

import json
import random
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.simulation.population_experiment import run_population_experiment


CONFIG = ROOT / "config" / "HH-EXP-001.json"
DISTRIBUTION = ROOT / "config" / "population_australia_2025.json"
OUTPUT = ROOT / "outputs" / "dashboard_population_snapshot.json"

PROFILE_FIELDS = (
    "age_group",
    "geography",
    "hearing_profile",
    "role",
    "measured_hearing_status",
    "self_reported_hearing_status",
    "auditory_functional_status",
)

STATE_FIELDS = (
    "communication_confidence",
    "trust_in_services",
    "perceived_support",
    "help_seeking_intention",
    "social_participation",
    "perceived_loneliness",
    "frustration",
)

TRAIT_FIELDS = (
    "extraversion",
    "agreeableness",
    "conscientiousness",
    "emotional_stability",
    "openness_to_experience",
    "personal_agency",
)


def distribution(agents, field):
    counts = Counter(
        str(agent.summary().get(field, "unknown"))
        for agent in agents
    )
    total = len(agents)
    return [
        {
            "category": category.replace("_", " ").title(),
            "count": count,
            "percentage": round(count / total * 100, 1) if total else 0,
        }
        for category, count in sorted(counts.items())
    ]


def numeric_distribution(agents, field, bins=20):
    """Summarise individual numeric values and retain their distribution."""

    values = []
    for agent in agents:
        value = agent.summary().get(field)
        if value is None:
            continue
        values.append(float(value))

    if not values:
        return {
            "count": 0,
            "mean": None,
            "std_dev": None,
            "median": None,
            "q1": None,
            "q3": None,
            "minimum": None,
            "maximum": None,
            "histogram": [],
        }

    ordered = sorted(values)

    def percentile(fraction):
        position = (len(ordered) - 1) * fraction
        lower = int(position)
        upper = min(lower + 1, len(ordered) - 1)
        weight = position - lower
        return ordered[lower] * (1 - weight) + ordered[upper] * weight

    # Traits and states use a normalised 0–1 scale.
    histogram = []
    for index in range(bins):
        lower = index / bins
        upper = (index + 1) / bins

        if index == bins - 1:
            count = sum(lower <= value <= upper for value in values)
        else:
            count = sum(lower <= value < upper for value in values)

        histogram.append({
            "interval": f"{lower:.2f}–{upper:.2f}",
            "midpoint": (lower + upper) / 2,
            "count": count,
            "percentage": round(count / len(values) * 100, 2),
        })

    return {
        "count": len(values),
        "mean": round(statistics.mean(values), 4),
        "std_dev": round(statistics.pstdev(values), 4),
        "median": round(statistics.median(values), 4),
        "q1": round(percentile(0.25), 4),
        "q3": round(percentile(0.75), 4),
        "minimum": round(min(values), 4),
        "maximum": round(max(values), 4),
        "histogram": histogram,
    }


def main():
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    population_size = config["population"]["size"]

    print(f"Generating static snapshot for {population_size:,} agents...")

    experiment = run_population_experiment(
        str(CONFIG),
        str(DISTRIBUTION),
        None,
        population_size_override=population_size,
    )

    agents = experiment.agents

    profiles = {
        field: distribution(agents, field)
        for field in PROFILE_FIELDS
    }

    relationships = experiment.relationships
    relationship_types = Counter(
        relationship.relationship_type
        for relationship in relationships
    )

    # Keep a bounded network sample for visualisation.
    # Counts and relationship-type distributions use the full network.
    rng = random.Random(42)
    sampled_relationships = (
        relationships
        if len(relationships) <= 500
        else rng.sample(relationships, 500)
    )

    network_edges = [
        {
            "source": relationship.agent_id,
            "target": relationship.contact_id,
            "type": relationship.relationship_type,
            "frequency": relationship.interactions_per_month,
            "trust": relationship.trust,
            "perceived_support": relationship.perceived_support,
        }
        for relationship in sampled_relationships
    ]

    snapshot = {
        "metadata": {
            "experiment_id": experiment.experiment_id,
            "experiment_name": experiment.experiment_name,
            "country_name": experiment.country_name,
            "population_size": len(agents),
            "random_seed": experiment.random_seed,
            "evidence_status": experiment.evidence_status,
            "relationship_evidence_status": (
                experiment.relationship_evidence_status
            ),
            "description": (
                "Static synthetic population snapshot. "
                "Not a forecast or observed population."
            ),
        },
        "profile_distributions": profiles,
        # Retain averages for compatibility with existing consumers.
        "average_traits": {
            field: numeric_distribution(agents, field)["mean"]
            for field in TRAIT_FIELDS
        },
        "average_states": {
            field: numeric_distribution(agents, field)["mean"]
            for field in STATE_FIELDS
        },
        # Full population-level distributions expose individual variation.
        "trait_distributions": {
            field: numeric_distribution(agents, field)
            for field in TRAIT_FIELDS
        },
        "state_distributions": {
            field: numeric_distribution(agents, field)
            for field in STATE_FIELDS
        },
        "relationship_summary": {
            "directed_relationship_records": len(relationships),
            "relationship_types": dict(relationship_types),
            "network_sample_size": len(network_edges),
            "network_sample_limit": 500,
        },
        "network_edges": network_edges,
    }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(snapshot, indent=2),
        encoding="utf-8",
    )

    print(f"Snapshot written to: {OUTPUT}")
    print(f"Agents: {len(agents):,}")
    print(f"Relationship records: {len(relationships):,}")
    print(f"Network sample edges: {len(network_edges):,}")


if __name__ == "__main__":
    main()
