"""Controlled closed-loop experiment for personality and experience feedback.

Uses the actual EventDrivenSimulation, decision model and experience
transitions. LLM functions are replaced with deterministic test doubles.

All behavioural weights, experience effects and personality profiles
remain provisional simulation assumptions, not empirical estimates.
"""

import csv
import random
import tempfile
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import src.simulation.event_driven_simulation as simulation_module

from src.agents.agent import Agent, AgentProfile, AgentState
from src.agents.relationships import SocialRelationship
from src.behaviour.llm_interpreter import (
    MessageGenerationResult,
    RecipientInterpretationResult,
    CommunicationExperienceAssessmentResult,
)


OUTPUT_DIR = Path("outputs")

REPLICATES = 20
SIMULATION_MONTHS = 12
INTERACTIONS_PER_MONTH = 6.0

START_TIME = datetime(2026, 1, 1)

STATE_FIELDS = [
    "communication_confidence",
    "trust_in_services",
    "perceived_support",
    "help_seeking_intention",
    "social_participation",
    "perceived_loneliness",
    "frustration",
]

PERSONALITY_PROFILES = {
    "outgoing_high_agency": {
        "extraversion": 0.9,
        "agreeableness": 0.7,
        "conscientiousness": 0.6,
        "emotional_stability": 0.7,
        "openness_to_experience": 0.7,
        "personal_agency": 0.9,
    },
    "reserved_low_agency": {
        "extraversion": 0.1,
        "agreeableness": 0.5,
        "conscientiousness": 0.5,
        "emotional_stability": 0.3,
        "openness_to_experience": 0.3,
        "personal_agency": 0.1,
    },
    "mixed": {
        "extraversion": 0.5,
        "agreeableness": 0.5,
        "conscientiousness": 0.5,
        "emotional_stability": 0.5,
        "openness_to_experience": 0.5,
        "personal_agency": 0.5,
    },
}


# ---------------------------------------------------------------------
# Deterministic LLM replacements
# ---------------------------------------------------------------------

def fake_generate_message(agent_id, interaction_context, **kwargs):
    """Return a predictable message without calling Ollama."""

    return MessageGenerationResult(
        text="Hello. I would like to discuss something with you.",
        model="controlled_experiment",
        status="generated",
    )


def fake_interpret_message(
    recipient_id,
    message,
    interaction_context,
    **kwargs,
):
    """Apply the same controlled comprehension outcome to everyone.

    This is an experimental input, not a prediction of actual
    comprehension or an inference about an agent's hearing.
    """

    return RecipientInterpretationResult(
        perceived_message=message,
        interpretation="The recipient did not fully understand the message.",
        comprehension_assessment="misunderstood",
        model="controlled_experiment",
        status="interpreted",
    )


def fake_assess_experience(
    participant_id,
    interaction_context,
    interaction,
    **kwargs,
):
    """Disable unverified LLM-based experience updates."""

    return CommunicationExperienceAssessmentResult(
        assessment=None,
        model="controlled_experiment",
        status="failed",
        error="disabled_for_controlled_experiment",
    )


# ---------------------------------------------------------------------
# Agent and relationship construction
# ---------------------------------------------------------------------

def create_experiment(profile_name, characteristics, seed):
    """Create two equivalent agents with reciprocal relationships."""

    agents = []

    for index in (1, 2):
        profile = AgentProfile(
            age_group="adult",
            hearing_profile="unknown",
            geography="unknown",
            **characteristics,
        )

        agents.append(
            Agent(
                agent_id=f"{profile_name}-{seed}-A{index}",
                profile=profile,
                state=AgentState(),
            )
        )

    first, second = agents

    relationships = [
        SocialRelationship(
            agent_id=first.agent_id,
            contact_id=second.agent_id,
            relationship_type="social",
            trust=0.5,
            perceived_support=0.5,
            interactions_per_month=INTERACTIONS_PER_MONTH,
        ),
        SocialRelationship(
            agent_id=second.agent_id,
            contact_id=first.agent_id,
            relationship_type="social",
            trust=0.5,
            perceived_support=0.5,
            interactions_per_month=INTERACTIONS_PER_MONTH,
        ),
    ]

    experiment = SimpleNamespace(
        agents=agents,
        relationships=relationships,
        random_seed=seed,
    )

    return experiment


# ---------------------------------------------------------------------
# Decision instrumentation
# ---------------------------------------------------------------------

def state_snapshot(agent):
    return {
        field: getattr(agent.state, field)
        for field in STATE_FIELDS
    }


def run_experiment():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    decision_rows = []
    summary_rows = []
    state_rows = []

    original_choose_action = simulation_module.choose_action
    original_generate_message = simulation_module.generate_message
    original_interpret_message = (
        simulation_module.interpret_recipient_message
    )
    original_assess_experience = (
        simulation_module.assess_communication_experience
    )

    active_run = {
        "run_id": None,
        "decisions": None,
    }

    def tracked_choose_action(*args, **kwargs):
        """Record actual decisions and their probability distributions."""

        result = original_choose_action(*args, **kwargs)

        agent = kwargs.get("agent")
        if agent is None and args:
            agent = args[0]

        context = kwargs.get("context", "unknown")

        if active_run["decisions"] is not None:
            row = {
                "run_id": active_run["run_id"],
                "agent_id": agent.agent_id,
                "decision_context": context,
                "selected_action": result["action"],
            }

            row.update(state_snapshot(agent))

            for name, value in result["probabilities"].items():
                row[f"probability_{name}"] = value

            active_run["decisions"].append(row)

        return result

    # Replace only module-level dependencies. Restore them afterwards.
    simulation_module.choose_action = tracked_choose_action
    simulation_module.generate_message = fake_generate_message
    simulation_module.interpret_recipient_message = fake_interpret_message
    simulation_module.assess_communication_experience = (
        fake_assess_experience
    )

    try:
        with tempfile.TemporaryDirectory(
            prefix="closed_loop_experiment_"
        ) as temporary_directory:

            temporary_directory = Path(temporary_directory)

            for profile_name, characteristics in (
                PERSONALITY_PROFILES.items()
            ):
                print()
                print("=" * 80)
                print(f"PROFILE: {profile_name}")
                print("=" * 80)

                for replicate in range(REPLICATES):
                    seed = 1000 + replicate

                    run_id = f"{profile_name}_replicate_{replicate + 1:02d}"

                    experiment = create_experiment(
                        profile_name,
                        characteristics,
                        seed,
                    )

                    memory_path = (
                        temporary_directory
                        / f"{run_id}.db"
                    )

                    simulation = simulation_module.EventDrivenSimulation(
                        experiment=experiment,
                        start_time=START_TIME,
                        random_seed=seed,
                        memory_path=str(memory_path),
                    )

                    active_run["run_id"] = run_id
                    active_run["decisions"] = []

                    initial_states = {
                        agent.agent_id: state_snapshot(agent)
                        for agent in experiment.agents
                    }

                    # Run the actual opportunity scheduler and interaction
                    # cycle. The scheduler remains independent of personality.
                    end_time = START_TIME + timedelta(
                        days=30.44 * SIMULATION_MONTHS
                    )

                    events = simulation.run_until(end_time)

                    decisions = active_run["decisions"]
                    decision_rows.extend(decisions)

                    # Count the actual decisions made in each context.
                    decision_counts = Counter(
                        row["decision_context"]
                        for row in decisions
                    )

                    action_counts = Counter(
                        (
                            row["decision_context"],
                            row["selected_action"],
                        )
                        for row in decisions
                    )

                    event_counts = Counter(
                        event.event_type
                        for event in events
                    )

                    # Initiation events contain the communication object
                    # whose final outcome may have been updated by repair.
                    initiation_events = [
                        event for event in events
                        if event.event_type == "communication_initiation"
                    ]

                    outcome_counts = Counter(
                        event.communication.final_outcome
                        for event in initiation_events
                        if event.communication is not None
                    )

                    for agent in experiment.agents:
                        before = initial_states[agent.agent_id]
                        after = state_snapshot(agent)

                        state_row = {
                            "run_id": run_id,
                            "profile": profile_name,
                            "replicate": replicate + 1,
                            "agent_id": agent.agent_id,
                        }

                        for field in STATE_FIELDS:
                            state_row[f"initial_{field}"] = before[field]
                            state_row[f"final_{field}"] = after[field]
                            state_row[f"change_{field}"] = (
                                after[field] - before[field]
                            )

                        state_rows.append(state_row)

                    summary = {
                        "run_id": run_id,
                        "profile": profile_name,
                        "replicate": replicate + 1,
                        "seed": seed,
                        "opportunity_frequency_per_month": (
                            INTERACTIONS_PER_MONTH
                        ),
                        "simulation_months": SIMULATION_MONTHS,
                        "decision_count": len(decisions),
                        "initiation_decisions": decision_counts["initiation"],
                        "response_decisions": decision_counts["response"],
                        "clarification_decisions": (
                            decision_counts["clarification"]
                        ),
                        "repair_decisions": decision_counts["repair"],
                        "initiated_interactions": len(initiation_events),
                    }

                    for event_type, count in event_counts.items():
                        summary[f"events_{event_type}"] = count

                    for outcome, count in outcome_counts.items():
                        summary[f"outcome_{outcome}"] = count

                    for (context, action), count in action_counts.items():
                        summary[f"action_{context}_{action}"] = count

                    summary_rows.append(summary)

                    if hasattr(simulation.memory, "close"):
                        simulation.memory.close()

                    if (replicate + 1) % 5 == 0:
                        print(
                            f"  Completed {replicate + 1}/{REPLICATES} "
                            f"replicates"
                        )

    finally:
        # Do not leave monkeypatches in place.
        simulation_module.choose_action = original_choose_action
        simulation_module.generate_message = original_generate_message
        simulation_module.interpret_recipient_message = (
            original_interpret_message
        )
        simulation_module.assess_communication_experience = (
            original_assess_experience
        )

    # -----------------------------------------------------------------
    # Export results
    # -----------------------------------------------------------------

    def write_csv(filename, rows):
        if not rows:
            print(f"No records to write: {filename}")
            return

        # Include all observed fields, including action probabilities
        # and event types that may not occur in every replicate.
        fieldnames = list(dict.fromkeys(
            key for row in rows for key in row
        ))

        output_file = OUTPUT_DIR / filename

        with output_file.open(
            "w",
            newline="",
            encoding="utf-8",
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=fieldnames,
                extrasaction="ignore",
            )
            writer.writeheader()
            writer.writerows(rows)

        print(f"Saved: {output_file}")

    write_csv(
        "closed_loop_decisions.csv",
        decision_rows,
    )

    write_csv(
        "closed_loop_replicate_summary.csv",
        summary_rows,
    )

    write_csv(
        "closed_loop_state_changes.csv",
        state_rows,
    )

    # -----------------------------------------------------------------
    # Basic profile-level summary
    # -----------------------------------------------------------------

    print()
    print("=" * 80)
    print("CLOSED-LOOP EXPERIMENT SUMMARY")
    print("=" * 80)

    for profile_name in PERSONALITY_PROFILES:
        profile_runs = [
            row for row in summary_rows
            if row["profile"] == profile_name
        ]

        initiated = sum(
            row["initiated_interactions"]
            for row in profile_runs
        )

        initiation_decisions = sum(
            row["initiation_decisions"]
            for row in profile_runs
        )

        initiation_rate = (
            initiated / initiation_decisions * 100
            if initiation_decisions else 0.0
        )

        print()
        print(profile_name)
        print(f"  Replicates: {len(profile_runs)}")
        print(f"  Initiation decisions: {initiation_decisions}")
        print(f"  Initiated interactions: {initiated}")
        print(f"  Initiations per decision: {initiation_rate:.2f}%")

    print()
    print("Output files:")
    print("  outputs/closed_loop_decisions.csv")
    print("  outputs/closed_loop_replicate_summary.csv")
    print("  outputs/closed_loop_state_changes.csv")
    print()
    print("Interpretation:")
    print("  Decision probabilities are model outputs.")
    print("  Selected actions are stochastic simulation outcomes.")
    print("  Communication comprehension was held at a controlled")
    print("  misunderstood outcome; it was not inferred from agent traits.")
    print("  LLM-based experience assessments were disabled.")
    print("  Results are exploratory simulation evidence, not empirical")
    print("  behavioural estimates.")


if __name__ == "__main__":
    run_experiment()
