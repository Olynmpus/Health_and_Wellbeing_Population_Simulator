"""Test personality and situational interactions independently."""

import csv
from pathlib import Path

from src.agents.agent import Agent, AgentProfile, AgentState
from src.agents.relationships import SocialRelationship
from src.behaviour.decision_model import choose_action


LEVELS = (0.1, 0.5, 0.9)

EXPERIMENTS = [
    {
        "name": "emotional_stability_frustration",
        "personality": "emotional_stability",
        "circumstance": "frustration",
        "context": "response",
        "actions": ["withdraw", "continue_interaction", "do_nothing"],
    },
    {
        "name": "agreeableness_relationship_support_response",
        "personality": "agreeableness",
        "circumstance": "relationship_support",
        "context": "response",
        "actions": ["continue_interaction", "withdraw", "do_nothing"],
    },
    {
        "name": "agreeableness_relationship_support_repair",
        "personality": "agreeableness",
        "circumstance": "relationship_support",
        "context": "repair",
        "actions": [
            "repeat_information",
            "rephrase_information",
            "provide_written_information",
            "decline_repair",
            "do_nothing",
        ],
    },
    {
        "name": "personal_agency_communication_confidence_initiation",
        "personality": "personal_agency",
        "circumstance": "communication_confidence",
        "context": "initiation",
        "actions": [
            "initiate_conversation",
            "avoid_interaction",
            "do_nothing",
        ],
    },
    {
        "name": "personal_agency_communication_confidence_clarification",
        "personality": "personal_agency",
        "circumstance": "communication_confidence",
        "context": "clarification",
        "actions": ["attempt_clarification", "do_nothing"],
    },
]


def make_agent(personality, personality_value, circumstance, circumstance_value):
    characteristics = {
        "extraversion": 0.5,
        "agreeableness": 0.5,
        "conscientiousness": 0.5,
        "emotional_stability": 0.5,
        "openness_to_experience": 0.5,
        "personal_agency": 0.5,
    }
    characteristics[personality] = personality_value

    state_values = {
        "communication_confidence": 0.5,
        "trust_in_services": 0.5,
        "perceived_support": 0.5,
        "help_seeking_intention": 0.5,
        "social_participation": 0.5,
        "perceived_loneliness": 0.5,
        "frustration": 0.0,
    }
    if circumstance in state_values:
        state_values[circumstance] = circumstance_value

    return Agent(
        agent_id="INTERACTION-EXPERIMENT",
        profile=AgentProfile(
            age_group="working_age_adult",
            hearing_profile="moderate",
            geography="regional",
            **characteristics,
        ),
        state=AgentState(**state_values),
    )


def get_probabilities(agent, actions, context, relationship):
    result = choose_action(
        agent=agent,
        available_actions=actions,
        relationship=relationship,
        context=context,
    )
    return result["probabilities"]


def run_experiment():
    output_path = Path("outputs/personality_interactions.csv")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    rows = []

    print("=" * 90)
    print("PERSONALITY AND CIRCUMSTANCE INTERACTION EXPERIMENT")
    print("=" * 90)

    for experiment in EXPERIMENTS:
        name = experiment["name"]
        personality = experiment["personality"]
        circumstance = experiment["circumstance"]
        context = experiment["context"]
        actions = experiment["actions"]

        print(f"\n{'=' * 90}")
        print(name.upper())
        print(f"Personality: {personality}")
        print(f"Circumstance: {circumstance}")
        print(f"Context: {context}")
        print("=" * 90)

        relationship = SocialRelationship(
            agent_id="INTERACTION-EXPERIMENT",
            contact_id="EXPERIMENT-CONTACT",
            relationship_type="friend",
        )

        # For each circumstance level, calculate the personality effect.
        for circumstance_value in LEVELS:
            if circumstance == "relationship_support":
                relationship.perceived_support = circumstance_value

            print(f"\n{circumstance} = {circumstance_value:.1f}")
            print(
                f"{'PERSONALITY':18s}"
                + "".join(f"{action:>25s}" for action in actions)
            )

            for personality_value in LEVELS:
                agent = make_agent(
                    personality,
                    personality_value,
                    circumstance,
                    circumstance_value,
                )

                probabilities = get_probabilities(
                    agent, actions, context, relationship
                )

                print(
                    f"{personality_value:<18.1f}"
                    + "".join(
                        f"{probabilities[action] * 100:>24.2f}%"
                        for action in actions
                    )
                )

                for action in actions:
                    rows.append({
                        "experiment": name,
                        "context": context,
                        "personality": personality,
                        "personality_value": personality_value,
                        "circumstance": circumstance,
                        "circumstance_value": circumstance_value,
                        "action": action,
                        "probability_pct": round(
                            probabilities[action] * 100, 4
                        ),
                    })

    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nResults saved to: {output_path}")
    print("Experiment complete.")


if __name__ == "__main__":
    run_experiment()
