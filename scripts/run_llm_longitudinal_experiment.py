"""Run a genuine LLM-in-the-loop longitudinal population experiment."""

import csv
import json
import os
import time
from dataclasses import asdict, is_dataclass
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

from src.config_loader import load_experiment_config
from src.country_config import load_country_profile
from src.population.generator import generate_population
from src.agents.relationships import SocialRelationship
from src.simulation import event_driven_simulation as simulation_module


ROOT = Path(__file__).resolve().parents[1]

EXPERIMENT_ID = "HH-LLM-LONG-001"
EXPERIMENT_NAME = "LLM-in-the-loop Longitudinal Communication Pilot"

MODEL = os.environ.get("LLM_MODEL", "qwen3:1.7b")
TIMEOUT = int(os.environ.get("LLM_TIMEOUT", "120"))
POPULATION_SIZE = int(os.environ.get("LLM_POPULATION_SIZE", "10"))
SIMULATION_MONTHS = int(os.environ.get("LLM_SIMULATION_MONTHS", "12"))
INTERACTIONS_PER_MONTH = float(
    os.environ.get("LLM_INTERACTIONS_PER_MONTH", "0.25")
)
RANDOM_SEED = int(os.environ.get("LLM_RANDOM_SEED", "20261207"))

START_TIME = datetime(2026, 1, 1)

OUTPUT_DIR = Path(
    os.environ.get(
        "LLM_OUTPUT_DIR",
        "outputs/llm_longitudinal_pilot",
    )
)
if not OUTPUT_DIR.is_absolute():
    OUTPUT_DIR = ROOT / OUTPUT_DIR
MEMORY_PATH = OUTPUT_DIR / f"memory_seed_{RANDOM_SEED}.db"


def json_value(value):
    """Convert nested simulation objects into JSON-compatible values."""
    if is_dataclass(value):
        return asdict(value)

    if isinstance(value, datetime):
        return value.isoformat()

    if isinstance(value, dict):
        return {str(k): json_value(v) for k, v in value.items()}

    if isinstance(value, (list, tuple)):
        return [json_value(item) for item in value]

    if value is None or isinstance(value, (str, int, float, bool)):
        return value

    return str(value)


def json_text(value):
    return json.dumps(
        json_value(value),
        ensure_ascii=False,
        default=str,
    )


def write_csv(path, rows):
    """Write dictionaries to CSV, preserving all observed columns."""
    rows = list(rows)

    if not rows:
        path.write_text("", encoding="utf-8")
        return

    columns = []
    for row in rows:
        for key in row:
            if key not in columns:
                columns.append(key)

    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=columns,
            extrasaction="ignore",
        )
        writer.writeheader()
        writer.writerows(rows)


def add_months(value, months):
    """Advance a date by whole calendar months."""
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    return value.replace(year=year, month=month)


def create_population():
    experiment_config = load_experiment_config(
        ROOT / "config" / "HH-EXP-001.json"
    )

    distribution_config = json.loads(
        (
            ROOT / "config" / "population_australia_2025.json"
        ).read_text(encoding="utf-8-sig")
    )

    country_profile = load_country_profile(
        ROOT / "config" / "countries" / "australia_reference.json"
    )

    experiment_config["population"]["size"] = POPULATION_SIZE
    experiment_config["simulation"]["random_seed"] = RANDOM_SEED

    agents = generate_population(
        experiment_config=experiment_config,
        distribution_config=distribution_config,
        country_profile=country_profile,
    )

    return agents, country_profile, distribution_config


def create_relationships(agents):
    """Create one sparse, connected ring of social relationships."""

    if len(agents) < 3:
        raise ValueError("At least three agents are required.")

    relationships = []

    for index, agent in enumerate(agents):
        next_agent = agents[(index + 1) % len(agents)]

        # Alternate the initiating direction around the ring.
        if index % 2 == 0:
            source, target = agent, next_agent
        else:
            source, target = next_agent, agent

        relationship = SocialRelationship(
            agent_id=source.agent_id,
            contact_id=target.agent_id,
            relationship_type="friend",
            interactions_per_month=INTERACTIONS_PER_MONTH,
        )
        relationship.validate()
        relationships.append(relationship)

    return relationships


def snapshot_agents(agents, month, timestamp):
    rows = []

    for agent in agents:
        rows.append({
            "month": month,
            "timestamp": timestamp.isoformat(),
            "agent_id": agent.agent_id,
            "profile_json": json_text(agent.profile),
            "state_json": json_text(agent.state),
            **asdict(agent.state),
        })

    return rows


def snapshot_initial_agents(agents):
    return [
        {
            "agent_id": agent.agent_id,
            "profile_json": json_text(agent.profile),
            "initial_state_json": json_text(agent.state),
            **asdict(agent.state),
        }
        for agent in agents
    ]


def event_rows(events):
    rows = []

    for event in events:
        communication = event.communication

        rows.append({
            "event_id": event.event_id,
            "timestamp": event.timestamp.isoformat(),
            "event_type": event.event_type,
            "participants": json_text(event.participants),
            "initiating_agent_id": event.initiating_agent_id,
            "action": event.action,
            "description": event.description,
            "decision_basis_json": json_text(event.decision_basis),
            "speaker_id": (
                communication.speaker_id if communication else None
            ),
            "listener_id": (
                communication.listener_id if communication else None
            ),
            "intended_message": (
                communication.intended_message if communication else None
            ),
            "perceived_message": (
                communication.perceived_message if communication else None
            ),
            "listener_interpretation": (
                communication.listener_interpretation
                if communication else None
            ),
            "channel": communication.channel if communication else None,
            "initial_outcome": (
                communication.initial_outcome if communication else None
            ),
            "final_outcome": (
                communication.final_outcome if communication else None
            ),
        })

    return rows


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if MEMORY_PATH.exists():
        raise FileExistsError(
            f"Memory database already exists: {MEMORY_PATH}\n"
            "Use a different LLM_RANDOM_SEED or move the existing "
            "experiment output before rerunning."
        )

    if POPULATION_SIZE < 3:
        raise ValueError("LLM_POPULATION_SIZE must be at least 3.")

    if SIMULATION_MONTHS < 1:
        raise ValueError("LLM_SIMULATION_MONTHS must be positive.")

    if INTERACTIONS_PER_MONTH <= 0:
        raise ValueError("LLM_INTERACTIONS_PER_MONTH must be positive.")

    print("=" * 76)
    print("LLM-IN-THE-LOOP LONGITUDINAL EXPERIMENT")
    print("=" * 76)
    print(f"Experiment: {EXPERIMENT_ID}")
    print(f"Model: {MODEL}")
    print(f"Population: {POPULATION_SIZE}")
    print(f"Relationships: {POPULATION_SIZE}")
    print(f"Duration: {SIMULATION_MONTHS} months")
    print(f"Opportunity rate: {INTERACTIONS_PER_MONTH}/relationship/month")
    print(f"Random seed: {RANDOM_SEED}")
    print(f"Output: {OUTPUT_DIR}")

    agents, country_profile, distribution_config = create_population()
    relationships = create_relationships(agents)

    experiment = SimpleNamespace(
        experiment_id=EXPERIMENT_ID,
        experiment_name=EXPERIMENT_NAME,
        agents=agents,
        relationships=relationships,
        random_seed=RANDOM_SEED,
    )

    calls = []

    original_functions = {
        "message_generation": simulation_module.generate_message,
        "recipient_interpretation": (
            simulation_module.interpret_recipient_message
        ),
        "experience_assessment": (
            simulation_module.assess_communication_experience
        ),
        "decision_generation": simulation_module.decide_agent_action,
    }

    def track_call(operation, original):
        def wrapper(*args, **kwargs):
            context = (
                args[1] if len(args) > 1
                else kwargs.get(
                    "decision_context",
                    kwargs.get("interaction_context", {}),
                )
            )

            try:
                context_size = len(json_text(context))
            except Exception:
                context_size = None

            kwargs["model"] = MODEL
            kwargs["timeout"] = TIMEOUT

            started = time.monotonic()

            try:
                result = original(*args, **kwargs)
                elapsed = time.monotonic() - started

                record = {
                    "operation": operation,
                    "model": getattr(result, "model", MODEL),
                    "status": getattr(result, "status", "unknown"),
                    "error": getattr(result, "error", None),
                    "elapsed_seconds": round(elapsed, 3),
                    "context_characters": context_size,
                }

                if operation == "message_generation":
                    record["generated_text"] = getattr(
                        result, "text", None
                    )

                elif operation == "recipient_interpretation":
                    record["perceived_message"] = getattr(
                        result, "perceived_message", None
                    )
                    record["interpretation"] = getattr(
                        result, "interpretation", None
                    )
                    record["comprehension_assessment"] = getattr(
                        result, "comprehension_assessment", None
                    )

                elif operation == "experience_assessment":
                    record["assessment_json"] = json_text(
                        getattr(result, "assessment", None)
                    )

                elif operation == "decision_generation":
                    record["selected_action"] = getattr(
                        result, "selected_action", None
                    )
                    record["decision_rationale"] = getattr(
                        result, "decision_rationale", None
                    )
                    record["uncertainty"] = getattr(
                        result, "uncertainty", None
                    )

                calls.append(record)

                print(
                    f"  LLM {operation}: {record['status']} "
                    f"({record['elapsed_seconds']:.1f}s)"
                )

                return result

            except Exception as error:
                calls.append({
                    "operation": operation,
                    "model": MODEL,
                    "status": "exception",
                    "error": str(error),
                    "elapsed_seconds": round(
                        time.monotonic() - started, 3
                    ),
                    "context_characters": context_size,
                })
                raise

        return wrapper

    simulation_module.generate_message = track_call(
        "message_generation",
        original_functions["message_generation"],
    )
    simulation_module.interpret_recipient_message = track_call(
        "recipient_interpretation",
        original_functions["recipient_interpretation"],
    )
    simulation_module.assess_communication_experience = track_call(
        "experience_assessment",
        original_functions["experience_assessment"],
    )
    simulation_module.decide_agent_action = track_call(
        "decision_generation",
        original_functions["decision_generation"],
    )

    started_at = datetime.now().astimezone()
    started_clock = time.monotonic()

    try:
        simulation = simulation_module.EventDrivenSimulation(
            experiment=experiment,
            start_time=START_TIME,
            random_seed=RANDOM_SEED,
            memory_path=str(MEMORY_PATH),
            enable_llm_decisions=True,
            llm_model=MODEL,
            llm_timeout=TIMEOUT,
        )

        state_rows = snapshot_agents(agents, 0, START_TIME)
        all_events = []

        for month in range(1, SIMULATION_MONTHS + 1):
            month_end = add_months(START_TIME, month)
            previous_event_count = len(simulation.events)

            print(f"\nRunning month {month}/{SIMULATION_MONTHS}...")
            simulation.run_until(month_end)

            month_events = simulation.events[previous_event_count:]
            all_events.extend(month_events)

            state_rows.extend(
                snapshot_agents(agents, month, month_end)
            )

            print(
                f"  New events: {len(month_events)} | "
                f"Cumulative events: {len(simulation.events)} | "
                f"LLM calls: {len(calls)}"
            )

        final_events = simulation.events
        finished_at = datetime.now().astimezone()
        elapsed_seconds = time.monotonic() - started_clock

    finally:
        simulation_module.generate_message = original_functions[
            "message_generation"
        ]
        simulation_module.interpret_recipient_message = original_functions[
            "recipient_interpretation"
        ]
        simulation_module.assess_communication_experience = (
            original_functions["experience_assessment"]
        )
        simulation_module.decide_agent_action = original_functions[
            "decision_generation"
        ]

    write_csv(
        OUTPUT_DIR / "agents.csv",
        snapshot_initial_agents(agents),
    )
    write_csv(
        OUTPUT_DIR / "agent_states_monthly.csv",
        state_rows,
    )
    write_csv(
        OUTPUT_DIR / "simulation_events.csv",
        event_rows(final_events),
    )
    write_csv(
        OUTPUT_DIR / "llm_calls.csv",
        calls,
    )

    operation_summary = {}

    expected_statuses = {
        "message_generation": "generated",
        "recipient_interpretation": "interpreted",
        "experience_assessment": "assessed",
        "decision_generation": "decided",
    }

    for operation, expected_status in expected_statuses.items():
        matching = [
            call for call in calls
            if call["operation"] == operation
        ]

        operation_summary[operation] = {
            "calls": len(matching),
            "successful": sum(
                call["status"] == expected_status
                for call in matching
            ),
            "failed": sum(
                call["status"] != expected_status
                for call in matching
            ),
        }

    event_type_counts = {}
    for event in final_events:
        event_type_counts[event.event_type] = (
            event_type_counts.get(event.event_type, 0) + 1
        )

    communication_outcomes = {}
    for event in final_events:
        if event.communication is None:
            continue

        outcome = event.communication.final_outcome
        communication_outcomes[outcome] = (
            communication_outcomes.get(outcome, 0) + 1
        )

    final_state_rows = snapshot_agents(
        agents,
        SIMULATION_MONTHS,
        add_months(START_TIME, SIMULATION_MONTHS),
    )

    metadata = {
        "experiment_id": EXPERIMENT_ID,
        "experiment_name": EXPERIMENT_NAME,
        "model": MODEL,
        "timeout_seconds": TIMEOUT,
        "llm_decisions_enabled": True,
        "decision_mode": "integrated",
        "random_seed": RANDOM_SEED,
        "start_time": START_TIME.isoformat(),
        "end_time": add_months(
            START_TIME, SIMULATION_MONTHS
        ).isoformat(),
        "started_at": started_at.isoformat(),
        "finished_at": finished_at.isoformat(),
        "elapsed_seconds": round(elapsed_seconds, 2),
        "population_size": len(agents),
        "relationship_count": len(relationships),
        "simulation_months": SIMULATION_MONTHS,
        "interactions_per_month_per_relationship": (
            INTERACTIONS_PER_MONTH
        ),
        "scheduled_opportunities_expected": (
            len(relationships)
            * INTERACTIONS_PER_MONTH
            * SIMULATION_MONTHS
        ),
        "event_count": len(final_events),
        "event_type_counts": event_type_counts,
        "communication_outcomes": communication_outcomes,
        "llm_call_count": len(calls),
        "llm_call_summary": operation_summary,
        "country_profile_id": country_profile.get(
            "country_profile_id"
        ),
        "country_profile_evidence_status": country_profile.get(
            "evidence_status"
        ),
        "population_distribution_evidence_status": (
            distribution_config.get("evidence_status")
        ),
        "population_note": (
            "Synthetic population. This experiment is not a forecast "
            "or a representation of observed individual behaviour."
        ),
        "llm_assessment_note": (
            "LLM assessments are tentative model assessments, "
            "not independently verified observations."
        ),
        "memory_database": str(MEMORY_PATH.relative_to(ROOT)),
    }

    (OUTPUT_DIR / "experiment_metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print("\n" + "=" * 76)
    print("EXPERIMENT COMPLETE")
    print("=" * 76)
    print(f"Events: {len(final_events)}")
    print(f"LLM calls: {len(calls)}")

    for operation, summary in operation_summary.items():
        print(
            f"{operation}: {summary['successful']}/"
            f"{summary['calls']} successful"
        )

    print("\nCommunication outcomes:")
    for outcome, count in sorted(communication_outcomes.items()):
        print(f"  {outcome}: {count}")

    print("\nOutput files:")
    for filename in (
        "agents.csv",
        "agent_states_monthly.csv",
        "simulation_events.csv",
        "llm_calls.csv",
        "experiment_metadata.json",
    ):
        print(f"  {OUTPUT_DIR / filename}")

    print(f"\nMemory database: {MEMORY_PATH}")

    if not calls:
        raise RuntimeError("No real LLM calls were recorded.")

    for operation, expected_status in expected_statuses.items():
        if not any(
            call["operation"] == operation
            and call["status"] == expected_status
            for call in calls
        ):
            raise RuntimeError(
                f"No successful LLM calls for {operation}."
            )

    print("\nLONGITUDINAL LLM EXPERIMENT PASSED")


if __name__ == "__main__":
    main()
