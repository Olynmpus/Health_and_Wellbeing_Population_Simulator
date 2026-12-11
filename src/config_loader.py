import json
import math
from pathlib import Path

def validate_currency_conversion(config):
    """Validate the experiment's currency conversion settings."""

    conversion = config.get("currency_conversion")

    if not isinstance(conversion, dict):
        raise ValueError(
            "Missing or invalid currency_conversion section."
        )

    for field in ("source_currency", "target_currency"):
        code = conversion.get(field)

        if (
            not isinstance(code, str)
            or len(code) != 3
            or not code.isascii()
            or not code.isalpha()
            or not code.isupper()
        ):
            raise ValueError(
                f"{field} must be a three-letter uppercase currency code."
            )

    if conversion["target_currency"] != "AUD":
        raise ValueError(
            "Target currency must be AUD."
        )

    rate = conversion.get("aud_per_unit")

    if (
        isinstance(rate, bool)
        or not isinstance(rate, (int, float))
        or not math.isfinite(rate)
        or rate <= 0
    ):
        raise ValueError(
            "aud_per_unit must be a finite positive number."
        )

    evidence = conversion.get("evidence_status")

    if not isinstance(evidence, str) or not evidence.strip():
        raise ValueError(
            "Currency conversion evidence_status must be a non-empty string."
        )

    return True

def validate_service_allocation(config):
    """Validate configurable service allocation settings."""

    settings = config.get("service_allocation")

    if settings is None:
        return True

    if not isinstance(settings, dict):
        raise ValueError(
            "service_allocation must be an object."
        )

    valid_policies = {
        "first_come_first_served",
        "need_based",
        "random",
    }

    policy = settings.get(
        "policy",
        "first_come_first_served",
    )

    if policy not in valid_policies:
        raise ValueError(
            f"Invalid service allocation policy: {policy}"
        )

    if policy == "need_based":
        priority = settings.get("need_priority")

        expected = {
            "functional_difficulty_confirmed",
            "difficulty_reported",
            "unknown",
            "no_identified_difficulty",
        }

        if (
            not isinstance(priority, list)
            or len(priority) != 4
            or set(priority) != expected
        ):
            raise ValueError(
                "need_priority must contain each recognised "
                "functional status exactly once."
            )

    evidence = settings.get(
        "evidence_status",
        "simulation_assumption",
    )

    if not isinstance(evidence, str) or not evidence.strip():
        raise ValueError(
            "Service allocation evidence_status must be "
            "a non-empty string."
        )

    return True

def load_experiment_config(config_path):
    """
    Load an experiment configuration from a JSON file.
    """

    path = Path(config_path)

    if not path.exists():
        raise FileNotFoundError(f"Configuration file not found: {path}")

    with path.open("r", encoding="utf-8-sig") as file:
        config = json.load(file)

    validate_config(config)

    return config

def _require_positive_integer(value, field_name):
    """Require a strictly positive integer, excluding Boolean values."""

    if (
        isinstance(value, bool)
        or not isinstance(value, int)
        or value <= 0
    ):
        raise ValueError(
            f"{field_name} must be a positive integer."
        )

def validate_config(config):
    """
    Validate the structure and core values of an experiment configuration.
    """

    if not isinstance(config, dict):
        raise ValueError("Experiment configuration must be a dictionary.")

    if (
        not isinstance(config.get("experiment_id"), str)
        or not config["experiment_id"].strip()
    ):
        raise ValueError(
            "experiment_id must be a non-empty string."
        )

    required_sections = (
        "population",
        "awareness",
        "access",
        "simulation",
    )

    for section in required_sections:
        if section not in config:
            raise ValueError(
                f"Missing configuration section: {section}"
            )

        if not isinstance(config[section], dict):
            raise ValueError(
                f"Configuration section '{section}' must be an object."
            )

    validate_currency_conversion(config)
    validate_service_allocation(config)

    # Population
    population = config["population"]

    if "size" not in population:
        raise ValueError("Missing population size.")

    _require_positive_integer(
        population["size"],
        "Population size",
    )

    geography = population.get("geography")

    if not isinstance(geography, dict) or not geography:
        raise ValueError(
            "Population geography must be a non-empty object."
        )

    geography_values = []

    for name, value in geography.items():
        if (
            not isinstance(name, str)
            or not name.strip()
            or isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or not 0 <= value <= 100
        ):
            raise ValueError(
                f"Invalid geographic percentage for '{name}': {value}"
            )

        geography_values.append(value)

    if not math.isclose(
        sum(geography_values),
        100.0,
        rel_tol=0,
        abs_tol=1e-9,
    ):
        raise ValueError(
            "Geographic percentages must add up to 100."
        )

    # Awareness
    awareness = config["awareness"]

    if "initial_awareness_rate" not in awareness:
        raise ValueError(
            "Missing initial_awareness_rate."
        )

    awareness_rate = awareness["initial_awareness_rate"]

    if (
        isinstance(awareness_rate, bool)
        or not isinstance(awareness_rate, (int, float))
        or not math.isfinite(awareness_rate)
        or not 0 <= awareness_rate <= 1
    ):
        raise ValueError(
            "Awareness rate must be a finite number between 0 and 1."
        )

    # Simulation
    simulation = config["simulation"]

    if "duration_months" not in simulation:
        raise ValueError("Missing simulation duration_months.")

    _require_positive_integer(
        simulation["duration_months"],
        "Simulation duration",
    )

    if "number_of_repetitions" not in simulation:
        raise ValueError(
            "Missing simulation number_of_repetitions."
        )

    _require_positive_integer(
        simulation["number_of_repetitions"],
        "Simulation number_of_repetitions",
    )

    seed = simulation.get("random_seed")

    if seed is not None and (
        isinstance(seed, bool)
        or not isinstance(seed, int)
    ):
        raise ValueError(
            "random_seed must be an integer or None."
        )

    return True


if __name__ == "__main__":

    config_file = Path(__file__).parent.parent / "config" / "HH-EXP-001.json"

    experiment = load_experiment_config(config_file)

    print("Experiment configuration loaded successfully.")
    print("---------------------------------------------")
    print("Experiment:", experiment["experiment_id"])
    print("Population:", experiment["population"]["size"])
    print("Awareness:", experiment["awareness"]["initial_awareness_rate"])
    print("Duration:", experiment["simulation"]["duration_months"], "months")
    print("Repetitions:", experiment["simulation"]["number_of_repetitions"])
