import copy
import json
import unittest
from pathlib import Path

from src.config_loader import validate_config


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class TestServiceAllocationConfig(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        with open(
            PROJECT_ROOT / "config" / "HH-EXP-001.json",
            encoding="utf-8",
        ) as file:
            cls.base_config = json.load(file)

    def test_accepts_default_configuration_without_allocation_section(self):
        config = copy.deepcopy(self.base_config)
        config.pop("service_allocation")

        self.assertTrue(validate_config(config))

    def test_accepts_first_come_first_served_policy(self):
        config = copy.deepcopy(self.base_config)
        config["service_allocation"]["policy"] = (
            "first_come_first_served"
        )

        self.assertTrue(validate_config(config))

    def test_accepts_need_based_policy(self):
        config = copy.deepcopy(self.base_config)
        config["service_allocation"]["policy"] = "need_based"

        self.assertTrue(validate_config(config))

    def test_accepts_random_policy(self):
        config = copy.deepcopy(self.base_config)
        config["service_allocation"]["policy"] = "random"

        self.assertTrue(validate_config(config))

    def test_rejects_unknown_allocation_policy(self):
        config = copy.deepcopy(self.base_config)
        config["service_allocation"]["policy"] = "priority_by_age"

        with self.assertRaises(ValueError):
            validate_config(config)

    def test_rejects_incomplete_need_priority(self):
        config = copy.deepcopy(self.base_config)
        config["service_allocation"]["policy"] = "need_based"
        config["service_allocation"]["need_priority"] = [
            "functional_difficulty_confirmed",
            "difficulty_reported",
            "unknown",
        ]

        with self.assertRaises(ValueError):
            validate_config(config)

    def test_rejects_duplicate_need_priority(self):
        config = copy.deepcopy(self.base_config)
        config["service_allocation"]["policy"] = "need_based"
        config["service_allocation"]["need_priority"] = [
            "functional_difficulty_confirmed",
            "difficulty_reported",
            "unknown",
            "unknown",
        ]

        with self.assertRaises(ValueError):
            validate_config(config)

    def test_rejects_invalid_allocation_section(self):
        config = copy.deepcopy(self.base_config)
        config["service_allocation"] = "need_based"

        with self.assertRaises(ValueError):
            validate_config(config)

    def test_rejects_empty_allocation_evidence_status(self):
        config = copy.deepcopy(self.base_config)
        config["service_allocation"]["evidence_status"] = " "

        with self.assertRaises(ValueError):
            validate_config(config)


class TestCoreConfigurationValidation(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        with open(
            PROJECT_ROOT / "config" / "HH-EXP-001.json",
            encoding="utf-8",
        ) as file:
            cls.base_config = json.load(file)

    def test_rejects_non_dictionary_root(self):
        for config in (None, [], "invalid"):
            with self.subTest(config=config):
                with self.assertRaises(ValueError):
                    validate_config(config)

    def test_rejects_non_dictionary_required_sections(self):
        for section in (
            "population",
            "awareness",
            "access",
            "simulation",
            "currency_conversion",
        ):
            config = copy.deepcopy(self.base_config)
            config[section] = []

            with self.subTest(section=section):
                with self.assertRaises(ValueError):
                    validate_config(config)

    def test_population_size_must_be_positive_integer(self):
        for value in (0, -1, 1.5, True, "100"):
            config = copy.deepcopy(self.base_config)
            config["population"]["size"] = value

            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    validate_config(config)

    def test_accepts_population_size_of_one(self):
        config = copy.deepcopy(self.base_config)
        config["population"]["size"] = 1

        self.assertTrue(validate_config(config))

    def test_duration_must_be_positive_integer(self):
        for value in (0, -1, 1.5, True, "12"):
            config = copy.deepcopy(self.base_config)
            config["simulation"]["duration_months"] = value

            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    validate_config(config)

    def test_accepts_duration_of_one_month(self):
        config = copy.deepcopy(self.base_config)
        config["simulation"]["duration_months"] = 1

        self.assertTrue(validate_config(config))

    def test_repetitions_must_be_positive_integer(self):
        for value in (0, -1, 1.5, True, "100"):
            config = copy.deepcopy(self.base_config)
            config["simulation"]["number_of_repetitions"] = value

            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    validate_config(config)

    def test_random_seed_must_be_integer_or_none(self):
        for value in (1.5, True, "42"):
            config = copy.deepcopy(self.base_config)
            config["simulation"]["random_seed"] = value

            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    validate_config(config)

    def test_accepts_none_random_seed(self):
        config = copy.deepcopy(self.base_config)
        config["simulation"]["random_seed"] = None

        self.assertTrue(validate_config(config))

    def test_geography_percentages_must_be_valid(self):
        invalid_geographies = (
            {},
            {"regional": 101, "metropolitan": -1},
            {"regional": 110, "metropolitan": -10},
            {"regional": True, "metropolitan": 0},
            {"regional": float("nan"), "metropolitan": 0},
            {"regional": float("inf"), "metropolitan": 0},
            {"regional": "100", "metropolitan": 0},
            [],
        )

        for geography in invalid_geographies:
            config = copy.deepcopy(self.base_config)
            config["population"]["geography"] = geography

            with self.subTest(geography=geography):
                with self.assertRaises(ValueError):
                    validate_config(config)

    def test_geography_percentages_must_sum_to_100(self):
        config = copy.deepcopy(self.base_config)
        config["population"]["geography"] = {
            "metropolitan": 50,
            "regional": 30,
        }

        with self.assertRaises(ValueError):
            validate_config(config)

    def test_awareness_rate_must_be_finite_and_between_zero_and_one(self):
        for value in (-0.1, 1.1, float("nan"), float("inf"), True, "0.4"):
            config = copy.deepcopy(self.base_config)
            config["awareness"]["initial_awareness_rate"] = value

            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    validate_config(config)

    def test_accepts_awareness_boundaries(self):
        for value in (0, 1):
            config = copy.deepcopy(self.base_config)
            config["awareness"]["initial_awareness_rate"] = value

            with self.subTest(value=value):
                self.assertTrue(validate_config(config))


if __name__ == "__main__":
    unittest.main()
