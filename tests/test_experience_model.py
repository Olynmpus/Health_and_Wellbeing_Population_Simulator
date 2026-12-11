import unittest

from src.agents.agent import AgentState
from src.behaviour.experience_model import (
    apply_assessed_experience,
    apply_experience,
)


class TestExperienceModel(unittest.TestCase):


    def test_understood_communication_increases_confidence(self):
        state = AgentState()

        changes = apply_experience(
            state,
            "communication_understood",
        )

        self.assertAlmostEqual(
            state.communication_confidence,
            0.51,
        )
        self.assertEqual(
            list(changes),
            ["communication_confidence"],
        )

    def test_partially_understood_communication_decreases_confidence(self):
        state = AgentState()

        apply_experience(
            state,
            "communication_partially_understood",
        )

        self.assertAlmostEqual(
            state.communication_confidence,
            0.495,
        )

    def test_misunderstood_communication_decreases_confidence(self):
        state = AgentState()

        apply_experience(
            state,
            "communication_misunderstood",
        )

        self.assertAlmostEqual(
            state.communication_confidence,
            0.49,
        )

    def test_repeated_experiences_accumulate_within_bounds(self):
        state = AgentState()

        for _ in range(100):
            apply_experience(
                state,
                "communication_understood",
            )

        self.assertEqual(
            state.communication_confidence,
            1.0,
        )

        for _ in range(200):
            apply_experience(
                state,
                "communication_misunderstood",
            )

        self.assertEqual(
            state.communication_confidence,
            0.0,
        )

    def test_communication_transition_changes_no_other_state(self):
        state = AgentState()

        original = {
            "social_participation": state.social_participation,
            "frustration": state.frustration,
            "perceived_support": state.perceived_support,
            "trust_in_services": state.trust_in_services,
            "help_seeking_intention": state.help_seeking_intention,
        }

        apply_experience(state, "communication_understood")

        for field_name, value in original.items():
            self.assertEqual(getattr(state, field_name), value)

    def test_negative_communication_changes_state(self):
        state = AgentState()

        changes = apply_experience(
            state,
            "negative_communication"
        )

        self.assertAlmostEqual(
            state.communication_confidence, 0.45
        )
        self.assertAlmostEqual(
            state.social_participation, 0.47
        )
        self.assertAlmostEqual(
            state.frustration, 0.10
        )

        self.assertIn("communication_confidence", changes)

    def test_supportive_experience_can_improve_state(self):
        state = AgentState()

        apply_experience(state, "supportive_communication")

        self.assertAlmostEqual(
            state.communication_confidence, 0.55
        )
        self.assertAlmostEqual(
            state.social_participation, 0.55
        )
        self.assertAlmostEqual(
            state.perceived_support, 0.55
        )

    def test_state_never_exceeds_bounds(self):
        state = AgentState(
            communication_confidence=0.98,
            frustration=0.95
        )

        apply_experience(state, "supportive_communication")

        self.assertEqual(state.communication_confidence, 1.0)
        self.assertAlmostEqual(state.frustration, 0.90)

    def test_unknown_outcome_is_rejected(self):
        state = AgentState()

        with self.assertRaises(ValueError):
            apply_experience(state, "unknown_experience")

    def test_high_frustration_assessment_changes_state(self):
        state = AgentState()

        record = {
            "status": "assessed",
            "assessment": {
                "assessment_confidence": "high",
                "evidence_status": "llm_assessed_not_verified",
                "verification_status": "not_verified",
                "assessment_source": "local_llm",
                "metrics": {
                    "frustration": "4",
                },
            },
        }

        result = apply_assessed_experience(state, record)

        self.assertAlmostEqual(state.frustration, 0.02)
        self.assertTrue(result["transition_applied"])
        self.assertIn("frustration", result["state_changes"])

    def test_willingness_changes_social_participation(self):
        state = AgentState()

        record = {
            "status": "assessed",
            "assessment": {
                "assessment_confidence": "moderate",
                "evidence_status": "llm_assessed_not_verified",
                "verification_status": "not_verified",
                "assessment_source": "local_llm",
                "metrics": {
                    "willingness_to_participate": "4",
                },
            },
        }

        apply_assessed_experience(state, record)

        self.assertAlmostEqual(
            state.social_participation,
            0.52,
        )

    def test_failed_assessment_does_not_change_state(self):
        state = AgentState()
        original = state.frustration

        result = apply_assessed_experience(
            state,
            {
                "status": "failed",
                "assessment": None,
            },
        )

        self.assertEqual(state.frustration, original)
        self.assertFalse(result["transition_applied"])

    def test_low_confidence_assessment_does_not_change_state(self):
        state = AgentState()

        result = apply_assessed_experience(
            state,
            {
                "status": "assessed",
                "assessment": {
                    "assessment_confidence": "high",
                    "evidence_status": "llm_assessed_not_verified",
                    "verification_status": "not_verified",
                    "assessment_source": "local_llm",
                    "metrics": {
                        # Keep the existing metrics unchanged.
                    },
                },
            },
        )

        self.assertEqual(state.frustration, 0.0)
        self.assertFalse(result["transition_applied"])

    def test_unestablished_metrics_do_not_change_state(self):
        state = AgentState()

        result = apply_assessed_experience(
            state,
            {
                "status": "assessed",
                "assessment": {
                    "assessment_confidence": "high",
                    "metrics": {
                        "frustration": "not_established",
                        "willingness_to_participate": "not_established",
                        "social_withdrawal": "not_established",
                    },
                },
            },
        )

        self.assertEqual(state.frustration, 0.0)
        self.assertEqual(state.social_participation, 0.5)
        self.assertFalse(result["transition_applied"])
    def test_low_social_withdrawal_does_not_increase_participation(self):
        state = AgentState()

        record = {
            "status": "assessed",
            "assessment": {
                "assessment_confidence": "moderate",
                "evidence_status": "llm_assessed_not_verified",
                "verification_status": "not_verified",
                "assessment_source": "local_llm",
                "metrics": {
                    "willingness_to_participate": "not_established",
                    "social_withdrawal": "0",
                },
            },
        }

        result = apply_assessed_experience(state, record)

        self.assertEqual(state.social_participation, 0.5)
        self.assertFalse(result["transition_applied"])

    def test_high_social_withdrawal_reduces_participation(self):
        state = AgentState()

        record = {
            "status": "assessed",
            "assessment": {
                "assessment_confidence": "moderate",
                "evidence_status": "llm_assessed_not_verified",
                "verification_status": "not_verified",
                "assessment_source": "local_llm",
                "metrics": {
                    "willingness_to_participate": "not_established",
                    "social_withdrawal": "4",
                },
            },
        }

        result = apply_assessed_experience(state, record)

        self.assertAlmostEqual(state.social_participation, 0.48)
        self.assertTrue(result["transition_applied"])

    def test_assessed_state_changes_respect_bounds(self):
        state = AgentState(frustration=0.99)

        apply_assessed_experience(
            state,
            {
                "status": "assessed",
                "assessment": {
                    "assessment_confidence": "high",
                    "evidence_status": "llm_assessed_not_verified",
                    "verification_status": "not_verified",
                    "assessment_source": "local_llm",
                    "metrics": {
                        "frustration": "4",
                    },
                },
            },
        )

        self.assertEqual(state.frustration, 1.0)
if __name__ == "__main__":
    unittest.main()
