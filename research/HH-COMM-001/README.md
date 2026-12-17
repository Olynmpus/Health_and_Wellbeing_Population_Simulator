# HH-COMM-001 Research Package

## Associated publication

**Title:** Exploring Communication and Social Interaction in Synthetic
Populations: A Proof-of-Concept Study of Rule-Based and LLM-Mediated
Communication

**Author:** Jorge Mejia

**Preprint:** Version 0.3, 17 December 2026

**DOI:** https://doi.org/10.5281/zenodo.25311715

**Concept DOI:** https://doi.org/10.5281/zenodo.25311714

This research uses synthetic agents. It is not a human participant
study and does not establish clinical effectiveness.

## Package structure

- `protocol/` — original planned experimental protocol.
- `execution/` — actual Run 02 execution record.
- `data/` — preserved Run 02 experiment outputs.
- `analysis/` — figures, tables and analysis documentation.

The execution record describes what actually happened. The original
protocol describes the planned design and must not be interpreted as
the executed Run 02 configuration.

## Run 02 overview

Run 02 compared two communication implementations:

- Deterministic control: fixed message generation and fixed
  `misunderstood` recipient interpretation.
- LLM communication: Qwen3 1.7B message generation and recipient
  interpretation.

Both arms used 30 synthetic agents over 30 simulated days.
The experiment seed and population seed were 42. One paired run
was completed.

The deterministic control did not execute the probabilistic
comprehension method described in the original protocol. Its
comprehension outputs are not probabilistic outcomes and must not
be used as a valid probabilistic comparator.

See `execution/HH-COMM-001_run02_execution_record.md` for the
full execution details and limitations.

## Preserved data

The packaged Run 02 data is located at:

`data/HH-COMM-001_30day_30agents_run02/`

It includes experiment metadata, the initial cohort, event records,
daily agent states, LLM call records, per-arm summaries and SQLite
memory databases.

The raw data is preserved as generated. The deterministic arm's
`llm_calls.jsonl` contains instrumentation records, not actual
LLM usage.

## Reproduce the analysis

From the repository root, install the research dependencies:

    python -m pip install -r requirements-research.txt

Regenerate the analysis into a separate verification directory:

    python scripts/revise_communication_figures.py \
      --input-dir research/HH-COMM-001/data/HH-COMM-001_30day_30agents_run02 \
      --output-dir outputs/verification/HH-COMM-001_revised

The analysis generates nine figures in PNG and PDF formats, supporting
tables, a figure-data audit and a manifest containing input SHA-256
hashes.

## Re-running the simulation

The paired runner is:

`scripts/run_paired_communication_comparison.py`

Run 02 used:

- Population: 30.
- Duration: 30 days.
- Experiment seed: 42.
- Population seed: 42.
- Cohort assignment seed: 20261215.
- Model: `qwen3:1.7b`.
- Timeout: 120 seconds.

Any new execution must use a separate output directory. LLM outputs
and runtimes may vary with model builds, runtime versions and hardware.
Matching random seeds alone does not guarantee identical results.

## Limitations

- Synthetic population, not human participants.
- One paired run, not a replicated statistical experiment.
- Integrated communication implementations, not isolated causal tests.
- Deterministic control imposes a fixed message and misunderstanding.
- LLM comprehension assessments are unverified model outputs.
- VADER sentiment is exploratory lexical polarity.
- Network connections do not establish friendship or social support.
- No clinical effectiveness, causal or population-level claims
  are established.

## Licensing

The simulator software is distributed under the repository's MIT
license. The associated Zenodo preprint has its own CC BY 4.0
license. These are separate works with separate licensing terms.
