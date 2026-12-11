"""Isolate the influence of each personality characteristic on decisions."""

import csv
import random
from pathlib import Path

from src.agents.agent import Agent, AgentProfile, AgentState
from src.agents.relationships import SocialRelationship
from src.behaviour.decision_model import choose_action


LEVELS = {
    "low": 0.1,
    "neutral": 0.5,
    "high": 0.9,
}

CHARACTERISTICS = [
    "extraversion",
    "agreeableness",
    "conscientiousness",
    "emotional_stability",
    "openness_to_experience",
    "personal_agency",
]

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


def make_agent(characteristic=None, value=0.5):
    personality = {name: 0.5 for name in CHARACTERISTICS}

    if characteristic is not None:
        personality[characteristic] = value

    return Agent(
        agent_id="SENSITIVITY-AGENT",
        profile=AgentProfile(
            age_group="working_age_adult",
            hearing_profile="moderate",
            geography="regional",
            **personality,
        ),
        state=AgentState(),
    )


def get_probabilities(agent, actions, context, relationship):
    result = choose_action(
        agent=agent,
        available_actions=actions,
        relationship=relationship,
        rng=random.Random(42),
        context=context,
    )
    return result["probabilities"]


def run_experiment():
    output_path = Path("outputs/personality_sensitivity.csv")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    relationship = SocialRelationship(
        agent_id="SENSITIVITY-AGENT",
        contact_id="SENSITIVITY-CONTACT",
        relationship_type="friend",
    )

    rows = []

    print("=" * 90)
    print("PERSONALITY SENSITIVITY EXPERIMENT")
    print("=" * 90)
    print("Each characteristic is varied independently.")
    print("All other personality scores remain at 0.5.")
    print("Agent state and relationship conditions remain identical.")
    print("Probabilities are calculated directly; no sampling is required.")

    for context, actions in CONTEXTS.items():
        baseline_agent = make_agent()
        baseline = get_probabilities(
            baseline_agent, actions, context, relationship
        )

        for characteristic in CHARACTERISTICS:
            probabilities = {}

            for level, value in LEVELS.items():
                agent = make_agent(characteristic, value)
                probabilities[level] = get_probabilities(
                    agent, actions, context, relationship
                )

            for action in actions:
                low = probabilities["low"][action]
                neutral = probabilities["neutral"][action]
                high = probabilities["high"][action]
                baseline_probability = baseline[action]

                rows.append({
                    "context": context,
                    "characteristic": characteristic,
                    "action": action,
                    "baseline_probability_pct": round(
                        baseline_probability * 100, 4
                    ),
                    "low_probability_pct": round(low * 100, 4),
                    "neutral_probability_pct": round(
                        neutral * 100, 4
                    ),
                    "high_probability_pct": round(high * 100, 4),
                    "low_vs_baseline_pp": round(
                        (low - baseline_probability) * 100, 4
                    ),
                    "high_vs_baseline_pp": round(
                        (high - baseline_probability) * 100, 4
                    ),
                    "high_minus_low_pp": round(
                        (high - low) * 100, 4
                    ),
                })

    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print("\nRESULTS: HIGH MINUS LOW PROBABILITY")
    print("Positive values mean a higher score increases the action probability.")
    print("Negative values mean a higher score decreases it.")
    print("Values are percentage-point differences.\n")

    for context in CONTEXTS:
        print(f"\n{'=' * 90}")
        print(f"CONTEXT: {context.upper()}")
        print("=" * 90)
        context_rows = [r for r in rows if r["context"] == context]

        for characteristic in CHARACTERISTICS:
            characteristic_rows = [
                r for r in context_rows
                if r["characteristic"] == characteristic
            ]

            effects = [
                r for r in characteristic_rows
                if abs(r["high_minus_low_pp"]) > 0.0001
            ]

            print(f"\n{characteristic}")

            if not effects:
                print("  No effect on available action probabilities.")
                continue

            for row in effects:
                print(
                    f"  {row['action']:30s}"
                    f"{row['high_minus_low_pp']:+8.3f} pp"
                )

    print(f"\n{'=' * 90}")
    print("RANKED PERSONALITY SENSITIVITY")
    print("=" * 90)

    totals = {}

    for characteristic in CHARACTERISTICS:
        effects = [
            abs(row["high_minus_low_pp"])
            for row in rows
            if row["characteristic"] == characteristic
        ]
        totals[characteristic] = max(effects, default=0.0)

    for characteristic, magnitude in sorted(
        totals.items(), key=lambda item: item[1], reverse=True
    ):
        print(f"{characteristic:30s} {magnitude:8.3f} pp")

    print(f"\nCSV results saved to: {output_path}")
    print("Experiment complete.")


if __name__ == "__main__":
    run_experiment()
