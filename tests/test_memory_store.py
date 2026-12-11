import tempfile
import unittest

from pathlib import Path

from src.agents.memory_store import MemoryStore


class TestMemoryStore(unittest.TestCase):

    def test_record_and_retrieve_event(self):

        with tempfile.TemporaryDirectory() as temporary_folder:

            database = Path(temporary_folder) / "test_memory.db"
            memory = MemoryStore(database)

            memory.record_event(
                agent_id="PERSON-001",
                month=1,
                event_type="family_conversation",
                sender_id="FAMILY-001",
                recipient_id="PERSON-001",
                actual_message="I already told you.",
                agent_interpretation="My family is frustrated with me.",
                outcome="negative_communication",
                source_accuracy=None,
                emotional_appraisal="embarrassment"
            )

            history = memory.get_history("PERSON-001")

            self.assertEqual(len(history), 1)
            self.assertEqual(
                history[0]["actual_message"],
                "I already told you."
            )
            self.assertEqual(
                history[0]["agent_interpretation"],
                "My family is frustrated with me."
            )

    def test_history_survives_reopening_database(self):

        with tempfile.TemporaryDirectory() as temporary_folder:

            database = Path(temporary_folder) / "test_memory.db"

            first_memory = MemoryStore(database)

            first_memory.record_event(
                agent_id="PERSON-002",
                month=2,
                event_type="service_interaction",
                outcome="misdirected_information",
                actual_message="You need to contact another service."
            )

            second_memory = MemoryStore(database)
            history = second_memory.get_history("PERSON-002")

            self.assertEqual(len(history), 1)
            self.assertEqual(history[0]["month"], 2)

    def test_invalid_accuracy_is_rejected(self):

        with tempfile.TemporaryDirectory() as temporary_folder:

            memory = MemoryStore(
                Path(temporary_folder) / "test_memory.db"
            )

            with self.assertRaises(ValueError):
                memory.record_event(
                    agent_id="PERSON-003",
                    month=1,
                    event_type="information",
                    outcome="unknown",
                    source_accuracy=1.5
                )
    def test_interpretation_provenance_is_preserved(self):
        with tempfile.TemporaryDirectory() as temporary_folder:

            database = Path(temporary_folder) / "test_memory.db"
            memory = MemoryStore(database)

            provenance = {
                "source": "scenario_script",
                "evidence_status": "simulation_assumption",
                "verified": False,
            }

            memory.record_event(
                agent_id="PERSON-001",
                month=1,
                event_type="family_conversation",
                outcome="negative_communication",
                agent_interpretation="I felt excluded.",
                additional_details={
                    "interpretation_provenance": provenance,
                },
            )

            history = memory.get_history("PERSON-001")

            self.assertEqual(
                history[0]["additional_details"]["interpretation_provenance"],
                provenance,
            )
    def test_same_interaction_can_have_individual_perspectives(self):

        with tempfile.TemporaryDirectory() as temporary_folder:

            database = Path(temporary_folder) / "test_memory.db"
            memory = MemoryStore(database)

            interaction_id = "INTERACTION-001"

            memory.record_event(
                agent_id="PERSON-001",
                month=1,
                event_type="family_conversation",
                sender_id="FAMILY-001",
                recipient_id="PERSON-001",
                actual_message="A difficult family conversation.",
                agent_interpretation="I felt excluded.",
                outcome="negative_communication",
                additional_details={
                    "interaction_id": interaction_id,
                    "perspective": "recipient",
                },
            )

            memory.record_event(
                agent_id="FAMILY-001",
                month=1,
                event_type="family_conversation",
                sender_id="PERSON-001",
                recipient_id="FAMILY-001",
                actual_message="A difficult family conversation.",
                agent_interpretation="I thought the conversation was becoming frustrating.",
                outcome="negative_communication",
                additional_details={
                    "interaction_id": interaction_id,
                    "perspective": "recipient",
                },
            )

            person_history = memory.get_history("PERSON-001")
            family_history = memory.get_history("FAMILY-001")

            self.assertEqual(len(person_history), 1)
            self.assertEqual(len(family_history), 1)

            self.assertEqual(
                person_history[0]["additional_details"]["interaction_id"],
                family_history[0]["additional_details"]["interaction_id"],
            )

            self.assertNotEqual(
                person_history[0]["agent_interpretation"],
                family_history[0]["agent_interpretation"],
            )
if __name__ == "__main__":
    unittest.main()


class TestRelevantMemoryRetrieval(unittest.TestCase):

    def setUp(self):
        self.temporary_folder = tempfile.TemporaryDirectory()
        database = Path(self.temporary_folder.name) / "test_memory.db"
        self.memory = MemoryStore(database)

    def tearDown(self):
        self.temporary_folder.cleanup()

    def test_string_coded_communication_metrics_affect_retrieval(self):

        self.memory.record_event(
            agent_id="PERSON-009",
            month=2,
            event_type="communication_interaction",
            actual_message="Conversation with recorded difficulty.",
            outcome="neutral",
            additional_details={
                "communication_event_metrics": {
                    "communication_breakdown": "1",
                    "understanding_difficulty": "1",
                    "repetition_required": "0",
                    "clarification_required": "not_established",
                    "missed_information": "not_established",
                },
                "communication_event_metrics_evidence":
                    "simulation_recorded_events",
            },
        )

        result = self.memory.retrieve_relevant_history(
            agent_id="PERSON-009",
            current_time="2026-02-02T10:00:00",
            limit=1,
        )

        event = result["events"][0]

        self.assertEqual(
            event["score_breakdown"]["communication_difficulty"],
            1.0,
        )
        self.assertIn(
            "recorded_communication_difficulty",
            event["retrieval_reasons"],
        )

    def test_relevant_older_memory_can_outrank_recent_irrelevant_memory(self):

        self.memory.record_event(
            agent_id="PERSON-001",
            month=1,
            event_type="communication_interaction",
            sender_id="FAMILY-001",
            recipient_id="PERSON-001",
            actual_message="We discussed your hearing appointment.",
            outcome="communication_difficulty",
            additional_details={
                "occurred_at": "2026-01-01T10:00:00",
            },
        )

        self.memory.record_event(
            agent_id="PERSON-001",
            month=2,
            event_type="general_conversation",
            actual_message="We discussed gardening and the weather.",
            outcome="positive",
            additional_details={
                "occurred_at": "2026-02-01T10:00:00",
            },
        )

        result = self.memory.retrieve_relevant_history(
            agent_id="PERSON-001",
            other_agent_id="FAMILY-001",
            interaction_context={
                "topic": "hearing appointment",
            },
            current_time="2026-02-02T10:00:00",
            limit=1,
        )

        self.assertEqual(result["audit"]["candidate_count"], 2)
        self.assertEqual(result["audit"]["selected_count"], 1)
        self.assertEqual(
            result["events"][0]["actual_message"],
            "We discussed your hearing appointment.",
        )
        self.assertIn(
            "same_interaction_partner",
            result["events"][0]["retrieval_reasons"],
        )

    def test_unresolved_assessment_requires_moderate_confidence(self):

        for message, confidence in (
            ("Qualified unresolved assessment.", "moderate"),
            ("Low confidence unresolved assessment.", "low"),
        ):
            self.memory.record_event(
                agent_id="PERSON-010",
                month=2,
                event_type="communication_interaction",
                actual_message=message,
                outcome="neutral",
                additional_details={
                    "experience_assessment": {
                        "status": "assessed",
                        "assessment": {
                            "metrics": {
                                "unresolved_communication_need": "yes",
                            },
                            "assessment_confidence": confidence,
                            "evidence_status": "llm_assessed_not_verified",
                            "verification_status": "not_verified",
                            "assessment_source": "local_llm",
                        },
                    },
                },
            )

        result = self.memory.retrieve_relevant_history(
            agent_id="PERSON-010",
            limit=2,
        )

        scores = {
            event["actual_message"]: event["score_breakdown"][
                "potentially_unresolved"
            ]
            for event in result["events"]
        }

        self.assertEqual(
            scores["Qualified unresolved assessment."],
            2.0,
        )
        self.assertEqual(
            scores["Low confidence unresolved assessment."],
            0.0,
        )

    def test_recent_memory_receives_higher_recency_score(self):

        self.memory.record_event(
            agent_id="PERSON-005",
            month=1,
            event_type="general_conversation",
            actual_message="An earlier conversation.",
            outcome="neutral",
            additional_details={
                "occurred_at": "2026-01-01T10:00:00",
            },
        )

        self.memory.record_event(
            agent_id="PERSON-005",
            month=2,
            event_type="general_conversation",
            actual_message="A recent conversation.",
            outcome="neutral",
            additional_details={
                "occurred_at": "2026-02-01T10:00:00",
            },
        )

        result = self.memory.retrieve_relevant_history(
            agent_id="PERSON-005",
            current_time="2026-02-02T10:00:00",
            limit=2,
        )

        scores = {
            event["actual_message"]: event["retrieval_score"]
            for event in result["events"]
        }

        self.assertGreater(
            scores["A recent conversation."],
            scores["An earlier conversation."],
        )

    def test_timezone_aware_timestamps_are_compared_correctly(self):

        self.memory.record_event(
            agent_id="PERSON-006",
            month=2,
            event_type="general_conversation",
            actual_message="A timezone-aware conversation.",
            outcome="neutral",
            additional_details={
                "occurred_at": "2026-02-02T00:00:00+10:00",
            },
        )

        result = self.memory.retrieve_relevant_history(
            agent_id="PERSON-006",
            current_time="2026-02-01T14:00:00+00:00",
            limit=1,
        )

        event = result["events"][0]

        self.assertAlmostEqual(
            event["score_breakdown"]["recency"],
            3.0,
        )

    def test_future_dated_memory_receives_no_recency_bonus(self):

        self.memory.record_event(
            agent_id="PERSON-007",
            month=2,
            event_type="general_conversation",
            actual_message="A future-dated conversation.",
            outcome="neutral",
            additional_details={
                "occurred_at": "2026-02-03T10:00:00",
            },
        )

        result = self.memory.retrieve_relevant_history(
            agent_id="PERSON-007",
            current_time="2026-02-02T10:00:00",
            limit=1,
        )

        event = result["events"][0]

        self.assertEqual(
            event["score_breakdown"]["recency"],
            0.0,
        )

        self.assertNotIn(
            "recent_memory",
            event["retrieval_reasons"],
        )

    def test_score_breakdown_matches_total_retrieval_score(self):

        self.memory.record_event(
            agent_id="PERSON-008",
            month=2,
            event_type="family_conversation",
            sender_id="FAMILY-001",
            recipient_id="PERSON-008",
            actual_message="A recent family conversation.",
            outcome="neutral",
            additional_details={
                "occurred_at": "2026-02-01T10:00:00",
            },
        )

        result = self.memory.retrieve_relevant_history(
            agent_id="PERSON-008",
            other_agent_id="FAMILY-001",
            current_time="2026-02-02T10:00:00",
            limit=1,
        )

        event = result["events"][0]
        breakdown = event["score_breakdown"]

        calculated_total = sum(
            value
            for key, value in breakdown.items()
            if key != "total"
        )

        self.assertAlmostEqual(
            round(calculated_total, 2),
            event["retrieval_score"],
        )

        self.assertAlmostEqual(
            breakdown["total"],
            event["retrieval_score"],
        )

    def test_retrieval_respects_limit_and_preserves_stored_history(self):

        for month in range(1, 5):
            self.memory.record_event(
                agent_id="PERSON-002",
                month=month,
                event_type="general_conversation",
                actual_message=f"Conversation {month}",
                outcome="neutral",
            )

        original_history = self.memory.get_history("PERSON-002")

        result = self.memory.retrieve_relevant_history(
            agent_id="PERSON-002",
            current_time="2026-04-01T10:00:00",
            limit=2,
        )

        self.assertEqual(len(result["events"]), 2)
        self.assertEqual(result["audit"]["candidate_count"], 4)
        self.assertEqual(result["audit"]["evaluated_count"], 4)
        self.assertEqual(result["audit"]["selected_count"], 2)
        self.assertEqual(len(result["audit"]["selected_event_ids"]), 2)
        self.assertEqual(result["audit"]["limit"], 2)
        self.assertEqual(
            result["audit"]["selection_method"],
            "relevance_ranked",
        )
        self.assertIn(
            "scoring_parameters",
            result["audit"],
        )

        self.assertEqual(
            self.memory.get_history("PERSON-002"),
            original_history,
        )

        for event in self.memory.get_history("PERSON-002"):
            self.assertNotIn("retrieval_score", event)
            self.assertNotIn("retrieval_reasons", event)

    def test_retrieval_does_not_include_another_agents_memories(self):

        self.memory.record_event(
            agent_id="PERSON-003",
            month=1,
            event_type="general_conversation",
            actual_message="Personal conversation.",
            outcome="neutral",
        )

        self.memory.record_event(
            agent_id="PERSON-004",
            month=1,
            event_type="general_conversation",
            actual_message="Another person's conversation.",
            outcome="neutral",
        )

        result = self.memory.retrieve_relevant_history(
            agent_id="PERSON-003",
        )

        self.assertEqual(result["audit"]["candidate_count"], 1)
        self.assertEqual(
            result["events"][0]["actual_message"],
            "Personal conversation.",
        )


if __name__ == "__main__":
    unittest.main()
