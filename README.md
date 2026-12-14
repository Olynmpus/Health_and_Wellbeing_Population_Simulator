# Health and Wellbeing Population Simulator

## Project purpose

The Health and Wellbeing Population Simulator is an experimental
research platform for modelling healthcare systems and exploring
**emergent population behaviour arising from individual decisions and
interactions**.

Rather than treating a population as a collection of averages or
assuming that everyone responds in the same way, the simulator models a
population of individual synthetic agents. Each agent has its own
characteristics, circumstances, needs, goals, preferences and
objectives. Agents make decisions based on their individual situations,
available opportunities, previous experiences and interactions with
other people and services.

As agents interact with one another and their surrounding environment,
their individual decisions and experiences can influence subsequent
behaviour. Over time, these interactions can produce broader
population-level patterns that emerge from the behaviour of the
individual agents. The purpose is to explore how these patterns develop
and how they may change under different conditions.

The project is **not intended to simulate or forecast the Australian
population**. Australian demographic, health and service-related data
are used as initial reference inputs for configuring synthetic agents
and establishing plausible starting conditions. These inputs support
experimentation; they do not make the generated population
representative of Australia.

Agents are not simply passive recipients of healthcare services. They
can initiate interactions, respond to other individuals, seek
information and support, make decisions and change their behaviour in
response to experiences. Their relationships, memories, circumstances
and internal states can influence subsequent decisions and
interactions.

The healthcare system provides the environment within which these
individual decisions and interactions take place. Its characteristics
can be configured and changed experimentally, including:

-   Healthcare costs, funding arrangements and financial barriers.
-   Availability and capacity of healthcare services.
-   Geographic accessibility and travel requirements.
-   Waiting times, eligibility requirements and service pathways.
-   Availability of information, support and intervention opportunities.
-   Changes in service provision, policy settings and other system
    conditions.

The primary research objective is to investigate how changes in these
conditions influence individual agents and the wider simulated
population over time. This includes examining how individuals respond
to reduced access, increased costs, fewer opportunities or changes in
available support, and how these responses may develop through
accumulated experiences and social interactions.

The initial implementation focuses on hearing healthcare. The
underlying modelling approach is intended to be adaptable to other
healthcare systems after appropriate configuration of system
structures, service pathways, funding arrangements and relevant
individual characteristics.

The simulator is an exploratory, hypothesis-testing environment. It
provides a means of investigating possible behavioural responses and
emergent population-level patterns under defined experimental
conditions. Its outputs represent the behaviour of the configured
model. They must not be interpreted as empirical predictions or
validated estimates of real-world population outcomes.

## Release 0.2.0

Version 0.2.0 introduces optional LLM-based agent action recommendations
within the event-driven simulation.

Key changes include:

- Optional agent action recommendations using individual context and
  recorded experiences.
- Validation of proposed actions against the agent's available actions.
- Deterministic fallback when LLM decisions fail or return invalid
  responses.
- Recording of decision provenance, including model, rationale and
  uncertainty.
- Improved recording of communication comprehension outcomes and
  interpretation evidence status.
- Expanded automated tests covering LLM decision-making and failure
  handling.

LLM decision-making is disabled by default. Model-generated decisions
and interpretations remain unverified and do not establish empirical
or behavioural validity.

See the project documentation for implementation details and research
limitations.

## Research and modelling principles

### Autonomous individual agents

Each agent represents an individual with their own characteristics,
circumstances, needs, goals, preferences and objectives. Agents make
decisions independently rather than following a single population-level
behavioural rule.

### Individual agency and decision-making

Agents can identify and respond to needs, make decisions based on their
circumstances, seek information and assistance, initiate or respond to
interactions, accept or decline opportunities, and change intentions or
behaviour as circumstances evolve.

Individual behaviour should not be treated as determined by a single
demographic or personal characteristic. Agents with similar starting
characteristics may make different decisions and develop different
trajectories.

### Social interaction and relationships

Individuals exist within social environments and interact with other
agents, including family members, friends, community members and
healthcare providers. Interactions can influence communication,
perceived support, trust, relationships, decisions and subsequent
behaviour.

The broader research objective is to examine how social relationships
and interaction networks develop and influence individual responses to
healthcare system conditions. The extent to which network formation and
growth are implemented should be distinguished from this longer-term
research objective.

### Healthcare system as an experimental environment

The healthcare system is modelled as an environment containing services,
resources, funding arrangements, access conditions, constraints and
opportunities. These conditions can be varied to investigate how agents
respond to different system configurations.

Examples include comparing subsidised services with higher out-of-pocket
costs, high service availability with constrained clinical capacity,
metropolitan access with regional or remote access barriers, and systems
with different levels of information or support.

### Evidence and assumptions

The simulator should distinguish between evidence-informed starting
conditions, configured assumptions, model-generated interpretations and
simulated outcomes.

Reference data can inform initial distributions and system parameters.
Using real-world data to configure a synthetic population does not make
the resulting population representative or predictive. Assumptions
should be identifiable and open to revision as research evidence and
model validation improve.

### Individual and population outcomes

The model distinguishes individual characteristics, circumstances,
experiences and decisions from aggregate population-level results.
Population-level patterns emerge from the combined behaviour and
interactions of individual agents; they do not describe every
individual.

## Initial research domain: hearing healthcare

The initial implementation uses hearing healthcare as its primary
application domain. This provides a practical environment for
investigating relationships between individual hearing-related needs,
communication experiences, social participation, help-seeking behaviour
and access to healthcare services.

Relevant model concepts include:

-   Hearing profiles and auditory functional status.
-   Individual circumstances and characteristics.
-   Awareness of hearing-related needs.
-   Communication experiences and comprehension.
-   Help-seeking intentions and decisions.
-   Access to assessment and support.
-   Healthcare service capacity and delivery.
-   Funding and financial accessibility.
-   Social relationships and perceived support.
-   Accumulated experiences and changes in individual state.

These concepts provide an initial research framework, not a complete or
validated representation of hearing healthcare.

## Model architecture

The project is organised into interconnected components:

  -----------------------------------------------------------------------
  Component                           Purpose
  ----------------------------------- -----------------------------------
  Population                          Generates synthetic populations and
                                      initial individual characteristics.

  Agents                              Represents autonomous individuals
                                      with profiles, circumstances and
                                      state.

  Behaviour                           Models individual decisions and
                                      behavioural responses.

  Communication                       Represents communication events,
                                      messages and interaction
                                      conditions.

  Experience                          Models how experiences influence
                                      individual state and subsequent
                                      behaviour.

  Memory                              Records individual experiences and
                                      supports retrieval of relevant
                                      history.

  Relationships                       Represents social relationships and
                                      relationship characteristics.

  Hearing support                     Models hearing-related needs,
                                      funding, access, care journeys and
                                      support use.

  Service capacity                    Models workforce, resources,
                                      service availability and
                                      operational constraints.

  Service delivery                    Models service demand, allocation
                                      and delivery.

  Interventions                       Supports configurable interventions
                                      and their application within
                                      experiments.

  Country configuration               Provides reference settings for
                                      adapting system context.

  Simulation                          Coordinates events, interactions,
                                      decisions and changes over
                                      simulated time.

  Dashboard                           Provides read-only reporting of
                                      generated experiment results.
  -----------------------------------------------------------------------

The components are intended to support controlled experiments without
requiring every experiment to use every component.

## Agents, behaviour and interaction

Agents are the primary units of the simulation. Depending on the
configured model, an agent can contain:

-   Individual profile and demographic characteristics.
-   Hearing-related characteristics and functional status.
-   Personality and behavioural characteristics.
-   Individual needs, goals and circumstances.
-   Communication preferences and capabilities.
-   Current state and behavioural intentions.
-   Relationships with other agents.
-   Recorded interaction and experience history.

Decision-making is handled by the behavioural components. Decisions can
be influenced by relevant individual characteristics, current
circumstances, available opportunities, previous experiences and
situational conditions.

Communication is modelled as an interaction rather than simply an
exchange of text. The model distinguishes between the message intended
by the speaker, the message available to the recipient, the recipient's
interpretation, the recipient's comprehension and the resulting
interaction or experience.

The event-driven simulation supports interaction initiation, responses,
clarification and communication repair. An interaction can be
experienced differently by different participants. Each agent maintains
its own interpretation and experience history rather than relying on a
single shared account of an event.

The memory model records individual events and supports retrieval of
relevant historical information. Memory retrieval is intended to be
selective and context-sensitive; older experiences are not automatically
treated as forgotten.

Experience and relationship models include state variables such as
communication confidence, trust, perceived support, help-seeking
intention, social participation and frustration. These are modelled
variables, not clinically validated measurements or direct observations
of an individual's psychological condition.

## Healthcare system modelling

The healthcare system provides the configurable environment in which
agents make decisions and interact with services.

Current modelling areas include:

-   **Healthcare needs and support:** individual hearing-related needs,
    service access, funding arrangements, care journeys and use of
    support.
-   **Service capacity:** workforce, clinical capacity, operational
    costs, service deployment, geographic routes and planned service
    schedules.
-   **Service demand and delivery:** service requests, allocation
    policies and delivery.
-   **Funding and financial access:** funding arrangements and financial
    conditions that can influence service accessibility.
-   **Interventions:** configurable interventions that can be introduced
    into experimental scenarios.

These components provide a foundation for investigating how service
availability, resource constraints and access conditions influence
simulated individuals and healthcare delivery.

## Experimental research and hypothesis testing

The principal purpose of the simulator is to support controlled
experiments. A researcher can configure baseline conditions, change
selected system parameters and examine resulting differences in agent
behaviour and simulated outcomes.

Potential research questions include:

-   How does increasing the cost of healthcare assessment affect
    help-seeking behaviour?
-   What happens when service capacity is reduced?
-   How do longer travel distances or reduced geographic accessibility
    influence service uptake?
-   How does removing financial support affect individuals with
    different circumstances?
-   What happens when opportunities for assessment or intervention
    become less available?
-   How do social relationships influence decisions to seek healthcare?
-   Can supportive social interactions offset some effects of reduced
    service accessibility?
-   How do repeated positive or negative experiences influence
    subsequent decisions?
-   How do changes in healthcare system conditions affect different
    agents over time?
-   How do individual responses combine to produce broader
    population-level patterns?

These are research questions, not established findings.

A well-defined experiment should identify:

1.  **Baseline conditions:** initial agent and healthcare system
    configuration.
2.  **Experimental conditions:** system parameters or opportunities
    being changed.
3.  **Individual responses:** agent decisions, interactions and state
    changes.
4.  **System outcomes:** service demand, access, allocation and
    delivery.
5.  **Longitudinal outcomes:** changes over time and accumulated
    experiences.
6.  **Comparative results:** differences between baseline and
    experimental scenarios.

Repeated experiments and sensitivity analysis can help identify whether
observed patterns depend on particular parameter values or random seeds.

## Country and healthcare system configuration

The simulator is designed to support configurable healthcare
environments. The initial reference configuration is Australian:

-   Country profile: `config/countries/australia_reference.json`
-   Main experiment configuration: `config/HH-EXP-001.json`

The Australian profile provides initial reference information for
configuring the model. It is explicitly a reference profile, not a
validated or complete description of Australian hearing healthcare,
policy, eligibility, funding or service delivery.

Australian population and health data are used as reference inputs for
synthetic starting conditions. They are not used to claim that the
simulator represents or forecasts Australia's population.

Adapting the simulator to another healthcare system would require
appropriate configuration and evidence for healthcare funding, public
and private service pathways, eligibility, service availability and
workforce, geographic and transport conditions, costs, financial
support, and relevant initial agent characteristics.

The modelling approach is intended to be independent of any single
national healthcare model. The accuracy and usefulness of another system
configuration will depend on the quality of its data, assumptions and
validation.

## Local language model integration

The simulator can optionally use a locally hosted language model through
Ollama. The model used for current integration testing is:

`qwen3:1.7b`

The optional local language model integration supports several experimental tasks:

-   Generating participant messages.
-   Interpreting messages from the recipient's perspective.
-   Assessing communication experiences.
-   Recommending an agent's next interaction action using its available
    context and recorded experiences.

LLM-based decision-making is optional and is disabled by default. When
enabled in a simulation experiment, the language model provides an
advisory action recommendation. The simulation validates the proposed
action against the actions available to the agent. Python-based
simulation components remain responsible for controlling event
execution, applying state changes, managing relationships and operating
the healthcare system model.

If an LLM call fails or returns an invalid or unavailable action, the
simulation falls back to its deterministic decision process. The LLM
does not directly apply simulation state changes.

LLM-generated messages, interpretations, assessments and decisions are
model-generated outputs. They are not independently verified observations
of actual comprehension, emotion, intention, experience or human
behaviour.

Structured output validation helps enforce expected response formats
and permitted actions. It does not guarantee that generated content is
factually correct, accurately represents an agent's experience or
constitutes a behaviourally valid decision.

LLM functionality is optional. Experiments that do not require
LLM-generated content or decisions can operate without it.

### Ollama configuration

The simulator communicates with the Ollama HTTP API using Python
standard-library HTTP functionality. It does not require the Python
`ollama` package.

The default endpoint is `http://localhost:11434`. If Ollama is running
on the Windows host and the simulator is running inside WSL, configure
`OLLAMA_HOST` to the Windows host address reachable from WSL.

For example:

```bash
export OLLAMA_HOST="http://<windows-host-address>:11434"
```

The address can vary between WSL environments and should not be
hard-coded into the project configuration. Confirm connectivity from WSL
before running an LLM experiment:

```bash
curl "$OLLAMA_HOST/api/tags"
```

The Ollama service must have the required model available. On the
machine hosting Ollama, the model can be obtained with:

```bash
ollama pull qwen3:1.7b
```

## Dashboard

The project includes a read-only Streamlit dashboard for inspecting
generated experiment results.

Entry point: `dashboard/app.py`

The dashboard uses Streamlit, Pandas and Plotly. It reads generated
files and databases from the project's `outputs/` directory. It does not
execute the simulation or modify agent states.

The dashboard only displays results for experiments whose expected
output files are available.

## Project structure

The main project areas are:

``` text
Health_and_Wellbeing_Population_Simulator/
├── config/
│   ├── countries/
│   ├── interventions/
│   ├── HH-EXP-001.json
│   ├── population_australia_2025.json
│   ├── population_baseline.synthetic.json
│   └── population_usa_2025.json
├── dashboard/
│   ├── app.py
│   └── data.py
├── documentation/
├── outputs/
├── scripts/
├── src/
│   ├── agents/
│   ├── behaviour/
│   ├── hearing_support/
│   ├── interventions/
│   ├── population/
│   ├── service_capacity/
│   ├── service_delivery/
│   └── simulation/
├── tests/
└── README.md
```

This is a high-level view. Additional modules and supporting files are
present within these directories.

## Technology

  Technology     Purpose
  -------------- -----------------------------------------------
  Python 3.11+   Simulation and application logic
  SQLite         Simulation and individual memory data storage
  Streamlit      Results dashboard
  Pandas         Dashboard data processing
  Plotly         Interactive reporting and visualisation
  Pytest         Automated testing
  Ollama         Optional local language model integration

The core simulation uses Python standard-library functionality and
project-local modules. The dashboard and test suite require their
respective packages.

## Development environment

The project can be developed on Linux, macOS or Windows using
Python 3.11 or later. Development should be performed inside the
project's activated virtual environment.

### Run the test suite

```bash
python -m pytest -q
```

### Compile project modules

```bash
python -m compileall -q src dashboard tests scripts
```

### Check dependencies

```bash
python -m pip check
```

### Check repository changes

```bash
git diff --check
git status --short
```

Use the installation instructions below to create and configure
a development environment.

## Installation and setup

### Requirements

- Python 3.11 or later.
- Git.
- The packages listed in `requirements.txt`.

Ollama is optional and is only required for experiments that use local
language model functionality.

### 1. Clone the repository

```bash
git clone https://github.com/Olynmpus/Health_and_Wellbeing_Population_Simulator.git
cd Health_and_Wellbeing_Population_Simulator
```

### 2. Create and activate a virtual environment

Linux or macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install runtime dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

For development and testing, install the additional development
dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

### 4. Verify the installation

```bash
python --version
python -m pip check
```

To start the results dashboard:

```bash
streamlit run dashboard/app.py
```

The dashboard opens at the local URL printed by Streamlit. It reads
available experiment outputs from `outputs/`; it does not generate
missing data.

## Running the simulation and experiments

### Longitudinal demonstration

Run the illustrative longitudinal demonstration:

```bash
python -m src.simulation.longitudinal_demo
```

The default database output is:

`outputs/HH-EXP-001-longitudinal-demo-v2.db`

Autonomous interaction is enabled by default. The demonstration
also creates a separate database:

`outputs/HH-EXP-001-longitudinal-demo-v2_autonomous.db`

The demonstration refuses to overwrite existing database files.
If a target file already exists, choose a different output path
or move the existing file before running it.

The Streamlit dashboard reads experiment outputs; it does not
run this demonstration or generate missing data. Its demonstration
database panels expect separately prepared v5 database files.
The v2 databases generated by this runner do not populate those
v5 dashboard panels.

This is an illustrative scenario, not a population-level healthcare
forecast.

### Experiment scripts

The `scripts/` directory contains separate experiment runners,
including:

  ---------------------------------------------------------------------------------
  Script                                        Experimental focus
  --------------------------------------------- -----------------------------------
  `run_closed_loop_experiment.py`               Closed-loop agent interaction and
                                                behavioural responses

  `run_accumulated_experience_experiment.py`    Effects of accumulated experiences

  `run_experience_feedback_experiment.py`       Experience feedback and subsequent
                                                state changes

  `run_factor_sensitivity_experiment.py`        Sensitivity to selected decision
                                                factors

  `run_personality_decision_experiment.py`      Personality and decision-making

  `run_personality_interaction_experiment.py`   Interactions between personality
                                                and circumstances

  `run_personality_sensitivity_experiment.py`   Sensitivity to personality
                                                characteristics

  `run_longitudinal_experience_experiment.py`   Longitudinal experience modelling

  `run_llm_longitudinal_experiment.py`          Longitudinal experiments involving
                                                LLM functionality

  `run_llm_in_loop_smoke_test.py`               Real LLM integration smoke test

  `export_dashboard_population.py`              Export of population data for
                                                dashboard reporting

  `validate_event_simulation_scale.py`           Controlled scale validation of
                                                simulation operation and data handling
  ---------------------------------------------------------------------------------

Individual scripts may have their own configuration and output
requirements. Inspect the relevant script before running it,
particularly where it creates database or output files.

## Testing and verification

Run the complete test suite from the repository root:

```bash
python -m pytest -q
```

Compile the source, dashboard, tests and scripts:

```bash
python -m compileall -q src dashboard tests scripts
```

Check installed dependencies:

```bash
python -m pip check
```

Automated tests verify implemented functionality and expected
behaviour under configured test conditions. Passing tests do not
establish empirical validity of the model or its assumptions.

### Optional real LLM integration smoke test

Run:

```bash
python scripts/run_llm_in_loop_smoke_test.py
```

This test requires an accessible Ollama service and the `qwen3:1.7b`
model to be available to that service. When Ollama is hosted on
Windows and the simulator runs in WSL, `OLLAMA_HOST` must point to
the Windows host endpoint reachable from WSL.

The smoke test exercises message generation, recipient interpretation
and communication experience assessment. It does not test the
LLM-based agent decision functionality used by the longitudinal
experiment runner. Successful structured responses demonstrate that
the tested integration functions are responding; they do not establish
that the language model's interpretations or assessments are factually
correct.

### Exploratory scale exercise

A development scale exercise used 1,000 synthetic agents and completed
six full simulated months. The run was originally configured for twelve
months but was deliberately interrupted after six months. It must not
be described as a completed twelve-month run.

Controlled deterministic replacements were used for LLM-related
responses during this exercise. The run assessed software operation
and data handling at scale; it was not an empirical validation of
human behaviour, communication comprehension or model predictions.
Its generated database is not included in the public source release.

## Research limitations and interpretation

The simulator is an evolving research platform. Its outputs must be
interpreted in the context of its assumptions, model structure and
experimental configuration.

Important limitations include:

-   Synthetic agents are not real people or statistically representative
    individuals.
-   Australian reference data does not make the generated population a
    representation or forecast of Australia.
-   Configured probabilities and behavioural relationships require
    further evidence and calibration.
-   Simulated decisions are model outputs, not direct estimates of
    actual human behaviour.
-   LLM-generated interpretations, assessments and decision
    recommendations are not independently verified observations or
    validated measures of human behaviour.
-   Modelled state variables should not be interpreted as clinical
    measurements.
-   Social relationships and interaction patterns depend on the current
    implementation and configured opportunities.
-   Results from controlled experiments may depend on selected
    parameters, scenarios and random seeds.

The purpose of experimentation is to identify possible mechanisms,
relationships, sensitivities and hypotheses that warrant further
investigation.

Empirical calibration, independent evaluation and validation against
relevant real-world evidence are necessary before making claims about
predictive performance or real-world healthcare outcomes.

## Development status

The project has progressed beyond initial population generation into an
integrated experimental simulation framework.

Implemented foundations include:

-   Synthetic population generation and configurable reference profiles.
-   Individual agents with profiles, characteristics and state.
-   Individual memory and experience recording.
-   Social relationships and relationship state.
-   Event-driven communication and interaction.
-   Behavioural decision modelling.
-   Communication interpretation and experience assessment.
-   Individual state and relationship updates.
-   Hearing support needs, funding and access modelling.
-   Healthcare service capacity, demand, allocation and delivery
    components.
-   Configurable interventions.
-   Controlled behavioural and sensitivity experiments.
-   Optional local LLM integration for message generation,
    interpretation, experience assessment and advisory agent action
    recommendations.
-   Automated tests and a read-only results dashboard.

Further development and research work includes:

-   Refinement of autonomous agent behaviour and individual
    goal-directed activity.
-   More complete modelling of social network formation and development.
-   Further refinement and evaluation of selective individual-context
    and memory retrieval.
-   Additional healthcare system configurations and policy scenarios.
-   Evidence-based calibration of behavioural and system parameters.
-   More comprehensive longitudinal and population-level analysis.
-   Independent evaluation and validation of model assumptions and
    outputs.

The long-term objective is to establish a flexible experimental platform
capable of investigating how healthcare system structures and changing
conditions influence individual behaviour, social interaction, access to
care and longer-term outcomes.

## Project philosophy

The healthcare system is not treated as a static service that
individuals simply enter and use.

It is an environment that creates constraints, opportunities, incentives
and barriers. Individuals respond to that environment according to their
own needs, circumstances, objectives, experiences and relationships.

The behaviour of the overall system emerges from the interactions
between these individuals and the healthcare environment.

**The central research question is not simply how a healthcare system
delivers services, but how people independently respond, adapt and
interact when the conditions of that system change.**
