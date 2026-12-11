"""Initial population experiment setup."""

import json
import random
import statistics
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from src.config_loader import load_experiment_config
from src.country_config import load_country_profile
from src.population.generator import generate_population
from src.population.integration import create_hearing_support_records
from src.hearing_support.need import HearingSupportNeed
from src.hearing_support.support_use import SupportUse
from src.service_delivery.demand import ServiceDemand
from src.service_delivery.allocation import allocate_service_demand

from src.service_capacity.assessment import assess_mobile_service_capacity
from src.service_capacity.age_suitability import AgeServiceSuitability
from src.service_capacity.deployment import MobileServiceDeployment
from src.service_capacity.geographic_access import GeographicRoute
from src.service_capacity.planned_schedule import create_planned_service_schedule
from src.service_capacity.workforce import WorkforceMember
from src.service_delivery.delivery import create_service_delivery
from src.interventions.loader import load_intervention
from src.service_capacity.planned_schedule import PlannedServiceSchedule
from src.agents.relationships import SocialRelationship
from src.hearing_support.service_access import ServiceAccess

RELATIONSHIP_FREQUENCY_RANGES = {
    "family": (4, 60),
    "friend": (0, 9),
    "community": (0, 4),
    "health_service": (0, 2),
}

def create_household_relationships(agents, random_seed=None):
    """Create family and illustrative non-family social relationships."""

    households = {}

    for agent in sorted(agents, key=lambda item: item.agent_id):
        if agent.household_id is not None:
            households.setdefault(agent.household_id, []).append(agent)

    relationships = []

    rng = random.Random(random_seed)

    # Create reciprocal family relationships with shared frequency.
    for household_members in households.values():
        for index, agent in enumerate(household_members):
            for other_agent in household_members[index + 1:]:
                frequency = rng.randint(
                    *RELATIONSHIP_FREQUENCY_RANGES["family"]
                )

                for source, target in (
                    (agent, other_agent),
                    (other_agent, agent),
                ):
                    relationship = SocialRelationship(
                        agent_id=source.agent_id,
                        contact_id=target.agent_id,
                        relationship_type="family",
                        interactions_per_month=frequency,
                    )
                    relationship.validate()
                    relationships.append(relationship)

    # Use a separate random generator so service-demand randomness is unchanged.

    social_pairs = set()

    for agent in agents:
        possible_contacts = sorted(
            [
                other_agent
                for other_agent in agents
                if other_agent.agent_id != agent.agent_id
                and (
                    agent.household_id is None
                    or other_agent.household_id != agent.household_id
                )
            ],
            key=lambda item: item.agent_id,
        )

        contact_count = min(
            rng.randint(0, 2),
            len(possible_contacts),
        )

        for contact in rng.sample(possible_contacts, contact_count):
            pair = tuple(sorted((agent.agent_id, contact.agent_id)))

            if pair in social_pairs:
                continue

            social_pairs.add(pair)

            relationship_type = rng.choice(["friend", "community"])
            frequency = rng.randint(
                *RELATIONSHIP_FREQUENCY_RANGES[relationship_type]
            )

            for source, target in (
                (agent.agent_id, contact.agent_id),
                (contact.agent_id, agent.agent_id),
            ):
                relationship = SocialRelationship(
                    agent_id=source,
                    contact_id=target,
                    relationship_type=relationship_type,
                    interactions_per_month=frequency,
                )
                relationship.validate()
                relationships.append(relationship)

    return relationships


def generate_remote_round_trip_travel_hours(random_seed):
    """Generate a reproducible illustrative remote travel time."""

    rng = random.Random(
        random_seed + 3 if random_seed is not None else None
    )

    return rng.randint(201, 1199) / 100

@dataclass
class PopulationExperiment:
    """Initialised synthetic population experiment."""

    experiment_id: str
    experiment_name: str
    country_profile_id: str
    country_name: str
    population_size: int
    duration_months: int
    random_seed: int | None
    distribution_profile_id: str
    evidence_status: str
    agents: list
    support_records: list
    relationships: list
    relationship_evidence_status: str | None = None
    intervention: object | None = None
    remote_travel_hours: float | None = None
    allocation_policy: str = "first_come_first_served"
    allocation_evidence_status: str = "simulation_assumption"
    allocation_need_priority: list | None = None
    capacity_assessment: object | None = None
    planned_schedule: PlannedServiceSchedule | None = None

    def summary(self):
        """Return population counts and profile distributions."""

        def distribution(values):
            values = list(values)
            counts = Counter(values)
            total = len(values)
            return {
                category: {
                    "count": count,
                    "percentage": round(count / total * 100, 1),
                }
                for category, count in sorted(counts.items())
            }

        demands = [
            demand
            for record in self.support_records
            for demand in record.service_demands
        ]

        allocations = [
            allocation
            for record in self.support_records
            for allocation in record.service_allocations
        ]

        deliveries = [
            delivery
            for record in self.support_records
            for delivery in record.service_deliveries
        ]


        access_records = [
            access
            for record in self.support_records
            for access in record.service_access_records
        ]

        access_availability_counts = Counter(
            access.availability_status for access in access_records
        )

        access_appointment_counts = Counter(
            access.appointment_status for access in access_records
        )

        access_attendance_counts = Counter(
            access.attendance_status for access in access_records
        )

        allocation_counts = Counter(
            allocation.allocation_status for allocation in allocations
        )

        attendance_counts = Counter(
            delivery.attendance_status for delivery in deliveries
        )

        delivery_counts = Counter(
            delivery.delivery_status for delivery in deliveries
        )

        allocations_by_clinician = Counter(
            allocation.clinician_id
            for allocation in allocations
            if allocation.allocation_status == "allocated"
        )

        deliveries_by_clinician = Counter(
            delivery.clinician_id for delivery in deliveries
        )

        support_use_records = [
            support_use
            for record in self.support_records
            for support_use in record.support_use_records
        ]

        support_use_by_type = {}
        for support_type in sorted({
            item.support_type for item in support_use_records
        }):
            type_records = [
                item for item in support_use_records
                if item.support_type == support_type
            ]
            support_use_by_type[support_type] = {
                "people_with_record": len({
                    item.agent_id for item in type_records
                }),
                "people_by_use_status": {
                    status: len({
                        item.agent_id
                        for item in type_records
                        if item.use_status == status
                    })
                    for status in sorted({
                        item.use_status for item in type_records
                    })
                },
                "record_count": len(type_records),
            }

        people_with_support_use_record = {
            item.agent_id for item in support_use_records
        }

        hearing_aid_records = [
            item for item in support_use_records
            if item.support_type == "hearing_aid"
        ]

        return {
            "experiment_id": self.experiment_id,
            "experiment_name": self.experiment_name,
            "country_profile_id": self.country_profile_id,
            "country_name": self.country_name,
            "population_size": self.population_size,
            "duration_months": self.duration_months,
            "random_seed": self.random_seed,
            "distribution_profile_id": self.distribution_profile_id,
            "evidence_status": self.evidence_status,
            "service_allocation": {
                "policy": self.allocation_policy,
                "need_priority": self.allocation_need_priority,
                "evidence_status": self.allocation_evidence_status,
            },
            "intervention": (
                {
                    "intervention_id": self.intervention.intervention_id,
                    "name": self.intervention.name,
                    "evidence_status": self.intervention.evidence_status,
                    "remote_round_trip_travel_hours": self.remote_travel_hours,
                }
                if self.intervention is not None
                else None
            ),
            "agent_count": len(self.agents),
            "support_record_count": len(self.support_records),
            "support_use": {
                "people_with_any_support_use_record": len(
                    people_with_support_use_record
                ),
                "people_without_support_use_record": (
                    len(self.support_records)
                    - len(people_with_support_use_record)
                ),
                "support_use_record_count": len(support_use_records),
                "hearing_aid": {
                    "people_ever_used": len({
                        item.agent_id
                        for item in hearing_aid_records
                        if item.use_status in {
                            "ever_used",
                            "previously_used",
                            "currently_using",
                        }
                    }),
                    "people_currently_using": len({
                        item.agent_id
                        for item in hearing_aid_records
                        if item.use_status == "currently_using"
                    }),
                    "record_count": len(hearing_aid_records),
                },
                "by_support_type": support_use_by_type,
            },
            "service_delivery": {
                "total_demands": len(demands),
                "allocated": allocation_counts["allocated"],
                "unallocated": allocation_counts["unallocated"],
                "attendance": dict(attendance_counts),
                "delivery_outcomes": dict(delivery_counts),
                "allocations_by_clinician": dict(allocations_by_clinician),
                "deliveries_by_clinician": dict(deliveries_by_clinician),
            },
            "service_access": {
                "total_records": len(access_records),
                "availability": dict(access_availability_counts),
                "appointments": dict(access_appointment_counts),
                "attendance": dict(access_attendance_counts),
            },
            "operational_assessment": {
                "capacity_status": (
                    self.capacity_assessment.assessment_status
                    if self.capacity_assessment is not None
                    else "not_assessed"
                ),
                "capacity_constraints": (
                    self.capacity_assessment.limiting_constraints
                    if self.capacity_assessment is not None
                    else []
                ),
                "capacity_reasons": (
                    self.capacity_assessment.reasons
                    if self.capacity_assessment is not None
                    else []
                ),
                "planned_schedule": (
                    {
                        "service_id": self.planned_schedule.service_id,
                        "service_type": self.planned_schedule.service_type,
                        "age_group": self.planned_schedule.age_group,
                        "planned_trips_per_month": (
                            self.planned_schedule.planned_trips_per_month
                        ),
                        "planned_appointments_per_month": (
                            self.planned_schedule.planned_appointments_per_month
                        ),
                        "planned_clinical_hours_per_month": (
                            self.planned_schedule.planned_clinical_hours_per_month
                        ),
                        "maximum_deliverable_appointments_per_month": (
                            self.planned_schedule.maximum_deliverable_appointments_per_month
                        ),
                        "schedule_status": self.planned_schedule.schedule_status,
                    }
                    if self.planned_schedule is not None
                    else None
                ),
                "cost_status": "not_configured",
                "funding_status": "not_configured",
            },
            "population_distributions": {
                "age_group": distribution(
                    agent.profile.age_group for agent in self.agents
                ),
                "hearing_profile": distribution(
                    agent.profile.hearing_profile for agent in self.agents
                ),
                "measured_hearing_status": distribution(
                    agent.profile.measured_hearing_status
                    for agent in self.agents
                ),
                "self_reported_hearing_status": distribution(
                    agent.profile.self_reported_hearing_status
                    for agent in self.agents
                ),
                "geography": distribution(
                    agent.profile.geography for agent in self.agents
                ),
                "functional_status": distribution(
                    agent.profile.auditory_functional_status
                    for agent in self.agents
                ),
            },
        }

def initialise_hearing_support_needs(support_records):
    """Create an initial month-zero need assessment for each individual.

    Functional difficulty is preserved from the agent profile.
    Perceived need and help-seeking intention remain unknown.
    """

    for record in support_records:
        need = HearingSupportNeed(
            agent_id=record.agent_id,
            assessment_month=0,
            functional_difficulty_status=(
                record.agent.profile.auditory_functional_status
            ),
            perceived_need="unknown",
            help_seeking_intention="unknown",
            help_seeking_action="unknown",
            evidence_status="simulation_assumption",
        )

        record.add_hearing_support_need(need)

    return support_records


def generate_service_demands(
    experiment_config,
    support_records,
    intervention=None,
    relationships=None,
):
    """Generate illustrative annual service requests."""

    settings = experiment_config["demand"]
    duration_months = experiment_config["simulation"]["duration_months"]
    seed = experiment_config["simulation"].get("random_seed")

    probability = settings["annual_request_probability"]

    if not 0.0 <= probability <= 1.0:
        raise ValueError(
            "annual_request_probability must be between 0 and 1."
        )

    access_settings = experiment_config.get("access", {})
    family_enabled = access_settings.get(
        "family_encouragement_enabled", False
    )
    family_effect = access_settings.get(
        "family_encouragement_effect", 0.0
    )

    if not 0.0 <= family_effect <= 1.0:
        raise ValueError(
            "family_encouragement_effect must be between 0 and 1."
        )

    family_support = {}

    if family_enabled:
        support_values = {}

        for relationship in relationships or []:
            if (
                relationship.relationship_type == "family"
                and relationship.status == "active"
            ):
                support_values.setdefault(
                    relationship.agent_id, []
                ).append(relationship.perceived_support)

        family_support = {
            agent_id: sum(values) / len(values)
            for agent_id, values in support_values.items()
        }

    rng = random.Random(seed + 1 if seed is not None else None)
    remote_rng = random.Random(seed + 3 if seed is not None else None)

    demand_number = 1
    outreach_months = (0, 3, 6, 9)

    # Process complete and partial annual periods separately.
    for year_start in range(0, duration_months, 12):
        year_end = min(year_start + 12, duration_months)
        period_months = year_end - year_start

        for record in support_records:
            profile = record.agent.profile

            if profile.age_group != settings["target_age_group"]:
                continue

            geography = profile.geography

            if geography == "remote_very_remote":
                if (
                    intervention is None
                    or "remote_very_remote"
                    not in intervention.target_geographies
                ):
                    continue

                request_months = [
                    year_start + month
                    for month in outreach_months
                    if year_start + month < year_end
                ]

            elif geography == settings["target_geography"]:
                request_months = list(range(year_start, year_end))

            else:
                continue

            if not request_months:
                continue

            demand_rng = (
                remote_rng
                if geography == "remote_very_remote"
                else rng
            )

            individual_probability = probability

            if family_enabled:
                support = family_support.get(record.agent_id, 0.5)
                adjustment = family_effect * (support - 0.5) * 2

                individual_probability = max(
                    0.0,
                    min(
                        1.0,
                        probability * (1.0 + adjustment),
                    ),
                )

            # Convert annual probability to the exposure period.
            period_probability = (
                1.0 - (1.0 - individual_probability)
                ** (period_months / 12.0)
            )

            if demand_rng.random() >= period_probability:
                continue

            demand = ServiceDemand(
                demand_id=f"DEMAND-{demand_number:06d}",
                agent_id=record.agent_id,
                service_type=settings["service_type"],
                request_month=demand_rng.choice(request_months),
                request_source=settings["request_source"],
                evidence_status=settings["evidence_status"],
            )

            record.add_service_demand(demand)
            demand_number += 1

    return support_records

def create_experiment_service_schedule(experiment_config):
    """Create the regional audiology schedule from experiment settings."""

    settings = experiment_config["service_capacity"]
    workforce_settings = settings["workforce"]
    service_settings = settings["regional_service"]
    evidence_status = settings["evidence_status"]

    if workforce_settings["number_of_clinicians"] != 1:
        raise ValueError(
            "The current experiment schedule supports one clinician."
        )

    workforce = WorkforceMember(
        clinician_id="CLINICIAN-001",
        role=workforce_settings["role"],
        qualifications=["Audiology qualification"],
        service_types=["audiology_assessment"],
        supported_age_groups=["working_age_adult"],
        available_clinical_hours_per_month=(
            workforce_settings["available_clinical_hours_per_month"]
        ),
        appointment_duration_minutes=(
            workforce_settings["appointment_duration_minutes"]
        ),
        evidence_status=evidence_status,
    )

    route = GeographicRoute(
        route_id="ROUTE-001",
        service_id="SERVICE-001",
        destination_geography="regional",
        round_trip_distance_km=service_settings["round_trip_distance_km"],
        round_trip_travel_hours=service_settings["round_trip_travel_hours"],
        maximum_round_trip_distance_km=(
            service_settings["maximum_round_trip_distance_km"]
        ),
        available_travel_hours_per_month=(
            service_settings["available_travel_hours_per_month"]
        ),
        evidence_status=evidence_status,
    )

    deployment = MobileServiceDeployment(
        deployment_id="DEPLOYMENT-001",
        service_id="SERVICE-001",
        route_id="ROUTE-001",
        service_types=["audiology_assessment"],
        target_age_groups=["working_age_adult"],
        service_delivery_hours_per_trip=(
            service_settings["service_delivery_hours_per_trip"]
        ),
        evidence_status=evidence_status,
    )

    suitability = AgeServiceSuitability(
        age_group="working_age_adult",
        service_type="audiology_assessment",
        suitability_status="suitable",
        requirements=[],
        limitations=[],
        evidence_status=evidence_status,
    )

    capacity = assess_mobile_service_capacity(
        workforce,
        route,
        deployment,
        suitability,
        "audiology_assessment",
        "working_age_adult",
    )

    planned_schedule = create_planned_service_schedule(
        capacity_assessment=capacity,
        workforce=workforce,
        deployment=deployment,
        planned_trips_per_month=(
            service_settings["planned_trips_per_month"]
        ),
        planned_appointments_per_month=(
            service_settings["planned_appointments_per_month"]
        ),
        planned_clinical_hours_per_month=(
            service_settings["planned_clinical_hours_per_month"]
        ),
    )

    return capacity, planned_schedule

def create_remote_service_schedule():
    """Create the quarterly remote outreach schedule."""

    schedule = PlannedServiceSchedule(
        service_id="SERVICE-REMOTE-001",
        service_type="audiology_assessment",
        age_group="working_age_adult",
        clinician_id="CLINICIAN-001",
        planned_trips_per_month=1,
        planned_appointments_per_month=2,
        planned_clinical_hours_per_month=2,
        maximum_deliverable_appointments_per_month=2,
        schedule_status="valid",
    )

    schedule.validate()
    return schedule


def allocate_monthly_service_demands(
    agents,
    support_records,
    planned_schedule,
    duration_months,
    remote_schedule=None,
    remote_travel_hours=None,
    allocation_settings=None,
    random_seed=None,
):
    """Allocate monthly requests against planned service capacity."""

    allocation_settings = allocation_settings or {}
    allocation_policy = allocation_settings.get(
        "policy",
        "first_come_first_served",
    )
    need_priority = allocation_settings.get("need_priority")

    record_lookup = {
        record.agent_id: record
        for record in support_records
    }

    agent_lookup = {
        agent.agent_id: agent
        for agent in agents
    }

    for month in range(duration_months):
        monthly_demands = [
            demand
            for record in support_records
            for demand in record.service_demands
            if demand.request_month == month
        ]

        regional_demands = [
            demand
            for demand in monthly_demands
            if agent_lookup[demand.agent_id].profile.geography == "regional"
        ]

        allocations = allocate_service_demand(
            demands=regional_demands,
            agents=agents,
            planned_schedule=planned_schedule,
            allocation_policy=allocation_policy,
            random_seed=(
                random_seed + month * 2
                if random_seed is not None else None
            ),
            need_priority=need_priority,
        )

        if (
            remote_schedule is not None
            and remote_travel_hours is not None
            and month % 12 in (0, 3, 6, 9)
        ):
            remote_demands = [
                demand
                for demand in monthly_demands
                if agent_lookup[demand.agent_id].profile.geography
                == "remote_very_remote"
            ]

            remote_allocations = allocate_service_demand(
                demands=remote_demands,
                agents=agents,
                planned_schedule=remote_schedule,
                allocation_policy=allocation_policy,
                random_seed=(
                    random_seed + month * 2 + 1
                    if random_seed is not None else None
                ),
                need_priority=need_priority,
            )

            allocations.extend(remote_allocations)

        for allocation in allocations:
            record_lookup[allocation.agent_id].add_service_allocation(
                allocation
            )

    return support_records


def record_monthly_service_delivery(
    support_records,
    experiment_config,
):
    """Record attendance and service delivery for allocated appointments."""

    settings = experiment_config["attendance"]
    probability = settings["attendance_probability"]
    evidence_status = settings["evidence_status"]

    seed = experiment_config["simulation"].get("random_seed")
    rng = random.Random(seed + 2 if seed is not None else None)

    for record in support_records:
        demand_lookup = {
            demand.demand_id: demand
            for demand in record.service_demands
        }

        for allocation in record.service_allocations:
            if allocation.allocation_status != "allocated":
                continue

            demand = demand_lookup.get(allocation.demand_id)
            if demand is None:
                raise ValueError(
                    f"No service demand found for allocation: "
                    f"{allocation.demand_id}"
                )

            attended = rng.random() < probability

            delivery = create_service_delivery(
                allocation=allocation,
                delivery_month=demand.request_month,
                attendance_status=(
                    "attended" if attended else "did_not_attend"
                ),
                delivery_status=(
                    "delivered" if attended else "not_delivered"
                ),
                evidence_status=evidence_status,
            )

            record.add_service_delivery(delivery)

    return support_records

def record_monthly_service_access(support_records):
    """Create an access record for every service demand."""

    for record in support_records:
        allocation_lookup = {
            item.demand_id: item
            for item in record.service_allocations
        }
        delivery_lookup = {
            item.demand_id: item
            for item in record.service_deliveries
        }

        for demand in record.service_demands:
            allocation = allocation_lookup.get(demand.demand_id)

            if allocation is None:
                raise ValueError(
                    f"No allocation outcome found for demand: "
                    f"{demand.demand_id}"
                )

            if allocation.agent_id != demand.agent_id:
                raise ValueError(
                    f"Allocation agent does not match demand: "
                    f"{demand.demand_id}"
                )

            delivery = delivery_lookup.get(demand.demand_id)

            if allocation.allocation_status == "allocated":
                if delivery is None:
                    raise ValueError(
                        f"No delivery outcome found for allocated demand: "
                        f"{demand.demand_id}"
                    )

                availability_status = "available"
                appointment_status = "scheduled"
                attendance_status = delivery.attendance_status

            else:
                if delivery is not None:
                    raise ValueError(
                        f"Unallocated demand has a delivery record: "
                        f"{demand.demand_id}"
                    )

                availability_status = (
                    "unavailable"
                    if allocation.reason == "planned_appointment_capacity_exhausted"
                    else "unknown"
                )
                appointment_status = "not_available"
                attendance_status = "not_yet_due"

            access = ServiceAccess(
                agent_id=demand.agent_id,
                service_type=demand.service_type,
                pathway="unknown",
                availability_status=availability_status,
                appointment_status=appointment_status,
                attendance_status=attendance_status,
                evidence_status=demand.evidence_status,
                demand_id=demand.demand_id,
                request_month=demand.request_month,
            )

            record.add_service_access(access)

    return support_records

def calibrate_hearing_aid_use(support_records, calibration_config, random_seed=None):
    """Sample reported lifetime hearing-aid use using AEEHS estimates.

    Applies only to people aged 50+ with measured bilateral impairment:
    26.9% for mild impairment and 69.1% for moderate-or-worse impairment.
    These estimates represent ever-use, not current use.
    """

    if not calibration_config:
        return support_records

    probabilities = calibration_config["conditional_probabilities"]
    rng = random.Random(
        random_seed + 4 if random_seed is not None else None
    )

    for record in support_records:
        profile = record.agent.profile

        if profile.age_years is None or profile.age_years < 50:
            continue

        any_impairment = profile.measured_any_hearing_impairment
        moderate_or_worse = (
            profile.measured_moderate_or_worse_hearing_impairment
        )

        if moderate_or_worse is True:
            probability = probabilities["moderate_or_worse_bilateral_impairment"]
        elif any_impairment is True and moderate_or_worse is False:
            probability = probabilities["mild_bilateral_impairment"]
        else:
            continue

        if rng.random() < probability:
            record.add_support_use(
                SupportUse(
                    agent_id=record.agent_id,
                    assessment_month=0,
                    support_type="hearing_aid",
                    use_status="ever_used",
                    evidence_status=calibration_config["evidence_status"],
                )
            )

    return support_records


def run_population_experiment(
    experiment_config_path,
    distribution_config_path,
    intervention_config_path=None,
    random_seed_override=None,
    population_size_override=None,
):
    """Load configurations and initialise the synthetic population."""
    intervention = None

    if intervention_config_path is not None:
        intervention = load_intervention(
            intervention_config_path
        )

    experiment_config = load_experiment_config(
        experiment_config_path
    )

    if population_size_override is not None:
        if (
            isinstance(population_size_override, bool)
            or not isinstance(population_size_override, int)
            or population_size_override <= 0
        ):
            raise ValueError(
                "population_size_override must be a positive integer."
            )
        experiment_config["population"]["size"] = (
            population_size_override
        )

    if random_seed_override is not None:
        if (
            isinstance(random_seed_override, bool)
            or not isinstance(random_seed_override, int)
        ):
            raise ValueError("random_seed_override must be an integer.")
        experiment_config["simulation"]["random_seed"] = (
            random_seed_override
        )

    experiment_path = Path(experiment_config_path).resolve()

    country_profile_path = (
        experiment_path.parent
        / experiment_config["country_profile"]
    )

    country_profile = load_country_profile(country_profile_path)

    distribution_path = Path(distribution_config_path)

    if not distribution_path.exists():
        raise FileNotFoundError(
            f"Population configuration not found: {distribution_path}"
        )

    with distribution_path.open("r", encoding="utf-8-sig") as file:
        distribution_config = json.load(file)

    if not isinstance(distribution_config, dict):
        raise ValueError(
            "Population distribution configuration must be an object."
        )

    agents = generate_population(
        experiment_config,
        distribution_config,
        country_profile=country_profile,
    )

    relationships = create_household_relationships(
        agents,
        random_seed=experiment_config.get("simulation", {}).get("random_seed"),
    )

    household_config = experiment_config.get(
        "population", {}
    ).get("households", {})

    relationship_evidence_status = household_config.get(
        "evidence_status"
    )

    support_records = create_hearing_support_records(agents)

    support_records = calibrate_hearing_aid_use(
        support_records,
        calibration_config=distribution_config.get(
            "hearing_aid_use_prevalence",
            {},
        ),
        random_seed=experiment_config.get("simulation", {}).get(
            "random_seed"
        ),
    )

    support_records = initialise_hearing_support_needs(
        support_records
    )

    support_records = generate_service_demands(
        experiment_config,
        support_records,
        intervention=intervention,
        relationships=relationships,
    )

    capacity_assessment, planned_schedule = (
        create_experiment_service_schedule(experiment_config)
    )

    remote_travel_hours = (
        generate_remote_round_trip_travel_hours(
            experiment_config["simulation"].get("random_seed")
        )
        if intervention is not None
        else None
    )

    remote_schedule = (
        create_remote_service_schedule()
        if intervention is not None
        else None
    )
    support_records = allocate_monthly_service_demands(
        agents=agents,
        support_records=support_records,
        planned_schedule=planned_schedule,
        duration_months=experiment_config["simulation"]["duration_months"],
        remote_schedule=remote_schedule,
        remote_travel_hours=remote_travel_hours,
        allocation_settings=experiment_config.get(
            "service_allocation",
            {},
        ),
        random_seed=experiment_config["simulation"].get(
            "random_seed"
        ),
    )

    support_records = record_monthly_service_delivery(
        support_records=support_records,
        experiment_config=experiment_config,
    )

    support_records = record_monthly_service_access(
        support_records
    )

    return PopulationExperiment(
        experiment_id=experiment_config["experiment_id"],
        experiment_name=experiment_config.get(
            "experiment_name",
            experiment_config["experiment_id"],
        ),
        country_profile_id=country_profile["country_profile_id"],
        country_name=country_profile["country_name"],
        population_size=len(agents),
        duration_months=experiment_config["simulation"]["duration_months"],
        random_seed=experiment_config.get("simulation", {}).get("random_seed"),
        distribution_profile_id=distribution_config.get(
            "profile_id",
            "unknown",
        ),
        evidence_status=distribution_config["evidence_status"],
        agents=agents,
        support_records=support_records,
        relationships=relationships,
        relationship_evidence_status=relationship_evidence_status,
        intervention=intervention,
        remote_travel_hours=remote_travel_hours,
        allocation_policy=experiment_config.get(
            "service_allocation", {}
        ).get("policy", "first_come_first_served"),
        allocation_evidence_status=experiment_config.get(
            "service_allocation", {}
        ).get("evidence_status", "simulation_assumption"),
        allocation_need_priority=experiment_config.get(
            "service_allocation", {}
        ).get("need_priority"),
        capacity_assessment=capacity_assessment,
        planned_schedule=planned_schedule,
    )


def run_population_experiment_repetitions(
    experiment_config_path,
    distribution_config_path,
    intervention_config_path=None,
    repetitions=None,
    base_seed=None,
):
    """Run repeated experiments using sequential, reproducible seeds."""
    config = load_experiment_config(experiment_config_path)

    if repetitions is None:
        repetitions = config["simulation"].get(
            "number_of_repetitions", 1
        )

    if (
        isinstance(repetitions, bool)
        or not isinstance(repetitions, int)
        or repetitions <= 0
    ):
        raise ValueError("repetitions must be a positive integer.")

    if base_seed is None:
        base_seed = config["simulation"].get("random_seed")

    if isinstance(base_seed, bool) or not isinstance(base_seed, int):
        raise ValueError("A valid integer base_seed is required.")

    return [
        run_population_experiment(
            experiment_config_path,
            distribution_config_path,
            intervention_config_path,
            random_seed_override=base_seed + index,
        )
        for index in range(repetitions)
    ]



def _service_delivery_metrics(experiment):
    """Flatten numeric service-delivery measures from an experiment."""
    delivery = experiment.summary()["service_delivery"]
    metrics = {}

    def collect(values, prefix=""):
        for key, value in values.items():
            name = f"{prefix}.{key}" if prefix else key
            if isinstance(value, dict):
                collect(value, name)
            elif isinstance(value, (int, float)) and not isinstance(value, bool):
                metrics[name] = value

    collect(delivery)
    return metrics


def _summarise_metric_values(values):
    """Calculate descriptive statistics for a sequence of values."""
    return {
        "mean": round(statistics.mean(values), 2),
        "standard_deviation": (
            round(statistics.stdev(values), 2)
            if len(values) > 1 else 0.0
        ),
        "minimum": min(values),
        "maximum": max(values),
    }


def summarise_population_experiment_repetitions(runs):
    """Summarise service-delivery outcomes across repeated experiments."""
    if not runs:
        raise ValueError("At least one experiment run is required.")

    run_metrics = [_service_delivery_metrics(run) for run in runs]
    metric_names = sorted({
        name for metrics in run_metrics for name in metrics
    })

    return {
        "run_count": len(runs),
        "seeds": [run.random_seed for run in runs],
        "metrics": {
            name: _summarise_metric_values([
                metrics.get(name, 0) for metrics in run_metrics
            ])
            for name in metric_names
        },
    }


def compare_population_experiments(baseline_runs, intervention_runs):
    """Compare repeated baseline and intervention runs using paired seeds."""
    if not baseline_runs or not intervention_runs:
        raise ValueError("Both scenarios must contain experiment runs.")

    baseline_seeds = [run.random_seed for run in baseline_runs]
    intervention_seeds = [run.random_seed for run in intervention_runs]

    if baseline_seeds != intervention_seeds:
        raise ValueError(
            "Baseline and intervention runs must use matching seed sequences."
        )

    baseline_metrics = [_service_delivery_metrics(run) for run in baseline_runs]
    intervention_metrics = [
        _service_delivery_metrics(run) for run in intervention_runs
    ]

    metric_names = sorted({
        name
        for metrics in baseline_metrics + intervention_metrics
        for name in metrics
    })

    paired_differences = {
        name: _summarise_metric_values([
            intervention.get(name, 0) - baseline.get(name, 0)
            for baseline, intervention
            in zip(baseline_metrics, intervention_metrics)
        ])
        for name in metric_names
    }

    return {
        "baseline": summarise_population_experiment_repetitions(
            baseline_runs
        ),
        "intervention": summarise_population_experiment_repetitions(
            intervention_runs
        ),
        "paired_differences_intervention_minus_baseline": paired_differences,
    }
