# HH-COMM-001 Revised Analysis

This is a descriptive analysis of one completed 30-agent, 30-day paired simulation run.

## Network metrics

| Arm | Agents | Unique connections | Isolates | Mean degree | Maximum degree |
|---|---:|---:|---:|---:|---:|
| Deterministic | 30 | 50 | 1 | 3.33 | 7 |
| LLM | 30 | 48 | 2 | 3.20 | 7 |

## Sentiment method

VADER compound polarity scores were used with conventional thresholds: positive >= 0.05, neutral between -0.05 and 0.05, negative <= -0.05.
This is exploratory lexical polarity, not a validated measure of emotion, communication quality or comprehension.

## Important limitations

- One completed paired run; event records are not independent observations.
- The arms compare integrated communication implementations, not isolated causal components.
- VADER scores are exploratory and may misclassify reflective or context-dependent language.
- LLM comprehension assessments are model judgements, not ground truth.
- The deterministic control used a fixed message and a fixed `misunderstood` recipient interpretation; it did not execute the planned probabilistic comprehension method.
- Deterministic comprehension records are not probabilistic outcomes and must not be interpreted as a valid probabilistic comparator.
- Network edges represent communication initiations, not friendship or social support.
- Withdrawal events are not a validated measure of social isolation.
- No causal claims should be inferred from this single run.

## Figures

1. Sentiment classification
2. Daily sentiment polarity
3. Repair sentiment by strategy
4. Repair decisions
5. Clarification and repair
6. Recorded comprehension
7. Communication networks
8. Network growth
9. Responses and withdrawal