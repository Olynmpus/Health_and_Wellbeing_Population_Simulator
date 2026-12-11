"""Read-only reporting dashboard for synthetic population experiments."""

import math
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dashboard.data import (
    AUTONOMOUS_DB,
    SCRIPTED_DB,
    agents_in,
    agent_interactions,
    get_experiment_catalogue,
    load_events,
    load_experiment_outputs,
)


# ---------------------------------------------------------------------
# Page setup and visual style
# ---------------------------------------------------------------------

st.set_page_config(
    page_title="Population Experience Simulator",
    page_icon="◉",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
    .stApp {
        background: #F7F8F6;
        color: #26343A;
    }

    [data-testid="stHeader"] {
        background: rgba(247, 248, 246, 0.95);
    }

    .block-container {
        max-width: 1440px;
        padding-top: 2.2rem;
        padding-bottom: 4rem;
    }

    h1, h2, h3 {
        color: #20343B;
        letter-spacing: -0.025em;
    }

    h1 {
        font-size: 2.5rem !important;
        font-weight: 650 !important;
    }

    h2 {
        font-size: 1.65rem !important;
        font-weight: 620 !important;
        margin-top: 1.4rem;
    }

    h3 {
        font-size: 1.1rem !important;
        font-weight: 620 !important;
    }

    p, li, label {
        color: #526168;
    }

    .intro {
        font-size: 1.08rem;
        line-height: 1.65;
        color: #58686D;
        max-width: 950px;
        margin-bottom: 1.6rem;
    }

    .eyebrow {
        color: #27847E;
        font-size: 0.76rem;
        font-weight: 700;
        letter-spacing: 0.13em;
        text-transform: uppercase;
        margin-bottom: 0.45rem;
    }

    .stat {
        background: #FFFFFF;
        border: 1px solid #E5EAE7;
        border-radius: 12px;
        padding: 1.15rem 1.25rem;
        min-height: 112px;
    }

    .stat-label {
        color: #718087;
        font-size: 0.82rem;
        margin-bottom: 0.5rem;
    }

    .stat-value {
        color: #20343B;
        font-size: 1.85rem;
        font-weight: 650;
        letter-spacing: -0.04em;
        overflow-wrap: anywhere;
    }

    .stat-note {
        color: #879398;
        font-size: 0.76rem;
        margin-top: 0.25rem;
    }

    .section-note {
        color: #758187;
        font-size: 0.88rem;
        line-height: 1.55;
    }

    [data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid #E5EAE7;
        border-radius: 12px;
        padding: 1rem;
    }

    [data-testid="stMetricLabel"] {
        color: #718087;
    }

    [data-testid="stMetricValue"] {
        color: #20343B;
    }

    div[data-testid="stExpander"] {
        border: 1px solid #E5EAE7;
        border-radius: 10px;
        background: #FFFFFF;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 1.2rem;
        border-bottom: 1px solid #E1E7E4;
    }

    .stTabs [data-baseweb="tab"] {
        color: #68777C;
        font-weight: 600;
    }

    .stTabs [aria-selected="true"] {
        color: #167C76 !important;
    }

    hr {
        border-color: #E4EAE7;
    }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------

def stat_card(label, value, note=""):
    st.markdown(
        f"""
        <div class="stat">
            <div class="stat-label">{label}</div>
            <div class="stat-value">{value}</div>
            <div class="stat-note">{note}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def chart_style(fig, height=350):
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Arial", color="#526168", size=12),
        margin=dict(l=10, r=20, t=30, b=10),
        legend_title_text="",
    )
    fig.update_xaxes(showgrid=False, zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor="#E8ECE9", zeroline=False)
    return fig


def frame(records):
    """Convert records to a dataframe, preserving missing-data semantics."""
    if records is None:
        return None
    return pd.DataFrame(records)


def numeric_columns(data, columns):
    """Convert selected dataframe columns to numeric values."""
    if data is None:
        return None

    result = data.copy()
    for column in columns:
        if column in result.columns:
            result[column] = pd.to_numeric(
                result[column],
                errors="coerce",
            )
    return result


def available_values(data, column):
    if data is None or data.empty or column not in data.columns:
        return []
    return sorted(data[column].dropna().astype(str).unique().tolist())


def filter_frame(data, column, label, key):
    """Add an optional multiselect filter to a dataframe."""
    if data is None or data.empty or column not in data.columns:
        return data

    values = available_values(data, column)
    if len(values) <= 1:
        return data

    selected = st.multiselect(
        label,
        values,
        default=values,
        key=key,
    )

    if not selected:
        return data.iloc[0:0]

    return data[data[column].astype(str).isin(selected)]


def show_missing(name):
    st.info(f"{name} is not available in the current outputs.")


def show_empty(name):
    st.info(f"{name} is available, but contains no records.")


def show_interpretation(text):
    st.caption(f"Interpretation: {text}")


def show_table(data, height=360):
    if data is None:
        show_missing("This dataset")
    elif data.empty:
        show_empty("This dataset")
    else:
        st.dataframe(
            data,
            use_container_width=True,
            hide_index=True,
            height=height,
        )


def show_probability_chart(
    data,
    category,
    value="probability",
    colour=None,
    title=None,
    height=370,
):
    if data is None:
        show_missing("The probability data")
        return

    if data.empty:
        show_empty("The probability data")
        return

    if category not in data.columns or value not in data.columns:
        st.warning("The expected chart fields are not present.")
        return

    plot_data = numeric_columns(data, [value]).dropna(subset=[value])
    if plot_data.empty:
        st.info("No numeric probability values are available.")
        return

    fig = px.bar(
        plot_data,
        x=category,
        y=value,
        color=colour if colour in plot_data.columns else None,
        barmode="group",
        title=title,
        labels={value: "Probability", category: ""},
        color_discrete_sequence=["#27847E", "#64849A", "#A4B8B2"],
    )
    fig.update_yaxes(tickformat=".0%", rangemode="tozero")
    st.plotly_chart(
        chart_style(fig, height),
        use_container_width=True,
    )


def show_state_change_chart(data, title="Mean state changes"):
    if data is None:
        show_missing("State-change data")
        return

    if data.empty:
        show_empty("State-change data")
        return

    change_columns = [
        column for column in data.columns
        if column.endswith("_change")
    ]

    if not change_columns:
        st.info("No state-change fields were found.")
        return

    numeric = numeric_columns(data, change_columns)
    means = numeric[change_columns].mean().dropna()

    if means.empty:
        st.info("No numeric state changes are available.")
        return

    chart_data = means.rename_axis("State").reset_index(name="Mean change")
    chart_data["State"] = (
        chart_data["State"]
        .str.replace("_change", "", regex=False)
        .str.replace("_", " ")
        .str.title()
    )

    fig = px.bar(
        chart_data,
        x="State",
        y="Mean change",
        title=title,
        color_discrete_sequence=["#27847E"],
    )
    fig.add_hline(y=0, line_dash="dash", line_color="#879398")
    st.plotly_chart(
        chart_style(fig, 340),
        use_container_width=True,
    )


def display_assessment(details):
    assessment = details.get("experience_assessment") or {}
    status = assessment.get("status", "not_recorded")

    labels = {
        "not_run": "Not run",
        "not_recorded": "Not recorded",
        "completed": "Completed",
        "failed": "Failed",
    }
    st.caption(
        f"Experience assessment: {labels.get(status, status)}"
    )

    if assessment.get("error"):
        st.caption(f"Assessment note: {assessment['error']}")

    if assessment.get("assessment") is not None:
        st.json(assessment["assessment"])


def show_experiment_header(catalogue_entry):
    st.markdown(f"### {catalogue_entry['name']}")
    st.markdown(
        f'<p class="section-note">{catalogue_entry["description"]}</p>',
        unsafe_allow_html=True,
    )
    st.markdown(f"**Purpose:** {catalogue_entry['purpose']}")
    show_interpretation(catalogue_entry["interpretation"])


# ---------------------------------------------------------------------
# Load registered experiment outputs
# ---------------------------------------------------------------------

catalogue = get_experiment_catalogue()
catalogue_by_id = {item["id"]: item for item in catalogue}

experiment_data = {}
load_errors = {}

for entry in catalogue:
    try:
        experiment_data[entry["id"]] = load_experiment_outputs(entry["id"])
    except Exception as error:
        experiment_data[entry["id"]] = {}
        load_errors[entry["id"]] = str(error)

population_outputs = experiment_data.get("population", {})
snapshot = population_outputs.get("snapshot") or {}

metadata = snapshot.get("metadata", {})
population_size = metadata.get("population_size", 0)

autonomous_events = load_events(AUTONOMOUS_DB)
scripted_events = load_events(SCRIPTED_DB)


# ---------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------

st.markdown(
    '<div class="eyebrow">Population simulation · Results and analysis</div>',
    unsafe_allow_html=True,
)
st.title("Population experience simulator")

st.markdown(
    """
    <div class="intro">
    An independent reporting interface for exploring synthetic population
    characteristics, modelled decisions, communication experiences,
    longitudinal state changes and experiment sensitivity results.
    </div>
    """,
    unsafe_allow_html=True,
)

st.caption(
    "Read-only reporting interface · Synthetic and controlled model outputs "
    "· Not a population forecast or clinical assessment"
)


# ---------------------------------------------------------------------
# Navigation
# ---------------------------------------------------------------------

(
    overview_tab,
    population_tab,
    behaviour_tab,
    experience_tab,
    longitudinal_tab,
    sensitivity_tab,
    communication_tab,
) = st.tabs([
    "Overview",
    "Population",
    "Behaviour",
    "Experience and change",
    "Longitudinal",
    "Sensitivity",
    "Communication",
])


# =====================================================================
# 01 — OVERVIEW
# =====================================================================

with overview_tab:
    st.markdown("## Experiment overview")
    st.markdown(
        '<p class="section-note">Availability and scope of the generated '
        'experiment outputs. The dashboard reads existing files; it does '
        'not initiate experiments.</p>',
        unsafe_allow_html=True,
    )

    available_experiments = sum(
        item["status"] == "complete" for item in catalogue
    )
    available_outputs = sum(
        item["available_outputs"] for item in catalogue
    )
    total_outputs = sum(
        item["total_outputs"] for item in catalogue
    )

    decision_records = experiment_data.get(
        "closed_loop", {}
    ).get("decisions")
    replicate_records = experiment_data.get(
        "closed_loop", {}
    ).get("replicate_summary")

    decision_count = (
        len(decision_records) if decision_records is not None else 0
    )
    replicate_count = (
        len(replicate_records) if replicate_records is not None else 0
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        stat_card(
            "Registered experiments",
            len(catalogue),
            "Across the project",
        )
    with c2:
        stat_card(
            "Complete datasets",
            f"{available_experiments}/{len(catalogue)}",
            "All registered outputs present",
        )
    with c3:
        stat_card(
            "Available output files",
            f"{available_outputs}/{total_outputs}",
            "Experiment data files",
        )
    with c4:
        stat_card(
            "Closed-loop decisions",
            f"{decision_count:,}",
            f"{replicate_count:,} replicate records",
        )

    st.divider()
    st.markdown("### Experiment catalogue")

    catalogue_rows = []
    for item in catalogue:
        catalogue_rows.append({
            "Experiment": item["name"],
            "Category": item["category"],
            "Status": item["status"].title(),
            "Available outputs": (
                f'{item["available_outputs"]}/{item["total_outputs"]}'
            ),
        })

    st.dataframe(
        pd.DataFrame(catalogue_rows),
        use_container_width=True,
        hide_index=True,
    )

    for item in catalogue:
        with st.expander(item["name"]):
            st.write(item["description"])
            st.markdown(f"**Purpose:** {item['purpose']}")
            st.caption(item["interpretation"])

            for output_name, status in item["outputs"].items():
                label = "Available" if status["available"] else "Missing"
                st.write(
                    f"- {output_name}: **{label}** "
                    f"({Path(status['path']).name})"
                )

    st.divider()
    st.markdown("### Population reference")

    if snapshot:
        c1, c2, c3 = st.columns(3)
        with c1:
            stat_card(
                "Synthetic population",
                f"{population_size:,}",
                "Initial population snapshot",
            )
        with c2:
            stat_card(
                "Experiment identifier",
                metadata.get("experiment_id", "Not recorded"),
                "Population configuration",
            )
        with c3:
            stat_card(
                "Random seed",
                metadata.get("random_seed", "Not recorded"),
                "Population generation",
            )

        st.write(
            metadata.get(
                "experiment_name",
                "Population experiment",
            )
        )
        st.caption(
            f"Country profile: {metadata.get('country_name', 'Not specified')} "
            f"· Evidence status: "
            f"{metadata.get('evidence_status', 'Not specified')}"
        )
        st.caption(
            metadata.get(
                "description",
                "No population description recorded.",
            )
        )
    else:
        show_missing("Population snapshot")

    if load_errors:
        st.warning("One or more experiment outputs could not be loaded.")
        for experiment_id, error in load_errors.items():
            st.caption(f"{experiment_id}: {error}")

    st.divider()
    st.markdown("### Important interpretation limits")
    st.markdown("""
    - Synthetic population distributions are model initialisation inputs,
      not observed population statistics.
    - Controlled experiments show the behaviour of the current model under
      specified inputs; they do not establish real-world behavioural effects.
    - Replicates are simulation runs, not independent human participants.
    - Scripted communication outcomes and deterministic test conditions
      must not be interpreted as naturally occurring behaviour.
    - LLM-generated messages, interpretations and assessments are model
      outputs, not verified accounts of human thoughts or experiences.
    """)


# =====================================================================
# 02 — POPULATION
# =====================================================================

with population_tab:
    st.markdown("## Population characteristics")

    if not snapshot:
        show_missing("Population snapshot")
    else:
        distributions = snapshot.get("profile_distributions", {})
        relationship_summary = snapshot.get("relationship_summary", {})

        c1, c2, c3 = st.columns(3)
        with c1:
            stat_card(
                "Synthetic agents",
                f"{population_size:,}",
                "Generated population",
            )
        with c2:
            stat_card(
                "Relationship records",
                f'{relationship_summary.get("directed_relationship_records", 0):,}',
                "Directed relationship records",
            )
        with c3:
            stat_card(
                "Evidence status",
                metadata.get("evidence_status", "Not specified")
                .replace("_", " ").title(),
                "Population assumptions",
            )

        st.divider()
        st.markdown("### Population composition")

        distribution_labels = {
            "age_group": "Age group",
            "geography": "Geography",
            "hearing_profile": "Hearing profile",
            "measured_hearing_status": "Measured hearing status",
            "self_reported_hearing_status": "Self-reported hearing status",
            "auditory_functional_status": "Auditory functional status",
            "role": "Agent role",
        }

        selected_distribution = st.selectbox(
            "Population characteristic",
            list(distribution_labels),
            format_func=lambda value: distribution_labels[value],
            key="population_distribution",
        )

        profile_frame = pd.DataFrame(
            distributions.get(selected_distribution, [])
        )

        if not profile_frame.empty:
            fig = px.bar(
                profile_frame.sort_values("count"),
                x="count",
                y="category",
                orientation="h",
                text="percentage",
                labels={
                    "count": "Number of agents",
                    "category": "",
                    "percentage": "Share",
                },
                color_discrete_sequence=["#27847E"],
            )
            fig.update_traces(
                texttemplate="%{text:.1f}%",
                textposition="outside",
                cliponaxis=False,
            )
            fig.update_layout(yaxis=dict(automargin=True))
            st.plotly_chart(
                chart_style(fig, 390),
                use_container_width=True,
            )
        else:
            st.info("No values are available for this characteristic.")

        st.divider()
        st.markdown("### Personality and agent states")

        trait_labels = {
            "extraversion": "Extraversion",
            "agreeableness": "Agreeableness",
            "conscientiousness": "Conscientiousness",
            "emotional_stability": "Emotional stability",
            "openness_to_experience": "Openness to experience",
            "personal_agency": "Personal agency",
        }

        state_labels = {
            "communication_confidence": "Communication confidence",
            "trust_in_services": "Trust in services",
            "perceived_support": "Perceived support",
            "help_seeking_intention": "Help-seeking intention",
            "social_participation": "Social participation",
            "perceived_loneliness": "Perceived loneliness",
            "frustration": "Frustration",
        }

        trait_data = snapshot.get("trait_distributions", {})
        state_data = snapshot.get("state_distributions", {})

        def show_numeric_distribution(title, data, labels, key):
            st.markdown(f"#### {title}")

            available = [
                field for field in labels
                if field in data and data[field].get("count", 0) > 0
            ]

            if not available:
                st.info("No individual-level values are available.")
                return

            selected = st.selectbox(
                f"Select {title.lower()}",
                available,
                format_func=lambda value: labels[value],
                key=key,
            )

            summary = data[selected]
            histogram = pd.DataFrame(summary.get("histogram", []))

            if not histogram.empty:
                fig = px.bar(
                    histogram,
                    x="interval",
                    y="count",
                    labels={
                        "interval": "Value range",
                        "count": "Number of agents",
                    },
                    color_discrete_sequence=["#5B8290"],
                    hover_data={"percentage": ":.2f%"},
                )
                fig.update_layout(
                    xaxis_title="Value (0–1)",
                    yaxis_title="Number of agents",
                    xaxis=dict(type="category"),
                )
                st.plotly_chart(
                    chart_style(fig, 280),
                    use_container_width=True,
                )

            statistics = [
                ("Mean", summary.get("mean")),
                ("Std. deviation", summary.get("std_dev")),
                ("Median", summary.get("median")),
                ("Minimum", summary.get("minimum")),
                ("Maximum", summary.get("maximum")),
            ]

            columns = st.columns(len(statistics))
            for column, (label, value) in zip(columns, statistics):
                with column:
                    display = (
                        f"{value:.3f}"
                        if isinstance(value, (int, float))
                        else "—"
                    )
                    stat_card(label, display, "Across individuals")

            st.caption(
                f'Interquartile range: {summary.get("q1", "—")}–'
                f'{summary.get("q3", "—")} · '
                f'{summary.get("count", 0):,} individual values'
            )

        left, right = st.columns(2, gap="large")
        with left:
            show_numeric_distribution(
                "Personality characteristics",
                trait_data,
                trait_labels,
                "trait_distribution",
            )
        with right:
            show_numeric_distribution(
                "Dynamic agent states",
                state_data,
                state_labels,
                "state_distribution",
            )

        st.divider()
        st.markdown("### Relationship network")

        network_edges = snapshot.get("network_edges", [])
        if network_edges:
            visible_edges = network_edges[:150]
            node_ids = sorted({
                edge["source"] for edge in visible_edges
            } | {
                edge["target"] for edge in visible_edges
            })

            positions = {}
            for index, node in enumerate(node_ids):
                angle = 2 * math.pi * index / max(len(node_ids), 1)
                positions[node] = (math.cos(angle), math.sin(angle))

            edge_x, edge_y = [], []
            for edge in visible_edges:
                x1, y1 = positions[edge["source"]]
                x2, y2 = positions[edge["target"]]
                edge_x.extend([x1, x2, None])
                edge_y.extend([y1, y2, None])

            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=edge_x,
                y=edge_y,
                mode="lines",
                line=dict(width=0.65, color="#B7C8C5"),
                hoverinfo="skip",
            ))
            fig.add_trace(go.Scatter(
                x=[positions[node][0] for node in node_ids],
                y=[positions[node][1] for node in node_ids],
                mode="markers",
                marker=dict(size=7, color="#27847E", opacity=0.8),
                text=node_ids,
                hovertemplate="Agent: %{text}<extra></extra>",
            ))
            fig.update_layout(
                height=480,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                margin=dict(l=10, r=10, t=10, b=10),
                showlegend=False,
                xaxis=dict(visible=False),
                yaxis=dict(visible=False, scaleanchor="x", scaleratio=1),
            )
            st.plotly_chart(fig, use_container_width=True)
            st.caption(
                f"Showing up to {len(visible_edges)} connections from "
                f"a stored sample of {len(network_edges)}."
            )
        else:
            st.info("No network sample is available.")

        type_counts = relationship_summary.get("relationship_types", {})
        if type_counts:
            type_frame = pd.DataFrame([
                {"Relationship": key.title(), "Records": value}
                for key, value in type_counts.items()
            ])
            fig = px.bar(
                type_frame,
                x="Relationship",
                y="Records",
                color_discrete_sequence=["#5B8290"],
            )
            st.plotly_chart(
                chart_style(fig, 260),
                use_container_width=True,
            )

        show_interpretation(
            "This is a static synthetic population snapshot. It is not "
            "an observed national population or a population forecast."
        )


# =====================================================================
# 03 — BEHAVIOUR
# =====================================================================

with behaviour_tab:
    entry = catalogue_by_id["closed_loop"]
    show_experiment_header(entry)

    outputs = experiment_data.get("closed_loop", {})
    decisions = frame(outputs.get("decisions"))
    replicates = frame(outputs.get("replicate_summary"))

    if decisions is None:
        show_missing("Closed-loop decision records")
    elif decisions.empty:
        show_empty("Closed-loop decision records")
    else:
        decisions = numeric_columns(
            decisions,
            [
                "probability",
                "communication_confidence",
                "trust_in_services",
                "perceived_support",
                "help_seeking_intention",
                "social_participation",
                "perceived_loneliness",
                "frustration",
            ],
        )

        c1, c2, c3 = st.columns(3)
        with c1:
            stat_card(
                "Decision records",
                f"{len(decisions):,}",
                "Recorded model decisions",
            )
        with c2:
            stat_card(
                "Profiles",
                decisions["profile"].nunique()
                if "profile" in decisions else "—",
                "Illustrative profiles",
            )
        with c3:
            stat_card(
                "Decision contexts",
                decisions["decision_context"].nunique()
                if "decision_context" in decisions else "—",
                "Recorded contexts",
            )

        st.divider()
        st.markdown("### Explore decision records")

        filtered = filter_frame(
            decisions, "profile", "Personality profile", "behaviour_profile"
        )
        filtered = filter_frame(
            filtered, "decision_context", "Decision context",
            "behaviour_context",
        )
        filtered = filter_frame(
            filtered, "selected_action", "Selected action",
            "behaviour_action",
        )

        if not filtered.empty:
            if "selected_action" in filtered.columns:
                action_counts = (
                    filtered["selected_action"]
                    .value_counts()
                    .rename_axis("Action")
                    .reset_index(name="Records")
                )
                fig = px.bar(
                    action_counts,
                    x="Action",
                    y="Records",
                    color_discrete_sequence=["#27847E"],
                )
                st.plotly_chart(
                    chart_style(fig, 330),
                    use_container_width=True,
                )

            probability_data = filtered.copy()
            if "selected_action" in probability_data.columns:
                show_probability_chart(
                    probability_data,
                    "selected_action",
                    "probability",
                    "profile",
                    "Decision probability by selected action and profile",
                )

            st.markdown("### Decision records")
            show_table(filtered, 420)
        else:
            st.info("No records match the selected filters.")

    st.divider()
    st.markdown("### Replicate-level results")

    if replicates is None:
        show_missing("Replicate summary")
    elif replicates.empty:
        show_empty("Replicate summary")
    else:
        replicates = numeric_columns(
            replicates,
            [
                "replicate",
                "decision_count",
                "initiation_decisions",
                "response_decisions",
                "clarification_decisions",
                "repair_decisions",
                "initiated_interactions",
                "events_communication_initiation",
                "events_clarification_decision",
                "events_repair_decision",
                "events_communication_repair",
                "events_communication_response",
                "outcome_misunderstood",
            ],
        )

        filtered_replicates = filter_frame(
            replicates,
            "profile",
            "Profile",
            "replicate_profile",
        )

        metric_options = [
            column for column in (
                "decision_count",
                "initiation_decisions",
                "response_decisions",
                "clarification_decisions",
                "repair_decisions",
                "initiated_interactions",
                "outcome_misunderstood",
            )
            if column in filtered_replicates.columns
        ]

        if metric_options:
            selected_metric = st.selectbox(
                "Replicate measure",
                metric_options,
                key="replicate_metric",
            )
            fig = px.box(
                filtered_replicates,
                x="profile",
                y=selected_metric,
                color="profile",
                points="all",
                labels={
                    selected_metric: selected_metric.replace("_", " ").title(),
                    "profile": "Profile",
                },
                color_discrete_sequence=["#27847E", "#64849A", "#A4B8B2"],
            )
            st.plotly_chart(
                chart_style(fig, 350),
                use_container_width=True,
            )

        show_table(filtered_replicates, 360)

    st.caption(
        "The closed-loop experiment uses controlled communication "
        "conditions and deterministic test doubles. Its replicates are "
        "simulation runs, not human participants or empirical observations."
    )


# =====================================================================
# 04 — EXPERIENCE AND CHANGE
# =====================================================================

with experience_tab:
    st.markdown("## Experience and state change")
    st.markdown(
        '<p class="section-note">Explore how specified experiences and '
        'conditions relate to modelled decisions and agent-state changes.</p>',
        unsafe_allow_html=True,
    )

    experience_choice = st.radio(
        "Experiment",
        [
            "Communication experience feedback",
            "Accumulated communication experience",
        ],
        horizontal=True,
        key="experience_experiment",
    )

    if experience_choice == "Communication experience feedback":
        experiment_id = "experience_feedback"
    else:
        experiment_id = "accumulated_experience"

    entry = catalogue_by_id[experiment_id]
    show_experiment_header(entry)
    outputs = experiment_data.get(experiment_id, {})

    if experiment_id == "experience_feedback":
        decisions = frame(outputs.get("decisions"))
        states = frame(outputs.get("state_changes"))

        st.markdown("### Decision probabilities")
        if decisions is not None and not decisions.empty:
            filtered = filter_frame(
                decisions, "condition", "Experience condition",
                "feedback_condition",
            )
            filtered = filter_frame(
                filtered, "decision_context", "Decision context",
                "feedback_context",
            )
            show_probability_chart(
                filtered,
                "action",
                "probability",
                "condition",
                "Decision probability by condition",
            )
            show_table(filtered)
        else:
            show_missing("Experience feedback decisions")

        st.divider()
        st.markdown("### State changes")
        if states is not None and not states.empty:
            if "condition" in states.columns:
                selected_condition = st.selectbox(
                    "Condition",
                    available_values(states, "condition"),
                    key="feedback_state_condition",
                )
                selected_states = states[
                    states["condition"].astype(str) == selected_condition
                ]
            else:
                selected_states = states

            state_columns = [
                column for column in selected_states.columns
                if column.endswith("_before")
                or column.endswith("_after")
                or column.endswith("_change")
            ]
            show_table(selected_states[state_columns])
            show_state_change_chart(
                selected_states,
                "State changes for selected condition",
            )
        else:
            show_missing("Experience feedback state changes")

    else:
        decisions = frame(outputs.get("decisions"))
        states = frame(outputs.get("states"))

        st.markdown("### Accumulated experience and decisions")
        if decisions is not None and not decisions.empty:
            decisions = numeric_columns(
                decisions,
                ["interaction_count", "probability"],
            )
            filtered = filter_frame(
                decisions, "scenario", "Scenario",
                "accumulated_scenario",
            )
            filtered = filter_frame(
                filtered, "decision_context", "Decision context",
                "accumulated_context",
            )
            filtered = filter_frame(
                filtered, "action", "Action",
                "accumulated_action",
            )

            show_probability_chart(
                filtered,
                "interaction_count",
                "probability",
                "action",
                "Decision probability across interaction counts",
            )
            show_table(filtered)
        else:
            show_missing("Accumulated experience decisions")

        st.divider()
        st.markdown("### Agent state across interaction counts")
        if states is not None and not states.empty:
            states = numeric_columns(
                states,
                [
                    "interaction_count",
                    "communication_confidence",
                    "social_participation",
                    "help_seeking_intention",
                    "trust_in_services",
                    "frustration",
                ],
            )
            filtered_states = filter_frame(
                states, "scenario", "Scenario",
                "accumulated_state_scenario",
            )

            state_options = [
                column for column in (
                    "communication_confidence",
                    "social_participation",
                    "help_seeking_intention",
                    "trust_in_services",
                    "frustration",
                )
                if column in filtered_states.columns
            ]

            if state_options:
                selected_state = st.selectbox(
                    "State measure",
                    state_options,
                    format_func=lambda value: value.replace("_", " ").title(),
                    key="accumulated_state_measure",
                )
                fig = px.line(
                    filtered_states,
                    x="interaction_count",
                    y=selected_state,
                    color="scenario",
                    markers=True,
                    labels={
                        "interaction_count": "Interaction count",
                        selected_state: selected_state.replace("_", " ").title(),
                    },
                )
                st.plotly_chart(
                    chart_style(fig, 350),
                    use_container_width=True,
                )

            show_table(filtered_states)
        else:
            show_missing("Accumulated experience states")


# =====================================================================
# 05 — LONGITUDINAL ANALYSIS
# =====================================================================

with longitudinal_tab:
    entry = catalogue_by_id["longitudinal"]
    show_experiment_header(entry)

    trajectory = frame(
        experiment_data.get("longitudinal", {}).get("trajectory")
    )

    if trajectory is None:
        show_missing("Longitudinal trajectory")
    elif trajectory.empty:
        show_empty("Longitudinal trajectory")
    else:
        trajectory = numeric_columns(
            trajectory,
            [
                "step",
                "communication_confidence",
                "trust_in_services",
                "perceived_support",
                "help_seeking_intention",
                "social_participation",
                "perceived_loneliness",
                "frustration",
                "probability",
            ],
        )

        c1, c2, c3 = st.columns(3)
        with c1:
            stat_card(
                "Trajectory records",
                f"{len(trajectory):,}",
                "Recorded steps",
            )
        with c2:
            stat_card(
                "Individuals",
                trajectory["agent_id"].nunique()
                if "agent_id" in trajectory else "—",
                "Illustrative agents",
            )
        with c3:
            stat_card(
                "Experience steps",
                trajectory["step"].nunique()
                if "step" in trajectory else "—",
                "Across trajectories",
            )

        st.divider()
        filtered = filter_frame(
            trajectory,
            "personality_profile",
            "Personality profile",
            "longitudinal_profile",
        )
        filtered = filter_frame(
            filtered,
            "agent_id",
            "Individual",
            "longitudinal_agent",
        )

        state_options = [
            column for column in (
                "communication_confidence",
                "trust_in_services",
                "perceived_support",
                "help_seeking_intention",
                "social_participation",
                "perceived_loneliness",
                "frustration",
            )
            if column in filtered.columns
        ]

        if state_options:
            selected_state = st.selectbox(
                "State measure",
                state_options,
                format_func=lambda value: value.replace("_", " ").title(),
                key="longitudinal_state",
            )

            fig = px.line(
                filtered,
                x="step",
                y=selected_state,
                color="agent_id",
                markers=True,
                hover_data=[
                    column for column in (
                        "experience",
                        "decision_context",
                        "sampled_action",
                    )
                    if column in filtered.columns
                ],
                labels={
                    "step": "Experience step",
                    selected_state: selected_state.replace("_", " ").title(),
                    "agent_id": "Individual",
                },
            )
            st.plotly_chart(
                chart_style(fig, 390),
                use_container_width=True,
            )

        st.markdown("### Recorded experience sequence")
        sequence_columns = [
            column for column in (
                "agent_id",
                "personality_profile",
                "step",
                "experience",
                "decision_context",
                "comprehension_context",
                "sampled_action",
            )
            if column in filtered.columns
        ]
        show_table(
            filtered[sequence_columns].sort_values(
                ["agent_id", "step"]
            ),
            420,
        )

        st.caption(
            "The experience sequence is controlled and specified for this "
            "experiment. It illustrates model responses to those inputs; "
            "it is not a prediction of an individual's future."
        )


# =====================================================================
# 06 — SENSITIVITY ANALYSIS
# =====================================================================

with sensitivity_tab:
    st.markdown("## Sensitivity and interaction analysis")
    st.markdown(
        '<p class="section-note">Explore how changing model inputs '
        'affects the probabilities assigned to available decisions.</p>',
        unsafe_allow_html=True,
    )

    sensitivity_choice = st.radio(
        "Analysis",
        [
            "Decision factor sensitivity",
            "Personality sensitivity",
            "Personality and circumstance interactions",
        ],
        horizontal=True,
        key="sensitivity_choice",
    )

    if sensitivity_choice == "Decision factor sensitivity":
        experiment_id = "factor_sensitivity"
    elif sensitivity_choice == "Personality sensitivity":
        experiment_id = "personality_sensitivity"
    else:
        experiment_id = "personality_interactions"

    entry = catalogue_by_id[experiment_id]
    show_experiment_header(entry)
    results = frame(
        experiment_data.get(experiment_id, {}).get("results")
    )

    if results is None:
        show_missing("Sensitivity results")
    elif results.empty:
        show_empty("Sensitivity results")
    else:
        if experiment_id == "factor_sensitivity":
            results = numeric_columns(results, ["factor_value", "probability"])

            filtered = filter_frame(
                results, "context", "Decision context",
                "factor_context",
            )
            filtered = filter_frame(
                filtered, "factor", "Factor",
                "factor_name",
            )
            filtered = filter_frame(
                filtered, "action", "Action",
                "factor_action",
            )

            if "factor_value" in filtered.columns:
                fig = px.line(
                    filtered,
                    x="factor_value",
                    y="probability",
                    color="factor",
                    line_dash="action",
                    markers=True,
                    labels={
                        "factor_value": "Factor value",
                        "probability": "Decision probability",
                    },
                )
                fig.update_yaxes(tickformat=".0%")
                st.plotly_chart(
                    chart_style(fig, 400),
                    use_container_width=True,
                )

        elif experiment_id == "personality_sensitivity":
            probability_columns = [
                "baseline_probability_pct",
                "low_probability_pct",
                "neutral_probability_pct",
                "high_probability_pct",
                "low_vs_baseline_pp",
                "high_vs_baseline_pp",
                "high_minus_low_pp",
            ]
            results = numeric_columns(results, probability_columns)

            filtered = filter_frame(
                results, "context", "Decision context",
                "personality_context",
            )
            filtered = filter_frame(
                filtered, "characteristic", "Characteristic",
                "personality_characteristic",
            )
            filtered = filter_frame(
                filtered, "action", "Action",
                "personality_action",
            )

            if not filtered.empty:
                selected = st.selectbox(
                    "Compare probability measure",
                    [
                        "baseline_probability_pct",
                        "low_probability_pct",
                        "neutral_probability_pct",
                        "high_probability_pct",
                    ],
                    format_func=lambda value: (
                        value.replace("_probability_pct", "")
                        .replace("_", " ").title()
                    ),
                    key="personality_probability_measure",
                )
                fig = px.bar(
                    filtered,
                    x="characteristic",
                    y=selected,
                    color="action",
                    barmode="group",
                    labels={
                        "characteristic": "Characteristic",
                        selected: "Probability (%)",
                    },
                )
                st.plotly_chart(
                    chart_style(fig, 390),
                    use_container_width=True,
                )

                st.markdown("### Change from baseline")
                if "high_minus_low_pp" in filtered.columns:
                    change = filtered.sort_values("high_minus_low_pp")
                    fig = px.bar(
                        change,
                        x="high_minus_low_pp",
                        y="characteristic",
                        color="action",
                        orientation="h",
                        labels={
                            "high_minus_low_pp": "High minus low (percentage points)",
                            "characteristic": "",
                        },
                    )
                    fig.add_vline(
                        x=0,
                        line_dash="dash",
                        line_color="#879398",
                    )
                    st.plotly_chart(
                        chart_style(fig, 390),
                        use_container_width=True,
                    )

        else:
            results = numeric_columns(
                results,
                [
                    "personality_value",
                    "circumstance_value",
                    "probability_pct",
                ],
            )

            filtered = filter_frame(
                results, "experiment", "Experiment",
                "interaction_experiment",
            )
            filtered = filter_frame(
                filtered, "context", "Decision context",
                "interaction_context",
            )
            filtered = filter_frame(
                filtered, "personality", "Personality characteristic",
                "interaction_personality",
            )
            filtered = filter_frame(
                filtered, "circumstance", "Circumstance",
                "interaction_circumstance",
            )
            filtered = filter_frame(
                filtered, "action", "Action",
                "interaction_action",
            )

            if not filtered.empty:
                selected_personality = st.selectbox(
                    "Personality input value",
                    sorted(filtered["personality_value"].dropna().unique()),
                    key="interaction_personality_value",
                )
                plot_data = filtered[
                    filtered["personality_value"] == selected_personality
                ]

                fig = px.line(
                    plot_data,
                    x="circumstance_value",
                    y="probability_pct",
                    color="circumstance",
                    line_dash="action",
                    markers=True,
                    labels={
                        "circumstance_value": "Circumstance value",
                        "probability_pct": "Probability (%)",
                    },
                )
                st.plotly_chart(
                    chart_style(fig, 400),
                    use_container_width=True,
                )

        st.divider()
        st.markdown("### Underlying experiment records")
        show_table(filtered, 420)

    st.caption(
        "Sensitivity results describe the current model's response to "
        "controlled input changes. They are not causal estimates or "
        "empirical evidence about real people."
    )


# =====================================================================
# 07 — COMMUNICATION
# =====================================================================

with communication_tab:
    st.markdown("## Communication and individual experience")
    st.markdown(
        '<p class="section-note">Explore recorded communication events, '
        'message generation, individual interpretations and experience '
        'assessments from the available demonstration databases.</p>',
        unsafe_allow_html=True,
    )

    source_label = st.radio(
        "Communication dataset",
        [
            "Autonomous interaction run",
            "Scripted longitudinal example",
        ],
        horizontal=True,
        key="communication_source",
    )

    if source_label == "Autonomous interaction run":
        selected_events = autonomous_events
        source_description = (
            "Recorded events from the autonomous interaction run. "
            "Some attempted responses may not have produced a message."
        )
    else:
        selected_events = scripted_events
        source_description = (
            "Scripted longitudinal scenario. Event descriptions are "
            "not necessarily verbatim dialogue."
        )

    st.caption(source_description)

    available_agents = agents_in(selected_events)

    c1, c2, c3 = st.columns(3)
    with c1:
        stat_card(
            "Recorded events",
            f"{len(selected_events):,}",
            "Selected communication database",
        )
    with c2:
        stat_card(
            "Individuals",
            len(available_agents),
            "Agents represented in events",
        )
    with c3:
        stat_card(
            "Event types",
            len({
                event.get("event_type")
                for event in selected_events
                if event.get("event_type")
            }),
            "Recorded event categories",
        )

    if not available_agents:
        st.warning("No individual interaction records are available.")
    else:
        selected_agent = st.selectbox(
            "Individual",
            available_agents,
            key="communication_agent",
        )

        interactions = agent_interactions(
            selected_events,
            selected_agent,
        )

        st.markdown(f"### {selected_agent}")
        st.caption(
            f"{len(interactions)} recorded interaction(s) "
            "in this dataset."
        )

        if not interactions:
            st.info("No recorded interactions for this individual.")
        else:
            for event in interactions:
                details = event.get("details", {})
                interaction_id = details.get(
                    "interaction_id",
                    "Unidentified",
                )
                month = event.get("month", 0)
                participants = details.get("participants") or []

                if not participants:
                    interaction = details.get("interaction") or {}
                    initiating = interaction.get("initiating_message") or {}
                    response = interaction.get("response") or {}
                    participants = sorted({
                        value for value in (
                            initiating.get("speaker_id"),
                            initiating.get("listener_id"),
                            response.get("speaker_id"),
                            response.get("listener_id"),
                        ) if value
                    })

                partners = [
                    participant for participant in participants
                    if participant != selected_agent
                ]

                with st.expander(
                    f"Month {month} · {interaction_id} · "
                    f"With: {', '.join(partners) if partners else 'Not recorded'}",
                    expanded=True,
                ):
                    st.caption(
                        f"Event type: {event.get('event_type', 'Not recorded')} "
                        f"· Outcome: {event.get('outcome', 'Not recorded')}"
                    )

                    if source_label == "Autonomous interaction run":
                        interaction = details.get("interaction") or {}
                        initiating = interaction.get("initiating_message") or {}
                        response = interaction.get("response") or {}

                        messages = []
                        initial_text = initiating.get("intended_message")
                        if initial_text:
                            messages.append((
                                initiating.get("speaker_id", "Unknown"),
                                initial_text,
                            ))

                        response_text = response.get("intended_message")
                        if response.get("occurred") and response_text:
                            messages.append((
                                response.get("speaker_id", "Unknown"),
                                response_text,
                            ))

                        if messages:
                            for speaker, message in messages:
                                role = (
                                    "user"
                                    if speaker == selected_agent
                                    else "assistant"
                                )
                                with st.chat_message(role):
                                    st.markdown(f"**{speaker}**")
                                    st.write(message)
                        else:
                            st.caption(
                                "No message text was recorded for this interaction."
                            )

                        if response.get("attempted") and not response.get("occurred"):
                            st.info(
                                "A response was attempted but no completed "
                                "message was recorded "
                                f"({response.get('generation_status', 'status unavailable')})."
                            )
                        elif not response.get("attempted"):
                            st.caption(
                                "No response was attempted in this interaction."
                            )

                        interpretation = event.get("agent_interpretation")
                        if interpretation:
                            st.markdown("**Recorded interpretation**")
                            st.write(interpretation)

                        display_assessment(details)

                        metrics = (
                            details.get("communication_event_metrics") or {}
                        )
                        if metrics:
                            with st.expander(
                                "Recorded communication indicators"
                            ):
                                st.json(metrics)
                                st.caption(
                                    "Unknown or unestablished values are not "
                                    "validated communication scores."
                                )

                    else:
                        observed = details.get("observed_event")
                        participant_report = details.get("participant_report")
                        actual_message = event.get("actual_message")
                        interpretation = event.get("agent_interpretation")

                        if observed:
                            st.markdown("**Recorded event**")
                            st.write(observed)
                        elif actual_message:
                            st.markdown("**Event description**")
                            st.write(actual_message)

                        if participant_report:
                            st.markdown("**Participant report**")
                            st.write(participant_report)

                        if interpretation:
                            st.markdown("**Recorded interpretation**")
                            st.write(interpretation)

                        provenance = details.get(
                            "interpretation_provenance"
                        )
                        if provenance:
                            st.caption(
                                f"Interpretation provenance: {provenance}"
                            )

                        display_assessment(details)

    st.divider()
    st.markdown("### Interpreting communication records")
    st.markdown("""
    - A recorded message is not proof that it was fully understood.
    - An interpretation is not an independently verified account of
      another person's thoughts or intentions.
    - An attempted response is not necessarily a completed response.
    - Communication indicators are shown as recorded; unknown values
      remain unknown.
    - Experience assessments are displayed with their execution status.
      A deferred or unrun assessment is not a score.
    """)


# ---------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------

st.divider()
st.caption(
    "Population Experience Simulator · Synthetic experiment outputs · "
    "Read-only reporting dashboard · Not a population forecast or "
    "clinical assessment"
)
