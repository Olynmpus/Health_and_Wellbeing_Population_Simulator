"""Controlled experiment: accumulated communication experiences and decisions."""

import csv
from pathlib import Path
from random import Random
from types import SimpleNamespace

from src.agents.agent import Agent, AgentProfile, AgentState
from src.behaviour.decision_model import choose_action
from src.behaviour.experience_model import apply_experience


OUTPUT_DIR = Path("outputs")
OUTPUT_DIR.mkdir(exist_ok=True)

CHECKPOINTS = (1, 5, 10, 20)

OUTCOMES = {
    "understood": "communication_understood",
    "partially_understood": "communication_partially_understood",
    "misunderstood": "communication_misunderstood",
}

SCENARIOS = {
    "repeated_understood": ["understood"] * 20,
    "repeated_partial": ["partially_understood"] * 20,
    "repeated_misunderstood": ["misunderstood"] * 20,
    "mixed_experience": [
        ["understood", "partially_understood", "misunderstood"][i % 3]
        for i in range(20)
    ],
}

DECISION_ACTIONS = {
    "initiation": [
        "initiate_conversation",
        "avoid_interaction",
        "do_nothing",
    ],
    "response": [
        "continue_interaction",
        "withdraw",
        "do_nothing",
    ],
    "clarification": [
        "attempt_clarification",
        "do_nothing",
    ],
    "repair": [
        "repeat_information",
        "rephrase_information",
        "provide_written_information",
        "decline_repair",
        "do_nothing",
    ],
}

COMPREHENSION_CONTEXTS = (
    None,
    "understood",
    "partially_understood",
    "misunderstood",
)

STATE_FIELDS = (
    "communication_confidence",
    "social_participation",
    "help_seeking_intention",
    "trust_in_services",
    "frustration",
)


def make_agent(agent_id):
    """Create an identical agent for each experimental condition."""
    profile = AgentProfile(
        age_group="adult",
        hearing_profile="unknown",
        geography="unknown",
        extraversion=0.5,
        agreeableness=0.5,
        conscientiousness=0.5,
        emotional_stability=0.5,
        openness_to_experience=0.5,
        personal_agency=0.5,
    )

    return Agent(
        agent_id=agent_id,
        profile=profile,
        state=AgentState(),
    )


def make_communication_context(comprehension):
    if comprehension is None:
        return None

    return {
        "status": "interpreted",
        "comprehension_assessment": comprehension,
    }


def record_state(writer, scenario, interaction_count, state, latest):
    row = {
        "scenario": scenario,
        "interaction_count": interaction_count,
        "latest_experience": latest,
    }

    for field in STATE_FIELDS:
        row[field] = getattr(state, field, None)

    writer.writerow(row)


def record_decisions(
    writer,
    scenario,
    interaction_count,
    agent,
    relationship,
):
    for context_name, comprehension in (
        ("state_only", None),
        ("immediate_understood", "understood"),
        ("immediate_partially_understood", "partially_understood"),
        ("immediate_misunderstood", "misunderstood"),
    ):
        communication_context = make_communication_context(
            comprehension
        )

        for decision_context, actions in DECISION_ACTIONS.items():
            result = choose_action(
                agent=agent,
                available_actions=actions,
                relationship=relationship,
                rng=Random(42),
                context=decision_context,
                communication_context=communication_context,
            )

            for action, probability in result["probabilities"].items():
                writer.writerow({
                    "scenario": scenario,
                    "interaction_count": interaction_count,
                    "decision_context": decision_context,
                    "experience_context": context_name,
                    "action": action,
                    "probability": probability,
                })


def run_experiment():
    decision_path = OUTPUT_DIR / "accumulated_experience_decisions.csv"
    state_path = OUTPUT_DIR / "accumulated_experience_states.csv"

    relationship = SimpleNamespace(
        trust=0.5,
        perceived_support=0.5,
    )

    with (
        decision_path.open("w", newline="", encoding="utf-8") as decision_file,
        state_path.open("w", newline="", encoding="utf-8") as state_file,
    ):
        decision_writer = csv.DictWriter(
            decision_file,
            fieldnames=[
                "scenario",
                "interaction_count",
                "decision_context",
                "experience_context",
                "action",
                "probability",
            ],
        )
        state_writer = csv.DictWriter(
            state_file,
            fieldnames=[
                "scenario",
                "interaction_count",
                "latest_experience",
                *STATE_FIELDS,
            ],
        )

        decision_writer.writeheader()
        state_writer.writeheader()

        for scenario, experience_sequence in SCENARIOS.items():
            agent = make_agent(scenario)

            print(f"\nSCENARIO: {scenario}")

            for index, experience in enumerate(
                experience_sequence,
                start=1,
            ):
                apply_experience(
                    agent.state,
                    OUTCOMES[experience],
                )

                if index not in CHECKPOINTS:
                    continue

                print(
                    f"  After {index:2d} interactions: "
                    f"confidence="
                    f"{agent.state.communication_confidence:.3f}"
                )

                record_state(
                    state_writer,
                    scenario,
                    index,
                    agent.state,
                    experience,
                )

                record_decisions(
                    decision_writer,
                    scenario,
                    index,
                    agent,
                    relationship,
                )

    print("\nEXPERIMENT COMPLETE")
    print(f"Decision results: {decision_path}")
    print(f"State results:    {state_path}")


if __name__ == "__main__":
    run_experiment()
