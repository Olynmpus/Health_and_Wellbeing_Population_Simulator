"""Controlled experiment: communication outcomes and assessed experience.

This script does not modify production code or call an LLM.
All appraisal values are scripted experimental inputs, not predictions
or measurements of real participants.
"""

import csv
import random
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

from src.agents.agent import Agent, AgentProfile, AgentState
from src.behaviour.decision_model import (
    DECISION_CONTEXTS,
    choose_action,
)
from src.behaviour.experience_model import (
    apply_experience,
    apply_assessed_experience,
)


OUTPUT_DIR = Path("outputs")

STATE_FIELDS = (
    "communication_confidence",
    "trust_in_services",
    "perceived_support",
    "help_seeking_intention",
    "social_participation",
    "perceived_loneliness",
    "frustration",
)

# Each condition starts with an identical agent.
# Appraisal is varied independently of the comprehension outcome.
CONDITIONS = [
    {
        "condition": "baseline",
        "description": "No communication experience applied",
        "communication_outcome": None,
        "assessment_metrics": None,
    },
    {
        "condition": "understood_neutral",
        "description": "Understood; no additional appraisal",
        "communication_outcome": "understood",
        "assessment_metrics": {},
    },
    {
        "condition": "partial_neutral",
        "description": "Partially understood; no additional appraisal",
        "communication_outcome": "partially_understood",
        "assessment_metrics": {},
    },
    {
        "condition": "misunderstood_neutral",
        "description": "Misunderstood; no additional appraisal",
        "communication_outcome": "misunderstood",
        "assessment_metrics": {},
    },
    {
        "condition": "misunderstood_frustration",
        "description": "Misunderstood; high assessed frustration",
        "communication_outcome": "misunderstood",
        "assessment_metrics": {
            "frustration": "4",
        },
    },
    {
        "condition": "misunderstood_participation",
        "description": "Misunderstood; low assessed willingness",
        "communication_outcome": "misunderstood",
        "assessment_metrics": {
            "willingness_to_participate": "0",
        },
    },
]


def create_agent():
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
        agent_id="controlled_experiment_agent",
        profile=profile,
        state=AgentState(),
    )


def state_snapshot(agent):
    return {
        field: getattr(agent.state, field)
        for field in STATE_FIELDS
    }


def apply_condition(agent, condition):
    """Apply communication outcome, followed by scripted appraisal."""

    transitions = {}

    outcome = condition["communication_outcome"]

    if outcome is not None:
        transitions["communication"] = apply_experience(
            agent.state,
            f"communication_{outcome}",
        )

    metrics = condition["assessment_metrics"]

    if metrics is not None:
        assessment = {
            "assessment_confidence": "high",
            "evidence_status": "llm_assessed_not_verified",
            "verification_status": "not_verified",
            "assessment_source": "local_llm",
            "metrics": {
                "frustration": "not_established",
                "willingness_to_participate": "not_established",
                "social_withdrawal": "not_established",
                **metrics,
            },
        }

        transitions["assessed_experience"] = apply_assessed_experience(
            agent.state,
            {
                "status": "assessed",
                "assessment": assessment,
            },
        )

    return transitions


def calculate_decisions(agent, relationship, condition_name):
    rows = []

    for context, available_actions in DECISION_CONTEXTS.items():
        result = choose_action(
            agent=agent,
            available_actions=sorted(available_actions),
            relationship=relationship,
            rng=random.Random(42),
            context=context,
        )

        for action, probability in result["probabilities"].items():
            rows.append({
                "condition": condition_name,
                "decision_context": context,
                "action": action,
                "probability": probability,
            })

    return rows


def write_csv(filename, rows):
    if not rows:
        return

    path = OUTPUT_DIR / filename
    path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = list(dict.fromkeys(
        key for row in rows for key in row
    ))

    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved: {path}")


def run_experiment():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    decision_rows = []
    state_rows = []

    relationship = SimpleNamespace(
        trust=0.5,
        perceived_support=0.5,
    )

    print("=" * 90)
    print("CONTROLLED EXPERIENCE FEEDBACK EXPERIMENT")
    print("=" * 90)

    for condition in CONDITIONS:
        agent = create_agent()

        before = state_snapshot(agent)

        transitions = apply_condition(agent, condition)

        after = state_snapshot(agent)

        state_row = {
            "condition": condition["condition"],
            "description": condition["description"],
        }

        for field in STATE_FIELDS:
            state_row[f"before_{field}"] = before[field]
            state_row[f"after_{field}"] = after[field]
            state_row[f"change_{field}"] = after[field] - before[field]

        state_rows.append(state_row)

        decision_rows.extend(
            calculate_decisions(
                agent,
                relationship,
                condition["condition"],
            )
        )

        print()
        print(f"CONDITION: {condition['condition']}")
        print(condition["description"])

        changed = {
            field: round(after[field] - before[field], 4)
            for field in STATE_FIELDS
            if after[field] != before[field]
        }

        print("State changes:", changed if changed else "None")

        for context in DECISION_CONTEXTS:
            context_rows = [
                row for row in decision_rows
                if row["condition"] == condition["condition"]
                and row["decision_context"] == context
            ]

            print(f"\n  {context.upper()}")

            for row in sorted(
                context_rows,
                key=lambda item: item["probability"],
                reverse=True,
            ):
                print(
                    f"    {row['action']:<32}"
                    f"{row['probability'] * 100:7.2f}%"
                )

    write_csv(
        "experience_feedback_decisions.csv",
        decision_rows,
    )

    write_csv(
        "experience_feedback_state_changes.csv",
        state_rows,
    )

    print()
    print("=" * 90)
    print("EXPERIMENT COMPLETE")
    print("=" * 90)
    print("Conditions:", len(CONDITIONS))
    print("Decision probability records:", len(decision_rows))
    print("State records:", len(state_rows))


if __name__ == "__main__":
    run_experiment()
