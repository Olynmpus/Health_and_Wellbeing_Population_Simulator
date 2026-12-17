#!/usr/bin/env python3
"""Revised descriptive analysis and publication figures for HH-COMM-001."""

import argparse
import json
import hashlib
from pathlib import Path
from collections import Counter, defaultdict

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "outputs/HH-COMM-001_30day_30agents_run02"
OUT = ROOT / "outputs/analysis/HH-COMM-001_revised"
FIG = OUT / "figures"
TAB = OUT / "tables"
LOG = OUT / "logs"

ARMS = {
    "deterministic_control": "Deterministic",
    "llm_communication": "LLM",
}

COLORS = {
    "Deterministic": "#4C91E8",
    "LLM": "#65BE83",
    "positive": "#65A879",
    "neutral": "#9CA3AF",
    "negative": "#D47777",
}

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.labelsize": 10,
    "figure.dpi": 120,
    "savefig.dpi": 300,
    "axes.spines.top": False,
    "axes.spines.right": False,
})


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_events(path):
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def get_pair(event):
    communication = event.get("communication") or {}
    speaker = communication.get("speaker_id")
    listener = communication.get("listener_id")
    if not speaker or not listener:
        return None
    if speaker == listener:
        return None
    return tuple(sorted((speaker, listener)))


def get_message(event):
    communication = event.get("communication") or {}
    return (
        communication.get("intended_message")
        or communication.get("perceived_message")
        or ""
    )


def save_figure(name):
    plt.tight_layout()
    plt.subplots_adjust(bottom=0.27, top=0.86)
    plt.savefig(FIG / f"{name}.png", bbox_inches="tight")
    plt.savefig(FIG / f"{name}.pdf", bbox_inches="tight")
    plt.close()


def validate_inputs(events_by_arm, summaries, states_by_arm):
    expected = {
        "Deterministic": {
            "events": 1414,
            "initiation": 316,
            "repair_decision": 197,
            "communication_repair": 140,
            "communication_response": 445,
            "connections": 50,
            "isolates": 1,
        },
        "LLM": {
            "events": 1395,
            "initiation": 353,
            "repair_decision": 75,
            "communication_repair": 44,
            "communication_response": 570,
            "connections": 48,
            "isolates": 2,
        },
    }

    for arm, events in events_by_arm.items():
        counts = Counter(e.get("event_type") for e in events)
        assert len(events) == expected[arm]["events"], (
            arm, len(events), expected[arm]["events"]
        )
        event_checks = {
            "communication_initiation": "initiation",
            "repair_decision": "repair_decision",
            "communication_repair": "communication_repair",
            "communication_response": "communication_response",
        }

        for event_type, expected_key in event_checks.items():
            actual = counts[event_type]
            required = expected[arm][expected_key]
            assert actual == required, (
                f"{arm}: {event_type}: expected {required}, got {actual}"
            )

        agents = set(states_by_arm[arm]["agent_id"].dropna().astype(str))
        assert len(agents) == 30, (arm, len(agents))

    llm_messages = [
        e for e in events_by_arm["LLM"]
        if e.get("event_type") in (
            "communication_initiation", "communication_repair"
        ) and get_message(e).strip()
    ]
    assert len(llm_messages) == 397, len(llm_messages)

    return expected


def make_network(events, agents):
    graph = nx.Graph()
    graph.add_nodes_from(sorted(agents))

    for event in events:
        if event.get("event_type") == "communication_initiation":
            pair = get_pair(event)
            if pair:
                graph.add_edge(*pair)

    return graph


def sentiment_analysis(events_by_arm):
    analyzer = SentimentIntensityAnalyzer()
    rows = []

    for event in events_by_arm["LLM"]:
        event_type = event.get("event_type")
        if event_type not in (
            "communication_initiation", "communication_repair"
        ):
            continue

        message = get_message(event)
        if not message.strip():
            continue

        score = analyzer.polarity_scores(message)["compound"]
        if score >= 0.05:
            label = "positive"
        elif score <= -0.05:
            label = "negative"
        else:
            label = "neutral"

        rows.append({
            "event_id": event.get("event_id"),
            "timestamp": event.get("timestamp"),
            "event_type": event_type,
            "action": event.get("action"),
            "speaker_id": (event.get("communication") or {}).get("speaker_id"),
            "listener_id": (event.get("communication") or {}).get("listener_id"),
            "message": message,
            "vader_compound": score,
            "vader_class": label,
            "word_count": len(message.split()),
        })

    frame = pd.DataFrame(rows)
    frame.to_csv(TAB / "vader_message_sentiment.csv", index=False)
    return frame


def figure_01(sentiment):
    grouped = (
        sentiment.groupby(["event_type", "vader_class"])
        .size().unstack(fill_value=0)
    )
    grouped = grouped.reindex(
        columns=["positive", "neutral", "negative"], fill_value=0
    )
    ax = grouped.plot(
        kind="bar",
        color=[COLORS[x] for x in grouped.columns],
        figsize=(8, 5),
    )
    ax.set_title("Sentiment polarity of LLM-generated messages")
    ax.set_xlabel("Message type")
    ax.set_ylabel("Number of messages")
    ax.text(0.5, -0.22,
            "VADER measures text polarity, not emotional state.",
            transform=ax.transAxes, ha="center", fontsize=9)
    ax.set_xticklabels(["Initiation", "Repair"], rotation=0)
    ax.legend(title="VADER classification")
    save_figure("figure_01_sentiment_classification")


def figure_02(sentiment):
    df = sentiment[
        sentiment["event_type"] == "communication_initiation"
    ].copy()
    df["date"] = pd.to_datetime(df["timestamp"]).dt.date
    daily = df.groupby("date")["vader_compound"].mean()

    plt.figure(figsize=(10, 5))
    plt.plot(daily.index, daily.values, marker="o", markersize=4,
             linewidth=1.8, color="#397DB5")
    plt.axhline(0, linestyle="--", linewidth=1, color="#777777")
    plt.ylim(-1.05, 1.05)
    plt.title("Daily polarity of LLM-generated initiation messages")
    plt.xlabel("Simulation date")
    plt.ylabel("Mean VADER compound score (-1 to +1)")
    plt.xticks(rotation=35)
    save_figure("figure_02_sentiment_over_time")


def figure_03(sentiment):
    df = sentiment[
        sentiment["event_type"] == "communication_repair"
    ].copy()

    strategies = [
        "provide_written_information",
        "repeat_information",
        "rephrase_information",
    ]
    labels = ["Written information", "Repeat information",
              "Rephrase information"]

    plt.figure(figsize=(9, 5))
    for i, (strategy, label) in enumerate(zip(strategies, labels)):
        values = df.loc[
            df["action"] == strategy, "vader_compound"
        ].dropna().tolist()

        if not values:
            continue

        # Deterministic horizontal jitter for readable individual observations.
        jitter = [((j % 5) - 2) * 0.035 for j in range(len(values))]
        plt.scatter(
            [i + x for x in jitter], values,
            s=48, alpha=0.75, color="#397DB5",
            edgecolors="white", linewidths=0.5,
        )
        mean_value = sum(values) / len(values)
        median_value = pd.Series(values).median()
        plt.scatter(i, mean_value, marker="D", s=75,
                    color="#D47732", zorder=4)
        plt.text(i, 1.07, f"n={len(values)}", ha="center", fontsize=9)
        plt.plot([i - 0.18, i + 0.18], [median_value, median_value],
                 color="#222222", linewidth=2)

    plt.axhline(0, linestyle="--", linewidth=1, color="#777777")
    plt.xticks(range(3), labels)
    plt.ylim(-1.1, 1.2)
    plt.ylabel("VADER compound score (-1 to +1)")
    plt.title("Text polarity of LLM-generated repair messages by strategy")
    plt.xlabel("Repair strategy")
    plt.scatter([], [], marker="D", color="#D47732", label="Mean")
    plt.plot([], [], color="#222222", linewidth=2, label="Median")
    plt.legend()
    save_figure("figure_03_repair_sentiment_by_strategy")


def figure_04(events_by_arm):
    # Include every repair action actually recorded in either arm.
    preferred_order = [
        "provide_written_information",
        "repeat_information",
        "rephrase_information",
        "decline_repair",
        "do_nothing",
    ]

    observed = {
        event.get("action")
        for events in events_by_arm.values()
        for event in events
        if event.get("event_type") == "repair_decision"
        and event.get("action")
    }

    actions = [a for a in preferred_order if a in observed]
    actions += sorted(observed - set(actions))

    if not actions:
        raise ValueError("No repair-decision actions found in experiment data.")

    labels = {
        "provide_written_information": "Written information",
        "repeat_information": "Repeat information",
        "rephrase_information": "Rephrase information",
        "decline_repair": "Decline repair",
        "do_nothing": "Do nothing",
    }
    display_labels = [labels.get(a, a.replace("_", " ").title())
                      for a in actions]

    fig, ax = plt.subplots(figsize=(11, 6))
    width = 0.36
    x = list(range(len(actions)))

    for offset, arm in zip([-width / 2, width / 2],
                           ["Deterministic", "LLM"]):
        decisions = [
            e for e in events_by_arm[arm]
            if e.get("event_type") == "repair_decision"
        ]
        counts = Counter(e.get("action") for e in decisions)
        total = len(decisions)
        values = [counts[a] for a in actions]
        percentages = [
            v / total * 100 if total else 0 for v in values
        ]

        bars = ax.bar(
            [i + offset for i in x],
            percentages,
            width,
            label=f"{arm} (n={total})",
            color=COLORS[arm],
        )

        for bar, count, pct in zip(bars, values, percentages):
            ax.annotate(
                f"{count}\n({pct:.1f}%)",
                (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                xytext=(0, 4), textcoords="offset points",
                ha="center", va="bottom", fontsize=8,
            )

    ax.set_xticks(x, display_labels, rotation=15, ha="right")
    ax.set_ylabel("Percentage of recorded repair decisions")
    ax.set_title("Repair decisions by recorded action")
    ax.legend()
    save_figure("figure_04_repair_decisions")


def figure_05(events_by_arm):
    # Each quantity is derived directly from its corresponding event type.
    categories = ["Clarification attempts", "Actual repair events"]

    fig, ax = plt.subplots(figsize=(8, 5))
    x = [0, 1]
    width = 0.34

    for offset, arm in zip([-width / 2, width / 2],
                           ["Deterministic", "LLM"]):
        events = events_by_arm[arm]

        initiations = [
            e for e in events
            if e.get("event_type") == "communication_initiation"
        ]
        clarification_decisions = [
            e for e in events
            if e.get("event_type") == "clarification_decision"
        ]
        clarification_attempts = sum(
            e.get("action") == "attempt_clarification"
            for e in clarification_decisions
        )
        repairs = [
            e for e in events
            if e.get("event_type") == "communication_repair"
        ]

        denominator = len(initiations)
        if denominator == 0:
            raise ValueError(f"{arm}: no communication initiations found.")

        counts = [clarification_attempts, len(repairs)]
        percentages = [count / denominator * 100 for count in counts]

        bars = ax.bar(
            [i + offset for i in x],
            percentages,
            width,
            color=COLORS[arm],
            label=f"{arm} (n={denominator})",
        )

        for bar, count, pct in zip(bars, counts, percentages):
            ax.annotate(
                f"{count}/{denominator}\n({pct:.1f}%)",
                (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                xytext=(0, 4), textcoords="offset points",
                ha="center", fontsize=8,
            )

    ax.set_xticks(x, categories)
    ax.set_ylabel("Percentage of communication initiations")
    ax.set_title("Clarification attempts and recorded communication repairs")
    ax.text(0.5, -0.32,
            "Both measures are percentages of communication initiations.",
            transform=ax.transAxes, ha="center", fontsize=8)
    ax.legend()
    save_figure("figure_05_clarification_and_repair")


def figure_06(events_by_arm):
    repairs = [
        e for e in events_by_arm["LLM"]
        if e.get("event_type") == "communication_repair"
    ]

    outcomes = Counter()
    for event in repairs:
        basis = event.get("decision_basis") or {}
        interpretation = basis.get("recipient_interpretation") or {}

        outcome = (
            interpretation.get("comprehension_assessment")
            or basis.get("comprehension")
            or "not_assessed"
        )

        if outcome not in (
            "understood",
            "partially_understood",
            "misunderstood",
            "not_assessed",
        ):
            outcome = "other_unrecognised"

        outcomes[outcome] += 1

    categories = [
        "understood",
        "partially_understood",
        "misunderstood",
        "not_assessed",
        "other_unrecognised",
    ]
    labels = [
        "Understood",
        "Partially understood",
        "Misunderstood",
        "Not assessed",
        "Other / unrecognised",
    ]
    values = [outcomes[x] for x in categories]

    # Every recorded repair must be represented in the figure.
    if sum(values) != len(repairs):
        raise AssertionError(
            f"Comprehension accounting mismatch: "
            f"{sum(values)} classified, {len(repairs)} repair events"
        )

    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(
        labels,
        values,
        color=["#65A879", "#E5B85C", "#D47777",
               "#9CA3AF", "#8B83B5"],
    )

    for bar, value in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.3,
            str(value),
            ha="center",
            fontsize=9,
        )

    ax.set_ylabel("Repair event count")
    ax.set_title(
        f"LLM-assessed comprehension following communication repair "
        f"(n={len(repairs)})"
    )
    ax.text(
        0.99, 0.98,
        "LLM-generated assessments; not independently verified or clinically validated",
        transform=ax.transAxes,
        ha="right", va="top", fontsize=10,
    )
    save_figure("figure_06_recorded_comprehension")


def figure_07(events_by_arm, states_by_arm):
    fig, axes = plt.subplots(1, 2, figsize=(14, 7))

    for ax, arm in zip(axes, ["Deterministic", "LLM"]):
        agents = set(
            states_by_arm[arm]["agent_id"].dropna().astype(str)
        )
        graph = make_network(events_by_arm[arm], agents)

        isolates = list(nx.isolates(graph))
        connected = [n for n in graph.nodes if n not in isolates]

        # Lay out connected component only. Place isolates separately.
        subgraph = graph.subgraph(connected)
        positions = nx.spring_layout(
            subgraph, seed=42, k=0.35, iterations=200
        ) if connected else {}

        # Shift the connected network to the centre-left.
        for node in positions:
            x, y = positions[node]
            positions[node] = (x - 0.45, y)

        # Place isolates in a separate right-hand column.
        for index, node in enumerate(sorted(isolates)):
            positions[node] = (
                1.45,
                0.65 - index * 0.65,
            )

        nx.draw_networkx_edges(
            graph, positions, ax=ax,
            edge_color="#929292", width=0.9, alpha=0.7,
        )
        nx.draw_networkx_nodes(
            graph, positions, nodelist=connected, ax=ax,
            node_color="#2583B8", node_size=115,
        )
        nx.draw_networkx_nodes(
            graph, positions, nodelist=isolates, ax=ax,
            node_color="#2583B8", node_size=115,
        )
        nx.draw_networkx_labels(
            graph, positions, ax=ax,
            labels={n: n.replace("PERSON-", "") for n in isolates},
            font_size=8,
        )

        ax.set_title(
            f"{arm} control\n"
            f"{graph.number_of_nodes()} agents, "
            f"{graph.number_of_edges()} unique connections\n"
            f"{len(isolates)} isolated agents"
        )
        ax.set_xlim(-1.8, 2.0)
        ax.set_ylim(-1.5, 1.5)
        ax.set_aspect("equal")
        ax.axis("off")

    fig.suptitle(
        "Observed communication networks during the 30-day simulation",
        fontsize=14,
    )
    save_figure("figure_07_communication_networks")


def figure_08(events_by_arm):
    fig, ax = plt.subplots(figsize=(10, 5))

    for arm in ["Deterministic", "LLM"]:
        daily_edges = defaultdict(set)

        for event in events_by_arm[arm]:
            if event.get("event_type") != "communication_initiation":
                continue
            pair = get_pair(event)
            if not pair:
                continue
            timestamp = event.get("timestamp")
            if timestamp:
                date = pd.to_datetime(timestamp).date()
                daily_edges[date].add(pair)

        cumulative = set()
        dates = []
        values = []
        for date in sorted(daily_edges):
            cumulative.update(daily_edges[date])
            dates.append(date)
            values.append(len(cumulative))

        ax.plot(
            dates, values, marker="o", markersize=3,
            linewidth=1.8, color=COLORS[arm], label=arm,
        )

    ax.set_title("Cumulative unique agent pairs observed through communication initiations")
    ax.set_xlabel("Simulation date")
    ax.set_ylabel("Cumulative unique communicating pairs")
    ax.legend()
    ax.tick_params(axis="x", rotation=35)
    save_figure("figure_08_network_growth")


def figure_09(events_by_arm, states_by_arm):
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))

    response_actions = ["continue_interaction", "withdraw", "do_nothing"]
    labels = ["Continue", "Withdraw", "Do nothing"]
    x = range(3)
    width = 0.34

    for offset, arm in zip([-width / 2, width / 2],
                           ["Deterministic", "LLM"]):
        responses = [
            e for e in events_by_arm[arm]
            if e.get("event_type") == "communication_response"
        ]
        counts = Counter(e.get("action") for e in responses)
        total = len(responses)
        values = [counts[a] / total * 100 for a in response_actions]

        bars = axes[0].bar(
            [i + offset for i in x], values, width,
            color=COLORS[arm], label=f"{arm} (n={total})",
        )
        for bar, action in zip(bars, response_actions):
            count = counts[action]
            pct = count / total * 100
            axes[0].annotate(
                f"{count}\n({pct:.1f}%)",
                (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                xytext=(0, 3), textcoords="offset points",
                ha="center", fontsize=8,
            )

    axes[0].set_xticks(x, labels)
    axes[0].set_ylabel("Percentage of recorded response events")
    axes[0].text(0.5, -0.27,
                  "Percentages calculated within each arm.",
                  transform=axes[0].transAxes, ha="center", fontsize=9)
    axes[0].set_title("Communication response actions")
    axes[0].legend()

    # Agent-level contact and withdrawal counts, including all 30 agents.
    for arm in ["Deterministic", "LLM"]:
        events = events_by_arm[arm]
        agents = set(
            states_by_arm[arm]["agent_id"].dropna().astype(str)
        )
        contacts = Counter()
        withdrawals = Counter()

        for event in events:
            if event.get("event_type") == "communication_initiation":
                pair = get_pair(event)
                if pair:
                    contacts[pair[0]] += 1
                    contacts[pair[1]] += 1

            if (
                event.get("event_type") == "communication_response"
                and event.get("action") == "withdraw"
            ):
                agent = event.get("initiating_agent_id")
                if agent:
                    withdrawals[agent] += 1

        axes[1].scatter(
            [contacts[a] for a in sorted(agents)],
            [withdrawals[a] for a in sorted(agents)],
            label=arm, alpha=0.8, color=COLORS[arm],
        )

    axes[1].set_xlabel("Initiation contact events involving agent")
    axes[1].set_ylabel("Recorded withdrawal responses received by agent")
    axes[1].set_title("Agent-level communication contacts and withdrawal responses")
    axes[1].legend()

    save_figure("figure_09_responses_and_withdrawal")



def build_figure_data_audit(
    events_by_arm, states_by_arm, sentiment, network_rows
):
    """Build a reproducible record of the data used by every figure."""

    rows = []

    def source_events(arm):
        key = next(k for k, v in ARMS.items() if v == arm)
        return str(RUN / key / "events.jsonl")

    def source_states(arm):
        key = next(k for k, v in ARMS.items() if v == arm)
        return str(RUN / key / "agent_states_daily.csv")

    def add(figure, sources, filters, observations,
            denominator, calculation, values):
        rows.append({
            "figure": figure,
            "source_files": "; ".join(sources),
            "event_filters": filters,
            "observations": observations,
            "denominator": denominator,
            "calculation": calculation,
            "plotted_values": json.dumps(values, sort_keys=True),
        })

    # Figure 1: LLM message sentiment classifications.
    grouped = (
        sentiment.groupby(["event_type", "vader_class"])
        .size().to_dict()
    )
    add(
        "Figure 1",
        [source_events("LLM")],
        "LLM communication_initiation and communication_repair; "
        "non-empty intended_message or perceived_message",
        len(sentiment),
        "Message count by event type and VADER class",
        "VADER compound thresholds: >=0.05 positive; "
        "<= -0.05 negative; otherwise neutral",
        {f"{event}|{label}": int(count)
         for (event, label), count in grouped.items()},
    )

    # Figure 2: daily mean polarity of initiation messages.
    f2 = sentiment[
        sentiment["event_type"] == "communication_initiation"
    ].copy()
    f2["date"] = pd.to_datetime(f2["timestamp"]).dt.date
    daily = f2.groupby("date")["vader_compound"].mean()
    add(
        "Figure 2",
        [source_events("LLM")],
        "LLM communication_initiation; non-empty message; valid timestamp",
        len(f2),
        "Messages per date",
        "Arithmetic mean of VADER compound scores per simulation date",
        {str(date): round(float(value), 6)
         for date, value in daily.items()},
    )

    # Figure 3: repair-message polarity by recorded strategy.
    f3 = sentiment[
        sentiment["event_type"] == "communication_repair"
    ].copy()
    repair_values = {}
    for action, group in f3.groupby("action", dropna=False):
        repair_values[str(action)] = {
            "n": int(len(group)),
            "mean": round(float(group["vader_compound"].mean()), 6),
            "median": round(float(group["vader_compound"].median()), 6),
        }
    add(
        "Figure 3",
        [source_events("LLM")],
        "LLM communication_repair; non-empty message",
        len(f3),
        "Repair messages per strategy",
        "Individual VADER scores, arithmetic mean and median",
        repair_values,
    )

    # Figure 4: repair decisions by action.
    f4_values = {}
    f4_n = 0
    for arm, events in events_by_arm.items():
        decisions = [
            e for e in events
            if e.get("event_type") == "repair_decision"
        ]
        counts = Counter(e.get("action", "<missing>") for e in decisions)
        f4_n += len(decisions)
        f4_values[arm] = {
            "n": len(decisions),
            "actions": dict(counts),
            "percentages": {
                str(action): round(count / len(decisions) * 100, 4)
                for action, count in counts.items()
            } if decisions else {},
        }
    add(
        "Figure 4",
        [source_events("Deterministic"), source_events("LLM")],
        "repair_decision events in each arm",
        f4_n,
        "Repair decisions within each arm",
        "Action counts divided by all repair decisions in the same arm",
        f4_values,
    )

    # Figure 5: clarification attempts and actual repair events.
    f5_values = {}
    f5_n = 0
    for arm, events in events_by_arm.items():
        initiations = [
            e for e in events
            if e.get("event_type") == "communication_initiation"
        ]
        clarifications = [
            e for e in events
            if e.get("event_type") == "clarification_decision"
        ]
        attempts = sum(
            e.get("action") == "attempt_clarification"
            for e in clarifications
        )
        repairs = [
            e for e in events
            if e.get("event_type") == "communication_repair"
        ]
        denominator = len(initiations)
        f5_n += len(clarifications) + len(repairs)
        f5_values[arm] = {
            "initiations": denominator,
            "clarification_decisions": len(clarifications),
            "clarification_attempts": attempts,
            "repair_events": len(repairs),
            "clarification_percentage": round(
                attempts / denominator * 100, 4
            ) if denominator else None,
            "repair_percentage": round(
                len(repairs) / denominator * 100, 4
            ) if denominator else None,
        }
    add(
        "Figure 5",
        [source_events("Deterministic"), source_events("LLM")],
        "communication_initiation; clarification_decision with "
        "action=attempt_clarification; communication_repair",
        f5_n,
        "Communication initiations within each arm",
        "Clarification attempts and repair events divided by "
        "communication initiations",
        f5_values,
    )

    # Figure 6: every LLM repair event must be classified.
    repairs = [
        e for e in events_by_arm["LLM"]
        if e.get("event_type") == "communication_repair"
    ]
    outcomes = Counter()
    for event in repairs:
        basis = event.get("decision_basis") or {}
        interpretation = basis.get("recipient_interpretation") or {}
        outcome = (
            interpretation.get("comprehension_assessment")
            or basis.get("comprehension")
            or "not_assessed"
        )
        if outcome not in (
            "understood", "partially_understood",
            "misunderstood", "not_assessed"
        ):
            outcome = "other_unrecognised"
        outcomes[outcome] += 1

    if sum(outcomes.values()) != len(repairs):
        raise AssertionError("Figure 6 accounting does not reconcile.")

    add(
        "Figure 6",
        [source_events("LLM")],
        "LLM communication_repair; recipient_interpretation or "
        "decision_basis comprehension assessment",
        len(repairs),
        "All LLM communication_repair events",
        "Count of recorded comprehension categories; missing values "
        "retained as not_assessed",
        dict(outcomes),
    )

    # Figure 7: network structure, including isolated agents.
    add(
        "Figure 7",
        [
            source_events("Deterministic"),
            source_events("LLM"),
            source_states("Deterministic"),
            source_states("LLM"),
        ],
        "communication_initiation sender-listener pairs; all agents "
        "from daily agent state files added as graph nodes",
        sum(row["agents"] for row in network_rows),
        "All agents in each arm",
        "Undirected unique dyads, isolates, mean degree and maximum degree",
        network_rows,
    )

    # Figure 8: cumulative unique communication dyads over time.
    f8_values = {}
    f8_n = 0
    for arm, events in events_by_arm.items():
        daily_edges = defaultdict(set)
        for event in events:
            if event.get("event_type") != "communication_initiation":
                continue
            pair = get_pair(event)
            timestamp = event.get("timestamp")
            if pair and timestamp:
                date = pd.to_datetime(timestamp).date()
                daily_edges[date].add(pair)
                f8_n += 1

        cumulative = set()
        points = {}
        for date in sorted(daily_edges):
            cumulative.update(daily_edges[date])
            points[str(date)] = len(cumulative)

        f8_values[arm] = {
            "daily_cumulative_unique_dyads": points,
            "final_unique_dyads": len(cumulative),
        }

    add(
        "Figure 8",
        [source_events("Deterministic"), source_events("LLM")],
        "communication_initiation with valid distinct sender/listener "
        "pair and timestamp",
        f8_n,
        "Unique dyads accumulated over simulation dates",
        "Cumulative count of unique undirected agent pairs",
        f8_values,
    )

    # Figure 9: response actions and agent-level contact/withdrawal.
    f9_values = {}
    f9_n = 0
    for arm, events in events_by_arm.items():
        responses = [
            e for e in events
            if e.get("event_type") == "communication_response"
        ]
        response_counts = Counter(
            e.get("action", "<missing>") for e in responses
        )
        initiations = [
            e for e in events
            if e.get("event_type") == "communication_initiation"
        ]
        agents = set(
            states_by_arm[arm]["agent_id"].dropna().astype(str)
        )
        contacts = Counter()
        withdrawals = Counter()

        for event in initiations:
            pair = get_pair(event)
            if pair:
                contacts[pair[0]] += 1
                contacts[pair[1]] += 1

        for event in responses:
            if event.get("action") == "withdraw":
                agent = event.get("initiating_agent_id")
                if agent:
                    withdrawals[agent] += 1

        f9_n += len(responses)
        f9_values[arm] = {
            "response_events": len(responses),
            "response_actions": dict(response_counts),
            "withdrawal_events": response_counts.get("withdraw", 0),
            "agents_in_scatter": len(agents),
            "agent_contact_and_withdrawal_counts": {
                agent: {
                    "contacts": contacts[agent],
                    "withdrawals": withdrawals[agent],
                }
                for agent in sorted(agents)
            },
        }

    add(
        "Figure 9",
        [
            source_events("Deterministic"),
            source_events("LLM"),
            source_states("Deterministic"),
            source_states("LLM"),
        ],
        "communication_response by action; communication_initiation "
        "sender/listener pairs; withdrawal attributed to "
        "initiating_agent_id; all agents included",
        f9_n,
        "Response events within each arm; 30 agents per arm",
        "Response action percentages and per-agent initiation contacts "
        "and withdrawal responses",
        f9_values,
    )

    return pd.DataFrame(rows)

def main():
    global RUN, OUT, FIG, TAB, LOG

    parser = argparse.ArgumentParser(
        description="Reproduce the HH-COMM-001 Run02 descriptive analysis."
    )
    parser.add_argument(
        "--input-dir", type=Path, default=RUN,
        help="Directory containing the two Run02 arm directories."
    )
    parser.add_argument(
        "--output-dir", type=Path, default=OUT,
        help="Directory for generated figures, tables and logs."
    )
    args = parser.parse_args()

    RUN = args.input_dir
    OUT = args.output_dir
    if not RUN.is_absolute():
        RUN = ROOT / RUN
    if not OUT.is_absolute():
        OUT = ROOT / OUT
    FIG = OUT / 'figures'
    TAB = OUT / 'tables'
    LOG = OUT / 'logs'

    for arm in ARMS:
        if not (RUN / arm / 'events.jsonl').is_file():
            parser.error(f'Missing Run02 event file for {arm}: {RUN / arm}')

    FIG.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)
    LOG.mkdir(parents=True, exist_ok=True)

    events_by_arm = {}
    summaries = {}
    states_by_arm = {}
    hashes = {}

    for key, label in ARMS.items():
        arm_dir = RUN / key
        metadata = load_json(arm_dir / "metadata.json")
        summary = load_json(arm_dir / "summary.json")

        assert summary["status"] == "completed"
        assert summary["days_completed"] == 30
        assert summary["population"] == 30
        assert metadata["random_seed"] == 42

        event_path = arm_dir / "events.jsonl"
        events_by_arm[label] = load_events(event_path)
        summaries[label] = summary

        state_frame = pd.read_csv(arm_dir / "agent_states_daily.csv")
        states_by_arm[label] = state_frame

        hashes[str(event_path.relative_to(RUN))] = hashlib.sha256(
            event_path.read_bytes()
        ).hexdigest()

    expected = validate_inputs(events_by_arm, summaries, states_by_arm)

    # Recalculate network counts including the full population.
    network_rows = []
    for arm in ["Deterministic", "LLM"]:
        agents = set(states_by_arm[arm]["agent_id"].dropna().astype(str))
        graph = make_network(events_by_arm[arm], agents)
        network_rows.append({
            "arm": arm,
            "agents": graph.number_of_nodes(),
            "connections": graph.number_of_edges(),
            "isolates": len(list(nx.isolates(graph))),
            "mean_degree": (
                sum(dict(graph.degree()).values()) / graph.number_of_nodes()
                if graph.number_of_nodes() else 0
            ),
            "maximum_degree": max(dict(graph.degree()).values()),
        })

    assert network_rows[0]["connections"] == 50
    assert network_rows[0]["isolates"] == 1
    assert network_rows[1]["connections"] == 48
    assert network_rows[1]["isolates"] == 2

    sentiment = sentiment_analysis(events_by_arm)

    figure_01(sentiment)
    figure_02(sentiment)
    figure_03(sentiment)
    figure_04(events_by_arm)
    figure_05(events_by_arm)
    figure_06(events_by_arm)
    figure_07(events_by_arm, states_by_arm)
    figure_08(events_by_arm)
    figure_09(events_by_arm, states_by_arm)

    figure_audit = build_figure_data_audit(
        events_by_arm, states_by_arm, sentiment, network_rows
    )
    figure_audit.to_csv(
        TAB / "figure_data_audit.csv", index=False
    )

    pd.DataFrame(network_rows).to_csv(
        TAB / "network_metrics.csv", index=False
    )

    # Event counts for audit.
    event_rows = []
    for arm, events in events_by_arm.items():
        counts = Counter(e.get("event_type") for e in events)
        for event_type, count in sorted(counts.items()):
            event_rows.append({
                "arm": arm,
                "event_type": event_type,
                "count": count,
            })
    pd.DataFrame(event_rows).to_csv(
        TAB / "event_summary.csv", index=False
    )

    # Repair decision table.
    decision_rows = []
    for arm, events in events_by_arm.items():
        decisions = [
            e for e in events if e.get("event_type") == "repair_decision"
        ]
        counts = Counter(e.get("action") for e in decisions)
        for action, count in counts.items():
            decision_rows.append({
                "arm": arm,
                "action": action,
                "count": count,
                "percentage": count / len(decisions) * 100,
            })
    pd.DataFrame(decision_rows).to_csv(
        TAB / "repair_decisions.csv", index=False
    )

    # Sentiment summary.
    sentiment_summary = (
        sentiment.groupby(["event_type", "vader_class"])
        .size().reset_index(name="count")
    )
    sentiment_summary.to_csv(
        TAB / "vader_sentiment_summary.csv", index=False
    )

    report = [
        "# HH-COMM-001 Revised Analysis",
        "",
        "This is a descriptive analysis of one completed 30-agent, 30-day paired simulation run.",
        "",
        "## Network metrics",
        "",
        "| Arm | Agents | Unique connections | Isolates | Mean degree | Maximum degree |",
        "|---|---:|---:|---:|---:|---:|",
    ]

    for row in network_rows:
        report.append(
            f"| {row['arm']} | {row['agents']} | {row['connections']} "
            f"| {row['isolates']} | {row['mean_degree']:.2f} "
            f"| {row['maximum_degree']} |"
        )

    report.extend([
        "",
        "## Sentiment method",
        "",
        "VADER compound polarity scores were used with conventional thresholds: "
        "positive >= 0.05, neutral between -0.05 and 0.05, negative <= -0.05.",
        "This is exploratory lexical polarity, not a validated measure of emotion, "
        "communication quality or comprehension.",
        "",
        "## Important limitations",
        "",
        "- One completed paired run; event records are not independent observations.",
        "- The arms compare integrated communication implementations, not isolated causal components.",
        "- VADER scores are exploratory and may misclassify reflective or context-dependent language.",
        "- LLM comprehension assessments are model judgements, not ground truth.",
        "- The deterministic control used a fixed message and a fixed `misunderstood` recipient interpretation; it did not execute the planned probabilistic comprehension method.",
        "- Deterministic comprehension records are not probabilistic outcomes and must not be interpreted as a valid probabilistic comparator.",
        "- Network edges represent communication initiations, not friendship or social support.",
        "- Withdrawal events are not a validated measure of social isolation.",
        "- No causal claims should be inferred from this single run.",
        "",
        "## Figures",
        "",
    ])
    report.extend(
        f"{i}. {name}"
        for i, name in enumerate([
            "Sentiment classification",
            "Daily sentiment polarity",
            "Repair sentiment by strategy",
            "Repair decisions",
            "Clarification and repair",
            "Recorded comprehension",
            "Communication networks",
            "Network growth",
            "Responses and withdrawal",
        ], 1)
    )

    (OUT / "analysis_summary.md").write_text(
        "\n".join(report), encoding="utf-8"
    )

    repo_root = Path(__file__).resolve().parents[1]

    manifest = {
        "experiment": "HH-COMM-001",
        "run": RUN.resolve().relative_to(repo_root).as_posix(),
        "analysis_output": OUT.resolve().relative_to(repo_root).as_posix(),
        "script": Path(__file__).resolve().relative_to(repo_root).as_posix(),
        "input_sha256": hashes,
        "network_metrics": network_rows,
        "sentiment_method": "VADER compound polarity",
        "generated_at": pd.Timestamp.now().isoformat(),
    }
    (LOG / "analysis_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )

    print("\nREVISED ANALYSIS COMPLETED")
    print("Output:", OUT)
    print("\nNetwork metrics:")
    print(pd.DataFrame(network_rows).to_string(index=False))
    print("\nSentiment classifications:")
    print(sentiment["vader_class"].value_counts().to_string())
    print("\nFigures generated:", len(list(FIG.glob("*.png"))))
    print("PDF figures generated:", len(list(FIG.glob("*.pdf"))))


if __name__ == "__main__":
    main()
