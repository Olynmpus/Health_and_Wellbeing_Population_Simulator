import random
import unittest

from src.agents.agent import Agent, AgentProfile, AgentState
from src.agents.relationships import SocialRelationship
from src.behaviour.decision_model import choose_action


class TestDecisionModel(unittest.TestCase):

    def setUp(self):
        self.agent = Agent(
            agent_id="PERSON-001",
            profile=AgentProfile(
                age_group="working_age_adult",
                hearing_profile="moderate",
                geography="regional",
            ),
            state=AgentState(),
        )

        self.relationship = SocialRelationship(
            agent_id="PERSON-001",
            contact_id="PERSON-002",
            relationship_type="friend",
        )

    def test_understood_comprehension_prevents_clarification(self):
        result = choose_action(
            self.agent,
            ["attempt_clarification", "do_nothing"],
            context="clarification",
            communication_context={
                "comprehension_assessment": "understood",
            },
            rng=random.Random(42),
        )

        self.assertEqual(
            result["probabilities"]["attempt_clarification"],
            0.0,
        )
        self.assertEqual(
            result["probabilities"]["do_nothing"],
            1.0,
        )
        self.assertEqual(result["action"], "do_nothing")

    def test_extraversion_influences_initiation_probability(self):
        actions = ["initiate_conversation", "do_nothing"]

        self.agent.profile.extraversion = 0.1
        lower = choose_action(
            self.agent, actions, context="initiation"
        )

        self.agent.profile.extraversion = 0.9
        higher = choose_action(
            self.agent, actions, context="initiation"
        )

        self.assertGreater(
            higher["probabilities"]["initiate_conversation"],
            lower["probabilities"]["initiate_conversation"],
        )

    def test_personal_agency_influences_initiation_probability(self):
        actions = ["initiate_conversation", "do_nothing"]

        self.agent.profile.personal_agency = 0.1
        lower = choose_action(
            self.agent, actions, context="initiation"
        )

        self.agent.profile.personal_agency = 0.9
        higher = choose_action(
            self.agent, actions, context="initiation"
        )

        self.assertGreater(
            higher["probabilities"]["initiate_conversation"],
            lower["probabilities"]["initiate_conversation"],
        )

    def test_personal_agency_influences_clarification_probability(self):
        actions = ["attempt_clarification", "do_nothing"]

        self.agent.profile.personal_agency = 0.1
        lower = choose_action(
            self.agent, actions, context="clarification"
        )

        self.agent.profile.personal_agency = 0.9
        higher = choose_action(
            self.agent, actions, context="clarification"
        )

        self.assertGreater(
            higher["probabilities"]["attempt_clarification"],
            lower["probabilities"]["attempt_clarification"],
        )

    def test_emotional_stability_modifies_frustration_effect_on_withdrawal(self):
        actions = ["withdraw", "do_nothing"]
        self.agent.state.frustration = 0.8

        self.agent.profile.emotional_stability = 0.1
        lower = choose_action(
            self.agent, actions, context="response"
        )

        self.agent.profile.emotional_stability = 0.9
        higher = choose_action(
            self.agent, actions, context="response"
        )

        self.assertGreater(
            lower["probabilities"]["withdraw"],
            higher["probabilities"]["withdraw"],
        )

    def test_personality_values_are_included_in_decision_basis(self):
        result = choose_action(
            self.agent,
            ["initiate_conversation", "do_nothing"],
            context="initiation",
        )

        basis = result["decision_basis"]

        self.assertEqual(basis["extraversion"], 0.5)
        self.assertEqual(basis["personal_agency"], 0.5)
        self.assertEqual(basis["emotional_stability"], 0.5)
    def test_comprehension_influences_clarification_decision(self):
        actions = ["attempt_clarification", "do_nothing"]

        baseline = choose_action(
            self.agent,
            actions,
            context="clarification",
            rng=random.Random(42),
        )

        misunderstood = choose_action(
            self.agent,
            actions,
            context="clarification",
            communication_context={
                "comprehension_assessment": "misunderstood",
            },
            rng=random.Random(42),
        )

        unknown = choose_action(
            self.agent,
            actions,
            context="clarification",
            communication_context={
                "comprehension_assessment": "not_established",
            },
            rng=random.Random(42),
        )

        self.assertGreater(
            misunderstood["probabilities"]["attempt_clarification"],
            baseline["probabilities"]["attempt_clarification"],
        )

        self.assertEqual(
            unknown["probabilities"],
            baseline["probabilities"],
        )

    def test_misunderstanding_favours_rephrasing_over_repeating(self):
        actions = [
            "repeat_information",
            "rephrase_information",
            "provide_written_information",
            "decline_repair",
            "do_nothing",
        ]

        baseline = choose_action(
            self.agent,
            actions,
            self.relationship,
            random.Random(42),
            context="repair",
        )

        misunderstood = choose_action(
            self.agent,
            actions,
            self.relationship,
            random.Random(42),
            context="repair",
            communication_context={
                "comprehension_assessment": "misunderstood",
            },
        )

        baseline_ratio = (
            baseline["probabilities"]["rephrase_information"]
            / baseline["probabilities"]["repeat_information"]
        )
        misunderstood_ratio = (
            misunderstood["probabilities"]["rephrase_information"]
            / misunderstood["probabilities"]["repeat_information"]
        )

        self.assertGreater(misunderstood_ratio, baseline_ratio)

    def test_partial_understanding_increases_rephrasing_probability(self):
        actions = [
            "repeat_information",
            "rephrase_information",
            "provide_written_information",
            "decline_repair",
            "do_nothing",
        ]

        baseline = choose_action(
            self.agent,
            actions,
            self.relationship,
            random.Random(42),
            context="repair",
        )

        partially_understood = choose_action(
            self.agent,
            actions,
            self.relationship,
            random.Random(42),
            context="repair",
            communication_context={
                "comprehension_assessment": "partially_understood",
            },
        )

        self.assertGreater(
            partially_understood["probabilities"]["rephrase_information"],
            baseline["probabilities"]["rephrase_information"],
        )

    def test_unknown_comprehension_does_not_bias_repair_decision(self):
        actions = [
            "repeat_information",
            "rephrase_information",
            "provide_written_information",
            "decline_repair",
            "do_nothing",
        ]

        baseline = choose_action(
            self.agent,
            actions,
            self.relationship,
            random.Random(42),
            context="repair",
        )

        unknown = choose_action(
            self.agent,
            actions,
            self.relationship,
            random.Random(42),
            context="repair",
            communication_context={
                "comprehension_assessment": "not_established",
            },
        )

        self.assertEqual(
            unknown["probabilities"],
            baseline["probabilities"],
        )

    def test_missing_comprehension_context_remains_valid(self):
        actions = [
            "repeat_information",
            "rephrase_information",
            "provide_written_information",
            "decline_repair",
            "do_nothing",
        ]

        result = choose_action(
            self.agent,
            actions,
            self.relationship,
            random.Random(42),
            context="repair",
        )

        self.assertIn(result["action"], actions)
        self.assertAlmostEqual(
            sum(result["probabilities"].values()),
            1.0,
        )

    def test_repair_probabilities_sum_to_one_after_comprehension_adjustment(self):
        actions = [
            "repeat_information",
            "rephrase_information",
            "provide_written_information",
            "decline_repair",
            "do_nothing",
        ]

        result = choose_action(
            self.agent,
            actions,
            self.relationship,
            random.Random(42),
            context="repair",
            communication_context={
                "comprehension_assessment": "misunderstood",
            },
        )

        self.assertAlmostEqual(
            sum(result["probabilities"].values()),
            1.0,
        )

    def test_decision_is_reproducible_with_same_seed(self):
        actions = [
            "initiate_conversation",
            "withdraw",
            "do_nothing",
        ]

        first = choose_action(
            self.agent, actions, self.relationship,
            random.Random(42),
        )
        second = choose_action(
            self.agent, actions, self.relationship,
            random.Random(42),
        )

        self.assertEqual(first, second)

    def test_probabilities_sum_to_one(self):
        result = choose_action(
            self.agent,
            ["initiate_conversation", "withdraw", "seek_help"],
            self.relationship,
            random.Random(42),
        )

        self.assertAlmostEqual(
            sum(result["probabilities"].values()), 1.0
        )

    def test_higher_confidence_increases_initiation_probability(self):
        actions = ["initiate_conversation", "withdraw"]

        baseline = choose_action(
            self.agent, actions, self.relationship,
            random.Random(42),
        )

        self.agent.state.communication_confidence = 0.9

        confident = choose_action(
            self.agent, actions, self.relationship,
            random.Random(42),
        )

        self.assertGreater(
            confident["probabilities"]["initiate_conversation"],
            baseline["probabilities"]["initiate_conversation"],
        )

    def test_relationship_support_influences_decision(self):
        actions = ["continue_interaction", "withdraw"]

        baseline = choose_action(
            self.agent, actions, self.relationship,
            random.Random(42),
        )

        self.relationship.perceived_support = 0.9

        supported = choose_action(
            self.agent, actions, self.relationship,
            random.Random(42),
        )

        self.assertGreater(
            supported["probabilities"]["continue_interaction"],
            baseline["probabilities"]["continue_interaction"],
        )

    def test_unknown_action_is_rejected(self):
        with self.assertRaises(ValueError):
            choose_action(
                self.agent,
                ["invented_action"],
                rng=random.Random(42),
            )

    def test_empty_action_list_is_rejected(self):
        with self.assertRaises(ValueError):
            choose_action(self.agent, [])

if __name__ == "__main__":
    unittest.main()


class TestDecisionContexts(unittest.TestCase):

    def setUp(self):
        self.agent = Agent(
            agent_id="PERSON-001",
            profile=AgentProfile(
                age_group="working_age_adult",
                hearing_profile="moderate",
                geography="regional",
            ),
            state=AgentState(),
        )

    def test_initiation_context_restricts_actions(self):
        actions = [
            "initiate_conversation",
            "avoid_interaction",
            "do_nothing",
        ]

        result = choose_action(
            self.agent, actions,
            context="initiation",
            rng=random.Random(42),
        )

        self.assertIn(result["action"], actions)

    def test_response_context_restricts_actions(self):
        actions = [
            "continue_interaction",
            "withdraw",
            "do_nothing",
        ]

        result = choose_action(
            self.agent, actions,
            context="response",
            rng=random.Random(42),
        )

        self.assertIn(result["action"], actions)

    def test_repair_context_restricts_actions(self):
        actions = [
            "repeat_information",
            "rephrase_information",
            "provide_written_information",
            "decline_repair",
            "do_nothing",
        ]

        result = choose_action(
            self.agent, actions,
            context="repair",
            rng=random.Random(42),
        )

        self.assertIn(result["action"], actions)

    def test_invalid_context_is_rejected(self):
        with self.assertRaises(ValueError):
            choose_action(
                self.agent,
                ["do_nothing"],
                context="invalid",
            )

    def test_action_from_wrong_context_is_rejected(self):
        with self.assertRaises(ValueError):
            choose_action(
                self.agent,
                ["withdraw"],
                context="initiation",
            )
    def test_comprehension_influences_response_decision(self):
        actions = ["continue_interaction", "withdraw"]

        understood = choose_action(
            self.agent,
            actions,
            context="response",
            communication_context={
                "comprehension_assessment": "understood",
            },
            rng=random.Random(42),
        )

        misunderstood = choose_action(
            self.agent,
            actions,
            context="response",
            communication_context={
                "comprehension_assessment": "misunderstood",
            },
            rng=random.Random(42),
        )

        self.assertGreater(
            understood["probabilities"]["continue_interaction"],
            misunderstood["probabilities"]["continue_interaction"],
        )
    def test_clarification_context_restricts_actions(self):
        actions = [
            "attempt_clarification",
            "do_nothing",
        ]

        result = choose_action(
            self.agent,
            actions,
            context="clarification",
            rng=random.Random(42),
        )

        self.assertIn(result["action"], actions)
