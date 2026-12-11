# Initial Longitudinal LLM-in-the-Loop Pilot Experiment

**Experiment ID:** HH-LLM-LONG-001\
**Experiment name:** LLM-in-the-loop Longitudinal Communication Pilot\
**Status:** Completed — initial technical and exploratory pilot\
**Date conducted:** 8 December 2026\
**Version:** 1.0

---

## 1. Executive summary

This experiment was conducted to test the operation of the Health and Wellbeing Population Simulator in a longitudinal, event-driven simulation involving autonomous synthetic individuals and a locally hosted Large Language Model (LLM).

The experiment investigated whether a synthetic population could participate in independently initiated interactions, make probabilistic decisions about communication and engagement, interpret communications, assess interaction experiences and record changes in individual states over a simulated 12-month period.

The experiment used 10 synthetic agents, 10 configured relationships and the local `qwen3:1.7b` language model. It generated 50 simulation events and recorded 72 LLM calls.

The simulation completed and produced its expected experimental output files. However, LLM execution was inconsistent. Overall, 48 of the 72 calls completed successfully, while 24 failed. Experience assessment was the least reliable operation.

The pilot demonstrates an operational foundation for conducting longitudinal, LLM-in-the-loop agent simulations. It also identifies technical and methodological limitations that need to be addressed before the platform can support larger-scale or more substantive behavioural investigations.

The results are exploratory. They do not establish that the simulated behaviour accurately represents human behaviour, nor do they demonstrate predictive validity.

## 2. Purpose and objectives

The primary purpose was to exercise the simulator's event-driven architecture under a longitudinal population experiment, rather than to evaluate a specific healthcare intervention or establish a validated behavioural hypothesis.

The objectives were to:

1. Generate a synthetic population using the project's configured reference data.
2. Establish a social relationship structure between agents.
3. Allow agents to make probabilistic decisions about initiating and responding to interactions.
4. Integrate a local LLM into communication generation and interpretation.
5. Assess individual experiences arising from interactions.
6. Record individual states and changes over simulated time.
7. Maintain interaction records from individual agent perspectives.
8. Evaluate the technical feasibility and limitations of running this process over 12 simulated months.

## 3. Experimental configuration

| Parameter | Configuration |
|---|---|
| Experiment ID | HH-LLM-LONG-001 |
| Model | qwen3:1.7b |
| LLM execution | Local Ollama |
| LLM timeout | 120 seconds |
| Random seed | 20261208 |
| Synthetic population | 10 agents |
| Configured relationships | 10 |
| Simulation duration | 12 months |
| Simulated start | 1 January 2026 |
| Simulated end | 1 January 2027 |
| Interaction opportunity rate | 0.25 per relationship per month |
| Expected scheduled opportunities | 30 |
| Actual simulation events | 50 |

The experiment used the Australian reference configuration identified as `AU-REFERENCE-001`.

The reference profile is an illustrative configuration, loosely informed by elements of the Australian hearing healthcare context. It is not a representation of the Australian population or a replication of the Australian hearing healthcare system.

The experiment metadata identifies the country profile assumptions as pending calibration and the population distribution as a simulation assumption.

The synthetic population included individual hearing-related profiles, demographic attributes, personality characteristics and initial behavioural or experiential state variables.

These characteristics were generated for simulation purposes and should not be interpreted as observations of real individuals.

## 4. Model operation

### 4.1 Synthetic agents

Each agent represents an individual with an initial profile and a set of state variables.

The generated profiles include characteristics such as:

- Age and age group
- Hearing-related profile
- Geographic classification
- Hearing-related functional status
- Personality characteristics
- Personal agency
- Communication confidence
- Trust in services
- Perceived support
- Help-seeking intention
- Social participation
- Perceived loneliness
- Frustration

The initial values establish the starting conditions for the simulation. Subsequent changes depend on the simulation's decision and experience mechanisms.

The agents are synthetic entities. They are not intended to represent identifiable people or a statistically representative sample.

### 4.2 Social relationships

The pilot established 10 relationships between the 10 agents.

These relationships provided the structure within which interaction opportunities could occur.

The relationship structure was configured for the experiment. This pilot therefore tests interaction within an existing network, rather than demonstrating autonomous network formation or relationship growth.

Dynamic relationship formation and network evolution remain subjects for future experimental work.

### 4.3 Individual decision-making

The simulation uses probabilistic decision mechanisms to determine whether agents initiate, continue, withdraw from or otherwise respond to interactions.

Recorded decision events include:

- Communication initiation
- Communication response
- Clarification decisions
- Repair decisions

Decision records include probabilities and relevant individual characteristics used by the decision mechanism.

These records provide a basis for examining how individual characteristics and current states influence simulated decisions.

The resulting behaviour is generated by the implemented model and its assumptions. It should not be interpreted as empirically established human decision-making behaviour.

### 4.4 Communication and LLM integration

The experiment integrated `qwen3:1.7b` into three operations:

1. Message generation: generating communication from the initiating agent.
2. Recipient interpretation: generating an interpretation of the received communication.
3. Experience assessment: assessing the agent's experience of the interaction.

The LLM was used as part of the simulation process, rather than solely as an external analysis tool.

Generated messages and interpretations were recorded alongside the simulation events.

LLM interpretations were not independently verified. The model's assessment of a message as understood, for example, is a simulated interpretation rather than an objectively measured comprehension result.

### 4.5 Individual experience assessment and state transitions

Following an interaction, the simulation separately assesses the experience of each participating agent. Each assessment is constructed from that participant's perspective, taking into account their role as initiator or recipient, the communications they sent and received, the interaction history, and relevant individual context.

The local language model is asked to assess a range of dimensions covering participant experience, behaviour and participation, and functional interaction outcomes.

These include listening effort, frustration, communication confidence, sense of inclusion, willingness to participate, social withdrawal, independence, interaction completion and unresolved communication needs.

The assessment framework also defines communication-event and demand measures, including communication breakdown, understanding difficulty, repetition, clarification, conversational repair and missed information. These measures are currently retained as unestablished in the LLM assessment output rather than independently assessed by this process.

Several safeguards restrict the interpretation of individual interaction evidence. In particular, listening fatigue and cognitive fatigue are not established from a single interaction. Participation disruption and goal achievement are also currently marked as not established because the required structured evidence is not available.

The LLM assessment is a tentative interpretation of recorded interaction evidence, not a direct measurement of the participant's actual feelings, experience or behaviour.

Two distinct mechanisms can influence individual state following an interaction:

**Communication-related state transitions**

The simulation applies provisional rule-based changes to communication confidence based on the recorded communication interpretation. These changes are identified as simulation-assumption-based transitions.

**LLM-assessed experience transitions**

The participant-specific LLM assessment can influence selected state variables, principally frustration and social participation. Social participation changes are informed by willingness-to-participate and social-withdrawal assessments. These transitions are subject to validation checks, including assessment status, evidence classification and confidence. Only moderate- or high-confidence assessments are eligible to influence state.

Other assessment dimensions are recorded but do not currently drive agent state transitions.

Both mechanisms can operate during the same interaction. The communication-related transition is applied first, followed by the assessment-based transition. An assessment can be successfully completed without necessarily producing a state change.

All transition rules and parameters are provisional simulation assumptions rather than empirically established relationships.

### 4.6 Individual memory

The experiment generates interaction records from the perspectives of both participating agents. Each record includes the interaction context, relevant communication history, the participant-specific experience assessment and the associated state-transition information.

The database therefore allows the same interaction to be examined from the perspectives of its participants, including differences in what each agent sent, received and interpreted.

The two individual-perspective records represent one shared simulation interaction, not two independent conversations. The original simulation interaction identifier is retained in the additional details to link the records.

The global simulation event stream remains the authoritative source for reconstructing the chronological sequence of simulation events.

## 5. Experimental results

### 5.1 Overall simulation output

The experiment completed its 12-month simulated period and generated the following results.

| Measure | Result |
|---|---:|
| Synthetic agents | 10 |
| Configured relationships | 10 |
| Simulation months | 12 |
| Scheduled interaction opportunities expected | 30 |
| Communication initiation events | 19 |
| Communication response events | 18 |
| Clarification decision events | 11 |
| Repair decision events | 1 |
| Communication repair events | 1 |
| **Total recorded simulation events** | **50** |

The 50 events represent different stages of the interaction process. They should not be interpreted as 50 separate conversations.

The event stream records 19 communication initiations. The number of recorded events is therefore different from the number of interaction opportunities scheduled or the number of individual LLM operations.

### 5.2 LLM execution performance

A total of 72 LLM calls were recorded.

| Operation | Calls | Successful | Failed | Success rate |
|---|---:|---:|---:|---:|
| Message generation | 30 | 20 | 10 | 66.7% |
| Recipient interpretation | 20 | 18 | 2 | 90.0% |
| Experience assessment | 22 | 10 | 12 | 45.5% |
| **Total** | **72** | **48** | **24** | **66.7%** |

Recipient interpretation had the highest success rate.

Experience assessment had the lowest success rate, with more than half of the calls failing.

The recorded call durations also indicate that LLM execution time was a significant operational constraint. Several calls approached or exceeded the configured 120-second timeout.

These results indicate that LLM execution reliability requires further investigation before the experiment can be scaled substantially.

### 5.3 Communication outcomes

The experiment metadata recorded:

| Recorded outcome | Count |
|---|---:|
| Understood | 17 |
| Not assessed | 5 |

These values describe the communication outcome fields recorded in the experiment metadata. They should not be interpreted as an independently verified communication comprehension rate.

The distinction between an LLM-generated interpretation and objectively established comprehension must be maintained in subsequent experiments.

### 5.4 Longitudinal state records

The experiment generated 130 agent-state records.

This corresponds to 10 agents recorded at 13 observation points: the initial state at month zero and subsequent monthly observations across the 12-month simulation.

The records provide a longitudinal representation of individual state variables and allow changes to be examined over time.

These state changes are model-generated outcomes. Their presence demonstrates that the simulation can record longitudinal changes; it does not establish that the changes are behaviourally valid or representative of real-world trajectories.

## 6. Generated experimental outputs

The experiment generated the following files:

| File | Purpose |
|---|---|
| `experiment_metadata.json` | Experiment configuration, execution summary and aggregate results |
| `agents.csv` | Synthetic agent profiles and initial states |
| `agent_states_monthly.csv` | Monthly agent-state records |
| `simulation_events.csv` | Chronological global simulation event stream |
| `llm_calls.csv` | Individual LLM operation records, including status and execution duration |
| `memory_seed_20261208.db` | SQLite database containing individual agent interaction memories |

The output directory was:

`outputs/llm_longitudinal_baseline_20261208/`

These outputs provide the basis for reviewing the experiment, reconstructing interactions and developing subsequent analytical tools.

The global event stream and individual memory records serve different purposes and must not be combined in a way that double-counts interactions.

## 7. Observations

The pilot provides several useful observations about the current implementation.

### 7.1 Event-driven simulation

The experiment completed a 12-month event-driven simulation and generated records covering communication initiation, response and clarification decisions, as well as repair-related events.

This demonstrates that the event-driven simulation pipeline can operate over a longitudinal population experiment.

### 7.2 Individual-level recording

The system generated individual profiles, initial states, monthly state records and individual-perspective interaction memories.

This provides a foundation for examining differences between agents and tracing their recorded experiences over time.

### 7.3 LLM integration

The experiment successfully executed LLM-based message generation, interpretation and experience assessment operations.

However, the different success rates indicate that these operations do not yet have sufficiently consistent execution reliability for unrestricted scaling.

### 7.4 Experience assessment

Experience assessment is a particular area requiring further examination.

The relatively low success rate means that a substantial proportion of attempted assessments were unavailable due to failed LLM calls.

Even successful assessments remain unverified model-generated interpretations. The reliability of the assessment mechanism therefore requires both technical and methodological evaluation.

### 7.5 Evidence and state transitions

The output includes evidence-status fields that distinguish simulation assumptions from unverified LLM assessments.

This is an important foundation for transparent reporting.

Future work should examine the consistency of these classifications, the conditions under which state transitions are applied, and whether the resulting changes can be independently justified.

## 8. Limitations

The experiment has important limitations.

**Small synthetic population**

Ten agents are sufficient for an initial technical pilot but are not sufficient to establish population-level behavioural patterns.

**Configured relationship structure**

The experiment used 10 configured relationships. It did not establish dynamic social network growth or autonomous relationship formation.

**LLM execution reliability**

One-third of the LLM calls failed. Experience assessment was particularly unreliable.

**Unverified LLM assessments**

Successful LLM interpretations and experience assessments were not independently validated against human observations or an external reference standard.

**Illustrative starting conditions**

The Australian reference configuration and population distributions are identified as illustrative assumptions pending calibration. They should not be interpreted as a representative population model.

**Model-generated behavioural outcomes**

The simulated decisions and state changes are dependent on the model's implemented mechanisms, parameters and assumptions.

**No predictive validation**

The experiment was not designed to predict real-world healthcare utilisation, communication outcomes or individual behaviour.

**Limited experimental comparisons**

This was a single run with one random seed and one configuration. It does not establish repeatability or isolate the effects of individual model parameters.

## 9. Conclusions

HH-LLM-LONG-001 successfully exercised the current simulator in a 12-month, event-driven, LLM-in-the-loop population experiment.

It demonstrated an operational foundation for generating synthetic agents, configuring relationships, recording probabilistic decisions, generating and interpreting communications, assessing interaction experiences and tracking individual states over time.

The experiment also exposed important technical limitations, particularly the reliability and execution time of LLM operations.

The results should therefore be regarded as an initial technical and exploratory baseline, rather than evidence of validated behavioural performance.

## 10. Research positioning and current status

This experiment represents an early stage in the development of an experimental platform for investigating healthcare systems through autonomous individual agents.

The initial healthcare environment is loosely informed by elements of the Australian hearing healthcare context. It provides an illustrative starting point rather than a fixed representation of a national healthcare system.

The broader research objective is to investigate how individual decisions, experiences and interactions may produce wider patterns within different healthcare environments.

HH-LLM-LONG-001 provides an initial demonstration of the platform's longitudinal, event-driven and LLM-integrated capabilities. It also identifies technical and methodological limitations that remain to be evaluated.

The platform remains under development. Its capabilities, assumptions and limitations should be considered when interpreting experimental outputs or undertaking further research.

---

**Experiment status:** Completed\
**Research stage:** Initial technical and exploratory pilot\
**Predictive validity:** Not established\
**Independent behavioural validation:** Not undertaken
