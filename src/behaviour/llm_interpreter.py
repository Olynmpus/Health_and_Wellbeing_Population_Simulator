"""Local LLM interpretation of individual communication events."""

import json
import subprocess
import math
import re
from dataclasses import dataclass
import os
import shutil
import time
import urllib.error
import urllib.request

DEFAULT_MODEL = "qwen3:1.7b"
DEFAULT_TIMEOUT = 60

COMMUNICATION_EVENT_AND_DEMAND_METRICS = (
    "communication_breakdown",
    "understanding_difficulty",
    "repetition_required",
    "clarification_required",
    "conversational_repair",
    "missed_information",
    "concentration_demand",
)

PARTICIPANT_EXPERIENCE_METRICS = (
    "listening_effort",
    "listening_fatigue",
    "cognitive_fatigue",
    "frustration",
    "disappointment",
    "embarrassment",
    "anxiety",
    "stress",
    "satisfaction",
    "communication_confidence",
    "sense_of_inclusion",
)

BEHAVIOUR_AND_PARTICIPATION_METRICS = (
    "willingness_to_participate",
    "social_withdrawal",
    "participation_disruption",
)

FUNCTIONAL_AND_OUTCOME_METRICS = (
    "independence",
    "interaction_completion",
    "goal_achievement",
    "unresolved_communication_need",
)

LLM_ASSESSMENT_METRICS = (
    PARTICIPANT_EXPERIENCE_METRICS
    + BEHAVIOUR_AND_PARTICIPATION_METRICS
    + FUNCTIONAL_AND_OUTCOME_METRICS
)

ALL_COMMUNICATION_EXPERIENCE_METRICS = (
    COMMUNICATION_EVENT_AND_DEMAND_METRICS
    + LLM_ASSESSMENT_METRICS
)


# Prompt controls for small local models. These are computational safeguards;
# they do not determine messages, interpretations, or comprehension outcomes.
PROMPT_VERSION = "HH-COMM-001-PROMPT-002"
PROMPT_CONTEXT_CHAR_BUDGET = 3600
PROMPT_MAX_CHAR_BUDGET = 5600
PROMPT_NUM_CTX = 2048
GENERATION_NUM_PREDICT = 100
INTERPRETATION_NUM_PREDICT = 150
MAX_RELEVANT_HISTORY_EVENTS = 3

_HISTORY_STOPWORDS = {
    "about", "after", "again", "also", "because", "been", "being", "could",
    "does", "doing", "from", "have", "into", "just", "more", "most", "only",
    "other", "same", "some", "than", "that", "their", "them", "then", "there",
    "these", "they", "this", "those", "through", "under", "very", "what",
    "when", "where", "which", "while", "with", "would", "your", "agent",
    "participant", "message", "interaction", "communication", "event",
}


def _text_terms(value):
    """Extract useful lexical terms for lightweight memory retrieval."""
    if isinstance(value, dict):
        parts = []
        for key, item in value.items():
            # Keys often identify the meaning of terse event values.
            parts.append(str(key))
            parts.append(_text_terms(item))
        return " ".join(parts)
    if isinstance(value, (list, tuple)):
        return " ".join(_text_terms(item) for item in value)
    if isinstance(value, str):
        return value
    return ""


def _history_relevance_terms(context, received_message=None):
    anchors = [
        context.get("interaction_context"),
        context.get("incoming_communication"),
        context.get("communication_repair"),
        context.get("communication_environment"),
        received_message,
    ]
    text = " ".join(_text_terms(item) for item in anchors if item is not None)
    terms = {
        term.lower()
        for term in re.findall(r"[A-Za-z][A-Za-z0-9_-]{2,}", text)
        if term.lower() not in _HISTORY_STOPWORDS
    }
    return terms


def _select_relevant_history(history, context, received_message=None, limit=None):
    """
    Lightweight retrieval over already-retrieved episodic memories.

    This is deliberately not a new embedding/RAG model: it ranks existing
    records using lexical overlap with the current situation, uses recency
    as a tie-breaker, and returns selected records in their original order.
    The LLM remains responsible for interpreting the selected evidence.
    """
    if not isinstance(history, list) or not history:
        return []

    limit = limit or MAX_RELEVANT_HISTORY_EVENTS
    terms = _history_relevance_terms(context, received_message)
    ranked = []
    total = len(history)

    for index, event in enumerate(history):
        event_terms = {
            term.lower()
            for term in re.findall(
                r"[A-Za-z][A-Za-z0-9_-]{2,}", _text_terms(event)
            )
            if term.lower() not in _HISTORY_STOPWORDS
        }
        overlap = len(terms.intersection(event_terms))
        recency = (index + 1) / total
        # Relevance dominates; recency breaks ties and retains continuity.
        score = overlap + (0.20 * recency)
        ranked.append((score, index, event))

    selected = sorted(ranked, key=lambda item: (item[0], item[1]), reverse=True)[:limit]
    selected_indices = sorted(item[1] for item in selected)
    return [history[index] for index in selected_indices]


def _compact_nested(value, depth=0, string_limit=420):
    """Bound nested context without altering protected current messages."""
    if depth >= 5:
        if isinstance(value, (str, int, float, bool)) or value is None:
            return value
        return str(value)[:string_limit]

    if isinstance(value, dict):
        compact = {}
        for key, item in value.items():
            # Drop empty values and implementation-only identifiers.
            if item is None or key in {"agent_id", "simulation_time"}:
                continue
            protected = key in {
                "message", "original_message", "repair_message",
                "received_message", "perceived_message", "interpretation",
            }
            compact[key] = _compact_nested(
                item,
                depth + 1,
                string_limit if not protected else max(string_limit, 5000),
            )
        return compact

    if isinstance(value, (list, tuple)):
        return [
            _compact_nested(item, depth + 1, string_limit)
            for item in value[:8]
        ]

    if isinstance(value, str):
        return value if len(value) <= string_limit else value[:string_limit] + "…"

    if isinstance(value, (int, float, bool)) or value is None:
        return value

    return str(value)[:string_limit]


def _compact_communication_context(interaction_context, purpose, received_message=None):
    """
    Build a task-specific context while retaining relevant historical evidence.

    Recipient interpretation preserves the existing exclusion of explicit
    demographic/hearing labels. Functional communication preferences remain.
    """
    context = interaction_context
    agent = context.get("agent", {})
    if not isinstance(agent, dict):
        agent = {}
    profile = agent.get("profile", {})
    if not isinstance(profile, dict):
        profile = {}
    state = agent.get("state", {})
    if not isinstance(state, dict):
        state = {}

    compact_profile = {}
    profile_fields = (
        "role",
        "communication_profile",
        "individual_characteristics",
        "hearing_profile",
        "auditory_functional_status",
    )
    for field in profile_fields:
        if field in profile:
            compact_profile[field] = profile[field]

    if purpose == "recipient_interpretation":
        # Preserve the established recipient-context policy.
        compact_profile.pop("hearing_profile", None)
        compact_profile.pop("auditory_functional_status", None)
        compact_profile.pop("age_group", None)

    compact_agent = {
        "profile": _compact_nested(compact_profile),
        "state": _compact_nested(state),
    }
    if agent.get("recent_communication_demand") is not None:
        compact_agent["recent_communication_demand"] = _compact_nested(
            agent["recent_communication_demand"]
        )

    history = agent.get("recent_history", [])
    compact_agent["recent_history"] = _compact_nested(
        _select_relevant_history(history, context, received_message)
    )

    result = {"agent": compact_agent}

    other = context.get("other_participant")
    if isinstance(other, dict):
        # Role is useful; identifiers do not help the model communicate.
        if other.get("role") is not None:
            result["other_participant"] = {"role": other["role"]}

    relationship = context.get("relationship")
    if relationship is not None:
        result["relationship"] = _compact_nested(relationship)

    situational = context.get("interaction_context")
    if situational is not None:
        result["interaction_context"] = _compact_nested(situational)

    # Preserve response/repair intent and environmental conditions when
    # supplied at the top level by existing call sites.
    for key in (
        "incoming_communication",
        "communication_repair",
        "communication_environment",
    ):
        if context.get(key) is not None:
            result[key] = _compact_nested(context[key])

    return result


def _bounded_context_json(context, purpose, received_message=None):
    """Serialize a compact context within a hard character budget."""
    compact = _compact_communication_context(
        context, purpose, received_message=received_message
    )

    def serialise():
        return json.dumps(compact, ensure_ascii=False, separators=(",", ":"))

    encoded = serialise()
    # Reduce historical payload first; do not truncate the current message,
    # repair instructions, or the selected profile/state fields.
    history = compact.get("agent", {}).get("recent_history", [])
    while len(encoded) > PROMPT_CONTEXT_CHAR_BUDGET and history:
        history.pop(0)
        encoded = serialise()

    if len(encoded) > PROMPT_CONTEXT_CHAR_BUDGET:
        # Remove lower-priority personality detail before essential context.
        profile = compact.get("agent", {}).get("profile", {})
        profile.pop("individual_characteristics", None)
        encoded = serialise()

    if len(encoded) > PROMPT_CONTEXT_CHAR_BUDGET:
        # Preserve exact message/repair content; fail visibly rather than
        # silently truncate evidence or change the communication task.
        raise ValueError(
            f"context_exceeds_budget:{len(encoded)}>"
            f"{PROMPT_CONTEXT_CHAR_BUDGET}"
        )

    return encoded, compact


def _prompt_within_budget(prompt):
    """Return whether a complete prompt fits the configured hard limit."""
    return len(prompt) <= PROMPT_MAX_CHAR_BUDGET


def _prompt_metadata(prompt, api_result, compact_context=None):
    """Compact diagnostic metadata; no semantic decision is made here."""
    agent = compact_context.get("agent", {}) if isinstance(compact_context, dict) else {}
    profile = agent.get("profile", {}) if isinstance(agent, dict) else {}
    return {
        "prompt_version": PROMPT_VERSION,
        "prompt_chars": len(prompt),
        # Conservative estimate only; Ollama's prompt_eval_count is authoritative.
        "estimated_prompt_tokens": math.ceil(len(prompt) / 3.5),
        "context_history_events": len(agent.get("recent_history", [])),
        "context_profile_fields": sorted(profile.keys()),
        "prompt_eval_count": api_result.get("prompt_eval_count"),
        "eval_count": api_result.get("eval_count"),
        "total_duration_ns": api_result.get("total_duration"),
        "load_duration_ns": api_result.get("load_duration"),
        "prompt_eval_duration_ns": api_result.get("prompt_eval_duration"),
        "eval_duration_ns": api_result.get("eval_duration"),
    }



@dataclass(frozen=True)
class InterpretationResult:
    text: str | None
    model: str
    status: str
    error: str | None = None

@dataclass(frozen=True)
class MessageGenerationResult:
    text: str | None
    model: str
    status: str
    error: str | None = None
    diagnostics: dict | None = None

@dataclass(frozen=True)
class RecipientInterpretationResult:
    perceived_message: str | None
    interpretation: str | None
    comprehension_assessment: str | None
    model: str
    status: str
    error: str | None = None
    diagnostics: dict | None = None

@dataclass(frozen=True)
class CommunicationExperienceAssessmentResult:
    assessment: dict | None
    model: str
    status: str
    error: str | None = None

@dataclass(frozen=True)
class AgentActionDecisionResult:
    selected_action: str | None
    decision_rationale: str | None
    relevant_context: list | None
    relevant_memories: list | None
    uncertainty: str | None
    model: str
    status: str
    error: str | None = None

def _resolve_ollama_executable():
    """Find the local Ollama executable across supported environments."""

    configured = os.environ.get("OLLAMA_EXECUTABLE")

    if configured and configured.strip():
        return configured.strip()

    return (
        shutil.which("ollama")
        or shutil.which("ollama.exe")
        or "ollama"
    )

def interpret_interaction(
    agent_id,
    interaction_context,
    model=DEFAULT_MODEL,
    timeout=DEFAULT_TIMEOUT,
):
    """
    Request an interpretation for one participant.

    This function does not modify participant state, relationships,
    simulation outcomes, or memory records.
    """

    if not isinstance(agent_id, str) or not agent_id.strip():
        raise ValueError("agent_id must be a non-empty string.")

    if not isinstance(interaction_context, dict):
        raise ValueError("interaction_context must be a dictionary.")

    if not isinstance(model, str) or not model.strip():
        raise ValueError("model must be a non-empty string.")

    if (
        isinstance(timeout, bool)
        or not isinstance(timeout, (int, float))
        or not math.isfinite(timeout)
        or timeout <= 0
    ):
        raise ValueError("timeout must be a finite number greater than zero.")

    try:
        context_json = json.dumps(
            interaction_context,
            ensure_ascii=False,
        )
    except (TypeError, ValueError):
        return InterpretationResult(
            text=None,
            model=model,
            status="failed",
            error="context_serialization_failed",
        )

    
    repair = interaction_context.get("communication_repair")
    incoming = interaction_context.get("incoming_communication")

    if repair:
        repair_action = repair.get("repair_action")

        if repair_action == "repeat_information":
            message_instruction = (
                "Repeat the original information faithfully. "
                "Do not add new information."
            )
        elif repair_action == "rephrase_information":
            message_instruction = (
                "Explain the original information again using "
                "different, clearer wording. Preserve its meaning "
                "and do not add new information."
            )
        elif repair_action == "provide_written_information":
            message_instruction = (
                "Provide the information in a concise written form. "
                "Do not simply copy the original message. "
                "Present its essential information clearly so the "
                "recipient can read it."
            )
        else:
            message_instruction = (
                "Generate an appropriate communication repair."
            )

    elif incoming:
        message_instruction = (
            "Generate a genuine response to the incoming communication. "
            "Address its meaning and the recipient's interpretation. "
            "Do not simply repeat or reproduce the incoming message."
        )
    else:
        message_instruction = (
            "Generate a realistic message appropriate to the current "
            "interaction."
        )

    prompt = (
        'Return exactly this JSON structure: {"message":"string"}. '
        f"Generate a message for agent {agent_id}. "
        f"{message_instruction} "
        "Use only communication preferences explicitly recorded "
        "in the context. Do not infer preferences, comprehension "
        "or communication abilities from hearing profile, age or "
        "device use. "
        "Use the individual's role, current state, relationship "
        "context and previous interaction history where relevant. "
        "The message must be natural, specific and appropriate "
        "to the current situation. "
        "Do not describe internal numerical state values. "
        "Do not assume the other participant knows private information "
        "about this individual. "
        "Do not invent events, diagnoses, services or resources. "
        "Do not force a positive or negative outcome. "
        "Do not guarantee any particular response. "
        "Do not infer participation_disruption='no' merely because "
        "no disruption was recorded. Use not_established unless "
        "the interaction explicitly establishes that participation "
        "was not disrupted. "
        "Only assess goal_achievement when an explicit participant "
        "goal is provided and there is evidence of its outcome. "
        "Otherwise use not_established. "
        "Do not treat the end of a recorded interaction cycle as "
        "proof that the participant's communication goal was achieved. "
        f"Context: {context_json}"
    )


    command = [
        _resolve_ollama_executable(),
        "run",
        model,
        "--think=false",
        "--hidethinking",
        "--format",
        "json",
        prompt,
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )

    except subprocess.TimeoutExpired:
        return InterpretationResult(
            text=None,
            model=model,
            status="failed",
            error="timeout",
        )
    except FileNotFoundError:
        return InterpretationResult(
            text=None,
            model=model,
            status="failed",
            error="ollama_executable_not_found",
        )

    if result.returncode != 0:
        return InterpretationResult(
            text=None,
            model=model,
            status="failed",
            error=result.stderr.strip() or "ollama_execution_failed",
        )

    try:
        response = json.loads(result.stdout)

    except (json.JSONDecodeError, TypeError):
        return InterpretationResult(
            text=None,
            model=model,
            status="failed",
            error="invalid_json_response",
        )

    if not isinstance(response, dict):
        return InterpretationResult(
            text=None,
            model=model,
            status="failed",
            error="invalid_response_structure",
        )

    interpretation = response.get("interpretation")

    if not isinstance(interpretation, str) or not interpretation.strip():
        return InterpretationResult(
            text=None,
            model=model,
            status="failed",
            error="missing_interpretation",
        )
    return InterpretationResult(
        text=interpretation.strip(),
        model=model,
        status="generated",
    )

def generate_message(
    agent_id,
    interaction_context,
    model=DEFAULT_MODEL,
    timeout=DEFAULT_TIMEOUT,
):
    """Generate a context-dependent message for one simulated agent."""

    if not isinstance(agent_id, str) or not agent_id.strip():
        raise ValueError("agent_id must be a non-empty string.")

    if not isinstance(interaction_context, dict):
        raise ValueError("interaction_context must be a dictionary.")

    if not isinstance(model, str) or not model.strip():
        raise ValueError("model must be a non-empty string.")

    if (
        isinstance(timeout, bool)
        or not isinstance(timeout, (int, float))
        or not math.isfinite(timeout)
        or timeout <= 0
    ):
        raise ValueError("timeout must be a finite number greater than zero.")

    try:
        context_json, compact_context = _bounded_context_json(
            interaction_context, "generation"
        )
    except (TypeError, ValueError) as error:
        return MessageGenerationResult(
            text=None,
            model=model,
            status="failed",
            error=f"context_compaction_failed:{error}",
        )

    # The simulation already marks response and repair contexts explicitly.
    # Detect their purpose here so existing call sites and other files remain
    # unchanged.
    agent_context = interaction_context.get("agent", {})
    agent_profile = agent_context.get("profile", {})
    other_participant = interaction_context.get("other_participant", {})

    agent_role = agent_profile.get("role", "unknown")
    other_role = other_participant.get("role", "unknown")
    if interaction_context.get("communication_repair"):
        message_purpose = "repair"
        purpose_instruction = (
            "You are repairing or clarifying something you previously said. "
            "Use the original message, the recipient's recorded interpretation "
            "and the requested repair action. Follow that action: repeat the "
            "information faithfully, rephrase it while preserving its meaning, "
            "or provide it in written form. Do not restart the conversation "
            "or introduce unrelated information."
        )
    elif interaction_context.get("incoming_communication"):
        message_purpose = "response"
        purpose_instruction = (
            "You are responding to a message from another participant. "
            "Read incoming_communication carefully. Respond directly to what "
            "the other participant said and to your recorded interpretation "
            "of it. Do not restart the conversation, give a generic greeting, "
            "repeat an introduction, or simply rephrase the incoming message. "
            "Your response may be brief, uncertain, a question, a disagreement, "
            "a request for clarification, or an indication that you do not "
            "understand. Do not assume that you want help, have a particular "
            "need, or agree with the other participant. Use only information "
            "supported by this agent's recorded context."
        )
    else:
        message_purpose = "initiation"
        purpose_instruction = (
            "You are initiating an interaction as an ordinary simulated "
            "person, not as an AI assistant or service representative. "
            f"The speaker's recorded role is '{agent_role}'. "
            f"The other participant's recorded role is '{other_role}'. "
            "Use these roles and the relationship context to guide how "
            "the interaction begins. "
            "Do not introduce yourself by agent ID. "
            "Do not offer assistance, support or services unless this is "
            "consistent with the speaker's recorded role and circumstances. "
            "Do not use customer-service phrases such as 'How can I assist "
            "you today?' or 'I'm here to help'. "
            "The opening may be a simple observation, question, greeting, "
            "comment or expression of something relevant to the situation. "
            "It does not need to contain a request or establish a problem. "
            "Do not invent a shared event, personal history or reason "
            "for contact."
        )

    prompt = (
        'Return exactly this JSON structure: {"message":"string"}. '
        f"Generate a realistic {message_purpose} message spoken by agent {agent_id}. "
        f"{purpose_instruction} "
        "Use the individual's role, communication preferences, "
        "individual characteristics, current state, relationship context "
        "and previous interaction history to guide the message. "
        "Treat individual characteristics as subtle tendencies that may "
        "influence conversational style, initiative, tone and engagement. "
        "They must not determine behaviour or override the current situation. "
        "Do not describe, quote or explicitly interpret the numerical scores. "
        "Do not infer personal history, beliefs, interests or communication "
        "preferences from these characteristics alone. "
        "Use recent communication demand as contextual evidence of "
        "previous clarification, repetition and repair events. "
        "It may inform how the individual approaches communication, "
        "but do not assume fatigue, distress or difficulty from event "
        "counts alone, and do not change the individual's state. "
        "The message must be natural, specific and appropriate to "
        "the current situation. "
        "Do not describe internal numerical state values. "
        "Do not assume the other participant knows private information "
        "about this individual. "
        "Do not invent events, diagnoses, services or resources. "
        "Do not force a positive or negative outcome. "
        "The message should reflect the individual's current circumstances "
        "without guaranteeing any particular response. "
        f"Context: {context_json}"
    )

    if not _prompt_within_budget(prompt):
        return MessageGenerationResult(
            text=None,
            model=model,
            status="failed",
            error=f"prompt_exceeds_budget:{len(prompt)}>{PROMPT_MAX_CHAR_BUDGET}",
        )

    ollama_host = os.environ.get(
        "OLLAMA_HOST",
        "http://127.0.0.1:11434",
    ).rstrip("/")

    url = f"{ollama_host}/api/generate"

    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "think": False,
        "options": {
            "num_ctx": PROMPT_NUM_CTX,
            "num_predict": GENERATION_NUM_PREDICT,
        },
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=timeout,
        ) as http_response:
            api_result = json.loads(
                http_response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as error:
        error_body = error.read().decode("utf-8", errors="replace")
        return MessageGenerationResult(
            text=None,
            model=model,
            status="failed",
            error=f"ollama_http_error_{error.code}: {error_body}",
        )

    except urllib.error.URLError as error:
        return MessageGenerationResult(
            text=None,
            model=model,
            status="failed",
            error=f"ollama_connection_error: {error.reason}",
        )

    except TimeoutError:
        return MessageGenerationResult(
            text=None,
            model=model,
            status="failed",
            error="timeout",
        )

    except OSError as error:
        return MessageGenerationResult(
            text=None,
            model=model,
            status="failed",
            error=f"ollama_io_error: {error}",
        )

    except (json.JSONDecodeError, UnicodeDecodeError):
        return MessageGenerationResult(
            text=None,
            model=model,
            status="failed",
            error="invalid_ollama_api_response",
        )

    if not isinstance(api_result, dict):
        return MessageGenerationResult(
            text=None,
            model=model,
            status="failed",
            error="invalid_ollama_api_structure",
        )

    response_text = api_result.get("response")

    if not isinstance(response_text, str):
        return MessageGenerationResult(
            text=None,
            model=model,
            status="failed",
            error="missing_ollama_response",
        )

    try:
        response = json.loads(response_text)

    except (json.JSONDecodeError, TypeError):
        return MessageGenerationResult(
            text=None,
            model=model,
            status="failed",
            error="invalid_json_response",
        )

    if not isinstance(response, dict):
        return MessageGenerationResult(
            text=None,
            model=model,
            status="failed",
            error="invalid_response_structure",
        )

    message = response.get("message")

    if not isinstance(message, str) or not message.strip():
        return MessageGenerationResult(
            text=None,
            model=model,
            status="failed",
            error="missing_message",
        )

    return MessageGenerationResult(
        text=message.strip(),
        model=model,
        status="generated",
        diagnostics=_prompt_metadata(prompt, api_result, compact_context),
    )


def interpret_recipient_message(
    recipient_id,
    message,
    interaction_context,
    model=DEFAULT_MODEL,
    timeout=DEFAULT_TIMEOUT,
):
    """Interpret a received message from the recipient's perspective."""

    if not isinstance(recipient_id, str) or not recipient_id.strip():
        raise ValueError("recipient_id must be a non-empty string.")

    if not isinstance(message, str) or not message.strip():
        raise ValueError("message must be a non-empty string.")

    if not isinstance(interaction_context, dict):
        raise ValueError("interaction_context must be a dictionary.")

    if not isinstance(model, str) or not model.strip():
        raise ValueError("model must be a non-empty string.")

    if (
        isinstance(timeout, bool)
        or not isinstance(timeout, (int, float))
        or not math.isfinite(timeout)
        or timeout <= 0
    ):
        raise ValueError("timeout must be a finite number greater than zero.")

    try:
        compact_context_json, compact_context = _bounded_context_json(
            interaction_context,
            "recipient_interpretation",
            received_message=message,
        )
        context = {
            "recipient_context": json.loads(compact_context_json),
            # The received message is preserved exactly, never truncated.
            "received_message": message,
        }
        context_json = json.dumps(
            context, ensure_ascii=False, separators=(",", ":")
        )
    except (TypeError, ValueError) as error:
        return RecipientInterpretationResult(
            perceived_message=None,
            interpretation=None,
            comprehension_assessment=None,
            model=model,
            status="failed",
            error=f"context_compaction_failed:{error}",
        )

    prompt = (
        'Return exactly this JSON structure: '
        '{"perceived_message":"string",'
        '"interpretation":"string",'
        '"comprehension_assessment":"understood|partially_understood|'
        'misunderstood|not_established"}. '
        f"You are interpreting a message received by agent {recipient_id}. "
        "Use only the recipient's context and the actual received message. "
        "Describe what the recipient appears to perceive and understand. "
        "Do not assume the recipient knows the sender's private thoughts, "
        "intentions, state or history. "
        "Do not invent missing information or infer a diagnosis. "
        "Do not treat communication preferences or hearing profiles "
        "as proof of comprehension. "
        "Use not_established when the available evidence is insufficient "
        "to assess comprehension. "
        "This is a tentative interpretation, not a verified measurement. "
        f"Context: {context_json}"
    )

    if not _prompt_within_budget(prompt):
        return RecipientInterpretationResult(
            None, None, None, model, "failed",
            f"prompt_exceeds_budget:{len(prompt)}>{PROMPT_MAX_CHAR_BUDGET}",
        )

    ollama_host = os.environ.get(
        "OLLAMA_HOST",
        "http://127.0.0.1:11434",
    ).rstrip("/")

    response_schema = {
        "type": "object",
        "properties": {
            "perceived_message": {
                "type": "string",
            },
            "interpretation": {
                "type": "string",
            },
            "comprehension_assessment": {
                "type": "string",
                "enum": [
                    "understood",
                    "partially_understood",
                    "misunderstood",
                    "not_established",
                ],
            },
        },
        "required": [
            "perceived_message",
            "interpretation",
            "comprehension_assessment",
        ],
        "additionalProperties": False,
    }

    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": response_schema,
        "think": False,
        "options": {
            "num_ctx": PROMPT_NUM_CTX,
            "num_predict": INTERPRETATION_NUM_PREDICT,
        },
    }

    request = urllib.request.Request(
        f"{ollama_host}/api/generate",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as http_response:
            api_result = json.loads(
                http_response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as error:
        error_body = error.read().decode("utf-8", errors="replace")
        return RecipientInterpretationResult(
            None, None, None, model, "failed",
            f"ollama_http_error_{error.code}: {error_body}",
        )

    except urllib.error.URLError as error:
        return RecipientInterpretationResult(
            None, None, None, model, "failed",
            f"ollama_connection_error: {error.reason}",
        )

    except TimeoutError:
        return RecipientInterpretationResult(
            None, None, None, model, "failed", "timeout"
        )

    except OSError as error:
        return RecipientInterpretationResult(
            None, None, None, model, "failed",
            f"ollama_io_error: {error}",
        )

    except (json.JSONDecodeError, UnicodeDecodeError):
        return RecipientInterpretationResult(
            None, None, None, model, "failed",
            "invalid_ollama_api_response",
        )

    if not isinstance(api_result, dict):
        return RecipientInterpretationResult(
            None, None, None, model, "failed",
            "invalid_ollama_api_structure",
        )

    response_text = api_result.get("response")

    if not isinstance(response_text, str):
        return RecipientInterpretationResult(
            None, None, None, model, "failed",
            "missing_ollama_response",
        )

    try:
        response = json.loads(response_text)
    except (json.JSONDecodeError, TypeError):
        return RecipientInterpretationResult(
            None, None, None, model, "failed",
            "invalid_json_response",
        )

    if not isinstance(response, dict):
        return RecipientInterpretationResult(
            None, None, None, model, "failed",
            "invalid_response_structure",
        )

    perceived_message = response.get("perceived_message")
    interpretation = response.get("interpretation")
    comprehension = response.get("comprehension_assessment")

    valid_assessments = {
        "understood",
        "partially_understood",
        "misunderstood",
        "not_established",
    }

    if (
        not isinstance(perceived_message, str)
        or not perceived_message.strip()
        or not isinstance(interpretation, str)
        or not interpretation.strip()
        or comprehension not in valid_assessments
    ):
        print(f"DEBUG invalid interpretation response: {response!r}")
        return RecipientInterpretationResult(
            None, None, None, model, "failed",
            "invalid_interpretation_fields",
        )

    return RecipientInterpretationResult(
        perceived_message=perceived_message.strip(),
        interpretation=interpretation.strip(),
        comprehension_assessment=comprehension,
        model=model,
        status="interpreted",
        diagnostics=_prompt_metadata(prompt, api_result, compact_context),
    )


def assess_communication_experience(
    participant_id,
    interaction_context,
    interaction,
    model=DEFAULT_MODEL,
    timeout=DEFAULT_TIMEOUT,
):
    """Tentatively assess one participant's experience of an interaction."""

    if not isinstance(participant_id, str) or not participant_id.strip():
        raise ValueError("participant_id must be a non-empty string.")

    if not isinstance(interaction_context, dict):
        raise ValueError("interaction_context must be a dictionary.")

    if not isinstance(interaction, dict):
        raise ValueError("interaction must be a dictionary.")

    if not isinstance(model, str) or not model.strip():
        raise ValueError("model must be a non-empty string.")

    if (
        isinstance(timeout, bool)
        or not isinstance(timeout, (int, float))
        or not math.isfinite(timeout)
        or timeout <= 0
    ):
        raise ValueError("timeout must be a finite number greater than zero.")

    context = {
        "participant_context": interaction_context,
        "completed_interaction": interaction,
    }

    try:
        context_json = json.dumps(context, ensure_ascii=False)
    except (TypeError, ValueError):
        return CommunicationExperienceAssessmentResult(
            None, model, "failed", "context_serialization_failed"
        )

    metric_names = list(ALL_COMMUNICATION_EXPERIENCE_METRICS)
    llm_metric_names = list(LLM_ASSESSMENT_METRICS)



    prompt = (
        "Return exactly one JSON object with these fields: "
        '{"metrics":{<each requested metric>:<valid value>},'
        '"evidence":"brief evidence from the interaction",'
        '"assessment_confidence":"low|moderate|high"}. '

        f"Assess the experience of participant {participant_id} only. "
        f"Assess every metric in this list: {llm_metric_names}. "

        "Identify whether the participant is the initiator or recipient. "
        "Distinguish their own actions and experiences from those of the "
        "other participant. Use available messages, responses, clarification "
        "and repair events as evidence. Distinguish attempted actions from "
        "actions that actually occurred and demonstrated outcomes. "

        "Treat profile, personality, hearing characteristics, current state, "
        "relationship information and memories as background context, not "
        "evidence of the participant's experience. Do not infer feelings, "
        "fatigue, satisfaction or confidence without supporting evidence. "

        "For all ordinal metrics except interaction_completion, "
        "goal_achievement, participation_disruption and "
        "unresolved_communication_need, use 0=none, 1=low, "
        "2=moderate, 3=high, 4=very high, or not_established. "

        "For willingness_to_participate, assess only direct evidence "
        "of the participant's expressed or demonstrated willingness "
        "to engage in the activity or interaction. Do not infer "
        "willingness merely because the participant was present, "
        "responded when addressed, or completed an expected action. "
        "A score of 0 means no willingness was demonstrated, "
        "1 means low willingness, 2 means moderate willingness, "
        "3 means high willingness, and 4 means very high willingness. "

        "For social_withdrawal, assess evidence of disengagement, "
        "avoidance or withdrawal during the interaction. A low score "
        "does not establish positive willingness to participate. "
        "Do not infer social withdrawal from hearing difficulty, "
        "communication breakdown or limited verbal output alone. "

        "Do not treat willingness to participate in one interaction "
        "as evidence of general social participation outside that "
        "interaction. Use not_established when the available evidence "
        "does not support a defensible score. "
        "Return ordinal values as JSON strings only: "
        '"0", "1", "2", "3", "4", or "not_established". '

        "For listening_fatigue and cognitive_fatigue, use not_established "
        "for an individual interaction. "
        "For interaction_completion use completed, partially_completed, "
        "not_completed or not_established. "
        "For goal_achievement use achieved, partially_achieved, "
        "not_achieved or not_established. "
        "For participation_disruption and unresolved_communication_need "
        "use yes, no or not_established. "

        "Use not_established when evidence is insufficient. "
        "An attempted clarification or repair does not prove success. "
        "Assessment confidence describes evidence reliability: high for "
        "clear direct evidence, moderate for incomplete or ambiguous evidence, "
        "and low for sparse or conflicting evidence. "
        "Do not invent events, feelings or outcomes. This is a tentative "
        "LLM assessment, not a verified measurement. "
        f"Context: {context_json}"
    )



    ollama_host = os.environ.get(
        "OLLAMA_HOST",
        "http://127.0.0.1:11434",
    ).rstrip("/")

    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "think": False,
    }

    request = urllib.request.Request(
        f"{ollama_host}/api/generate",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as http_response:
            api_result = json.loads(
                http_response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as error:
        error_body = error.read().decode("utf-8", errors="replace")
        return CommunicationExperienceAssessmentResult(
            None,
            model,
            "failed",
            f"ollama_http_error_{error.code}: {error_body}",
        )

    except urllib.error.URLError as error:
        return CommunicationExperienceAssessmentResult(
            None,
            model,
            "failed",
            f"ollama_connection_error: {error.reason}",
        )

    except TimeoutError:
        return CommunicationExperienceAssessmentResult(
            None, model, "failed", "timeout"
        )

    except OSError as error:
        return CommunicationExperienceAssessmentResult(
            None, model, "failed", f"ollama_io_error: {error}"
        )

    except (json.JSONDecodeError, UnicodeDecodeError):
        return CommunicationExperienceAssessmentResult(
            None, model, "failed", "invalid_ollama_api_response"
        )

    if not isinstance(api_result, dict):
        return CommunicationExperienceAssessmentResult(
            None, model, "failed", "invalid_ollama_api_structure"
        )

    response_text = api_result.get("response")

    if not isinstance(response_text, str):
        return CommunicationExperienceAssessmentResult(
            None, model, "failed", "missing_ollama_response"
        )

    try:
        response = json.loads(response_text)
    except (json.JSONDecodeError, TypeError):
        return CommunicationExperienceAssessmentResult(
            None, model, "failed", "invalid_json_response"
        )

    if not isinstance(response, dict):
        return CommunicationExperienceAssessmentResult(
            None, model, "failed", "invalid_response_structure"
        )

    metrics = response.get("metrics")
    evidence = response.get("evidence")
    confidence = response.get("assessment_confidence")

    ordinal_values = {"0", "1", "2", "3", "4", "not_established"}

    categorical_values = {
        "interaction_completion": {
            "completed",
            "partially_completed",
            "not_completed",
            "not_established",
        },
        "goal_achievement": {
            "achieved",
            "partially_achieved",
            "not_achieved",
            "not_established",
        },
        "participation_disruption": {
            "yes",
            "no",
            "not_established",
        },
        "unresolved_communication_need": {
            "yes",
            "no",
            "not_established",
        },
    }

    valid_confidence = {"low", "moderate", "high"}

    if not isinstance(metrics, dict):
        return CommunicationExperienceAssessmentResult(
            None, model, "failed", "invalid_assessment_metrics_type"
        )

    missing_keys = set(llm_metric_names) - set(metrics)
    unexpected_keys = set(metrics) - set(llm_metric_names)

    if missing_keys or unexpected_keys:
        return CommunicationExperienceAssessmentResult(
            None,
            model,
            "failed",
            f"invalid_assessment_metric_keys: "
            f"missing={sorted(missing_keys)}; "
            f"unexpected={sorted(unexpected_keys)}",
        )

    normalised_metrics = {}

    for key, value in metrics.items():
        if key in categorical_values:
            if (
                not isinstance(value, str)
                or value not in categorical_values[key]
            ):
                return CommunicationExperienceAssessmentResult(
                    None,
                    model,
                    "failed",
                    f"invalid_assessment_value: {key}={value!r}",
                )

            normalised_metrics[key] = value
            continue

        if isinstance(value, bool):
            return CommunicationExperienceAssessmentResult(
                None,
                model,
                "failed",
                f"invalid_assessment_value: {key}={value!r}",
            )

        if isinstance(value, int) and 0 <= value <= 4:
            value = str(value)

        elif isinstance(value, float):
            if not math.isfinite(value):
                return CommunicationExperienceAssessmentResult(
                    None,
                    model,
                    "failed",
                    f"invalid_assessment_value: {key}={value!r}",
                )

            if value.is_integer() and 0 <= value <= 4:
                value = str(int(value))
            else:
                value = "not_established"

        if isinstance(value, str) and value not in ordinal_values:
            try:
                numeric_value = float(value)
            except ValueError:
                numeric_value = None

            if numeric_value is not None:
                if not math.isfinite(numeric_value):
                    return CommunicationExperienceAssessmentResult(
                        None,
                        model,
                        "failed",
                        f"invalid_assessment_value: {key}={value!r}",
                    )

                if numeric_value.is_integer() and 0 <= numeric_value <= 4:
                    value = str(int(numeric_value))
                elif 0 <= numeric_value <= 4:
                    value = "not_established"

        if not isinstance(value, str) or value not in ordinal_values:
            return CommunicationExperienceAssessmentResult(
                None,
                model,
                "failed",
                f"invalid_assessment_value: {key}={value!r}",
            )

        normalised_metrics[key] = value

    if not isinstance(evidence, str) or not evidence.strip():
        return CommunicationExperienceAssessmentResult(
            None, model, "failed", "invalid_assessment_evidence"
        )

    if (
        not isinstance(confidence, str)
        or confidence not in valid_confidence
    ):
        return CommunicationExperienceAssessmentResult(
            None, model, "failed", "invalid_assessment_confidence"
        )

    metrics = normalised_metrics

    # Conservative safeguards: these outcomes require structured
    # evidence that is not currently available in the interaction data.
    metrics["participation_disruption"] = "not_established"
    metrics["goal_achievement"] = "not_established"

    complete_metrics = {
        name: "not_established"
        for name in COMMUNICATION_EVENT_AND_DEMAND_METRICS
    }
    complete_metrics.update(metrics)

    assessment = {
        "metrics": complete_metrics,
        "evidence": evidence.strip(),
        "assessment_confidence": confidence,
        "evidence_status": "llm_assessed_not_verified",
        "verification_status": "not_verified",
        "assessment_source": "local_llm",
    }

    return CommunicationExperienceAssessmentResult(
        assessment=assessment,
        model=model,
        status="assessed",
    )

def decide_agent_action(
    agent_id,
    decision_context,
    available_actions,
    model=DEFAULT_MODEL,
    timeout=DEFAULT_TIMEOUT,
):
    """Ask an LLM to select an action from an agent's own perspective.

    This function is advisory and has no simulation-state side effects.
    The caller remains responsible for validating and applying the action.
    """

    def failed(error):
        return AgentActionDecisionResult(
            selected_action=None,
            decision_rationale=None,
            relevant_context=None,
            relevant_memories=None,
            uncertainty=None,
            model=model,
            status="failed",
            error=error,
        )

    if not isinstance(agent_id, str) or not agent_id.strip():
        return failed("invalid_agent_id")

    if not isinstance(decision_context, dict):
        return failed("invalid_decision_context")

    if (
        not isinstance(available_actions, (list, tuple))
        or not available_actions
        or any(
            not isinstance(action, str) or not action.strip()
            for action in available_actions
        )
        or len(set(available_actions)) != len(available_actions)
    ):
        return failed("invalid_available_actions")

    if not isinstance(model, str) or not model.strip():
        return failed("invalid_model")

    if (
        isinstance(timeout, bool)
        or not isinstance(timeout, (int, float))
        or not math.isfinite(timeout)
        or timeout <= 0
    ):
        return failed("invalid_timeout")

    try:
        context_json = json.dumps(
            decision_context,
            ensure_ascii=False,
            default=str,
        )
    except (TypeError, ValueError):
        return failed("context_serialisation_error")

    prompt = f"""
You are modelling the decision of one individual synthetic agent
in a population simulation.

Make a decision from the focal agent's own perspective.

Consider the agent's individual characteristics, current state,
circumstances, relationship context, incoming communication,
and relevant recorded memories.

Treat recorded events as evidence of what was recorded, not proof
of another person's private thoughts or intentions. Prior LLM
interpretations are unverified and must not be treated as facts.

Do not invent experiences, motives, emotions, or information.
Do not assume that continuing an interaction is always preferable.
Choosing to do nothing is a legitimate decision when appropriate.

Select exactly one action from this permitted list:
{json.dumps(list(available_actions))}

Return only valid JSON with exactly these fields:
- selected_action: one permitted action
- decision_rationale: concise explanation from the focal agent's perspective
- relevant_context: array of short strings identifying context considered
- relevant_memories: array of short strings identifying relevant recorded memories
- uncertainty: "low", "moderate", or "high"

Do not return probabilities or additional fields.

Agent identifier:
{agent_id}

Decision context:
{context_json}
""".strip()

    ollama_host = os.environ.get(
        "OLLAMA_HOST",
        "http://127.0.0.1:11434",
    ).rstrip("/")

    url = f"{ollama_host}/api/generate"

    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "think": False,
        "options": {"temperature": 0},
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=timeout,
        ) as http_response:
            api_result = json.loads(
                http_response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as error:
        error_body = error.read().decode("utf-8", errors="replace")
        return failed(f"ollama_http_error_{error.code}: {error_body}")

    except urllib.error.URLError as error:
        return failed(f"ollama_connection_error: {error.reason}")

    except TimeoutError:
        return failed("timeout")

    except OSError as error:
        return failed(f"ollama_io_error: {error}")

    except (json.JSONDecodeError, UnicodeDecodeError):
        return failed("invalid_ollama_api_response")

    if not isinstance(api_result, dict):
        return failed("invalid_ollama_api_structure")

    response_text = api_result.get("response")

    if not isinstance(response_text, str):
        return failed("missing_ollama_response")

    try:
        response = json.loads(response_text)
    except (json.JSONDecodeError, TypeError):
        return failed("invalid_json_response")

    if not isinstance(response, dict):
        return failed("invalid_response_structure")

    required_fields = {
        "selected_action",
        "decision_rationale",
        "relevant_context",
        "relevant_memories",
        "uncertainty",
    }

    if set(response) != required_fields:
        return failed("invalid_response_fields")

    action = response["selected_action"]
    rationale = response["decision_rationale"]
    relevant_context = response["relevant_context"]
    relevant_memories = response["relevant_memories"]
    uncertainty = response["uncertainty"]

    if (
        not isinstance(action, str)
        or action not in available_actions
    ):
        return failed("invalid_selected_action")

    if (
        not isinstance(rationale, str)
        or not rationale.strip()
        or len(rationale) > 2000
    ):
        return failed("invalid_decision_rationale")

    if (
        not isinstance(relevant_context, list)
        or any(
            not isinstance(item, str) or not item.strip()
            for item in relevant_context
        )
        or len(relevant_context) > 20
    ):
        return failed("invalid_relevant_context")

    if (
        not isinstance(relevant_memories, list)
        or any(
            not isinstance(item, str) or not item.strip()
            for item in relevant_memories
        )
        or len(relevant_memories) > 20
    ):
        return failed("invalid_relevant_memories")

    if (
        not isinstance(uncertainty, str)
        or uncertainty not in {"low", "moderate", "high"}
    ):
        return failed("invalid_uncertainty")

    return AgentActionDecisionResult(
        selected_action=action,
        decision_rationale=rationale.strip(),
        relevant_context=relevant_context,
        relevant_memories=relevant_memories,
        uncertainty=uncertainty,
        model=model,
        status="decided",
    )
