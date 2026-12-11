import json
import runpy
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

# Ensure the project root is available for imports when run from scripts/.
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config_loader import load_experiment_config
from src.country_config import load_country_profile
from src.population.generator import generate_population
from src.simulation.population_experiment import create_household_relationships


# ------------------------------------------------------------
# Original experiment configuration
# ------------------------------------------------------------

ROOT = Path.cwd()
SEED = 42
POPULATION_SIZE = 1000
MONTHS = 12
START_TIME = datetime(2026, 1, 1)

CONFIG_PATH = ROOT / "config" / "HH-EXP-001.json"
DISTRIBUTION_PATH = ROOT / "config" / "population_australia_2025.json"
COUNTRY_PATH = ROOT / "config" / "countries" / "australia_reference.json"

RUN_ID = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
OUTPUT_DIR = ROOT / "outputs" / f"scale_validation_1000_seed42_{RUN_ID}"

OUTPUT_DIR.mkdir(parents=True, exist_ok=False)

PROGRESS_PATH = OUTPUT_DIR / "progress.json"
SUMMARY_PATH = OUTPUT_DIR / "summary.json"
METADATA_PATH = OUTPUT_DIR / "metadata.json"


def write_json(path, data):
    """Write JSON atomically so an interrupted write cannot corrupt a checkpoint."""
    temporary_path = path.with_suffix(path.suffix + ".tmp")
    temporary_path.write_text(
        json.dumps(data, indent=2, default=str),
        encoding="utf-8",
    )
    temporary_path.replace(path)


def add_months(value, count):
    month_index = value.month - 1 + count
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    return value.replace(year=year, month=month)


def utc_now():
    return datetime.now(timezone.utc).isoformat()


# ------------------------------------------------------------
# Recover the exact deterministic replacements
# ------------------------------------------------------------

controlled = runpy.run_path(
    "scripts/run_closed_loop_experiment.py"
)
simulation_module = controlled["simulation_module"]

originals = {
    "generate": simulation_module.generate_message,
    "interpret": simulation_module.interpret_recipient_message,
    "assess": simulation_module.assess_communication_experience,
}

simulation = None
monthly_results = []
status = "running"
error = None

overall_started = time.perf_counter()
run_started_at = utc_now()

metadata = {
    "run_id": RUN_ID,
    "experiment_id": "HH-SCALE-001",
    "experiment_name": "Deterministic 1,000-Agent Scale Validation",
    "population_size": POPULATION_SIZE,
    "random_seed": SEED,
    "duration_months": MONTHS,
    "start_time": START_TIME.isoformat(),
    "configuration": str(CONFIG_PATH),
    "distribution": str(DISTRIBUTION_PATH),
    "country_profile": str(COUNTRY_PATH),
    "llm_replacements": {
        "message_generation": "controlled deterministic message",
        "recipient_interpretation": "always misunderstood",
        "experience_assessment": "disabled",
    },
    "behavioural_engine": "original EventDrivenSimulation",
    "started_at": run_started_at,
    "output_directory": str(OUTPUT_DIR),
}

write_json(METADATA_PATH, metadata)

print("========== SCALE VALIDATION CONFIGURATION ==========", flush=True)
print(f"Run ID: {RUN_ID}", flush=True)
print(f"Population: {POPULATION_SIZE:,}", flush=True)
print(f"Seed: {SEED}", flush=True)
print(f"Duration: {MONTHS} months", flush=True)
print(f"Output: {OUTPUT_DIR}", flush=True)

try:
    # --------------------------------------------------------
    # Generate population
    # --------------------------------------------------------

    config = load_experiment_config(CONFIG_PATH)
    config["population"]["size"] = POPULATION_SIZE
    config["simulation"]["random_seed"] = SEED

    distribution = json.loads(
        DISTRIBUTION_PATH.read_text(encoding="utf-8-sig")
    )

    country = load_country_profile(COUNTRY_PATH)

    print("\n========== GENERATING POPULATION ==========", flush=True)

    started = time.perf_counter()

    agents = generate_population(
        experiment_config=config,
        distribution_config=distribution,
        country_profile=country,
    )

    population_seconds = time.perf_counter() - started

    print(
        f"Agents: {len(agents):,} | Time: {population_seconds:.2f}s",
        flush=True,
    )

    # --------------------------------------------------------
    # Generate relationships
    # --------------------------------------------------------

    print("\n========== GENERATING RELATIONSHIPS ==========", flush=True)

    started = time.perf_counter()

    relationships = create_household_relationships(
        agents,
        random_seed=SEED,
    )

    relationship_seconds = time.perf_counter() - started

    print(
        f"Relationships: {len(relationships):,} | "
        f"Time: {relationship_seconds:.2f}s",
        flush=True,
    )

    experiment = SimpleNamespace(
        experiment_id="HH-SCALE-001",
        experiment_name="Deterministic 1,000-Agent Scale Validation",
        agents=agents,
        relationships=relationships,
        random_seed=SEED,
    )

    # --------------------------------------------------------
    # Apply the exact original deterministic replacements
    # --------------------------------------------------------

    simulation_module.generate_message = controlled["fake_generate_message"]
    simulation_module.interpret_recipient_message = controlled["fake_interpret_message"]
    simulation_module.assess_communication_experience = controlled["fake_assess_experience"]

    # --------------------------------------------------------
    # Start event-driven simulation with persistent database
    # --------------------------------------------------------

    memory_path = OUTPUT_DIR / "scale_validation_memory.db"

    print("\n========== STARTING EVENT-DRIVEN SIMULATION ==========", flush=True)

    simulation_started = time.perf_counter()

    simulation = simulation_module.EventDrivenSimulation(
        experiment=experiment,
        start_time=START_TIME,
        random_seed=SEED,
        memory_path=str(memory_path),
    )

    # Initial checkpoint
    progress = {
        "run_id": RUN_ID,
        "status": "running",
        "months_completed": 0,
        "population": len(agents),
        "relationships": len(relationships),
        "events": 0,
        "monthly_results": monthly_results,
        "updated_at": utc_now(),
    }
    write_json(PROGRESS_PATH, progress)

    # --------------------------------------------------------
    # Run one month at a time
    # --------------------------------------------------------

    for month in range(1, MONTHS + 1):
        month_started = time.perf_counter()

        simulation.run_until(add_months(START_TIME, month))

        month_seconds = time.perf_counter() - month_started
        simulation_elapsed = time.perf_counter() - simulation_started

        event_count = len(simulation.events)

        month_result = {
            "month": month,
            "cumulative_events": event_count,
            "month_runtime_seconds": round(month_seconds, 2),
            "cumulative_simulation_runtime_seconds": round(
                simulation_elapsed, 2
            ),
            "completed_at": utc_now(),
        }

        monthly_results.append(month_result)

        progress = {
            "run_id": RUN_ID,
            "status": "running",
            "months_completed": month,
            "population": len(agents),
            "relationships": len(relationships),
            "events": event_count,
            "monthly_results": monthly_results,
            "updated_at": utc_now(),
        }

        # Persist the checkpoint before continuing.
        write_json(PROGRESS_PATH, progress)

        print(
            f"Month {month:02}/{MONTHS}: "
            f"{event_count:,} cumulative events | "
            f"{month_seconds:.2f}s | "
            f"Total simulation: {simulation_elapsed:.2f}s",
            flush=True,
        )

    # --------------------------------------------------------
    # Completed successfully
    # --------------------------------------------------------

    status = "completed"

except KeyboardInterrupt:
    status = "interrupted"
    error = "User-requested graceful interruption (KeyboardInterrupt)"
    raise

except Exception as exc:
    status = "failed"
    error = f"{type(exc).__name__}: {exc}"
    raise

finally:
    total_elapsed = time.perf_counter() - overall_started

    if simulation is not None and hasattr(simulation.memory, "close"):
        simulation.memory.close()

    simulation_module.generate_message = originals["generate"]
    simulation_module.interpret_recipient_message = originals["interpret"]
    simulation_module.assess_communication_experience = originals["assess"]

    event_count = len(simulation.events) if simulation is not None else 0

    summary = {
        "run_id": RUN_ID,
        "status": status,
        "error": error,
        "population": POPULATION_SIZE,
        "agents_generated": len(agents) if "agents" in locals() else 0,
        "relationships": len(relationships) if "relationships" in locals() else 0,
        "months_requested": MONTHS,
        "months_completed": len(monthly_results),
        "events": event_count,
        "population_generation_seconds": (
            round(population_seconds, 2)
            if "population_seconds" in locals() else None
        ),
        "relationship_generation_seconds": (
            round(relationship_seconds, 2)
            if "relationship_seconds" in locals() else None
        ),
        "total_runtime_seconds": round(total_elapsed, 2),
        "event_throughput_per_second": (
            round(event_count / total_elapsed, 2)
            if total_elapsed > 0 else None
        ),
        "monthly_results": monthly_results,
        "started_at": run_started_at,
        "finished_at": utc_now(),
        "memory_database": str(OUTPUT_DIR / "scale_validation_memory.db"),
    }

    write_json(SUMMARY_PATH, summary)

    progress = {
        "run_id": RUN_ID,
        "status": status,
        "months_completed": len(monthly_results),
        "population": summary["agents_generated"],
        "relationships": summary["relationships"],
        "events": event_count,
        "monthly_results": monthly_results,
        "updated_at": utc_now(),
    }

    write_json(PROGRESS_PATH, progress)

    print("\n========== SCALE VALIDATION RESULT ==========", flush=True)
    print(f"Status: {status}", flush=True)
    print(f"Population: {summary['agents_generated']:,}", flush=True)
    print(f"Relationships: {summary['relationships']:,}", flush=True)
    print(f"Months completed: {len(monthly_results)}/{MONTHS}", flush=True)
    print(f"Events: {event_count:,}", flush=True)
    print(f"Total runtime: {total_elapsed:.2f}s", flush=True)

    if error:
        print(f"Error: {error}", flush=True)

    print(f"Summary: {SUMMARY_PATH}", flush=True)
    print(f"Progress: {PROGRESS_PATH}", flush=True)
    print(f"Database: {OUTPUT_DIR / 'scale_validation_memory.db'}", flush=True)
