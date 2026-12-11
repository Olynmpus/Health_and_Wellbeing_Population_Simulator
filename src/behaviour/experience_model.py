"""Transparent, illustrative rules for updating agent state."""

from dataclasses import fields


# These are provisional simulation parameters, not empirical estimates.
EXPERIENCE_EFFECTS = {
    "negative_communication": {
        "communication_confidence": -0.05,
        "social_participation": -0.03,
        "frustration": 0.10,
    },
    "misdirected_information": {
        "trust_in_services": -0.10,
        "frustration": 0.10,
    },
    "supportive_communication": {
        "communication_confidence": 0.05,
        "social_participation": 0.05,
        "perceived_support": 0.05,
        "frustration": -0.05,
    },
    "successful_service_interaction": {
        "trust_in_services": 0.10,
        "help_seeking_intention": 0.05,
        "frustration": -0.05,
    },
    "blocked_service_access": {
        "trust_in_services": -0.05,
        "help_seeking_intention": -0.05,
        "frustration": 0.10,
    },
    "communication_understood": {
        "communication_confidence": 0.01,
    },
    "communication_partially_understood": {
        "communication_confidence": -0.005,
    },
    "communication_misunderstood": {
        "communication_confidence": -0.01,
    },
}


def apply_experience(state, outcome):
    """Apply one explicitly defined experience to an agent's state.

    Values are bounded between 0 and 1.
    Returns the changes that were applied.
    """

    if outcome not in EXPERIENCE_EFFECTS:
        raise ValueError(f"Unknown experience outcome: {outcome}")

    changes = EXPERIENCE_EFFECTS[outcome]

    valid_fields = {item.name for item in fields(state)}

    for field_name in changes:
        if field_name not in valid_fields:
            raise ValueError(f"Unknown agent state field: {field_name}")

    applied_changes = {}

    for field_name, delta in changes.items():
        old_value = getattr(state, field_name)
        new_value = max(0.0, min(1.0, old_value + delta))

        setattr(state, field_name, new_value)
        applied_changes[field_name] = {
            "before": old_value,
            "after": new_value,
            "requested_change": delta,
        }

    state.validate()

    return applied_changes

def apply_assessed_experience(state, assessment_record):
    """Apply conservative state changes from an individual LLM assessment.

    LLM assessments are tentative and unverified. Only moderate or
    high-confidence assessments can influence agent state.

    These are provisional simulation rules, not empirical estimates.
    """

    transition = {
        "transition_applied": False,
        "evidence_source": "local_llm",
        "evidence_status": "llm_assessed_not_verified",
        "assessment_confidence": None,
        "state_changes": {},
        "reason": None,
    }

    if not isinstance(assessment_record, dict):
        transition["reason"] = "invalid_assessment_record"
        return transition

    if assessment_record.get("status") != "assessed":
        transition["reason"] = "assessment_not_successful"
        return transition

    assessment = assessment_record.get("assessment")

    if not isinstance(assessment, dict):
        transition["reason"] = "assessment_missing"
        return transition

    if assessment.get("evidence_status") != "llm_assessed_not_verified":
        transition["reason"] = "invalid_evidence_status"
        return transition

    if assessment.get("verification_status") != "not_verified":
        transition["reason"] = "invalid_verification_status"
        return transition

    if assessment.get("assessment_source") != "local_llm":
        transition["reason"] = "invalid_assessment_source"
        return transition

    confidence = assessment.get("assessment_confidence")
    transition["assessment_confidence"] = confidence

    if confidence not in ("moderate", "high"):
        transition["reason"] = "insufficient_assessment_confidence"
        return transition

    metrics = assessment.get("metrics")

    if not isinstance(metrics, dict):
        transition["reason"] = "assessment_metrics_missing"
        return transition

    def ordinal(metric):
        value = metrics.get(metric)

        if value not in ("0", "1", "2", "3", "4"):
            return None

        return int(value)

    requested_changes = {}

    # Elevated frustration can increase accumulated frustration.
    frustration = ordinal("frustration")

    if frustration is not None and frustration >= 3:
        requested_changes["frustration"] = (
            frustration - 2
        ) * 0.01

     # Combine positive willingness and elevated withdrawal evidence.
    # Absence of observed withdrawal is not evidence of increased
    # willingness or participation.
    participation_signals = []

    willingness = ordinal("willingness_to_participate")

    if willingness is not None:
        participation_signals.append(
            (willingness - 2) * 0.01
        )

    withdrawal = ordinal("social_withdrawal")

    if withdrawal is not None and withdrawal > 2:
        participation_signals.append(
            (2 - withdrawal) * 0.01
        )

    if participation_signals:
        requested_changes["social_participation"] = (
            sum(participation_signals)
            / len(participation_signals)
        )

    valid_fields = {
        item.name for item in fields(state)
    }

    applied_changes = {}

    for field_name, delta in requested_changes.items():
        if field_name not in valid_fields:
            raise ValueError(
                f"Unknown agent state field: {field_name}"
            )

        if delta == 0:
            continue

        before = getattr(state, field_name)
        after = max(0.0, min(1.0, before + delta))

        setattr(state, field_name, after)

        applied_changes[field_name] = {
            "before": before,
            "after": after,
            "requested_change": delta,
        }

    if applied_changes:
        state.validate()
        transition["transition_applied"] = True

    transition["state_changes"] = applied_changes
    transition["reason"] = (
        "assessment_applied"
        if applied_changes
        else "no_supported_state_change"
    )

    return transition