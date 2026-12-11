"""Controlled experiment: personality effects on simulated decisions.

All agents have identical initial state and relationship conditions.
Only their six personality characteristics differ.

Results are model outputs, not empirically validated human behaviour.
"""

import random
from collections import Counter

from src.agents.agent import Agent, AgentProfile, AgentState
from src.agents.relationships import SocialRelationship
from src.behaviour.decision_model import choose_action


DECISIONS_PER_AGENT = 10_000

PROFILES = {
    "outgoing": {
        "extraversion": 0.9,
        "agreeableness": 0.8,
        "conscientiousness": 0.8,
        "emotional_stability": 0.8,
        "openness_to_experience": 0.8,
        "personal_agency": 0.9,
    },
    "reserved": {
        "extraversion": 0.1,
        "agreeableness": 0.2,
        "conscientiousness": 0.2,
        "emotional_stability": 0.2,
        "openness_to_experience": 0.2,
        "personal_agency": 0.2,
    },
    "mixed": {
        "extraversion": 0.5,
        "agreeableness": 0.9,
        "conscientiousness": 0.1,
        "emotional_stability": 0.5,
        "openness_to_experience": 0.9,
        "personal_agency": 0.5,
    },
}

CONTEXTS = {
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


def make_agent(name, characteristics):
    profile = AgentProfile(
        age_group="working_age_adult",
        hearing_profile="moderate",
        geography="regional",
        **characteristics,
    )

    return Agent(
        agent_id=f"EXPERIMENT-{name.upper()}",
        profile=profile,
        state=AgentState(),
    )


def run_experiment():
    agents = {
        name: make_agent(name, characteristics)
        for name, characteristics in PROFILES.items()
    }

    relationships = {
        name: SocialRelationship(
            agent_id=agent.agent_id,
            contact_id="EXPERIMENT-CONTACT",
            relationship_type="friend",
        )
        for name, agent in agents.items()
    }

    print("=" * 78)
    print("PERSONALITY AND DECISION DIVERSITY EXPERIMENT")
    print("=" * 78)
    print(f"Decisions per agent per context: {DECISIONS_PER_AGENT:,}")
    print("Initial agent states: identical")
    print("Relationship conditions: identical defaults")
    print("Only personality characteristics differ")

    print("\nPERSONALITY PROFILES")
    for name, characteristics in PROFILES.items():
        print(f"\n{name.upper()}")
        for characteristic, value in characteristics.items():
            print(f"  {characteristic:28s} {value:.1f}")

    for context, actions in CONTEXTS.items():
        print("\n" + "=" * 78)
        print(f"CONTEXT: {context.upper()}")
        print("=" * 78)

        results = {}

        for agent_name, agent in agents.items():
            rng = random.Random(
                20261207 + list(PROFILES).index(agent_name) * 1000
                + list(CONTEXTS).index(context) * 100
            )

            counts = Counter()
            theoretical_probabilities = None

            for _ in range(DECISIONS_PER_AGENT):
                result = choose_action(
                    agent=agent,
                    available_actions=actions,
                    relationship=relationships[agent_name],
                    rng=rng,
                    context=context,
                )

                counts[result["action"]] += 1

                if theoretical_probabilities is None:
                    theoretical_probabilities = result["probabilities"]

            results[agent_name] = {
                "counts": counts,
                "probabilities": theoretical_probabilities,
            }

        print(
            f"\n{'ACTION':30s}"
            f"{'OUTGOING':>16s}"
            f"{'RESERVED':>16s}"
            f"{'MIXED':>16s}"
        )
        print("-" * 78)

        for action in actions:
            print(f"\n{action}")

            for metric in ("probabilities", "counts"):
                label = (
                    "Probability"
                    if metric == "probabilities"
                    else "Observed %"
                )
                values = []

                for agent_name in PROFILES:
                    result = results[agent_name]

                    if metric == "probabilities":
                        value = result[metric][action] * 100
                    else:
                        value = (
                            result[metric][action]
                            / DECISIONS_PER_AGENT
                            * 100
                        )

                    values.append(value)

                print(
                    f"  {label:12s}"
                    f"{values[0]:15.2f}%"
                    f"{values[1]:15.2f}%"
                    f"{values[2]:15.2f}%"
                )

    print("\n" + "=" * 78)
    print("EXPERIMENT COMPLETE")
    print("=" * 78)
    print(
        "Interpretation: probabilities show the model's decision "
        "preferences; observed percentages show sampled outcomes."
    )
    print(
        "These results demonstrate model behaviour, not validated "
        "real-world personality effects."
    )


if __name__ == "__main__":
    run_experiment()
