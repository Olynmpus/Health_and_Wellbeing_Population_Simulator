"""Run one genuine interaction using the local Ollama model."""

import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import src.simulation.event_driven_simulation as simulation_module

from src.agents.agent import Agent, AgentProfile, AgentState
from src.agents.relationships import SocialRelationship


MODEL = "qwen3:1.7b"
TIMEOUT = int(os.environ.get("TIMEOUT", "120"))
MAX_SEEDS = 30

STATE_FIELDS = [
    "communication_confidence",
    "trust_in_services",
    "perceived_support",
    "help_seeking_intention",
    "social_participation",
    "perceived_loneliness",
    "frustration",
]

PERSONALITY = {
    "extraversion": 0.5,
    "agreeableness": 0.5,
    "conscientiousness": 0.5,
    "emotional_stability": 0.5,
    "openness_to_experience": 0.5,
    "personal_agency": 0.5,
}


def snapshot(agent):
    return {
        field: getattr(agent.state, field, None)
        for field in STATE_FIELDS
    }


def create_experiment(seed):
    agents = []

    for index in (1, 2):
        profile = AgentProfile(
            age_group="adult",
            hearing_profile="unknown",
            geography="unknown",
            **PERSONALITY,
        )
        agents.append(
            Agent(
                agent_id=f"llm-smoke-{seed}-A{index}",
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
            interactions_per_month=1.0,
        ),
        SocialRelationship(
            agent_id=second.agent_id,
            contact_id=first.agent_id,
            relationship_type="social",
            trust=0.5,
            perceived_support=0.5,
            interactions_per_month=1.0,
        ),
    ]

    return SimpleNamespace(
        agents=agents,
        relationships=relationships,
        random_seed=seed,
    )


def main():
    print("=" * 72)
    print("REAL LLM-IN-THE-LOOP SMOKE TEST")
    print("=" * 72)
    print(f"Model: {MODEL}")
    print(f"Ollama host: {os.environ.get('OLLAMA_HOST', 'not set')}")
    print("LLM replacements: NONE")

    calls = []

    original_functions = {
        "message_generation": simulation_module.generate_message,
        "recipient_interpretation": simulation_module.interpret_recipient_message,
        "experience_assessment": simulation_module.assess_communication_experience,
    }

    def track_call(operation, original):
        def wrapper(*args, **kwargs):
            context = (
                args[1] if len(args) > 1
                else kwargs.get("interaction_context", {})
            )
            context_size = len(json.dumps(context, ensure_ascii=False))
            print(f"  Context size: {context_size:,} characters")
            print(f"  Timeout: {TIMEOUT} seconds")

            result = original(
                *args,
                model=MODEL,
                timeout=TIMEOUT,
                **kwargs,
            )
            record = {
                "operation": operation,
                "status": result.status,
                "model": result.model,
                "error": result.error,
            }

            if operation == "experience_assessment":
                participant_interaction = (
                    args[2] if len(args) > 2
                    else kwargs.get("interaction", {})
                )

                perspective = participant_interaction.get(
                    "participant_perspective", {}
                )
                history = participant_interaction.get(
                    "interaction_history", {}
                )

                record["participant_id"] = args[0] if args else None
                record["role"] = perspective.get("role")
                record["sent_communications"] = len(
                    perspective.get("sent_communications", [])
                )
                record["received_communications"] = len(
                    perspective.get("received_communications", [])
                )
                record["repair_communication_available"] = (
                    history.get("repair_communication") is not None
                )
                record["assessment_confidence"] = (
                    result.assessment.get("assessment_confidence")
                    if result.assessment
                    else None
                )
                record["assessment_evidence"] = (
                    result.assessment.get("evidence")
                    if result.assessment
                    else None
                )

            if operation == "message_generation":
                record["text"] = result.text
            elif operation == "recipient_interpretation":
                record["interpretation"] = result.interpretation
                record["perceived_message"] = result.perceived_message
                record["comprehension_assessment"] = (
                    result.comprehension_assessment
                )
            elif operation == "experience_assessment":
                record["assessment"] = result.assessment

            calls.append(record)

            print(f"\nREAL LLM CALL: {operation}")
            print(f"  Status: {result.status}")
            print(f"  Model: {result.model}")

            if result.error:
                print(f"  Error: {result.error}")

            if operation == "message_generation":
                print(f"  Generated message: {result.text}")
            elif operation == "recipient_interpretation":
                print(f"  Interpretation: {result.interpretation}")
                print(f"  Perceived message: {result.perceived_message}")
                print(
                    "  Comprehension assessment: "
                    f"{result.comprehension_assessment}"
                )

            elif operation == "experience_assessment":
                print(
                    "  Participant: "
                    f"{calls[-1]['participant_id'] if calls else 'unknown'}"
                )
                print(
                    "  Role: "
                    f"{calls[-1]['role'] if calls else 'unknown'}"
                )
                print(
                    "  Sent communications: "
                    f"{calls[-1]['sent_communications'] if calls else 0}"
                )
                print(
                    "  Received communications: "
                    f"{calls[-1]['received_communications'] if calls else 0}"
                )
                print(
                    "  Repair history available: "
                    f"{calls[-1]['repair_communication_available'] if calls else False}"
                )
                print(
                    "  Assessment: "
                    + json.dumps(result.assessment, ensure_ascii=False)
                )

            return result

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

    simulation = None
    selected_seed = None
    initial_states = None
    experiment = None
    events = []
    initiation = None

    try:
        with tempfile.TemporaryDirectory(prefix="llm_smoke_test_") as temp_dir:
            for seed in range(1000, 1000 + MAX_SEEDS):
                experiment = create_experiment(seed)

                initial_states = {
                    agent.agent_id: snapshot(agent)
                    for agent in experiment.agents
                }

                memory_path = Path(temp_dir) / f"memory_{seed}.db"

                simulation = simulation_module.EventDrivenSimulation(
                    experiment=experiment,
                    start_time=datetime(2026, 1, 1),
                    random_seed=seed,
                    memory_path=str(memory_path),
                )

                events = simulation.run_interaction_cycle(
                    experiment.relationships[0]
                )

                initiation_event = next(
                    (
                        event for event in events
                        if event.event_type == "communication_initiation"
                    ),
                    None,
                )

                initiation = next(
                    (
                        event for event in events
                        if event.event_type == "communication_initiation"
                    ),
                    None,
                )

                if initiation is not None:
                    selected_seed = seed
                    break

                print(f"Seed {seed}: no initiation; trying another seed.")
                simulation = None

            if initiation is None:
                print(
                    f"\nNo initiation occurred in {MAX_SEEDS} attempts."
                )
                print("No genuine LLM interaction was completed.")
                raise SystemExit(1)

            print(f"\nInteraction initiated using seed {selected_seed}.")
            print(f"Events recorded: {len(events)}")

            if initiation.communication is None:
                print(
                    "\nWARNING: Initiation occurred, but no communication "
                    "object was produced. Check the LLM call results above."
                )
            else:
                communication = initiation.communication

                print("\nINITIAL COMMUNICATION")
                print(f"  Speaker: {communication.speaker_id}")
                print(f"  Listener: {communication.listener_id}")
                print(f"  Intended: {communication.intended_message}")
                print(f"  Perceived: {communication.perceived_message}")
                print(
                    f"  Interpretation: "
                    f"{communication.listener_interpretation}"
                )
                print(f"  Outcome: {communication.initial_outcome}")
                print(
                    "  Note: comprehension is an LLM assessment, "
                    "not independently verified."
                )

            print("\nEVENT SUMMARY")
            for event in events:
                print(f"  {event.event_type}: action={event.action}")

            print("\nAGENT STATE CHANGES")
            for agent in experiment.agents:
                print(f"\n{agent.agent_id}")
                final_state = snapshot(agent)

                for field in STATE_FIELDS:
                    before = initial_states[agent.agent_id][field]
                    after = final_state[field]

                    if before is not None and after is not None:
                        print(
                            f"  {field}: {before:.3f} -> {after:.3f} "
                            f"(change {after - before:+.3f})"
                        )

    finally:
        simulation_module.generate_message = original_functions[
            "message_generation"
        ]
        simulation_module.interpret_recipient_message = original_functions[
            "recipient_interpretation"
        ]
        simulation_module.assess_communication_experience = original_functions[
            "experience_assessment"
        ]

    print("\n" + "=" * 72)
    print("LLM CALL SUMMARY")
    print("=" * 72)

    for operation in (
        "message_generation",
        "recipient_interpretation",
        "experience_assessment",
    ):
        matching = [
            call for call in calls
            if call["operation"] == operation
        ]
        successful = sum(
            call["status"] in ("generated", "interpreted", "assessed")
            for call in matching
        )
        print(f"{operation}: {successful}/{len(matching)} successful")

    print(f"\nTotal real LLM calls: {len(calls)}")
    print(f"Selected seed: {selected_seed}")

    expected_statuses = {
        "message_generation": "generated",
        "recipient_interpretation": "interpreted",
        "experience_assessment": "assessed",
    }

    missing_operations = [
        operation
        for operation in expected_statuses
        if not any(
            call["operation"] == operation
            for call in calls
        )
    ]

    failed_calls = [
        call for call in calls
        if call["status"] != expected_statuses[call["operation"]]
    ]

    communication_available = (
        initiation is not None
        and initiation.communication is not None
    )

    if (
        not communication_available
        or missing_operations
        or failed_calls
    ):
        print("\\nSMOKE TEST FAILED")

        if not communication_available:
            print("No initial communication object was produced.")

        if missing_operations:
            print(f"Operations not exercised: {missing_operations}")

        if failed_calls:
            print(f"Failed LLM calls: {failed_calls}")

        raise SystemExit(1)

    print("\\nSMOKE TEST PASSED")


if __name__ == "__main__":
    main()
