# HH-COMM-001: Original Experimental Protocol

> **Document status: Original planned design, not the executed Run 02 configuration.**
>
> This protocol records the proposed experimental design. Its planned
> contextual rule-based message generation, probabilistic recipient
> comprehension, 20-agent population and three repetitions were not
> implemented as described in Run 02.
>
> The actual Run 02 implementation is documented in
> `../execution/HH-COMM-001_run02_execution_record.md`.
> In particular, Run 02 used a fixed deterministic message and a fixed
> `misunderstood` recipient interpretation in its control arm.
>
> This original protocol is retained for research provenance. It must
> not be cited as evidence that the planned probabilistic pathway was
> executed in Run 02.


## 1. Research purpose

Investigate how alternative communication generation and recipient
comprehension implementations influence communication outcomes,
subsequent agent behaviour and population-level patterns in a synthetic
population of autonomous agents.

The underlying research concept is emergent population behaviour arising
from individual decisions and interactions.

## 2. Primary research question

How do two alternative communication implementations produce different
communication outcomes and subsequent interaction patterns within an
otherwise shared synthetic agent population?

## 3. Experimental arms

### Arm A: Rule-based and probabilistic communication

- Contextual rule-based message generation.
- Probabilistic recipient comprehension.
- Explicit environmental inputs.
- Illustrative probability assumptions pending calibration.
- No LLM message generation or interpretation.

### Arm B: LLM-mediated communication

- Existing LLM message generation.
- Existing LLM recipient interpretation.
- Existing comprehension assessment.
- LLM assessments treated as unverified.

## 4. Shared simulation mechanisms

Both arms use:

- Matched initial synthetic populations and relationship networks.
- Matched initial agent states.
- The same interaction opportunity generation.
- The same communication environment generation.
- The same Python-based agent decision model.
- The same experience-transition model.
- Disabled LLM agent decision-making.
- Disabled LLM experience assessment.

Matched initial conditions do not imply identical subsequent trajectories
or random-number consumption.

## 5. Experimental configuration

Pilot configuration:

- Population: 20 agents.
- Duration: 30 days.
- Repetitions: 3.
- Experiment seeds: 42, 43 and 44.
- LLM model: qwen3:1.7b.
- Arm A: LLM communication disabled.
- Arm B: LLM communication enabled.

The pilot is exploratory and is not intended to establish statistical
generalisability.

## 6. Outcomes and measurements

### Communication level

- Message generation success and failure.
- Message length and contextual relevance.
- Understood, partially understood, misunderstood and not-assessed outcomes.
- Clarification and repair frequency.
- Interaction continuation and withdrawal.
- Messages per interaction.
- LLM processing time and failure rates.
- Probabilistic assessment inputs, distributions and sampled outcomes.

### Individual agent level

- Communication confidence.
- Frustration.
- Perceived support.
- Social participation.
- Variation between agents and over time.

### Population level

- Communication outcome distributions.
- Agent-state means, standard deviations and ranges.
- Between-agent variation.
- Changes over the experimental period.
- Variation between repetitions.

Report distributions and variation, not only averages.

## 7. Probabilistic comprehension assumptions

For speech, the condition score is:

q = 0.30(1 - N)
  + 0.20(1 - min(D / 5, 1))
  + 0.15F
  + 0.15W
  + 0.20C

Where:

- N: normalised background noise.
- D: distance in metres.
- F: speaker face visibility.
- W: supplementary written information availability.
- C: message clarity.

For text, the condition score is message clarity, provided written
information is available.

For both channels:

- P(understood) = q²
- P(partially understood) = 2q(1-q)
- P(misunderstood) = (1-q)²

Text clarity is sampled from U(0.4, 1.0) when not explicitly supplied.

These are illustrative modelling assumptions, not empirically estimated
or validated human comprehension probabilities.

Unsupported or invalid conditions remain not_assessed.

## 8. Analysis approach

Compare the arms at communication-event, individual-agent and
population levels.

Report:

- Descriptive distributions and variation.
- Differences between repetitions.
- Missing and not-assessed outcomes.
- Message generation and interpretation failures.
- Processing time where available.
- Sensitivity to the illustrative comprehension assumptions.

Do not interpret differences as evidence of real-world causal effects.

## 9. Interpretation and limitations

The experiment compares two complete communication implementations.
It does not isolate the effect of LLM technology from all other
differences in message generation and comprehension.

The rule-based generator cannot reliably reproduce open-ended semantic
interpretation or genuine paraphrasing.

LLM-generated messages and assessments are not assumed to be correct.
Schema validity does not establish semantic quality.

The synthetic agents are not representations of actual people.
The experiment does not predict real populations or clinical outcomes.

## 10. Minimum implementation acceptance criteria

Before the pilot:

1. Both arms use the same interaction and decision pathways.
2. Initial populations, networks and states are matched within each
   repetition.
3. Arm A does not call an LLM for communication generation or
   comprehension.
4. Arm B uses the existing LLM communication pathways.
5. Both arms use the same agent decision and experience-transition
   mechanisms.
6. Every communication assessment has an auditable record.
7. Event seeds and experiment configuration are recorded.
8. Not-assessed outcomes are preserved.
9. Experimental tests pass.
10. Production source files remain unchanged.

## 11. Research status

Design and implementation are experimental.
No pilot results or validation claims are established by this protocol.
