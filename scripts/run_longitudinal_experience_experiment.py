"""Controlled experiment: personality and accumulated experience.

All agents start with identical states and receive identical experiences.
Personality profiles differ. Decision probabilities are recorded after
each experience, using identical relationship and comprehension settings.

All decision weights and experience effects remain provisional
simulation assumptions.
"""

import csv
import random
from pathlib import Path
from types import SimpleNamespace

from src.agents.agent import Agent, AgentProfile, AgentState
from src.behaviour.decision_model import choose_action
from src.behaviour.experience_model import apply_experience


OUTPUT_DIR = Path("outputs")

EXPERIENCES = [
    "supportive_communication",
    "communication_understood",
    "negative_communication",
    "communication_misunderstood",
    "successful_service_interaction",
    "blocked_service_access",
    "supportive_communication",
]

# These are deliberately contrasting illustrative profiles.
# They are not empirical personality categories.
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

DECISION_CONTEXTS = {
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

# Held constant for every agent and every decision.
RELATIONSHIP = SimpleNamespace(
    trust=0.5,
    perceived_support=0.5,
)

COMMUNICATION_CONTEXT = {
    "comprehension_assessment": "misunderstood",
}

STATE_FIELDS = [
    "communication_confidence",
    "trust_in_services",
    "perceived_support",
    "help_seeking_intention",
    "social_participation",
    "perceived_loneliness",
    "frustration",
]

PERSONALITY_FIELDS = [
    "extraversion",
    "agreeableness",
    "conscientiousness",
    "emotional_stability",
    "openness_to_experience",
    "personal_agency",
]

ALL_ACTIONS = sorted({
    action
    for actions in DECISION_CONTEXTS.values()
    for action in actions
})


def create_agents():
    """Create agents with identical initial states."""

    agents = {}

    for index, (name, characteristics) in enumerate(
        PERSONALITY_PROFILES.items(),
        start=1,
    ):
        profile = AgentProfile(
            age_group="adult",
            hearing_profile="unknown",
            geography="unknown",
            **characteristics,
        )

        agents[name] = Agent(
            agent_id=f"EXP-{index:03d}",
            profile=profile,
            state=AgentState(),
        )

    return agents


def record_decisions(agent, agent_name, step, experience):
    """Record theoretical decision probabilities for every context."""

    rows = []

    for context_index, (context, actions) in enumerate(
        DECISION_CONTEXTS.items()
    ):
        result = choose_action(
            agent=agent,
            available_actions=actions,
            relationship=RELATIONSHIP,
            rng=random.Random(
                1000 + step * 100 + context_index
            ),
            context=context,
            communication_context=COMMUNICATION_CONTEXT,
        )

        row = {
            "agent_id": agent.agent_id,
            "personality_profile": agent_name,
            "step": step,
            "experience": experience,
            "decision_context": context,
            "comprehension_context": (
                COMMUNICATION_CONTEXT["comprehension_assessment"]
            ),
            "sampled_action": result["action"],
        }

        for field in PERSONALITY_FIELDS:
            row[field] = getattr(agent.profile, field)

        for field in STATE_FIELDS:
            row[field] = getattr(agent.state, field)

        for action in ALL_ACTIONS:
            row[f"probability_{action}"] = (
                result["probabilities"].get(action, "")
            )

        rows.append(row)

    return rows


def run_experiment():
    agents = create_agents()
    results = []

    total_steps = len(EXPERIENCES) + 1

    print("=" * 90)
    print("LONGITUDINAL EXPERIENCE AND PERSONALITY EXPERIMENT")
    print("=" * 90)
    print("Agents:", len(agents))
    print("Experiences per agent:", len(EXPERIENCES))
    print("Decision contexts:", len(DECISION_CONTEXTS))
    print("Relationship values: held constant at 0.5")
    print("Comprehension context: misunderstood")
    print()

    for agent_name, agent in agents.items():
        print(f"Running: {agent_name}")

        # Step zero records the initial state before any experiences.
        results.extend(
            record_decisions(
                agent,
                agent_name,
                step=0,
                experience="baseline",
            )
        )

        for step, experience in enumerate(EXPERIENCES, start=1):
            changes = apply_experience(
                agent.state,
                experience,
            )

            results.extend(
                record_decisions(
                    agent,
                    agent_name,
                    step=step,
                    experience=experience,
                )
            )

            print(
                f"  Step {step}: {experience} "
                f"(changed fields: {len(changes.get('after', {}))})"
            )

        print()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_file = (
        OUTPUT_DIR / "longitudinal_experience_trajectory.csv"
    )

    fieldnames = [
        "agent_id",
        "personality_profile",
        "step",
        "experience",
        "decision_context",
        "comprehension_context",
        "sampled_action",
        *PERSONALITY_FIELDS,
        *STATE_FIELDS,
        *[f"probability_{action}" for action in ALL_ACTIONS],
    ]

    with output_file.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )
        writer.writeheader()
        writer.writerows(results)

    print("=" * 90)
    print("EXPERIMENT COMPLETE")
    print("=" * 90)
    print(f"Agents: {len(agents)}")
    print(f"Experience steps: {len(EXPERIENCES)}")
    print(f"Recorded decision rows: {len(results)}")
    print(f"Output: {output_file}")
    print()

    print("FINAL STATE COMPARISON")
    print("-" * 90)

    for agent_name, agent in agents.items():
        print(f"\n{agent_name}")

        for field in STATE_FIELDS:
            print(f"  {field:30s} {getattr(agent.state, field):.4f}")

    print()
    print("CSV contains baseline plus every experience step.")
    print("Decision probabilities are theoretical, not observed behaviour.")


if __name__ == "__main__":
    run_experiment()
