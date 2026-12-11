"""Read-only data access and experiment registry for the results dashboard."""

import csv
import json
import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "outputs"

SNAPSHOT_PATH = OUTPUT_DIR / "dashboard_population_snapshot.json"
AUTONOMOUS_DB = OUTPUT_DIR / "HH-EXP-001-longitudinal-demo-v5_autonomous.db"
SCRIPTED_DB = OUTPUT_DIR / "HH-EXP-001-longitudinal-demo-v5.db"


# ---------------------------------------------------------------------
# Experiment catalogue
# ---------------------------------------------------------------------

EXPERIMENTS = {
    "population": {
        "name": "Baseline population",
        "category": "Population initialisation",
        "description": (
            "Static synthetic population snapshot containing population "
            "characteristics, initial agent states and relationship records."
        ),
        "purpose": (
            "Describe the generated starting population and its variation."
        ),
        "interpretation": (
            "Synthetic population, not an observed population or forecast. "
            "The distributions depend on the configured assumptions."
        ),
        "outputs": {
            "snapshot": "dashboard_population_snapshot.json",
        },
    },
    "closed_loop": {
        "name": "Closed-loop behavioural experiment",
        "category": "Controlled behavioural experiment",
        "description": (
            "Replicated event-driven simulations examining decisions, "
            "communication events and state changes across three illustrative "
            "personality profiles."
        ),
        "purpose": (
            "Examine modelled decisions and state transitions under "
            "controlled communication conditions."
        ),
        "interpretation": (
            "Three profiles, 20 replicates per profile, two agents per "
            "replicate and 12 simulated months. Communication comprehension "
            "is held at a controlled misunderstood outcome. LLM-based "
            "experience assessments are disabled. These are exploratory "
            "simulation results, not empirical behavioural estimates."
        ),
        "outputs": {
            "decisions": "closed_loop_decisions.csv",
            "replicate_summary": "closed_loop_replicate_summary.csv",
            "state_changes": "closed_loop_state_changes.csv",
        },
    },
    "longitudinal": {
        "name": "Longitudinal accumulated experience",
        "category": "Controlled longitudinal experiment",
        "description": (
            "Records decision probabilities and agent states after a "
            "sequence of specified communication and service experiences."
        ),
        "purpose": (
            "Examine how accumulated experiences affect modelled decisions "
            "and agent states over successive steps."
        ),
        "interpretation": (
            "Uses specified experience sequences and illustrative "
            "personality profiles. It is a controlled model experiment, "
            "not a forecast of individual behaviour."
        ),
        "outputs": {
            "trajectory": "longitudinal_experience_trajectory.csv",
        },
    },
    "accumulated_experience": {
        "name": "Accumulated communication experience",
        "category": "Controlled experience experiment",
        "description": (
            "Compares decision probabilities and state values across "
            "scenarios with different accumulated communication experiences."
        ),
        "purpose": (
            "Examine the relationship between accumulated experiences, "
            "comprehension context and subsequent decision probabilities."
        ),
        "interpretation": (
            "Uses scripted experience sequences and controlled "
            "comprehension contexts. Results are model outputs."
        ),
        "outputs": {
            "decisions": "accumulated_experience_decisions.csv",
            "states": "accumulated_experience_states.csv",
        },
    },
    "experience_feedback": {
        "name": "Communication experience feedback",
        "category": "Controlled experience experiment",
        "description": (
            "Compares decision probabilities and state changes under "
            "specified communication outcomes and experience conditions."
        ),
        "purpose": (
            "Examine how specified communication outcomes and assessment "
            "inputs affect modelled agent states and decisions."
        ),
        "interpretation": (
            "Conditions and appraisal inputs are scripted experimental "
            "inputs. Assessed experience values are not independently "
            "verified observations."
        ),
        "outputs": {
            "decisions": "experience_feedback_decisions.csv",
            "state_changes": "experience_feedback_state_changes.csv",
        },
    },
    "factor_sensitivity": {
        "name": "Decision factor sensitivity",
        "category": "Sensitivity analysis",
        "description": (
            "Examines changes in decision probabilities as individual "
            "model factors are varied across specified levels."
        ),
        "purpose": (
            "Identify how changes in selected model inputs affect "
            "available action probabilities."
        ),
        "interpretation": (
            "One-factor sensitivity analysis using model-defined inputs. "
            "Results describe the current model structure and assumptions."
        ),
        "outputs": {
            "results": "factor_sensitivity.csv",
        },
    },
    "personality_sensitivity": {
        "name": "Personality sensitivity",
        "category": "Sensitivity analysis",
        "description": (
            "Examines how varying individual personality characteristics "
            "affects decision probabilities across contexts."
        ),
        "purpose": (
            "Compare low, neutral and high characteristic values against "
            "the baseline model probabilities."
        ),
        "interpretation": (
            "Illustrates model sensitivity. Personality values and their "
            "effects are not empirical estimates."
        ),
        "outputs": {
            "results": "personality_sensitivity.csv",
        },
    },
    "personality_interactions": {
        "name": "Personality and circumstance interactions",
        "category": "Interaction analysis",
        "description": (
            "Examines combinations of personality and circumstance values "
            "and their associated decision probabilities."
        ),
        "purpose": (
            "Explore whether the effect of a personality characteristic "
            "changes under different circumstances."
        ),
        "interpretation": (
            "Controlled combinations of model inputs. Results are "
            "probability outputs, not observed behaviour."
        ),
        "outputs": {
            "results": "personality_interactions.csv",
        },
    },
}


# ---------------------------------------------------------------------
# General read-only data access
# ---------------------------------------------------------------------

def load_json(path):
    """Load a JSON file without modifying it."""
    path = Path(path)

    with path.open(encoding="utf-8") as file:
        return json.load(file)


def load_csv(path):
    """Load CSV records as dictionaries, preserving source values."""
    path = Path(path)

    with path.open(
        "r",
        newline="",
        encoding="utf-8-sig",
    ) as file:
        return list(csv.DictReader(file))


def output_status(path):
    """Describe an output file without assuming missing means zero."""
    path = Path(path)

    if not path.exists():
        return {
            "available": False,
            "status": "missing",
            "path": str(path),
            "record_count": None,
        }

    if not path.is_file():
        return {
            "available": False,
            "status": "not_a_file",
            "path": str(path),
            "record_count": None,
        }

    return {
        "available": True,
        "status": "available",
        "path": str(path),
        "record_count": None,
    }


def get_experiment_catalogue():
    """Return experiment descriptions and the availability of their outputs."""
    catalogue = []

    for experiment_id, definition in EXPERIMENTS.items():
        outputs = {}

        for output_name, filename in definition["outputs"].items():
            path = OUTPUT_DIR / filename
            outputs[output_name] = output_status(path)

        available_count = sum(
            item["available"] for item in outputs.values()
        )

        total_count = len(outputs)

        if available_count == total_count:
            status = "complete"
        elif available_count:
            status = "partial"
        else:
            status = "unavailable"

        catalogue.append({
            "id": experiment_id,
            "name": definition["name"],
            "category": definition["category"],
            "description": definition["description"],
            "purpose": definition["purpose"],
            "interpretation": definition["interpretation"],
            "outputs": outputs,
            "available_outputs": available_count,
            "total_outputs": total_count,
            "status": status,
        })

    return catalogue


def load_experiment_outputs(experiment_id):
    """Load the available outputs for one registered experiment.

    Missing outputs are represented by None, not an empty list. An existing
    CSV containing only a header is represented by an empty list.
    """
    if experiment_id not in EXPERIMENTS:
        raise ValueError(f"Unknown experiment: {experiment_id}")

    definition = EXPERIMENTS[experiment_id]
    results = {}

    for output_name, filename in definition["outputs"].items():
        path = OUTPUT_DIR / filename

        if not path.is_file():
            results[output_name] = None
            continue

        if path.suffix.lower() == ".csv":
            results[output_name] = load_csv(path)
        elif path.suffix.lower() == ".json":
            results[output_name] = load_json(path)
        else:
            raise ValueError(
                f"Unsupported output format for {filename}"
            )

    return results


# ---------------------------------------------------------------------
# Population snapshot
# ---------------------------------------------------------------------

def load_snapshot():
    """Load the generated population snapshot."""
    return load_json(SNAPSHOT_PATH)


# ---------------------------------------------------------------------
# Communication event databases
# ---------------------------------------------------------------------

def load_events(database_path):
    """Read interaction events from SQLite without modifying the database."""
    database_path = Path(database_path)

    if not database_path.is_file():
        return []

    connection = sqlite3.connect(
        f"{database_path.resolve().as_uri()}?mode=ro",
        uri=True,
    )
    connection.row_factory = sqlite3.Row

    try:
        rows = connection.execute("""
            SELECT event_id, agent_id, month, event_type,
                   sender_id, recipient_id, actual_message,
                   agent_interpretation, outcome, additional_details
            FROM interaction_events
            ORDER BY month, event_id
        """).fetchall()

        events = []

        for row in rows:
            event = dict(row)

            try:
                event["details"] = json.loads(
                    event.pop("additional_details") or "{}"
                )
            except (TypeError, json.JSONDecodeError):
                event["details"] = {}

            events.append(event)

        return events
    finally:
        connection.close()


def agents_in(events):
    """Return sorted unique agent identifiers from event records."""
    return sorted({
        event["agent_id"]
        for event in events
        if event.get("agent_id")
    })


def agent_interactions(events, agent_id):
    """Return one record per interaction from the selected agent's perspective."""
    interactions = {}

    for event in events:
        if event.get("agent_id") != agent_id:
            continue

        details = event.get("details", {})
        interaction_id = details.get("interaction_id")

        if not interaction_id:
            interaction_id = f"event-{event['event_id']}"

        if interaction_id not in interactions:
            interactions[interaction_id] = event

    return sorted(
        interactions.values(),
        key=lambda event: (
            event.get("month", 0),
            event.get("event_id", 0),
        ),
    )
