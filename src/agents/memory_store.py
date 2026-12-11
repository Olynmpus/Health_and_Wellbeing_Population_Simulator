import json
import sqlite3

from pathlib import Path
from datetime import datetime, timezone

class MemoryStore:
    """Persistent storage for individual agent experiences."""

    def __init__(self, database_path="outputs/agent_memory.db"):
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def initialize(self):
        """Create the interaction history table if it does not exist."""

        with sqlite3.connect(self.database_path) as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS interaction_events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent_id TEXT NOT NULL,
                    month INTEGER NOT NULL,
                    event_type TEXT NOT NULL,
                    sender_id TEXT,
                    recipient_id TEXT,
                    actual_message TEXT,
                    agent_interpretation TEXT,
                    outcome TEXT NOT NULL,
                    source_accuracy REAL,
                    emotional_appraisal TEXT,
                    additional_details TEXT
                )
            """)
            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_interaction_events_agent_time
                ON interaction_events (agent_id, month, event_id)
            """)

    def record_event(
        self,
        agent_id,
        month,
        event_type,
        outcome,
        sender_id=None,
        recipient_id=None,
        actual_message=None,
        agent_interpretation=None,
        source_accuracy=None,
        emotional_appraisal=None,
        additional_details=None,
    ):
        """Save one experience to an agent's persistent history."""

        if not agent_id:
            raise ValueError("Agent ID cannot be empty.")

        if month < 0:
            raise ValueError("Month cannot be negative.")

        if source_accuracy is not None:
            if not 0.0 <= source_accuracy <= 1.0:
                raise ValueError("Source accuracy must be between 0 and 1.")

        details_json = json.dumps(
            additional_details or {},
            ensure_ascii=False
        )

        with sqlite3.connect(self.database_path) as connection:
            cursor = connection.execute("""
                INSERT INTO interaction_events (
                    agent_id,
                    month,
                    event_type,
                    sender_id,
                    recipient_id,
                    actual_message,
                    agent_interpretation,
                    outcome,
                    source_accuracy,
                    emotional_appraisal,
                    additional_details
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                agent_id,
                month,
                event_type,
                sender_id,
                recipient_id,
                actual_message,
                agent_interpretation,
                outcome,
                source_accuracy,
                emotional_appraisal,
                details_json,
            ))

            return cursor.lastrowid

    def get_history(self, agent_id, limit=None):
        """Retrieve an agent's events in chronological order."""

        query = """
            SELECT *
            FROM interaction_events
            WHERE agent_id = ?
            ORDER BY month ASC, event_id ASC
        """

        parameters = [agent_id]

        if limit is not None:
            if limit < 1:
                raise ValueError("Limit must be at least 1.")

            query += " LIMIT ?"
            parameters.append(limit)

        with sqlite3.connect(self.database_path) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(
                query, parameters
            ).fetchall()

        events = []

        for row in rows:
            event = dict(row)
            event["additional_details"] = json.loads(
                event["additional_details"]
            )
            events.append(event)

        return events

    def retrieve_relevant_history(
        self,
        agent_id,
        other_agent_id=None,
        interaction_context=None,
        current_time=None,
        limit=5,
    ):
        """
        Retrieve a bounded set of relevant memories without changing history.

        Selection considers recency, participant relevance, interaction
        context, and recorded communication difficulties.
        """

        import re
        from datetime import datetime

        if not isinstance(agent_id, str) or not agent_id.strip():
            raise ValueError("Agent ID must be a non-empty string.")

        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or limit < 1
        ):
            raise ValueError("Limit must be a positive integer.")

        if other_agent_id is not None and (
            not isinstance(other_agent_id, str)
            or not other_agent_id.strip()
        ):
            raise ValueError(
                "Other agent ID must be a non-empty string or None."
            )

        if interaction_context is not None and not isinstance(
            interaction_context, dict
        ):
            raise ValueError(
                "Interaction context must be a dictionary or None."
            )

        # Retrieve the agent's existing memories. Nothing is deleted.
        history = self.get_history(agent_id)

        if not history:
            return {
                "events": [],
                "audit": {
                    "candidate_count": 0,
                    "evaluated_count": 0,
                    "selected_count": 0,
                    "selected_event_ids": [],
                    "selection_method": "relevance_ranked",
                    "limit": limit,
                    "scoring_parameters": {
                        "base_score": 1.0,
                        "maximum_recency_score": 3.0,
                        "recency_decay_days": 30,
                        "same_interaction_partner": 4.0,
                        "maximum_context_overlap_score": 2.0,
                        "context_overlap_per_word": 0.5,
                        "maximum_communication_difficulty_score": 3.0,
                        "communication_difficulty_per_metric": 0.5,
                        "potentially_unresolved_experience": 2.0,
                    },
                },
            }

        # Convert the current simulation time into a datetime.
        if isinstance(current_time, str):
            try:
                current_time = datetime.fromisoformat(current_time)
            except ValueError:
                current_time = None

        # Identify meaningful words in the current interaction.
        context_text = json.dumps(
            interaction_context or {},
            ensure_ascii=False,
            default=str,
        ).lower()

        stop_words = {
            "the", "and", "for", "with", "that", "this", "from",
            "have", "has", "was", "were", "are", "you", "your",
            "they", "their", "them", "what", "when", "where",
            "how", "why", "who", "into", "about", "would",
            "could", "should", "can", "not", "but", "its",
        }

        context_words = {
            word for word in re.findall(r"[a-z]{4,}", context_text)
            if word not in stop_words
        }

        scored_events = []

        for event in history:
            details = event.get("additional_details") or {}
            score = 1.0
            reasons = ["base_memory_relevance"]

            score_breakdown = {
                "base": 1.0,
                "recency": 0.0,
                "interaction_partner": 0.0,
                "context_overlap": 0.0,
                "communication_difficulty": 0.0,
                "potentially_unresolved": 0.0,
            }

            # 1. Recency: newer memories receive a modest advantage.
            occurred_at = details.get("occurred_at")

            if occurred_at and current_time:
                try:
                    event_time = datetime.fromisoformat(occurred_at)

                    comparison_time = current_time

                    # Normalise timezone-aware timestamps to UTC.
                    if event_time.tzinfo is not None:
                        event_time = event_time.astimezone(
                            timezone.utc
                        )
                    else:
                        event_time = event_time.replace(
                            tzinfo=timezone.utc
                        )

                    if comparison_time.tzinfo is not None:
                        comparison_time = comparison_time.astimezone(
                            timezone.utc
                        )
                    else:
                        comparison_time = comparison_time.replace(
                            tzinfo=timezone.utc
                        )

                    # Future-dated memories receive no recency bonus.
                    age_seconds = (
                        comparison_time - event_time
                    ).total_seconds()

                    if age_seconds >= 0:
                        age_days = age_seconds / 86400
                        recency_score = max(
                            0,
                            3 - age_days / 30,
                        )

                        if recency_score > 0:
                            score += recency_score
                            score_breakdown["recency"] = recency_score
                            reasons.append("recent_memory")

                except (TypeError, ValueError):
                    pass

            # 2. Relevance to the current conversation partner.
            if other_agent_id and other_agent_id in {
                event.get("sender_id"),
                event.get("recipient_id"),
            }:
                score += 4
                score_breakdown["interaction_partner"] = 4.0
                reasons.append("same_interaction_partner")

            # 3. Relevance to the current interaction.
            event_text = " ".join([
                str(event.get("actual_message") or ""),
                str(event.get("agent_interpretation") or ""),
                json.dumps(details, ensure_ascii=False, default=str),
            ]).lower()

            event_words = set(
                re.findall(r"[a-z]{4,}", event_text)
            )

            overlap = context_words.intersection(event_words)

            if overlap:
                context_score = min(2, len(overlap) * 0.5)
                score += context_score
                score_breakdown["context_overlap"] = context_score
                reasons.append("interaction_context_overlap")

            # 4. Recorded communication difficulties.
            metrics = details.get(
                "communication_event_metrics", {}
            )

            if isinstance(metrics, dict):
                difficulty_count = 0

                for key, value in metrics.items():
                    if not isinstance(key, str):
                        continue

                    key_lower = key.lower()

                    if any(term in key_lower for term in (
                        "breakdown",
                        "difficulty",
                        "missed",
                        "clarification",
                        "repetition",
                        "repair",
                    )):
                        if isinstance(value, bool):
                            if value:
                                difficulty_count += 1

                        elif isinstance(value, (int, float)):
                            if value > 0:
                                difficulty_count += 1

                        elif isinstance(value, str):
                            if value.strip().lower() in {
                                "1", "true", "yes"
                            }:
                                difficulty_count += 1

                if difficulty_count:
                    difficulty_score = min(3, difficulty_count * 0.5)
                    score += difficulty_score
                    score_breakdown["communication_difficulty"] = (
                        difficulty_score
                    )
                    reasons.append("recorded_communication_difficulty")

            # 5. Preserve potentially unresolved experiences using
            # structured, qualified participant assessments.
            experience_assessment = details.get(
                "experience_assessment"
            )

            if isinstance(experience_assessment, dict):
                assessment = experience_assessment.get("assessment")

                if (
                    experience_assessment.get("status") == "assessed"
                    and isinstance(assessment, dict)
                    and assessment.get("evidence_status")
                    == "llm_assessed_not_verified"
                    and assessment.get("verification_status")
                    == "not_verified"
                    and assessment.get("assessment_source") == "local_llm"
                    and assessment.get("assessment_confidence")
                    in {"moderate", "high"}
                ):
                    metrics = assessment.get("metrics")

                    if (
                        isinstance(metrics, dict)
                        and metrics.get("unresolved_communication_need")
                        == "yes"
                    ):
                        score += 2.0
                        score_breakdown["potentially_unresolved"] = 2.0
                        reasons.append(
                            "llm_assessed_potentially_unresolved_experience"
                        )

            # Finalise the score and retain the scored event.
            score_breakdown["total"] = round(score, 2)

            selected_event = dict(event)
            selected_event["retrieval_score"] = round(score, 2)
            selected_event["_retrieval_score_raw"] = score
            selected_event["retrieval_reasons"] = reasons
            selected_event["score_breakdown"] = score_breakdown

            scored_events.append(selected_event)

        # Rank by relevance, then recency, then event ID.
        scored_events.sort(
            key=lambda event: (
                event["_retrieval_score_raw"],
                event["month"],
                event["event_id"],
            ),
            reverse=True,
        )

        selected = scored_events[:limit]

        # Return selected memories in chronological order.
        selected.sort(
            key=lambda event: (
                event["month"],
                event["event_id"],
            )
        )

        for event in selected:
            event.pop("_retrieval_score_raw", None)

        return {
            "events": selected,
            "audit": {
                "candidate_count": len(history),
                "evaluated_count": len(scored_events),
                "selected_count": len(selected),
                "selected_event_ids": [
                    event["event_id"] for event in selected
                ],
                "selection_method": "relevance_ranked",
                "limit": limit,
                "scoring_parameters": {
                    "base_score": 1.0,
                    "maximum_recency_score": 3.0,
                    "recency_decay_days": 30,
                    "same_interaction_partner": 4.0,
                    "maximum_context_overlap_score": 2.0,
                    "context_overlap_per_word": 0.5,
                    "maximum_communication_difficulty_score": 3.0,
                    "communication_difficulty_per_metric": 0.5,
                    "potentially_unresolved_experience": 2.0,
                },
            },
        }
