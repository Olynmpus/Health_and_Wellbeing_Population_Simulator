import unittest
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
from src.hearing_support.service_access import ServiceAccess
from src.hearing_support.support_use import SupportUse
from src.agents.agent import Agent
from src.simulation.population_experiment import (
    RELATIONSHIP_FREQUENCY_RANGES,
    create_household_relationships,
    generate_service_demands,
    run_population_experiment,
    run_population_experiment_repetitions,
    summarise_population_experiment_repetitions,
    compare_population_experiments,
    calibrate_hearing_aid_use,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class CalibrationTestRecord:
    def __init__(self, agent_id, age, any_impairment, moderate_or_worse):
        self.agent_id = agent_id
        self.agent = SimpleNamespace(
            profile=SimpleNamespace(
                age_years=age,
                measured_any_hearing_impairment=any_impairment,
                measured_moderate_or_worse_hearing_impairment=moderate_or_worse,
            )
        )
        self.support_use_records = []

    def add_support_use(self, support_use):
        self.support_use_records.append(support_use)


class TestHearingAidUseCalibration(unittest.TestCase):

    CALIBRATION = {
        "evidence_status": "evidence_supported",
        "conditional_probabilities": {
            "mild_bilateral_impairment": 0.269,
            "moderate_or_worse_bilateral_impairment": 0.691,
        },
    }

    def make_records(self, count, age, any_impairment, moderate_or_worse):
        return [
            CalibrationTestRecord(
                f"AGENT-{index}",
                age,
                any_impairment,
                moderate_or_worse,
            )
            for index in range(count)
        ]

    def test_sampled_hearing_aid_use_matches_aeehs_rates(self):
        mild = self.make_records(10000, 65, True, False)
        moderate = self.make_records(10000, 75, True, True)

        calibrate_hearing_aid_use(mild, self.CALIBRATION, random_seed=42)
        calibrate_hearing_aid_use(
            moderate, self.CALIBRATION, random_seed=42
        )

        mild_rate = sum(bool(r.support_use_records) for r in mild) / len(mild)
        moderate_rate = (
            sum(bool(r.support_use_records) for r in moderate)
            / len(moderate)
        )

        self.assertAlmostEqual(mild_rate, 0.269, delta=0.015)
        self.assertAlmostEqual(moderate_rate, 0.691, delta=0.015)

    def test_under_50_and_unknown_measurement_are_not_calibrated(self):
        records = (
            self.make_records(100, 45, True, False)
            + self.make_records(100, 65, None, None)
            + self.make_records(100, 65, False, False)
        )

        calibrate_hearing_aid_use(
            records, self.CALIBRATION, random_seed=42
        )

        self.assertTrue(
            all(not record.support_use_records for record in records)
        )

    def test_calibration_is_reproducible(self):
        first = self.make_records(1000, 70, True, False)
        second = self.make_records(1000, 70, True, False)

        calibrate_hearing_aid_use(first, self.CALIBRATION, random_seed=123)
        calibrate_hearing_aid_use(second, self.CALIBRATION, random_seed=123)

        self.assertEqual(
            [bool(r.support_use_records) for r in first],
            [bool(r.support_use_records) for r in second],
        )


class DemandTestRecord:
    def __init__(self, agent_id, geography="regional"):
        self.agent_id = agent_id
        self.agent = SimpleNamespace(
            profile=SimpleNamespace(
                age_group="working_age_adult",
                geography=geography,
            )
        )
        self.service_demands = []

    def add_service_demand(self, demand):
        self.service_demands.append(demand)


class TestServiceDemandGeneration(unittest.TestCase):

    def make_config(self, duration, probability=1.0):
        return {
            "simulation": {
                "duration_months": duration,
                "random_seed": 42,
            },
            "demand": {
                "annual_request_probability": probability,
                "service_type": "audiology_assessment",
                "target_age_group": "working_age_adult",
                "target_geography": "regional",
                "request_source": "individual_request",
                "evidence_status": "simulation_assumption",
            },
        }

    def test_regional_demand_generates_one_request_per_year(self):
        records = [
            DemandTestRecord("AGENT-001"),
        ]

        generate_service_demands(
            self.make_config(36),
            records,
        )

        demands = records[0].service_demands

        self.assertEqual(len(demands), 3)

        self.assertEqual(
            [d.request_month // 12 for d in demands],
            [0, 1, 2],
        )

        self.assertTrue(
            all(0 <= d.request_month < 36 for d in demands)
        )

    def test_remote_demand_repeats_quarterly_outreach(self):
        records = [
            DemandTestRecord(
                "AGENT-REMOTE",
                geography="remote_very_remote",
            ),
        ]

        intervention = SimpleNamespace(
            target_geographies=["remote_very_remote"]
        )

        generate_service_demands(
            self.make_config(36),
            records,
            intervention=intervention,
        )

        demands = records[0].service_demands

        self.assertEqual(len(demands), 3)

        for demand in demands:
            self.assertIn(
                demand.request_month % 12,
                (0, 3, 6, 9),
            )

    def test_first_year_is_unchanged_by_longer_duration(self):
        first_year_records = [
            DemandTestRecord(f"AGENT-{i:04d}")
            for i in range(1000)
        ]

        longer_records = [
            DemandTestRecord(f"AGENT-{i:04d}")
            for i in range(1000)
        ]

        generate_service_demands(
            self.make_config(12, 0.07),
            first_year_records,
        )

        generate_service_demands(
            self.make_config(24, 0.07),
            longer_records,
        )

        first_year = [
            (r.agent_id, d.request_month, d.demand_id)
            for r in first_year_records
            for d in r.service_demands
        ]

        extended_first_year = [
            (r.agent_id, d.request_month, d.demand_id)
            for r in longer_records
            for d in r.service_demands
            if d.request_month < 12
        ]

        self.assertEqual(first_year, extended_first_year)

    def test_generation_is_reproducible(self):
        first = [
            DemandTestRecord(f"AGENT-{i:04d}")
            for i in range(1000)
        ]

        second = [
            DemandTestRecord(f"AGENT-{i:04d}")
            for i in range(1000)
        ]

        config = self.make_config(36, 0.07)

        generate_service_demands(config, first)
        generate_service_demands(config, second)

        self.assertEqual(
            [
                (r.agent_id, d.to_dict())
                for r in first
                for d in r.service_demands
            ],
            [
                (r.agent_id, d.to_dict())
                for r in second
                for d in r.service_demands
            ],
        )


class TestPopulationExperiment(unittest.TestCase):

    def setUp(self):
        source_config = PROJECT_ROOT / "config" / "HH-EXP-001.json"

        with source_config.open(encoding="utf-8") as file:
            config = json.load(file)

        config["population"]["size"] = 1000

        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".json",
            prefix=".test_population_",
            dir=PROJECT_ROOT / "config",
            encoding="utf-8",
            delete=False,
        ) as file:
            json.dump(config, file, indent=4)
            self.test_config_path = Path(file.name)

        self.addCleanup(self.test_config_path.unlink, missing_ok=True)

        self.experiment = run_population_experiment(
            self.test_config_path,
            PROJECT_ROOT / "config" / "population_baseline.synthetic.json",
        )

    def test_remote_demands_are_allocated_in_each_year(self):
        with self.test_config_path.open(encoding="utf-8") as file:
            config = json.load(file)

        config["simulation"]["duration_months"] = 36
        config["demand"]["annual_request_probability"] = 1.0
        config["demand"]["target_geography"] = "remote_very_remote"
        config["access"]["mobile_outreach_enabled"] = True

        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".json",
            prefix=".test_remote_multiyear_",
            dir=PROJECT_ROOT / "config",
            encoding="utf-8",
            delete=False,
        ) as file:
            json.dump(config, file, indent=4)
            remote_config_path = Path(file.name)

        try:
            experiment = run_population_experiment(
                remote_config_path,
                PROJECT_ROOT / "config" / "population_baseline.synthetic.json",
                PROJECT_ROOT / "config" / "interventions" / "mobile_hearing_outreach.json",
                random_seed_override=42,
                population_size_override=1000,
            )

            remote_records = [
                record
                for record in experiment.support_records
                if record.agent.profile.geography == "remote_very_remote"
            ]

            demands = [
                demand
                for record in remote_records
                for demand in record.service_demands
            ]

            allocations = [
                allocation
                for record in remote_records
                for allocation in record.service_allocations
            ]

            allocation_lookup = {
                allocation.demand_id: allocation
                for allocation in allocations
            }

            self.assertTrue(demands)

            self.assertEqual(
                len(demands),
                len(allocations),
            )

            for demand in demands:
                self.assertIn(demand.demand_id, allocation_lookup)
                self.assertIn(
                    demand.request_month % 12,
                    (0, 3, 6, 9),
                )

            for year in range(3):
                year_demands = [
                    demand
                    for demand in demands
                    if year * 12 <= demand.request_month < (year + 1) * 12
                ]

                self.assertTrue(
                    year_demands,
                    f"No remote demands generated in year {year + 1}.",
                )

                self.assertTrue(
                    all(
                        allocation_lookup[demand.demand_id].allocation_status
                        in {"allocated", "unallocated"}
                        for demand in year_demands
                    )
                )

        finally:
            remote_config_path.unlink(missing_ok=True)

    def test_summary_reports_service_access_outcomes(self):
        first, second = self.experiment.support_records[:2]
        baseline = self.experiment.summary()["service_access"]

        first.add_service_access(
            ServiceAccess(
                agent_id=first.agent_id,
                service_type="audiology_assessment",
                availability_status="available",
                appointment_status="scheduled",
                attendance_status="attended",
                evidence_status="simulation_assumption",
                demand_id="DEMAND-001",
                request_month=0,
            )
        )

        second.add_service_access(
            ServiceAccess(
                agent_id=second.agent_id,
                service_type="audiology_assessment",
                availability_status="unavailable",
                appointment_status="not_available",
                attendance_status="not_yet_due",
                evidence_status="simulation_assumption",
                demand_id="DEMAND-002",
                request_month=1,
            )
        )

        access = self.experiment.summary()["service_access"]

        self.assertEqual(
            access["total_records"],
            baseline["total_records"] + 2,
        )

        for category, additions in {
            "availability": ["available", "unavailable"],
            "appointments": ["scheduled", "not_available"],
            "attendance": ["attended", "not_yet_due"],
        }.items():
            expected = dict(baseline[category])

            for value in additions:
                expected[value] = expected.get(value, 0) + 1

            self.assertEqual(access[category], expected)

    def test_monthly_capacity_handles_excess_demand_reproducibly(self):
        with self.test_config_path.open(encoding="utf-8") as file:
            config = json.load(file)

        config["demand"]["annual_request_probability"] = 1.0

        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".json",
            prefix=".test_capacity_stress_",
            dir=PROJECT_ROOT / "config",
            encoding="utf-8",
            delete=False,
        ) as file:
            json.dump(config, file, indent=4)
            stress_config_path = Path(file.name)

        try:
            distribution = (
                PROJECT_ROOT / "config" / "population_australia_2025.json"
            )

            first = run_population_experiment(
                stress_config_path,
                distribution,
                random_seed_override=42,
                population_size_override=1000,
            )

            second = run_population_experiment(
                stress_config_path,
                distribution,
                random_seed_override=42,
                population_size_override=1000,
            )

            self.assertEqual(first.summary(), second.summary())

            records = first.support_records

            demands = [
                demand
                for record in records
                for demand in record.service_demands
            ]

            allocations = [
                allocation
                for record in records
                for allocation in record.service_allocations
            ]

            deliveries = [
                delivery
                for record in records
                for delivery in record.service_deliveries
            ]

            allocation_lookup = {
                allocation.demand_id: allocation
                for allocation in allocations
            }

            planned_capacity = (
                first.planned_schedule.planned_appointments_per_month
            )

            self.assertEqual(len(demands), len(allocations))
            self.assertGreater(len(demands), planned_capacity * 12)

            allocated = [
                item for item in allocations
                if item.allocation_status == "allocated"
            ]

            unallocated = [
                item for item in allocations
                if item.allocation_status == "unallocated"
            ]

            self.assertEqual(
                len(allocated) + len(unallocated),
                len(demands),
            )

            self.assertGreater(len(unallocated), 0)

            self.assertTrue(
                all(
                    item.reason == "planned_appointment_capacity_exhausted"
                    for item in unallocated
                )
            )

            self.assertEqual(len(deliveries), len(allocated))

            for delivery in deliveries:
                self.assertIn(delivery.demand_id, allocation_lookup)
                self.assertEqual(
                    allocation_lookup[delivery.demand_id].allocation_status,
                    "allocated",
                )

            for month in range(12):
                monthly_demands = [
                    demand for demand in demands
                    if demand.request_month == month
                ]

                monthly_allocated = sum(
                    allocation_lookup[demand.demand_id].allocation_status
                    == "allocated"
                    for demand in monthly_demands
                )

                self.assertLessEqual(
                    monthly_allocated,
                    planned_capacity,
                    f"Monthly capacity exceeded in month {month + 1}.",
                )

                self.assertEqual(
                    monthly_allocated
                    + sum(
                        allocation_lookup[demand.demand_id].allocation_status
                        == "unallocated"
                        for demand in monthly_demands
                    ),
                    len(monthly_demands),
                )

        finally:
            stress_config_path.unlink(missing_ok=True)


    def test_repeated_runs_use_sequential_seeds(self):
        runs = run_population_experiment_repetitions(
            self.test_config_path,
            PROJECT_ROOT / "config" / "population_baseline.synthetic.json",
            repetitions=3,
            base_seed=100,
        )

        self.assertEqual(
            [run.random_seed for run in runs],
            [100, 101, 102],
        )

    def test_repeated_runs_are_reproducible(self):
        config = self.test_config_path
        distribution = (
            PROJECT_ROOT / "config" / "population_baseline.synthetic.json"
        )

        first = run_population_experiment_repetitions(
            config, distribution, repetitions=2, base_seed=200
        )
        second = run_population_experiment_repetitions(
            config, distribution, repetitions=2, base_seed=200
        )

        self.assertEqual(
            [run.summary() for run in first],
            [run.summary() for run in second],
        )

    def test_repetition_summary_reports_mean_and_variability(self):
        runs = run_population_experiment_repetitions(
            self.test_config_path,
            PROJECT_ROOT / "config" / "population_baseline.synthetic.json",
            repetitions=2,
            base_seed=300,
        )

        summary = summarise_population_experiment_repetitions(runs)

        self.assertEqual(summary["run_count"], 2)
        self.assertEqual(summary["seeds"], [300, 301])
        self.assertIn("total_demands", summary["metrics"])
        self.assertIn("mean", summary["metrics"]["total_demands"])
        self.assertIn(
            "standard_deviation",
            summary["metrics"]["total_demands"],
        )

    def test_comparison_requires_matching_seed_sequences(self):
        config = self.test_config_path
        distribution = (
            PROJECT_ROOT / "config" / "population_baseline.synthetic.json"
        )

        baseline = run_population_experiment_repetitions(
            config, distribution, repetitions=2, base_seed=400
        )
        intervention = run_population_experiment_repetitions(
            config, distribution, repetitions=2, base_seed=401
        )

        with self.assertRaisesRegex(ValueError, "matching seed sequences"):
            compare_population_experiments(baseline, intervention)

    def test_population_size_matches_configuration(self):
        self.assertEqual(self.experiment.population_size, 1000)

    def test_one_support_record_per_agent(self):
        self.assertEqual(
            len(self.experiment.support_records),
            len(self.experiment.agents),
        )

    def test_agent_identifiers_are_unique(self):
        identifiers = [
            agent.agent_id for agent in self.experiment.agents
        ]
        self.assertEqual(len(identifiers), len(set(identifiers)))

    def test_support_records_preserve_agent_identifiers(self):
        agent_ids = [
            agent.agent_id for agent in self.experiment.agents
        ]
        record_ids = [
            record.agent_id for record in self.experiment.support_records
        ]
        self.assertEqual(agent_ids, record_ids)

    def test_delivery_month_matches_original_demand_month(self):
        demand_lookup = {
            demand.demand_id: demand
            for record in self.experiment.support_records
            for demand in record.service_demands
        }

        deliveries = [
            delivery
            for record in self.experiment.support_records
            for delivery in record.service_deliveries
        ]

        self.assertTrue(deliveries)

        for delivery in deliveries:
            self.assertIn(delivery.demand_id, demand_lookup)
            self.assertEqual(
                delivery.delivery_month,
                demand_lookup[delivery.demand_id].request_month,
            )

    def test_experiment_metadata(self):
        self.assertEqual(self.experiment.experiment_id, "HH-EXP-001")
        self.assertEqual(self.experiment.duration_months, 12)
        self.assertEqual(self.experiment.random_seed, 42)
        self.assertEqual(
            self.experiment.evidence_status,
            "simulation_assumption",
        )

    def test_country_profile_metadata(self):
        self.assertEqual(
            self.experiment.country_profile_id,
            "AU-REFERENCE-001",
        )
        self.assertEqual(
            self.experiment.country_name,
            "Australia",
        )

    def test_summary_reports_operational_assessment(self):
        summary = self.experiment.summary()
        operational = summary["operational_assessment"]

        self.assertEqual(
            operational["capacity_status"],
            self.experiment.capacity_assessment.assessment_status,
        )
        self.assertEqual(
            operational["capacity_constraints"],
            self.experiment.capacity_assessment.limiting_constraints,
        )
        self.assertEqual(
            operational["capacity_reasons"],
            self.experiment.capacity_assessment.reasons,
        )

        schedule = operational["planned_schedule"]
        self.assertIsNotNone(schedule)
        self.assertEqual(schedule["service_id"], "SERVICE-001")
        self.assertEqual(schedule["service_type"], "audiology_assessment")
        self.assertEqual(schedule["planned_trips_per_month"], 1)
        self.assertEqual(schedule["planned_appointments_per_month"], 4)
        self.assertEqual(schedule["planned_clinical_hours_per_month"], 4)

        self.assertEqual(operational["cost_status"], "not_configured")
        self.assertEqual(operational["funding_status"], "not_configured")

    def test_summary_reports_country_profile(self):
        summary = self.experiment.summary()

        self.assertEqual(
            summary["country_profile_id"],
            "AU-REFERENCE-001",
        )
        self.assertEqual(
            summary["country_name"],
            "Australia",
        )


    def test_summary_reports_population_counts(self):
        summary = self.experiment.summary()

        self.assertEqual(summary["agent_count"], 1000)
        self.assertEqual(summary["support_record_count"], 1000)

    def test_summary_reports_support_use_separately(self):
        first, second = self.experiment.support_records[:2]

        first.add_support_use(
            SupportUse(
                agent_id=first.agent_id,
                assessment_month=0,
                support_type="hearing_aid",
                use_status="ever_used",
                evidence_status="evidence_supported",
            )
        )
        first.add_support_use(
            SupportUse(
                agent_id=first.agent_id,
                assessment_month=1,
                support_type="hearing_aid",
                use_status="currently_using",
                evidence_status="user_reported",
            )
        )
        first.add_support_use(
            SupportUse(
                agent_id=first.agent_id,
                assessment_month=2,
                support_type="hearing_aid",
                use_status="previously_used",
                evidence_status="user_reported",
            )
        )
        second.add_support_use(
            SupportUse(
                agent_id=second.agent_id,
                assessment_month=0,
                support_type="lip_reading",
                use_status="currently_using",
                evidence_status="user_reported",
            )
        )

        support_use = self.experiment.summary()["support_use"]

        self.assertEqual(
            support_use["people_with_any_support_use_record"], 2
        )
        self.assertEqual(
            support_use["people_without_support_use_record"], 998
        )
        self.assertEqual(support_use["support_use_record_count"], 4)
        self.assertEqual(support_use["hearing_aid"]["people_ever_used"], 1)
        self.assertEqual(
            support_use["hearing_aid"]["people_currently_using"], 1
        )
        self.assertEqual(
            support_use["by_support_type"]["hearing_aid"]["people_with_record"],
            1,
        )
        self.assertEqual(
            support_use["by_support_type"]["lip_reading"]["people_with_record"],
            1,
        )


    def test_summary_contains_all_population_distributions(self):
        summary = self.experiment.summary()

        distributions = summary["population_distributions"]

        self.assertEqual(
            set(distributions.keys()),
            {
                "age_group",
                "hearing_profile",
                "measured_hearing_status",
                "self_reported_hearing_status",
                "geography",
                "functional_status",
            },
        )

    def test_functional_status_distribution_totals_population(self):
        summary = self.experiment.summary()

        distribution = summary["population_distributions"][
            "functional_status"
        ]

        total = sum(
            item["count"] for item in distribution.values()
        )

        self.assertEqual(total, self.experiment.population_size)
        self.assertAlmostEqual(
            sum(item["percentage"] for item in distribution.values()),
            100.0,
            places=1,
        )

class TestRelationshipFrequencies(unittest.TestCase):

    def test_reciprocal_relationships_share_valid_frequency(self):
        agents = [
            SimpleNamespace(agent_id="PERSON-001", household_id="HOME-001"),
            SimpleNamespace(agent_id="PERSON-002", household_id="HOME-001"),
            SimpleNamespace(agent_id="PERSON-003", household_id="HOME-002"),
            SimpleNamespace(agent_id="PERSON-004", household_id="HOME-003"),
            SimpleNamespace(agent_id="PERSON-005", household_id="HOME-004"),
        ]

        relationships = create_household_relationships(
            agents,
            random_seed=42,
        )

        relationship_lookup = {
            (item.agent_id, item.contact_id): item
            for item in relationships
        }

        for relationship in relationships:
            with self.subTest(
                relationship=(
                    relationship.agent_id,
                    relationship.contact_id,
                )
            ):
                reciprocal = relationship_lookup[
                    (relationship.contact_id, relationship.agent_id)
                ]

                self.assertEqual(
                    relationship.relationship_type,
                    reciprocal.relationship_type,
                )
                self.assertEqual(
                    relationship.interactions_per_month,
                    reciprocal.interactions_per_month,
                )

                minimum, maximum = RELATIONSHIP_FREQUENCY_RANGES[
                    relationship.relationship_type
                ]

                self.assertGreaterEqual(
                    relationship.interactions_per_month,
                    minimum,
                )
                self.assertLessEqual(
                    relationship.interactions_per_month,
                    maximum,
                )
if __name__ == "__main__":
    unittest.main()
