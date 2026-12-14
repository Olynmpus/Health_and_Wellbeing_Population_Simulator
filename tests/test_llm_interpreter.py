import json
import subprocess
import unittest
import math
import os
from unittest.mock import patch, MagicMock

from src.behaviour.llm_interpreter import (
    LLM_ASSESSMENT_METRICS,
    interpret_interaction,
    generate_message,
    interpret_recipient_message,
    assess_communication_experience,
)

from src.behaviour.llm_interpreter import (
    _resolve_ollama_executable,
)

def _mock_ollama_http_response(response_text):
    """Build a mocked response from the Ollama HTTP generate API."""
    http_response = MagicMock()
    http_response.__enter__.return_value = http_response
    http_response.read.return_value = json.dumps(
        {"response": response_text}
    ).encode("utf-8")
    return http_response


class TestOllamaExecutableResolution(unittest.TestCase):

    def test_uses_environment_override(self):
        with patch.dict(
            os.environ,
            {"OLLAMA_EXECUTABLE": "/custom/path/ollama"},
        ):
            result = _resolve_ollama_executable()

        self.assertEqual(result, "/custom/path/ollama")

    def test_discovers_ollama_from_path(self):
        with patch.dict(os.environ, {}, clear=True):
            with patch(
                "src.behaviour.llm_interpreter.shutil.which",
                side_effect=lambda name: (
                    "/usr/bin/ollama" if name == "ollama" else None
                ),
            ):
                result = _resolve_ollama_executable()

        self.assertEqual(result, "/usr/bin/ollama")

    def test_discovers_windows_executable_from_path(self):
        with patch.dict(os.environ, {}, clear=True):
            with patch(
                "src.behaviour.llm_interpreter.shutil.which",
                side_effect=lambda name: (
                    "/mnt/c/ollama.exe" if name == "ollama.exe" else None
                ),
            ):
                result = _resolve_ollama_executable()

        self.assertEqual(result, "/mnt/c/ollama.exe")

    def test_falls_back_to_command_name_when_not_installed(self):
        with patch.dict(os.environ, {}, clear=True):
            with patch(
                "src.behaviour.llm_interpreter.shutil.which",
                return_value=None,
            ):
                result = _resolve_ollama_executable()

        self.assertEqual(result, "ollama")

class TestLLMInterpreter(unittest.TestCase):

    def test_valid_response(self):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps({
            "interpretation": "The conversation was difficult to follow."
        })
        mock_result.stderr = ""

        with patch(
            "src.behaviour.llm_interpreter.subprocess.run",
            return_value=mock_result,
        ):
            result = interpret_interaction(
                "PERSON-001",
                {"event": "family conversation"},
            )

        self.assertEqual(result.status, "generated")
        self.assertEqual(
            result.text,
            "The conversation was difficult to follow.",
        )
        self.assertEqual(result.model, "qwen3:1.7b")
        self.assertIsNone(result.error)

    def test_timeout(self):
        with patch(
            "src.behaviour.llm_interpreter.subprocess.run",
            side_effect=subprocess.TimeoutExpired("ollama", 60),
        ):
            result = interpret_interaction(
                "PERSON-001",
                {"event": "family conversation"},
            )

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error, "timeout")
        self.assertIsNone(result.text)

    def test_invalid_json(self):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "not valid json"
        mock_result.stderr = ""

        with patch(
            "src.behaviour.llm_interpreter.subprocess.run",
            return_value=mock_result,
        ):
            result = interpret_interaction(
                "PERSON-001",
                {"event": "family conversation"},
            )

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error, "invalid_json_response")

    def test_ollama_execution_failure(self):
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stdout = ""
        mock_result.stderr = "Model unavailable"

        with patch(
            "src.behaviour.llm_interpreter.subprocess.run",
            return_value=mock_result,
        ):
            result = interpret_interaction(
                "PERSON-001",
                {"event": "family conversation"},
            )

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error, "Model unavailable")

    def test_invalid_agent_id_rejected(self):
        with self.assertRaises(ValueError):
            interpret_interaction(
                "",
                {"event": "family conversation"},
            )

    def test_invalid_context_rejected(self):
        with self.assertRaises(ValueError):
            interpret_interaction(
                "PERSON-001",
                "family conversation",
            )

    def test_invalid_model_rejected(self):
        with self.assertRaises(ValueError):
            interpret_interaction(
                "PERSON-001",
                {"event": "family conversation"},
                model=" ",
            )

    def test_invalid_timeout_rejected(self):
        for timeout in (0, -1, True):
            with self.subTest(timeout=timeout):
                with self.assertRaises(ValueError):
                    interpret_interaction(
                        "PERSON-001",
                        {"event": "family conversation"},
                        timeout=timeout,
                    )

    def test_invalid_response_structure(self):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps(["unexpected", "list"])
        mock_result.stderr = ""

        with patch(
            "src.behaviour.llm_interpreter.subprocess.run",
            return_value=mock_result,
        ):
            result = interpret_interaction(
                "PERSON-001",
                {"event": "family conversation"},
            )

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error, "invalid_response_structure")

    def test_missing_interpretation(self):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps({"other": "value"})
        mock_result.stderr = ""

        with patch(
            "src.behaviour.llm_interpreter.subprocess.run",
            return_value=mock_result,
        ):
            result = interpret_interaction(
                "PERSON-001",
                {"event": "family conversation"},
            )

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error, "missing_interpretation")

    def test_unserializable_context(self):
        result = interpret_interaction(
            "PERSON-001",
            {"event": {"unsupported", "set"}},
        )

        self.assertEqual(result.status, "failed")
        self.assertEqual(
            result.error,
            "context_serialization_failed",
        )
        self.assertIsNone(result.text)

    def test_generate_message_timeout(self):
        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            side_effect=TimeoutError,
        ):
            result = generate_message(
                "PERSON-001",
                {"situation": "family conversation"},
            )

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error, "timeout")
        self.assertIsNone(result.text)

    def test_generate_message_invalid_json(self):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "not valid json"
        mock_result.stderr = ""

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(mock_result.stdout),
        ):
            result = generate_message(
                "PERSON-001",
                {"situation": "family conversation"},
            )

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error, "invalid_json_response")

    def test_generate_message_missing_message(self):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps({"other": "value"})
        mock_result.stderr = ""

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(mock_result.stdout),
        ):
            result = generate_message(
                "PERSON-001",
                {"situation": "family conversation"},
            )

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error, "missing_message")

    def test_generate_message_valid_response(self):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps({
            "message": "I've been having difficulty following conversations."
        })
        mock_result.stderr = ""

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(mock_result.stdout),
        ):
            result = generate_message(
                "PERSON-001",
                {"situation": "family conversation"},
            )

        self.assertEqual(result.status, "generated")
        self.assertEqual(
            result.text,
            "I've been having difficulty following conversations.",
        )
        self.assertEqual(result.model, "qwen3:1.7b")
        self.assertIsNone(result.error)

    def test_recipient_interpretation_valid_response(self):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps({
            "perceived_message": "The speaker is having difficulty.",
            "interpretation": "They may be asking for understanding.",
            "comprehension_assessment": "understood",
        })
        mock_result.stderr = ""

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(mock_result.stdout),
        ):
            result = interpret_recipient_message(
                "PERSON-002",
                "I've been having difficulty following conversations.",
                {"situation": "family conversation"},
            )

        self.assertEqual(result.status, "interpreted")
        self.assertEqual(
            result.perceived_message,
            "The speaker is having difficulty.",
        )
        self.assertEqual(
            result.interpretation,
            "They may be asking for understanding.",
        )
        self.assertEqual(result.comprehension_assessment, "understood")
        self.assertEqual(result.model, "qwen3:1.7b")
        self.assertIsNone(result.error)

    def test_recipient_interpretation_rejects_invalid_comprehension(self):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps({
            "perceived_message": "The speaker needs help.",
            "interpretation": "They are asking for assistance.",
            "comprehension_assessment": "certain",
        })
        mock_result.stderr = ""

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(mock_result.stdout),
        ):
            result = interpret_recipient_message(
                "PERSON-002",
                "I've been having difficulty following conversations.",
                {"situation": "family conversation"},
            )

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error, "invalid_interpretation_fields")
        self.assertIsNone(result.comprehension_assessment)

    def test_recipient_interpretation_allows_not_established(self):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps({
            "perceived_message": "The speaker said something about conversations.",
            "interpretation": "The intended meaning is unclear.",
            "comprehension_assessment": "not_established",
        })
        mock_result.stderr = ""

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(mock_result.stdout),
        ):
            result = interpret_recipient_message(
                "PERSON-002",
                "I've been having difficulty following conversations.",
                {"situation": "family conversation"},
            )

        self.assertEqual(result.status, "interpreted")
        self.assertEqual(
            result.comprehension_assessment,
            "not_established",
        )

    def test_recipient_interpretation_uses_required_json_schema(self):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps({
            "perceived_message": "The message was perceived.",
            "interpretation": "The recipient understood the message.",
            "comprehension_assessment": "understood",
        })
        mock_result.stderr = ""

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(mock_result.stdout),
        ) as mock_run:
            result = interpret_recipient_message(
                "PERSON-002",
                "Hello, how are you?",
                {"situation": "family conversation"},
            )

        self.assertEqual(result.status, "interpreted")

        request = mock_run.call_args.args[0]
        payload = json.loads(request.data.decode("utf-8"))
        schema = payload["format"]

        self.assertEqual(schema["type"], "object")
        self.assertEqual(
            schema["required"],
            [
                "perceived_message",
                "interpretation",
                "comprehension_assessment",
            ],
        )
        self.assertFalse(schema["additionalProperties"])
        self.assertEqual(
            schema["properties"]["comprehension_assessment"]["enum"],
            [
                "understood",
                "partially_understood",
                "misunderstood",
                "not_established",
            ],
        )

class TestCommunicationExperienceAssessment(unittest.TestCase):

    def test_event_metrics_are_not_assessed_by_llm(self):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps(
            self.valid_assessment_response()
        )
        mock_result.stderr = ""

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(mock_result.stdout),
        ) as mock_run:
            result = assess_communication_experience(
                "PERSON-001",
                {"situation": "family conversation"},
                {"messages": ["Hello", "Hi"]},
            )

        self.assertEqual(result.status, "assessed")

        for metric in (
            "communication_breakdown",
            "understanding_difficulty",
            "repetition_required",
            "clarification_required",
            "conversational_repair",
            "missed_information",
            "concentration_demand",
        ):
            self.assertEqual(
                result.assessment["metrics"][metric],
                "not_established",
            )

        request = mock_run.call_args.args[0]
        payload = json.loads(request.data.decode("utf-8"))
        prompt = payload["prompt"]

        for metric in (
            "communication_breakdown",
            "repetition_required",
            "missed_information",
        ):
            self.assertNotIn(metric, prompt)

    def test_prompt_defines_participation_metrics_and_evidence(self):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps(
            self.valid_assessment_response()
        )
        mock_result.stderr = ""

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(mock_result.stdout),
        ) as mock_run:
            result = assess_communication_experience(
                "PERSON-001",
                {"situation": "family conversation"},
                {"messages": ["Hello", "Hi"]},
            )

        self.assertEqual(result.status, "assessed")

        request = mock_run.call_args.args[0]
        payload = json.loads(request.data.decode("utf-8"))
        prompt = payload["prompt"]

        self.assertIn("willingness_to_participate", prompt)
        self.assertIn("social_withdrawal", prompt)
        self.assertIn("A low score does not establish positive willingness", prompt)
        self.assertIn("Use not_established when the available evidence", prompt)
        self.assertIn("general social participation outside that interaction", prompt)

    def test_recipient_interpretation_uses_required_json_schema(self):
        mock_result = MagicMock()
        mock_result.stdout = json.dumps({
            "perceived_message": "The message was perceived.",
            "interpretation": "The recipient understood the message.",
            "comprehension_assessment": "understood",
        })
        mock_result.stderr = ""

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(mock_result.stdout),
        ) as mock_run:
            result = interpret_recipient_message(
                "PERSON-002",
                "Hello, how are you?",
                {"situation": "family conversation"},
            )

        self.assertEqual(result.status, "interpreted")

        request = mock_run.call_args.args[0]
        payload = json.loads(request.data.decode("utf-8"))
        schema = payload["format"]

        self.assertEqual(schema["type"], "object")
        self.assertEqual(
            schema["required"],
            [
                "perceived_message",
                "interpretation",
                "comprehension_assessment",
            ],
        )
        self.assertFalse(schema["additionalProperties"])
        self.assertEqual(
            schema["properties"]["comprehension_assessment"]["enum"],
            [
                "understood",
                "partially_understood",
                "misunderstood",
                "not_established",
            ],
        )

    def test_normalises_integer_ordinal_values(self):
        response = self.valid_assessment_response()
        response["metrics"]["listening_effort"] = 2
        response["metrics"]["frustration"] = 1

        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps(response)
        mock_result.stderr = ""

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(mock_result.stdout),
        ):
            result = assess_communication_experience(
                "PERSON-001", {}, {"messages": ["Hello"]}
            )

        self.assertEqual(result.status, "assessed")
        self.assertEqual(
            result.assessment["metrics"]["listening_effort"], "2"
        )
        self.assertEqual(
            result.assessment["metrics"]["frustration"], "1"
        )

    def test_decimal_ordinal_value_becomes_not_established(self):
        response = self.valid_assessment_response()
        response["metrics"]["communication_confidence"] = 0.5

        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps(response)
        mock_result.stderr = ""

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(mock_result.stdout),
        ):
            result = assess_communication_experience(
                "PERSON-001", {}, {"messages": ["Hello"]}
            )

        self.assertEqual(result.status, "assessed")
        self.assertEqual(
            result.assessment["metrics"]["communication_confidence"],
            "not_established",
        )

    def test_unverified_categorical_outcomes_are_forced_to_not_established(self):
        response = self.valid_assessment_response()
        response["metrics"]["participation_disruption"] = "no"
        response["metrics"]["goal_achievement"] = "partially_achieved"

        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps(response)
        mock_result.stderr = ""

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(mock_result.stdout),
        ):
            result = assess_communication_experience(
                "PERSON-001", {}, {"messages": ["Hello"]}
            )

        self.assertEqual(result.status, "assessed")
        self.assertEqual(
            result.assessment["metrics"]["participation_disruption"],
            "not_established",
        )
        self.assertEqual(
            result.assessment["metrics"]["goal_achievement"],
            "not_established",
        )

    def valid_assessment_response(self):
        metric_names = list(LLM_ASSESSMENT_METRICS)

        return {
            "metrics": {
                name: "not_established"
                for name in metric_names
            },
            "evidence": "Insufficient evidence to assess subjective experience.",
            "assessment_confidence": "low",
        }

    def test_valid_assessment_response(self):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps(
            self.valid_assessment_response()
        )
        mock_result.stderr = ""

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(mock_result.stdout),
        ):
            result = assess_communication_experience(
                "PERSON-001",
                {"situation": "family conversation"},
                {"messages": ["Hello", "Hi"]},
            )

        self.assertEqual(result.status, "assessed")
        self.assertEqual(
            result.assessment["evidence_status"],
            "llm_assessed_not_verified",
        )
        self.assertEqual(
            result.assessment["verification_status"],
            "not_verified",
        )
        self.assertTrue(
            all(
                value == "not_established"
                for value in result.assessment["metrics"].values()
            )
        )

    def test_rejects_invalid_metric_value(self):
        response = self.valid_assessment_response()
        response["metrics"]["listening_effort"] = "extreme"

        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps(response)
        mock_result.stderr = ""

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(mock_result.stdout),
        ):
            result = assess_communication_experience(
                "PERSON-001",
                {},
                {"messages": ["Hello"]},
            )

        self.assertEqual(result.status, "failed")
        self.assertEqual(
            result.error,
            "invalid_assessment_value: listening_effort='extreme'",
        )

    def test_rejects_non_string_metric_value(self):
        response = self.valid_assessment_response()
        response["metrics"]["listening_effort"] = []

        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps(response)
        mock_result.stderr = ""

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(mock_result.stdout),
        ):
            result = assess_communication_experience(
                "PERSON-001",
                {},
                {"messages": ["Hello"]},
            )

        self.assertEqual(result.status, "failed")
        self.assertEqual(
            result.error,
            'invalid_assessment_value: listening_effort=[]',
        )

    def test_accepts_categorical_outcome_values(self):
        response = self.valid_assessment_response()
        response["metrics"].update({
            "interaction_completion": "partially_completed",
            "goal_achievement": "achieved",
            "participation_disruption": "yes",
            "unresolved_communication_need": "no",
        })

        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps(response)
        mock_result.stderr = ""

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(mock_result.stdout),
        ):
            result = assess_communication_experience(
                "PERSON-001",
                {},
                {"messages": ["Hello"]},
            )

        self.assertEqual(result.status, "assessed")

    def test_rejects_ordinal_value_for_categorical_outcome(self):
        response = self.valid_assessment_response()
        response["metrics"]["interaction_completion"] = "2"

        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = json.dumps(response)
        mock_result.stderr = ""

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(mock_result.stdout),
        ):
            result = assess_communication_experience(
                "PERSON-001",
                {},
                {"messages": ["Hello"]},
            )

        self.assertEqual(result.status, "failed")
        self.assertEqual(
            result.error,
            "invalid_assessment_value: interaction_completion='2'",
        )

    def test_handles_invalid_json(self):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "not valid json"
        mock_result.stderr = ""

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(mock_result.stdout),
        ):
            result = assess_communication_experience(
                "PERSON-001",
                {},
                {"messages": ["Hello"]},
            )

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error, "invalid_json_response")

    def test_handles_timeout(self):
        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            side_effect=TimeoutError,
        ):
            result = assess_communication_experience(
                "PERSON-001",
                {},
                {"messages": ["Hello"]},
            )

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error, "timeout")

    def test_rejects_non_finite_decision_timeout(self):
        from src.behaviour.llm_interpreter import decide_agent_action

        for timeout in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(timeout=timeout):
                with patch(
                    "src.behaviour.llm_interpreter.urllib.request.urlopen"
                ) as mock_urlopen:
                    result = decide_agent_action(
                        "PERSON-001",
                        {},
                        [
                            "continue_interaction",
                            "withdraw",
                            "do_nothing",
                        ],
                        timeout=timeout,
                    )

                self.assertEqual(result.status, "failed")
                self.assertEqual(result.error, "invalid_timeout")
                mock_urlopen.assert_not_called()

    def test_decides_permitted_action(self):
        from src.behaviour.llm_interpreter import decide_agent_action

        response = {
            "selected_action": "continue_interaction",
            "decision_rationale": "The agent feels comfortable continuing.",
            "relevant_context": ["communication confidence"],
            "relevant_memories": ["previous positive interaction"],
            "uncertainty": "moderate",
        }

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(
                json.dumps(response)
            ),
        ):
            result = decide_agent_action(
                "PERSON-001",
                {"current_state": {"communication_confidence": 0.8}},
                ["continue_interaction", "withdraw", "do_nothing"],
            )

        self.assertEqual(result.status, "decided")
        self.assertEqual(
            result.selected_action,
            "continue_interaction",
        )
        self.assertEqual(result.uncertainty, "moderate")

    def test_rejects_action_not_in_permitted_list(self):
        from src.behaviour.llm_interpreter import decide_agent_action

        response = {
            "selected_action": "schedule_appointment",
            "decision_rationale": "The agent wants an appointment.",
            "relevant_context": [],
            "relevant_memories": [],
            "uncertainty": "low",
        }

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(
                json.dumps(response)
            ),
        ):
            result = decide_agent_action(
                "PERSON-001",
                {},
                ["continue_interaction", "withdraw", "do_nothing"],
            )

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error, "invalid_selected_action")

    def test_distinguishes_legitimate_do_nothing_decision(self):
        from src.behaviour.llm_interpreter import decide_agent_action

        response = {
            "selected_action": "do_nothing",
            "decision_rationale": "The agent chooses not to respond.",
            "relevant_context": ["uncertainty about the interaction"],
            "relevant_memories": [],
            "uncertainty": "high",
        }

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(
                json.dumps(response)
            ),
        ):
            result = decide_agent_action(
                "PERSON-001",
                {},
                ["continue_interaction", "withdraw", "do_nothing"],
            )

        self.assertEqual(result.status, "decided")
        self.assertEqual(result.selected_action, "do_nothing")

    def test_handles_timeout(self):
        from src.behaviour.llm_interpreter import decide_agent_action

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            side_effect=TimeoutError,
        ):
            result = decide_agent_action(
                "PERSON-001",
                {},
                ["continue_interaction", "withdraw", "do_nothing"],
            )

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error, "timeout")

    def test_rejects_non_string_selected_action(self):
        from src.behaviour.llm_interpreter import decide_agent_action

        response = {
            "selected_action": ["withdraw"],
            "decision_rationale": "Invalid action type.",
            "relevant_context": [],
            "relevant_memories": [],
            "uncertainty": "low",
        }

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(json.dumps(response)),
        ):
            result = decide_agent_action(
                "PERSON-001",
                {},
                ["continue_interaction", "withdraw", "do_nothing"],
            )

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error, "invalid_selected_action")

    def test_rejects_non_string_uncertainty(self):
        from src.behaviour.llm_interpreter import decide_agent_action

        response = {
            "selected_action": "do_nothing",
            "decision_rationale": "The agent chooses not to respond.",
            "relevant_context": [],
            "relevant_memories": [],
            "uncertainty": ["high"],
        }

        with patch(
            "src.behaviour.llm_interpreter.urllib.request.urlopen",
            return_value=_mock_ollama_http_response(json.dumps(response)),
        ):
            result = decide_agent_action(
                "PERSON-001",
                {},
                ["continue_interaction", "withdraw", "do_nothing"],
            )

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error, "invalid_uncertainty")

if __name__ == "__main__":
    unittest.main()
