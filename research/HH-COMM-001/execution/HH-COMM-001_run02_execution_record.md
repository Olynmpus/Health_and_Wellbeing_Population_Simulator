# HH-COMM-001 — Run 02 Execution Record

**Experiment:** Paired Deterministic-versus-LLM Communication Comparison
**Research identifier:** HH-COMM-001
**Execution identifier:** HH-PAIRED-COMM-001
**Run:** 02
**Status:** Both arms completed; interpretation subject to documented limitations
**Population:** 30 synthetic agents
**Duration:** 30 simulated days
**Experiment seed:** 42
**Population seed:** 42
**Cohort assignment seed:** 20261215
**Simulation start:** 2026-01-01
**LLM:** Qwen3 1.7B (`qwen3:1.7b`)
**LLM timeout:** 120 seconds

## 1. Purpose and scope

This record describes the experiment that was actually executed and the
outputs preserved for Run 02.

The experiment compared a deterministic control communication
implementation with an LLM-mediated communication implementation in a
shared synthetic population.

The two arms began with identical initial agents and relationships.
They were subsequently simulated independently.

This was one paired execution. It was not a replicated statistical
experiment and does not establish causal effects or population estimates.

The original experimental protocol is retained separately as a record
of the planned research design. Its proposed probabilistic control
implementation and three-repetition configuration were not executed
in Run 02.

## 2. Actual experimental implementations

### 2.1 Deterministic control

The executed deterministic control used fixed functions defined in
`scripts/run_paired_communication_comparison.py`.

Message generation returned the fixed message:

> Hello. I would like to discuss something with you.

Recipient interpretation returned:

> The recipient did not fully understand the message.

The corresponding comprehension assessment was always:

`misunderstood`

These were imposed deterministic outputs. They were not sampled from
a probabilistic comprehension model.

The deterministic implementation also disabled communication
experience assessment in this arm.

Consequently, this control is a constrained software comparison
condition. It is not a neutral behavioural baseline and does not
represent a validated rule-based communication model.

### 2.2 LLM communication

The LLM arm used Qwen3 1.7B for:

- Communication message generation.
- Recipient message interpretation.

The shared Python decision model and experience-transition mechanisms
remained in use.

LLM-driven agent action decisions and LLM communication-experience
assessments were disabled.

The LLM did not process audio waveforms. The experiment concerned
text-based communication within a synthetic simulation.

### 2.3 Shared mechanisms

Both arms used:

- The same initial synthetic agents.
- The same initial relationships.
- The same population and cohort configuration.
- The same Python agent decision model.
- The same general simulation and experience-transition framework.

Although initial conditions were matched, subsequent random-number
consumption and simulation trajectories could diverge between arms.

The comparison therefore concerns two integrated communication
implementations. It does not isolate the independent effect of
message generation or recipient interpretation.

## 3. Executed configuration

| Parameter | Executed value |
|---|---|
| Experiment identifier | HH-PAIRED-COMM-001 |
| Population | 30 agents |
| Simulation duration | 30 days |
| Experiment seed | 42 |
| Population seed | 42 |
| Cohort assignment seed | 20261215 |
| Simulation start | 2026-01-01 |
| LLM model | qwen3:1.7b |
| LLM timeout | 120 seconds |
| Completed repetitions | One paired run |
| Control arm | Fixed deterministic message and misunderstanding |
| LLM arm | LLM message generation and recipient interpretation |

The original protocol proposed 20 agents and three repetitions using
seeds 42, 43 and 44. Those settings do not describe Run 02.

## 4. Execution completion and runtime

Both arms completed the 30-day simulation.

| Measure | Deterministic control | LLM communication |
|---|---:|---:|
| Status | Completed | Completed |
| Simulated duration | 30 days | 30 days |
| Communication events | 1,414 | 1,395 |
| Runtime | 72.71 seconds | 14,183.01 seconds |

The LLM arm took approximately 3 hours and 56 minutes, approximately
195 times the deterministic arm runtime in this execution.

These timings are specific to this run, software environment, model
and hardware. They are not general performance benchmarks.

## 5. Communication event counts

| Event type | Deterministic control | LLM |
|---|---:|---:|
| Communication initiation | 316 | 353 |
| Communication response | 445 | 570 |
| Clarification decision | 316 | 353 |
| Repair decision | 197 | 75 |
| Communication repair | 140 | 44 |

Clarification attempts, identified by the
`attempt_clarification` action, were:

- Deterministic control: 197 of 316 initiation events (62.3%).
- LLM: 75 of 353 initiation events (21.2%).

Communication repair events relative to initiation events were:

- Deterministic control: 140 of 316 initiation events (44.3%).
- LLM: 44 of 353 initiation events (12.5%).

These are descriptive event-count ratios. They are not proportions
of unique people or necessarily unique conversations. Events within
a simulation are not independent observations.

## 6. LLM execution

The LLM arm recorded:

| Operation | Calls | Successful | Failed |
|---|---:|---:|---:|
| Message generation | 637 | 637 | 0 |
| Recipient interpretation | 651 | 636 | 15 |
| Total | 1,288 | 1,273 | 15 |

Recipient interpretation failures were 15 of 651 calls
(approximately 2.3%).

Failed or unassessed interpretations must not be treated as valid
comprehension judgements.

The deterministic arm's instrumentation callback records are not
actual LLM calls and must not be counted as LLM usage.

## 7. Comprehension data-quality qualification

The deterministic control produced 608 communication assessment
entries classified as `misunderstood`.

This result is expected from the fixed interpretation function
implemented in the executed runner. It is not evidence of a
probabilistic comprehension distribution.

The deterministic control did not execute the contextual
rule-based message generation and probabilistic recipient
comprehension pathway described in the original planned protocol.

The expected `communication_audit.jsonl` file is also absent from
the deterministic arm output.

Accordingly:

1. The deterministic comprehension entries must not be reported as
   probabilistically sampled outcomes.
2. The deterministic comprehension distribution must not be used
   as a valid probabilistic comparator for LLM interpretation.
3. LLM interpretation assessments are model-generated judgements,
   not independently verified measurements of human comprehension.
4. The original Run 02 data must remain unchanged.
5. Any later probabilistic verification must be recorded as a
   separate supplementary experiment, not as a correction to Run 02.

## 8. Communication networks

Networks were constructed from communication-initiation pairs.
All 30 agents were retained, including agents without recorded
communication partners.

| Metric | Deterministic control | LLM |
|---|---:|---:|
| Agents | 30 | 30 |
| Unique undirected dyads | 50 | 48 |
| Isolates | 1 | 2 |
| Largest connected component | 29 | 28 |
| Mean degree | 3.33 | 3.20 |
| Maximum degree | 7 | 7 |

These are descriptions of recorded communication networks. They do
not establish friendship, social support, social inclusion or
validated social isolation.

## 9. Analysis outputs

The revised descriptive analysis is stored in:

`research/HH-COMM-001/analysis/HH-COMM-001_revised/`

It contains nine figures, in PNG and PDF formats:

1. Sentiment classification.
2. Sentiment over time.
3. Repair sentiment by strategy.
4. Repair decisions.
5. Clarification and repair.
6. Recorded comprehension.
7. Communication networks.
8. Network growth.
9. Responses and withdrawal.

Supporting tables include event summaries, repair decisions,
network metrics, VADER message sentiment and the figure-data audit.

Sentiment analysis uses VADER lexical polarity applied to generated
text. It is exploratory and is not a validated measure of emotion,
psychological state, comprehension or communication effectiveness.

The figure-data audit documents the inputs, filters, denominators
and calculations used for the figures.

The analysis manifest records SHA-256 hashes of both event files.

## 10. Interpretation boundaries

Run 02 supports descriptive reporting of the recorded simulation
events, implementation behaviour, runtime and communication-network
structure, subject to the limitations documented here.

It does not establish:

- Which approach is more effective for real people.
- Real-world comprehension probabilities.
- Clinical validity or clinical effectiveness.
- Causal effects in human populations.
- Predictive accuracy for an actual population.
- Statistical generalisability across repeated experiments.

The population consists of synthetic agents, not human participants.
The LLM outputs are not ground truth. The deterministic control
imposes a fixed message and misunderstanding, and is not a neutral
behavioural baseline.

## 11. Reproduction and source files

The preserved Run 02 data is stored in:

`research/HH-COMM-001/data/HH-COMM-001_30day_30agents_run02/`

The paired runner is:

`scripts/run_paired_communication_comparison.py`

The revised analysis script is:

`scripts/revise_communication_figures.py`

The analysis can be regenerated from the packaged data using:

```bash
python scripts/revise_communication_figures.py \
  --input-dir research/HH-COMM-001/data/HH-COMM-001_30day_30agents_run02 \
  --output-dir outputs/verification/HH-COMM-001_revised
```

A new simulation execution must use a separate output directory.
The runner refuses to reuse an existing output directory.

The original simulation may not reproduce bit-for-bit across
different LLM builds, runtime environments or hardware. Matching
random seeds alone does not guarantee identical LLM outputs.

## 12. Research status

Run 02 is complete for both arms.

The executed deterministic control is documented as a fixed
message and fixed misunderstanding condition. The probabilistic
comprehension design in the original protocol was not executed
in this run.

The results remain exploratory and descriptive. They must not be
interpreted as evidence of clinical effectiveness, human
communication performance or population-level causal effects.

**Execution status:** Both arms completed.
**Data status:** Preserved.
**Analysis status:** Regenerated and verified against the preserved event-file hashes.
**Interpretation status:** Exploratory, with the limitations above.
