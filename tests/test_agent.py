import unittest
from pathlib import Path

from src.agents.agent import (
    Agent,
    AgentProfile,
    AgentState,
    AgentCommunicationProfile,
)
from src.communication.vocabulary import CommunicationVocabulary


PROJECT_ROOT = Path(__file__).resolve().parents[1]

VOCABULARY_PATH = (
    PROJECT_ROOT / "config" / "communication_vocabulary.json"
)


class TestAgent(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.vocabulary = CommunicationVocabulary.from_file(
            VOCABULARY_PATH
        )

    def test_create_agent(self):
        profile = AgentProfile(
            age_group="working_age_adult",
            hearing_profile="moderate",
            geography="regional",
            role="community_member",
            communication_profile=AgentCommunicationProfile(
                spoken_preferences=["face_to_face"],
                environmental_preferences=["quiet_environment"],
            ),
        )

        agent = Agent(
            agent_id="PERSON-001",
            profile=profile
        )

        agent.validate(self.vocabulary)

        self.assertEqual(agent.agent_id, "PERSON-001")
        self.assertEqual(agent.profile.hearing_profile, "moderate")
        self.assertEqual(agent.state.social_participation, 0.5)

    def test_empty_communication_profile_is_valid(self):
        profile = AgentCommunicationProfile()

        self.assertTrue(profile.validate(self.vocabulary))

    def test_valid_vocabulary_identifiers_are_accepted(self):
        profile = AgentCommunicationProfile(
            modalities=["spoken_communication"],
            spoken_preferences=["face_to_face"],
            environmental_preferences=["quiet_environment"],
        )

        self.assertTrue(profile.validate(self.vocabulary))

    def test_identifier_from_wrong_domain_is_rejected(self):
        profile = AgentCommunicationProfile(
            modalities=["quiet_environment"]
        )

        with self.assertRaises(ValueError):
            profile.validate(self.vocabulary)

    def test_unknown_identifier_is_rejected(self):
        profile = AgentCommunicationProfile(
            modalities=["unknown_communication_method"]
        )

        with self.assertRaises(ValueError):
            profile.validate(self.vocabulary)

    def test_duplicate_identifier_is_rejected(self):
        profile = AgentCommunicationProfile(
            modalities=[
                "spoken_communication",
                "spoken_communication",
            ]
        )

        with self.assertRaises(ValueError):
            profile.validate(self.vocabulary)

    def test_personality_and_agency_defaults(self):
        profile = AgentProfile(
            age_group="working_age_adult",
            hearing_profile="normal",
            geography="metropolitan",
        )

        fields = (
            "extraversion",
            "agreeableness",
            "conscientiousness",
            "emotional_stability",
            "openness_to_experience",
            "personal_agency",
        )

        for name in fields:
            with self.subTest(characteristic=name):
                self.assertEqual(getattr(profile, name), 0.5)

        self.assertTrue(profile.validate(self.vocabulary))

    def test_personality_and_agency_boundary_values_are_valid(self):
        profile = AgentProfile(
            age_group="working_age_adult",
            hearing_profile="normal",
            geography="metropolitan",
            extraversion=0.0,
            agreeableness=1.0,
            conscientiousness=0.0,
            emotional_stability=1.0,
            openness_to_experience=0.0,
            personal_agency=1.0,
        )

        self.assertTrue(profile.validate(self.vocabulary))

    def test_invalid_personality_and_agency_values_are_rejected(self):
        fields = (
            "extraversion",
            "agreeableness",
            "conscientiousness",
            "emotional_stability",
            "openness_to_experience",
            "personal_agency",
        )

        invalid_values = (
            -0.1,
            1.1,
            "0.5",
            True,
            float("nan"),
            float("inf"),
            float("-inf"),
        )

        for name in fields:
            for value in invalid_values:
                with self.subTest(characteristic=name, value=value):
                    profile = AgentProfile(
                        age_group="working_age_adult",
                        hearing_profile="normal",
                        geography="metropolitan",
                    )
                    setattr(profile, name, value)

                    with self.assertRaises(ValueError):
                        profile.validate(self.vocabulary)

    def test_agent_summary_includes_personality_and_agency(self):
        profile = AgentProfile(
            age_group="working_age_adult",
            hearing_profile="normal",
            geography="metropolitan",
            extraversion=0.1,
            agreeableness=0.2,
            conscientiousness=0.3,
            emotional_stability=0.4,
            openness_to_experience=0.6,
            personal_agency=0.7,
        )
        agent = Agent(agent_id="PERSON-003", profile=profile)

        summary = agent.summary()

        self.assertEqual(summary["extraversion"], 0.1)
        self.assertEqual(summary["agreeableness"], 0.2)
        self.assertEqual(summary["conscientiousness"], 0.3)
        self.assertEqual(summary["emotional_stability"], 0.4)
        self.assertEqual(summary["openness_to_experience"], 0.6)
        self.assertEqual(summary["personal_agency"], 0.7)

    def test_invalid_state_is_rejected(self):
        state = AgentState(social_participation=1.5)

        with self.assertRaises(ValueError):
            state.validate()

    def test_agent_summary(self):
        agent = Agent(
            agent_id="PERSON-002",
            profile=AgentProfile(
                age_group="older_adult",
                hearing_profile="severe",
                geography="remote_very_remote",
                communication_profile=AgentCommunicationProfile(
                    modalities=["spoken_communication"],
                ),
            )
        )

        summary = agent.summary()

        self.assertEqual(summary["agent_id"], "PERSON-002")
        self.assertEqual(summary["geography"], "remote_very_remote")
        self.assertEqual(
            summary["communication_profile"]["modalities"],
            ["spoken_communication"],
        )


if __name__ == "__main__":
    unittest.main()
