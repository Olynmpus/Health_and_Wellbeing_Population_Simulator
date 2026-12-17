"""Paired deterministic-versus-LLM communication population experiment."""

import argparse
import copy
import csv
import hashlib
import json
import os
import pickle
import time
import sys
import random

from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone, timedelta
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config_loader import load_experiment_config
from src.country_config import load_country_profile
from src.population.generator import generate_population
from src.simulation.population_experiment import create_household_relationships
from src.simulation import event_driven_simulation as sim_module


START_TIME = datetime(2026, 1, 1)
MODEL = os.environ.get("LLM_MODEL", "qwen3:1.7b")
TIMEOUT = int(os.environ.get("LLM_TIMEOUT", "120"))


def json_value(value):
    if is_dataclass(value):
        return json_value(asdict(value))
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(k): json_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_value(v) for v in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def write_json(path, data):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(json_value(data), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    temporary.replace(path)


def add_months(value, count):
    month_index = value.month - 1 + count
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    return value.replace(year=year, month=month)


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def fingerprint(agents, relationships):
    payload = json.dumps(
        {
            "agents": json_value(agents),
            "relationships": json_value(relationships),
        },
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def create_initial_population(population_size, seed):
    config = load_experiment_config(ROOT / "config/HH-EXP-001.json")
    config["population"]["size"] = population_size
    config["simulation"]["random_seed"] = seed

    distribution = json.loads(
        (ROOT / "config/population_australia_2025.json").read_text(
            encoding="utf-8-sig"
        )
    )
    country = load_country_profile(
        ROOT / "config/countries/australia_reference.json"
    )

    agents = generate_population(
        experiment_config=config,
        distribution_config=distribution,
        country_profile=country,
    )
    relationships = create_household_relationships(
        agents,
        random_seed=seed,
    )
    return agents, relationships, config, distribution, country


def apply_experimental_cohort(agents, seed=20261215):
    """Apply a purposive, non-representative HH-COMM-001 cohort."""

    if len(agents) != 30:
        raise ValueError(
            f"Experimental cohort requires exactly 30 agents; got {len(agents)}."
        )

    rng = random.Random(seed)

    profiles = []

    def add_group(name, records):
        for record in records:
            profiles.append((name, record))

    def hearing(status, measured, moderate_or_worse,
                reported, reported_status, functional):
        return {
            "hearing_profile": status,
            "measured_hearing_status": status,
            "measured_any_hearing_impairment": measured,
            "measured_moderate_or_worse_hearing_impairment": moderate_or_worse,
            "self_reported_hearing_loss": reported,
            "self_reported_hearing_status": reported_status,
            "auditory_functional_status": functional,
        }

    # 1. No identified hearing difficulty: 6
    add_group("no_identified_difficulty", [
        hearing("normal", False, False, False,
                "no_difficulty", "no_identified_difficulty")
        for _ in range(6)
    ])

    # 2. Mild measured hearing difficulty: 5
    add_group("mild", [
        hearing("mild", True, False, True,
                "some_difficulty", "difficulty_reported")
        for _ in range(5)
    ])

    # 3. Moderate measured hearing difficulty: 5
    add_group("moderate", [
        hearing("moderate", True, True, True,
                "some_difficulty", "functional_difficulty_confirmed")
        for _ in range(5)
    ])

    # 4. Severe/profound measured hearing difficulty: 4
    add_group("severe_profound", [
        hearing(
            status, True, True, True,
            reported_status, "functional_difficulty_confirmed"
        )
        for status, reported_status in [
            ("severe", "a_lot_of_difficulty"),
            ("severe", "unable_to_hear"),
            ("profound", "a_lot_of_difficulty"),
            ("profound", "unable_to_hear"),
        ]
    ])

    # 5. Self-reported difficulty without measured impairment: 4
    add_group("self_reported_only", [
        hearing("normal", False, False, True,
                status, "difficulty_reported")
        for status in [
            "some_difficulty",
            "some_difficulty",
            "a_lot_of_difficulty",
            "unable_to_hear",
        ]
    ])

    # 6. Hearing status not assessed or unknown: 3
    add_group("unknown_unassessed", [
        hearing(
            status, None, None, None,
            reported_status, "unknown"
        )
        for status, reported_status in [
            ("not_assessed", "not_asked"),
            ("not_assessed", "unsure"),
            ("unknown", "unknown"),
        ]
    ])

    # 7. Discordant measured and self-reported profiles: 3
    add_group("discordant", [
        hearing("moderate", True, True, False,
                "no_difficulty", "functional_difficulty_confirmed"),
        hearing("severe", True, True, False,
                "no_difficulty", "difficulty_reported"),
        hearing("normal", False, False, True,
                "unable_to_hear", "functional_difficulty_confirmed"),
    ])

    if len(profiles) != 30:
        raise RuntimeError("Experimental cohort does not contain 30 profiles.")

    rng.shuffle(profiles)

    personality_fields = [
        "extraversion",
        "agreeableness",
        "conscientiousness",
        "emotional_stability",
        "openness_to_experience",
        "personal_agency",
    ]

    state_fields = [
        "communication_confidence",
        "trust_in_services",
        "perceived_support",
        "help_seeking_intention",
        "social_participation",
        "perceived_loneliness",
        "frustration",
    ]

    # Each personality trait has a balanced low-to-high distribution.
    personality_values = {}
    for field in personality_fields:
        values = [level for level in (0.1, 0.3, 0.5, 0.7, 0.9)
                  for _ in range(6)]
        rng.shuffle(values)
        personality_values[field] = values

    # Initial behavioural states vary independently of hearing status.
    state_values = {}
    for field in state_fields:
        levels = (
            (0.0, 0.05, 0.15, 0.3, 0.5)
            if field == "frustration"
            else (0.1, 0.3, 0.5, 0.7, 0.9)
        )
        values = [level for level in levels for _ in range(6)]
        rng.shuffle(values)
        state_values[field] = values

    cohort_records = []

    for index, (agent, (group, profile_values)) in enumerate(
        zip(agents, profiles)
    ):
        for field, value in profile_values.items():
            setattr(agent.profile, field, value)

        for field in personality_fields:
            setattr(
                agent.profile,
                field,
                personality_values[field][index],
            )

        for field in state_fields:
            setattr(
                agent.state,
                field,
                state_values[field][index],
            )

        agent.validate()

        cohort_records.append({
            "agent_id": agent.agent_id,
            "experimental_group": group,
            "hearing_profile": agent.profile.hearing_profile,
            "measured_hearing_status": agent.profile.measured_hearing_status,
            "self_reported_hearing_status": (
                agent.profile.self_reported_hearing_status
            ),
            "auditory_functional_status": (
                agent.profile.auditory_functional_status
            ),
            "personality": {
                field: getattr(agent.profile, field)
                for field in personality_fields
            },
            "initial_state": {
                field: getattr(agent.state, field)
                for field in state_fields
            },
        })

    return cohort_records


def deduplicated_opportunity_summary(relationships):
    """Mirror the simulation's first-active-record-per-unordered-pair rule."""
    seen = set()
    selected = []

    for relationship in relationships:
        if relationship.status != "active":
            continue
        pair = tuple(sorted((relationship.agent_id, relationship.contact_id)))
        if pair in seen:
            continue
        seen.add(pair)
        selected.append(relationship)

    frequencies = [
        float(item.interactions_per_month)
        for item in selected
    ]
    return {
        "directed_relationship_records": len(relationships),
        "scheduled_unordered_pairs": len(selected),
        "sum_retained_interactions_per_month": sum(frequencies),
        "minimum_pair_frequency": min(frequencies) if frequencies else 0,
        "maximum_pair_frequency": max(frequencies) if frequencies else 0,
    }


def append_jsonl(path, records):
    with path.open("a", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(json_value(record), ensure_ascii=False) + "\n")


def append_state_snapshot(path, agents, day, timestamp):
    rows = []
    for agent in agents:
        state = json_value(agent.state)
        rows.append({
            "day": day,
            "timestamp": timestamp.isoformat(),
            "agent_id": agent.agent_id,
            "state_json": json.dumps(state, ensure_ascii=False),
        })

    write_header = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["day", "timestamp", "agent_id", "state_json"],
        )
        if write_header:
            writer.writeheader()
        writer.writerows(rows)


def make_deterministic_functions():
    from src.behaviour.llm_interpreter import (
        MessageGenerationResult,
        RecipientInterpretationResult,
        CommunicationExperienceAssessmentResult,
    )

    def generate(agent_id, interaction_context, **kwargs):
        return MessageGenerationResult(
            text="Hello. I would like to discuss something with you.",
            model="controlled_experiment",
            status="generated",
        )

    def interpret(recipient_id, message, interaction_context, **kwargs):
        return RecipientInterpretationResult(
            perceived_message=message,
            interpretation="The recipient did not fully understand the message.",
            comprehension_assessment="misunderstood",
            model="controlled_experiment",
            status="interpreted",
        )

    def assess(participant_id, interaction_context, interaction, **kwargs):
        return CommunicationExperienceAssessmentResult(
            assessment=None,
            model="controlled_experiment",
            status="failed",
            error="disabled_for_controlled_experiment",
        )

    return generate, interpret, assess


def run_arm(
    arm_name,
    agents,
    relationships,
    seed,
    days,
    output_dir,
    experiment_config,
    llm_enabled,
):
    arm_dir = output_dir / arm_name
    arm_dir.mkdir(parents=True, exist_ok=False)

    memory_path = arm_dir / "memory.db"
    calls_path = arm_dir / "llm_calls.jsonl"
    events_path = arm_dir / "events.jsonl"
    states_path = arm_dir / "agent_states_daily.csv"
    progress_path = arm_dir / "progress.json"
    metadata_path = arm_dir / "metadata.json"

    calls = []
    call_counter = 0

    SUCCESS_STATUSES = {"generated", "interpreted", "assessed"}

    def is_successful_call(item):
        return item["status"] in SUCCESS_STATUSES

    def is_disabled_call(item):
        return item["status"] == "disabled"

    def record_call(item):
        calls.append(item)

        # Persist each call immediately.
        with calls_path.open("a", encoding="utf-8") as audit_file:
            audit_file.write(json.dumps(item, ensure_ascii=False) + "\n")
            audit_file.flush()

        successful = sum(is_successful_call(c) for c in calls)
        failed = sum(
            not is_successful_call(c) and not is_disabled_call(c)
            for c in calls
        )

        stage_counts = {}
        for stage in (
            "message_generation",
            "recipient_interpretation",
            "experience_assessment",
        ):
            stage_calls = [c for c in calls if c["stage"] == stage]
            stage_counts[stage] = {
                "total": len(stage_calls),
                "successful": sum(is_successful_call(c) for c in stage_calls),
                "failed": sum(
                    not is_successful_call(c) and not is_disabled_call(c)
                    for c in stage_calls
                ),
                "disabled": sum(is_disabled_call(c) for c in stage_calls),
            }

        write_json(progress_path, {
            "status": "running",
            "days_completed": len(daily_results),
            "daily_results": daily_results,
            "total_calls": len(calls),
            "successful_calls": successful,
            "failed_calls": sum(
                not is_successful_call(item) and not is_disabled_call(item)
                for item in calls
            ),
            "stage_counts": stage_counts,
            "last_call": item,
            "runtime_seconds": round(
                time.perf_counter() - overall_started, 2
            ),
            "updated_at": utc_now(),
        })

        # Print every five calls, and immediately on a failure.
        if len(calls) % 5 == 0 or failed > 0 and not is_successful_call(item):
            print(
                f"{arm_name} | Calls: {len(calls)} | "
                f"Successful: {successful} | Failed: {failed} | "
                f"Latest: {item['stage']} / {item['status']} | "
                f"{item['duration_seconds']:.1f}s",
                flush=True,
            )

    originals = {
        "generate": sim_module.generate_message,
        "interpret": sim_module.interpret_recipient_message,
        "assess": sim_module.assess_communication_experience,
        "decision": sim_module.decide_agent_action,
    }

    deterministic_functions = make_deterministic_functions()

    if llm_enabled:
        functions = {
            "generate": originals["generate"],
            "interpret": originals["interpret"],
            "assess": deterministic_functions[2],
        }
    else:
        functions = dict(zip(
            ("generate", "interpret", "assess"),
            deterministic_functions,
        ))


    def instrument(stage, function):
        def wrapped(*args, **kwargs):
            nonlocal call_counter
            call_counter += 1
            started = time.perf_counter()
            kwargs["model"] = MODEL if llm_enabled else "controlled_experiment"
            kwargs["timeout"] = TIMEOUT

            try:
                result = function(*args, **kwargs)
                status = getattr(result, "status", "unknown")
                error = getattr(result, "error", None)
                record = {
                    "call_id": call_counter,
                    "stage": stage,
                    "status": status,
                    "error": error,
                    "model": getattr(result, "model", kwargs["model"]),
                    "duration_seconds": round(
                        time.perf_counter() - started, 4
                    ),
                }

                if (
                    stage == "experience_assessment"
                    and error == "disabled_for_controlled_experiment"
                ):
                    record["status"] = "disabled"

                record_call(record)
                return result
            except Exception as exc:
                record_call({
                    "call_id": call_counter,
                    "stage": stage,
                    "status": "exception",
                    "error": f"{type(exc).__name__}: {exc}",
                    "model": kwargs["model"],
                    "duration_seconds": round(
                        time.perf_counter() - started, 4
                    ),
                })
                raise
                raise
        return wrapped

    def forbidden_decision(*args, **kwargs):
        raise RuntimeError(
            "LLM action decision was invoked despite being disabled."
        )

    simulation = None
    daily_results = []
    status = "running"
    error = None
    started_at = utc_now()
    overall_started = time.perf_counter()
    previous_event_count = 0

    metadata = {
        "arm": arm_name,
        "condition": (
            "LLM message generation and recipient interpretation; "
            "experience assessment disabled"
            if llm_enabled else
            "deterministic message generation and recipient interpretation; "
            "experience assessment disabled"
        ),
        "population_size": len(agents),
        "random_seed": seed,
        "days_requested": days,
        "start_time": START_TIME.isoformat(),
        "llm_enabled": llm_enabled,
        "llm_model": MODEL if llm_enabled else None,
        "llm_timeout_seconds": TIMEOUT if llm_enabled else None,
        "llm_action_decisions": False,
        "evidence_status": {
            "population": "simulation_assumption",
            "relationship_network": "simulation_assumption",
            "llm_assessments": "disabled_by_design",
        },
        "started_at": started_at,
    }
    write_json(metadata_path, metadata)

    try:
        sim_module.generate_message = instrument(
            "message_generation", functions["generate"]
        )
        sim_module.interpret_recipient_message = instrument(
            "recipient_interpretation", functions["interpret"]
        )
        sim_module.assess_communication_experience = instrument(
            "experience_assessment", functions["assess"]
        )
        sim_module.decide_agent_action = forbidden_decision

        experiment = SimpleNamespace(
            experiment_id="HH-PAIRED-COMM-001",
            experiment_name="Paired Communication Comparison",
            agents=agents,
            relationships=relationships,
            random_seed=seed,
        )

        simulation = sim_module.EventDrivenSimulation(
            experiment=experiment,
            start_time=START_TIME,
            random_seed=seed,
            memory_path=str(memory_path),
            enable_llm_decisions=False,
            llm_model=MODEL,
            llm_timeout=TIMEOUT,
        )

        for day in range(1, days + 1):
            day_started = time.perf_counter()
            simulation.run_until(
                START_TIME + timedelta(days=day)
            )

            new_events = simulation.events[previous_event_count:]
            append_jsonl(events_path, new_events)
            previous_event_count = len(simulation.events)

            timestamp = START_TIME + timedelta(days=day)
            append_state_snapshot(
                states_path, agents, day, timestamp
            )

            day_result = {
                "day": day,
                "simulation_time": timestamp.isoformat(),
                "cumulative_events": len(simulation.events),
                "cumulative_llm_calls": sum(
                    c["stage"] in {
                        "message_generation",
                        "recipient_interpretation",
                    }
                    for c in calls
                ),
                "successful_calls": sum(
                    is_successful_call(item) for item in calls
                ),
                "failed_calls": sum(
                    not is_successful_call(item)
                    and not is_disabled_call(item)
                    for item in calls
                ),
                "day_runtime_seconds": round(
                    time.perf_counter() - day_started, 2
                ),
                "completed_at": utc_now(),
            }

            daily_results.append(day_result)

            write_json(progress_path, {
                "status": "running",
                "days_completed": day,
                "days_requested": days,
                "simulation_time": timestamp.isoformat(),
                "daily_results": daily_results,
                "updated_at": utc_now(),
            })

            print(
                f"{arm_name} | Day {day}/{days} | "
                f"Events: {len(simulation.events):,} | "
                f"LLM requests: {sum(c['stage'] in {'message_generation', 'recipient_interpretation'} for c in calls):,} | "
                f"Failures: {sum(not is_successful_call(c) and not is_disabled_call(c) for c in calls)}",
                flush=True,
            )

        status = "completed"

    except KeyboardInterrupt:
        status = "interrupted"
        error = "User-requested interruption"
        raise

    except Exception as exc:
        status = "failed"
        error = f"{type(exc).__name__}: {exc}"
        raise

    finally:
        # MemoryStore opens and closes SQLite connections per operation.
        # There is no persistent connection to close.
        # Preserve events generated during an incomplete simulation day.
        if (
            simulation is not None
            and len(simulation.events) > previous_event_count
        ):
            remaining_events = simulation.events[previous_event_count:]
            append_jsonl(events_path, remaining_events)
            previous_event_count = len(simulation.events)
            
        sim_module.generate_message = originals["generate"]
        sim_module.interpret_recipient_message = originals["interpret"]
        sim_module.assess_communication_experience = originals["assess"]
        sim_module.decide_agent_action = originals["decision"]

        call_summary = {}
        for stage in (
            "message_generation",
            "recipient_interpretation",
            "experience_assessment",
        ):
            stage_calls = [c for c in calls if c["stage"] == stage]
            call_summary[stage] = {
                "total": len(stage_calls),
                "successful": sum(
                    is_successful_call(c) for c in stage_calls
                ),
                "failed": sum(
                    not is_successful_call(c) and not is_disabled_call(c)
                    for c in stage_calls
                ),
                "disabled": sum(
                    is_disabled_call(c) for c in stage_calls
                ),
            }

        summary = {
            "arm": arm_name,
            "status": status,
            "error": error,
            "population": len(agents),
            "days_requested": days,
            "days_completed": len(daily_results),
            "events": len(simulation.events) if simulation else 0,
            "llm_calls": sum(
                c["stage"] in {
                    "message_generation",
                    "recipient_interpretation",
                }
                for c in calls
            ),
            "instrumented_callbacks": len(calls),
            "call_summary": call_summary,
            "llm_action_decisions": 0,
            "daily_results": daily_results,
            "runtime_seconds": round(
                time.perf_counter() - overall_started, 2
            ),
            "memory_database": str(memory_path),
            "finished_at": utc_now(),
        }
        write_json(arm_dir / "summary.json", summary)
        write_json(progress_path, {
            "status": status,
            "days_completed": len(daily_results),
            "days_requested": days,
            "daily_results": daily_results,
            "updated_at": utc_now(),
        })
        print(
            f"{arm_name} finished: {status}; "
            f"{summary['events']:,} events; "
            f"{len(calls):,} communication calls.",
            flush=True,
        )

    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--population-size", type=int, default=1000)
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--output-dir",
        default="outputs/paired_communication_comparison",
    )
    parser.add_argument(
        "--population-seed",
        type=int,
        default=None,
        help="Fixed seed for reproducing the initial population and relationships.",
    )

    parser.add_argument(
        "--preflight-only",
        action="store_true",
        help="Generate the population and report workload without running.",
    )
    args = parser.parse_args()

    if args.population_size < 2 or args.days < 1:
        parser.error("Population must be at least 2 and days at least 1.")

    output_dir = Path(args.output_dir)
    if not output_dir.is_absolute():
        output_dir = ROOT / output_dir
    output_dir.mkdir(parents=True, exist_ok=False)

    print("Generating shared initial population...", flush=True)
    started = time.perf_counter()
    population_seed = (
        args.population_seed
        if args.population_seed is not None
        else args.seed
    )

    agents, relationships, config, distribution, country = (
        create_initial_population(args.population_size, population_seed)
    )

    cohort_records = apply_experimental_cohort(agents)

    write_json(
        output_dir / "experimental_cohort.json",
        {
            "design": "purposive_exploratory_cohort",
            "population_representative": False,
            "population_seed": population_seed,
            "agents": cohort_records,
        },
    )
    
    generation_seconds = time.perf_counter() - started

    initial_hash = fingerprint(agents, relationships)
    workload = deduplicated_opportunity_summary(relationships)

    metadata = {
        "experiment_id": "HH-PAIRED-COMM-001",
        "experiment_name": (
            "Paired Deterministic-versus-LLM Communication Comparison"
        ),
        "population_size": len(agents),
        "days": args.days,
        "end_time": (START_TIME + timedelta(days=args.days)).isoformat(),
        "seed": args.seed,
        "start_time": START_TIME.isoformat(),
        "initial_population_relationship_sha256": initial_hash,
        "workload_estimate": workload,
        "population_generation_seconds": round(generation_seconds, 2),
        "model": MODEL,
        "timeout_seconds": TIMEOUT,
        "arms": ["deterministic_control", "llm_communication"],
        "action_decisions": "Python decision model in both arms",
        "pairing_note": (
            "Both arms share identical initial agents and relationships. "
            "Random streams may diverge after interactions because "
            "communication pathways consume random values differently."
        ),
        "evidence_limitations": [
            "Synthetic population, not a representation or forecast.",
            "One paired run, not a replicated statistical experiment.",
            "LLM assessments are unverified model outputs.",
            "Deterministic control imposes a fixed message and "
            "misunderstanding; it is not a neutral behavioural baseline.",
        ],
        "population_seed": population_seed,
        "population_design": "purposive_exploratory_cohort",
        "population_representative": False,
        "experimental_cohort_file": "experimental_cohort.json",
    }
    write_json(output_dir / "experiment_metadata.json", metadata)

    print("\n========== PAIRED EXPERIMENT PREFLIGHT ==========", flush=True)
    print(f"Agents: {len(agents):,}")
    print(f"Directed relationship records: {len(relationships):,}")
    print(f"Scheduled unordered pairs: {workload['scheduled_unordered_pairs']:,}")
    print(
        "Sum of retained pair frequencies per month: "
        f"{workload['sum_retained_interactions_per_month']:,.1f}"
    )
    print(
        "Approximate scheduled opportunities over requested duration: "
        f"{workload['sum_retained_interactions_per_month'] * args.days / 30:,.1f}"
    )
    print(f"Initial condition hash: {initial_hash}")
    print(f"Population generation: {generation_seconds:.2f}s")
    print(f"Output: {output_dir}")

    if args.preflight_only:
        print("\nPreflight only. No simulation was run.")
        return

    deterministic_agents = copy.deepcopy(agents)
    deterministic_relationships = copy.deepcopy(relationships)
    llm_agents = copy.deepcopy(agents)
    llm_relationships = copy.deepcopy(relationships)

    deterministic_hash = fingerprint(
        deterministic_agents, deterministic_relationships
    )
    llm_hash = fingerprint(llm_agents, llm_relationships)

    if deterministic_hash != initial_hash or llm_hash != initial_hash:
        raise RuntimeError("Initial conditions differ between experiment arms.")

    print("\nInitial-condition hashes match across both arms.", flush=True)

    deterministic_summary = run_arm(
        "deterministic_control",
        deterministic_agents,
        deterministic_relationships,
        args.seed,
        args.days,
        output_dir,
        config,
        llm_enabled=False,
    )

    llm_summary = run_arm(
        "llm_communication",
        llm_agents,
        llm_relationships,
        args.seed,
        args.days,
        output_dir,
        config,
        llm_enabled=True,
    )

    comparison = {
        "experiment_id": "HH-PAIRED-COMM-001",
        "status": (
            "completed"
            if deterministic_summary["status"] == "completed"
            and llm_summary["status"] == "completed"
            else "incomplete"
        ),
        "initial_condition_hash": initial_hash,
        "deterministic_control": deterministic_summary,
        "llm_communication": llm_summary,
        "interpretation_warning": (
            "Differences are descriptive for this paired illustrative run. "
            "They do not establish causal effects or population estimates."
        ),
    }
    write_json(output_dir / "comparison_summary.json", comparison)

    print("\n========== COMPARISON RUN FINISHED ==========", flush=True)
    print(f"Output directory: {output_dir}")
    print(f"Comparison summary: {output_dir / 'comparison_summary.json'}")


if __name__ == "__main__":
    main()
