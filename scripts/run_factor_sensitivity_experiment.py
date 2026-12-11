"""Measure the sensitivity of decision probabilities to individual factors."""

import csv
from pathlib import Path
from types import SimpleNamespace

from src.behaviour.decision_model import choose_action

LEVELS = (0.1, 0.5, 0.9)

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

# Factors varied independently.
FACTORS = {
    "extraversion": "personality",
    "agreeableness": "personality",
    "conscientiousness": "personality",
    "emotional_stability": "personality",
    "openness_to_experience": "personality",
    "personal_agency": "personality",
    "communication_confidence": "state",
    "social_participation": "state",
    "frustration": "state",
    "relationship_trust": "relationship",
    "relationship_support": "relationship",
}

PERSONALITY_DEFAULTS = {
    "extraversion": 0.5,
    "agreeableness": 0.5,
    "conscientiousness": 0.5,
    "emotional_stability": 0.5,
    "openness_to_experience": 0.5,
    "personal_agency": 0.5,
}

STATE_DEFAULTS = {
    "communication_confidence": 0.5,
    "trust_in_services": 0.5,
    "perceived_support": 0.5,
    "help_seeking_intention": 0.5,
    "social_participation": 0.5,
    "perceived_loneliness": 0.5,
    "frustration": 0.5,
}


def make_inputs(factor, value):
    """Create an agent-like object with one independently varied factor."""

    personality = PERSONALITY_DEFAULTS.copy()
    state = STATE_DEFAULTS.copy()

    relationship = SimpleNamespace(
        trust=0.5,
        perceived_support=0.5,
    )

    if FACTORS[factor] == "personality":
        personality[factor] = value

    elif FACTORS[factor] == "state":
        state[factor] = value

    elif factor == "relationship_trust":
        relationship.trust = value

    elif factor == "relationship_support":
        relationship.perceived_support = value

    agent = SimpleNamespace(
        profile=SimpleNamespace(**personality),
        state=SimpleNamespace(**state),
    )

    return agent, relationship


def calculate_probabilities(agent, relationship, context, actions):
    result = choose_action(
        agent=agent,
        available_actions=actions,
        relationship=relationship,
        context=context,
    )
    return result["probabilities"]


def run_experiment():
    output_path = Path("outputs/factor_sensitivity.csv")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    rows = []

    print("=" * 100)
    print("DECISION FACTOR SENSITIVITY EXPERIMENT")
    print("=" * 100)

    for context, actions in CONTEXTS.items():

        print("\n" + "=" * 100)
        print(f"CONTEXT: {context.upper()}")
        print("=" * 100)

        context_results = []

        for factor in FACTORS:

            probabilities_by_level = {}

            for value in LEVELS:
                agent, relationship = make_inputs(factor, value)

                probabilities = calculate_probabilities(
                    agent,
                    relationship,
                    context,
                    actions,
                )

                probabilities_by_level[value] = probabilities

                for action, probability in probabilities.items():
                    rows.append({
                        "context": context,
                        "factor": factor,
                        "factor_type": FACTORS[factor],
                        "factor_value": value,
                        "action": action,
                        "probability": probability,
                    })

            low = probabilities_by_level[0.1]
            baseline = probabilities_by_level[0.5]
            high = probabilities_by_level[0.9]

            effects = {
                action: (high[action] - low[action]) * 100
                for action in actions
            }

            max_effect = max(
                abs(effect) for effect in effects.values()
            )

            context_results.append({
                "factor": factor,
                "effects": effects,
                "max_effect": max_effect,
            })

        context_results.sort(
            key=lambda item: item["max_effect"],
            reverse=True,
        )

        print(
            f"\n{'FACTOR':<28}"
            f"{'MAX EFFECT (pp)':>18}"
            f"    ACTION EFFECTS: HIGH MINUS LOW"
        )

        for result in context_results:
            effect_text = " | ".join(
                f"{action}: {effect:+.2f}"
                for action, effect in result["effects"].items()
            )

            print(
                f"{result['factor']:<28}"
                f"{result['max_effect']:>15.2f} pp    "
                f"{effect_text}"
            )

    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "context",
                "factor",
                "factor_type",
                "factor_value",
                "action",
                "probability",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    print("\n" + "=" * 100)
    print(f"Results saved to: {output_path}")
    print("Experiment complete.")


if __name__ == "__main__":
    run_experiment()
