# Individual Characteristics and Life Circumstances

## Evidence and Calibration Framework

**Project:** Health and Wellbeing Population Simulator\
**Reference population:** Australia (initial reference profile)\
**Document status:** Working research and design document --- Version
0.1\
**Implementation status:** Not implemented\
**Last updated:** 29 November 2026

------------------------------------------------------------------------

## 1. Purpose

The simulator should represent people as individuals with different
enduring characteristics, life circumstances, relationships, resources
and experiences.

These differences may influence how people recognise a health need, seek
information, ask for assistance, access services, follow recommendations
and persist with care.

The purpose of this document is to record the agreed conceptual model,
identify relevant Australian evidence, distinguish evidence from
assumptions, and guide subsequent data-model and implementation
decisions.

This is a living document. It should be updated as evidence is checked
and design decisions are made. It is not yet a detailed implementation
specification.

## 2. Design principles

1.  **Separate constructs.** Personality, personal agency, life
    circumstances, social relationships, psychological states and
    behaviour are distinct model layers.
2.  **Avoid deterministic labels.** Characteristics modify the
    likelihood of actions; they do not dictate behaviour.
3.  **Do not infer without evidence.** Do not infer personality,
    communication preferences, comprehension, language, diagnosis,
    identity or capability from age, hearing status, occupation,
    geography or other profile attributes unless a validated
    relationship supports that inference.
4.  **Unknown remains unknown.** Missing or unmeasured information must
    not be silently converted into a negative value or an assumed
    average.
5.  **Preserve provenance.** Each calibrated variable needs a source,
    reference period, population definition, measurement description and
    evidence status.
6.  **Preserve observed dependencies where possible.** Do not
    independently sample variables when evidence indicates they are
    correlated.
7.  **Distinguish association from causation.** A population association
    is not automatically a causal behavioural effect.
8.  **Keep the model general.** Hearing health is the initial
    application, but the architecture should support broader health and
    wellbeing scenarios.
9.  **Keep the LLM in its intended role.** The LLM may support language
    generation and interpretation; it must not invent profile
    characteristics or directly update agent state.

## 3. Evidence status

Use the project's evidence classifications consistently:

  -----------------------------------------------------------------------
  Status                              Meaning
  ----------------------------------- -----------------------------------
  `evidence_supported`                Supported by an identified source
                                      for the stated population, period
                                      and construct

  `simulation_assumption`             An explicit modelling choice not
                                      directly established by the
                                      available evidence

  `not_yet_established`               Evidence is insufficient to assign
                                      a defensible value or relationship
  -----------------------------------------------------------------------

A variable may have an evidence-supported measurement instrument but
still lack an evidence-supported distribution for the simulator's target
population. Record those separately.

For every numerical value, record: - source and exact table, figure,
page or variable where possible; - survey wave and reference year; -
target population and age coverage; - denominator and observation
period; - measurement instrument and scoring; - whether the statistic is
weighted; - known limitations and uncertainty; - intended use in the
simulator.

Do not treat published population averages as individual behavioural
probabilities.

## 4. Proposed agent model: four layers

### Layer 1 --- Persistent individual characteristics

These describe relatively enduring individual differences. They should
not be treated as immutable, but should generally change more slowly
than current states or circumstances.

The agreed initial six dimensions are:

  -----------------------------------------------------------------------
  Proposed simulator      Construct               Candidate evidence
  variable                                        source
  ----------------------- ----------------------- -----------------------
  `extraversion`          Sociability,            HILDA Big Five
                          assertiveness and
                          social engagement

  `agreeableness`         Cooperation and         HILDA Big Five
                          interpersonal
                          orientation

  `conscientiousness`     Organisation,           HILDA Big Five
                          responsibility and
                          goal-directed behaviour

  `emotional_stability`   Emotional stability     HILDA Big Five

  `openness`              Openness to experience  HILDA Big Five
                          and ideas

  `personal_agency`       Perceived control over  HILDA Mastery Scale as
                          circumstances and       a candidate proxy
                          outcomes
  -----------------------------------------------------------------------

**Scoring and terminology**

-   Retain the source instrument's scoring direction and document any
    transformation.
-   Use continuous scores where supported, rather than assigning fixed
    personality types.
-   Do not assume the six dimensions are statistically independent.
-   The HILDA Mastery Scale measures mastery/perceived control. It is
    related to, but not identical with, self-efficacy. `personal_agency`
    is a proposed simulator construct name; preserve the source name in
    metadata.
-   Do not label people as "friendly", "grumpy", "easily convinced",
    "introverted" or "technically minded" as fixed types. If later
    required, define measurable constructs and evidence separately.

**Age coverage**

HILDA respondent measures principally cover people aged 15 and over. Do
not automatically apply adult distributions to children. Under-15
assignment remains unresolved pending suitable evidence or an explicit,
documented modelling decision.

### Layer 2 --- Current life circumstances and resources

These describe the person's current situation. They are not personality
traits.

#### 4.2.1 Relationships and household

Candidate variables: - relationship status; - living arrangement and
household composition; - relationship quality or satisfaction; -
dependent children; - caring responsibilities; - recent separation,
divorce or reconciliation; - bereavement and serious illness in the
family.

Potential relevance to behaviour: - availability of practical or
emotional assistance; - competing responsibilities and time
constraints; - changes in household income or housing; - help arranging,
attending or following through with services.

A relationship breakdown must not automatically imply poor social
support. Support may come from friends, family, community or other
relationships.

#### 4.2.2 Social support and connectedness

Candidate variables: - availability of practical help; - availability of
emotional support; - someone to confide in; - someone to assist in a
crisis; - perceived loneliness; - frequency of social contact; -
community participation; - help actually received.

Keep separate: - network size; - perceived availability of support; -
support sought; - support received; - satisfaction with support.

A person may have many social contacts but little practical support.

#### 4.2.3 Financial circumstances

Candidate variables: - household income and financial resources; -
financial stress; - difficulty paying essential bills; - food
insecurity; - housing affordability; - access to savings or emergency
resources; - ability to afford health services and transport.

Financial hardship may affect the feasibility of pursuing care. It
should not automatically eliminate help-seeking intention.

#### 4.2.4 Employment, education and responsibilities

Candidate variables: - employment status and job security; - job
changes, redundancy and retirement; - working hours and schedule
flexibility; - education and skills; - caring responsibilities; - time
availability.

Potential relevance includes appointment scheduling, income security,
time, and ability to follow recommendations.

#### 4.2.5 Health and functional circumstances

Candidate variables: - self-reported health; - long-term health
conditions; - functional limitations; - psychological distress; -
illness or injury; - health-related activity limitations.

Health status must remain distinct from personality and personal agency.
Functional difficulty is not equivalent to a diagnosis.

#### 4.2.6 Housing and living environment

Candidate variables: - housing tenure; - housing affordability; -
residential stability; - recent relocation; - household crowding; -
transport availability; - access to local services.

Potential relevance includes travel burden, service access and
continuity of care.

### Layer 3 --- Changing experiences and states

These can change over the course of a simulation and may respond to life
events, interactions and service experiences.

Candidate states: - stress; - psychological distress; - fatigue; -
frustration; - worry or anxiety; - current confidence; - motivation; -
perceived control; - current perceived support.

HILDA's Kessler Psychological Distress Scale (K10) is a candidate
evidence source for psychological distress. Distress scores should not
be interpreted as personality traits or diagnoses.

A stressful event may affect a person's state, but the size, direction
and duration of the effect should depend on context and available
resources. Do not assume distress always reduces help-seeking: it may
increase urgency in some situations while making planning or
follow-through harder in others.

### Layer 4 --- Life events and transitions

Life events should be represented as dated events, not permanent
personality attributes.

Initial event categories: - relationship separation or reconciliation; -
bereavement; - serious personal illness or injury; - serious illness or
injury of a family member; - job loss or redundancy; - employment
change; - major financial deterioration; - relocation; - retirement; -
natural disaster or housing damage.

Potential consequences may include changes to household composition,
income, housing, support, caring responsibilities, stress and available
time.

Events should not be generated as unrelated independent occurrences when
evidence or causal structure indicates dependencies. For example,
separation may coincide with changes in housing, finances and caring
arrangements.

Record event incidence period carefully. A prevalence measured over six
months must not be treated as an annual rate without a justified
conversion method.

## 5. How the layers may influence behaviour

The intended conceptual relationship is:

`P(action) = f(persistent characteristics, circumstances, support, current state, service opportunity, prior experience)`

This is a conceptual statement, not an estimated equation.

Potential hypotheses to investigate include:

  -----------------------------------------------------------------------
  Factor                              Possible pathway to investigate
  ----------------------------------- -----------------------------------
  Higher personal agency              May increase perceived ability to
                                      initiate action

  Higher conscientiousness            May influence planning and
                                      follow-through

  Extraversion                        May influence initiating social
                                      contact

  Practical support                   May make arranging and attending
                                      services easier

  Financial stress                    May increase affordability barriers

  Caring responsibilities             May reduce available time

  Relationship breakdown              May change support, resources and
                                      competing priorities

  Psychological distress              May affect urgency, motivation and
                                      planning capacity

  Fatigue                             May reduce capacity for sustained
                                      effort

  Poor service availability           May reduce the chance of completing
                                      a care pathway
  -----------------------------------------------------------------------

These are hypotheses, not established numerical effects. Each
behavioural effect needs separate evidence or a clearly labelled
simulation assumption, and should be tested for sensitivity.

The model should preserve the distinction between: - recognising a
need; - intending to seek help; - initiating contact; - receiving a
response; - being allocated a service; - attending; - following
advice; - persisting; - postponing or disengaging.

A failure to observe a request does not establish that a person declined
care.

## 6. Initial evidence leads and provisional reference points

The following are research leads and previously identified published
reference points. They must be checked against the original source
tables and definitions before being used as generator parameters.

### 6.1 HILDA

HILDA is a longitudinal Australian household study. It provides repeated
measures on household and family circumstances, employment, income,
health, wellbeing, attitudes and life events.

Candidate HILDA measures: - Big Five personality measures; - Mastery
Scale; - relationship quality; - household and family composition; -
social support and loneliness; - financial stress and food insecurity; -
employment and life events; - K10 psychological distress.

The 2026 HILDA Statistical Report was identified as covering data
through 2024. Previously noted figures include: - average
partner-relationship quality score of 4.3 out of 5; - food insecurity
reported by 18% of people aged 15+ in 2024.

**Do not use these figures as final calibration values until the
report's exact population, denominator, item wording, missing-data
treatment and table are verified.**

### 6.2 Major life events --- HILDA-based 2020 analysis

A previously reviewed Melbourne Institute analysis of 2020 HILDA data
(reported sample of 14,777 respondents) provided the following event
prevalence estimates for the previous 12 months:

  Event                                       Reported prevalence
  ----------------------------------------- ---------------------
  Changed residence                                         14.1%
  Serious illness/injury to family member                   13.1%
  Death of close relative                                   11.8%
  Changed jobs                                              11.6%
  Death of close friend                                     10.9%
  Serious personal illness/injury                            7.6%
  Fired or made redundant                                    4.4%
  Separated from partner                                     3.5%
  Major financial worsening                                  3.2%
  Weather disaster damaged home                              1.5%

These are historical estimates from a COVID-period dataset, not current
2026 estimates. Check source definitions and denominators before reuse.

The same analysis reported differences in financial wellbeing associated
with life events. These are descriptive comparisons and must not be
interpreted as causal effects.

### 6.3 ABS General Social Survey 2025

Previously identified published figures include: - 53% had weekly
face-to-face contact with family or friends outside their household; -
83% said they could get help when needed; - 88% had someone to confide
in; - 93% could obtain support in a crisis; - 50% agreed that most
people can be trusted; - 25% of households reported at least one
cash-flow problem; - 34% of people were always or often rushed for time.

These are distinct measures. Do not combine them into a single support
or personality score. Verify age coverage, denominator and exact wording
in the source.

### 6.4 ABS Patient Experiences 2024--25

Previously identified figures include: - 26.6% delayed or did not see a
GP when needed; - 67.2% could always see their preferred GP when needed.

These can provide external health-service access context. They are not
estimates of hearing-health help-seeking or the causal effects of
personality and life circumstances.

## 7. Data access and what can be established without microdata

Published reports, data dictionaries and research papers can support: -
marginal population distributions; - published subgroup comparisons; -
selected associations and regression estimates; - definitions and
measurement instruments; - some event prevalence estimates.

Without respondent-level HILDA data, we cannot reliably reconstruct: -
the exact joint distribution of all six persistent characteristics; -
all correlations between personality, mastery and life circumstances; -
individual transition probabilities across survey waves; - a complete
longitudinal event sequence for synthetic agents.

Do not manufacture joint distributions from unrelated marginal
percentages. If only marginal distributions are available, document the
independence assumption or leave dependencies unmodelled until evidence
is available.

HILDA unit-record access is subject to the relevant application,
eligibility and confidentiality requirements. Access arrangements should
be checked directly with the Australian Data Archive.

## 8. Proposed configuration and data architecture --- not yet approved

Potential separation of configuration:

-   country population profile: demographic and country-specific
    population calibration;
-   individual characteristics profile: personality and personal agency
    distributions;
-   life circumstances profile: household, support, financial,
    employment and housing distributions;
-   event model configuration: incidence, timing and transition
    assumptions;
-   behavioural model configuration: explicitly documented behavioural
    effects.

Potential agent representation:

**Persistent profile** - six personality and agency dimensions; -
source, score and calibration provenance.

**Current circumstances** - household and relationship circumstances; -
social support; - financial and employment circumstances; - health and
functional circumstances; - housing and access context.

**Dynamic state** - stress, distress, fatigue, frustration, motivation
and current confidence.

**Event history** - event type; - occurrence time; - source or
generation mechanism; - state/circumstance changes; - duration or
recovery where modelled.

This is a conceptual proposal only. Exact class names, fields, types,
defaults and migration strategy require inspection of the current code
before implementation.

## 9. Research and implementation sequence

### Stage 1 --- Evidence inventory

-   Verify HILDA and ABS source documents.
-   Identify exact variables, item wording and scoring.
-   Extract distributions with population, denominator and year.
-   Record subgroup differences and uncertainty.
-   Identify where only aggregate data are available.

### Stage 2 --- Calibration design

-   Decide which variables can be sampled from published distributions.
-   Identify where joint distributions are essential.
-   Document independence assumptions and missing-data handling.
-   Define age coverage and treatment of under-15s.
-   Separate source measures from simulator-derived constructs.

### Stage 3 --- Agent data model

-   Inspect existing `AgentProfile`, `AgentState` and event structures.
-   Add new fields only after compatibility and migration decisions.
-   Preserve existing defaults and tests.
-   Keep unknown values explicit.

### Stage 4 --- Population generation

-   Use reproducible random sampling.
-   Preserve observed correlations where suitable data support them.
-   Keep country-specific distributions separate from general agent
    architecture.
-   Record calibration provenance.

### Stage 5 --- Behavioural integration

-   Introduce one behavioural influence at a time.
-   Keep effects probabilistic.
-   Test direction and magnitude separately.
-   Use sensitivity analysis where effects are assumptions.
-   Validate against relevant external population evidence.

### Stage 6 --- Longitudinal events

-   Model event timing and dependencies.
-   Update circumstances and states through explicit rules.
-   Model adaptation and recovery only where supported or explicitly
    assumed.
-   Test cumulative effects and interactions.

## 10. Open decisions and evidence gaps

  -----------------------------------------------------------------------
  Question                            Current position
  ----------------------------------- -----------------------------------
  Can we use HILDA Big Five measures? Strong candidate; verify exact
                                      instruments, scoring and
                                      distributions

  Can we use HILDA Mastery as         Candidate proxy; retain source
  personal agency?                    terminology and document construct
                                      limitations

  Can we preserve six-way             Requires respondent-level data or
  correlations?                       suitable published joint statistics

  How should children under 15 be     Unresolved; do not extrapolate
  represented?                        adult values automatically

  Which life-circumstance variables   To be prioritised after evidence
  are essential for version 1?        inventory

  What are the causal effects on      Not established by descriptive
  help-seeking?                       population statistics alone

  How should life events affect       Requires event-specific evidence or
  states and resources?               labelled assumptions

  Can we access HILDA unit records?   User does not currently have the
                                      data; access options need checking
  -----------------------------------------------------------------------

## 11. Source register

These are starting points. The exact report editions, tables and
variable definitions must be recorded as they are verified.

1.  Melbourne Institute --- HILDA Statistical Reports:\
    https://melbourneinstitute.unimelb.edu.au/hilda/publications/hilda-statistical-reports

2.  Melbourne Institute --- HILDA questionnaires and fieldwork
    materials:\
    https://melbourneinstitute.unimelb.edu.au/hilda/for-data-users/questionnaires-and-fieldwork-materials

3.  Melbourne Institute --- HILDA research and bibliography:\
    https://melbourneinstitute.unimelb.edu.au/hilda/publications

4.  Australian Bureau of Statistics --- General Social Survey, Summary
    Results, Australia, 2025:\
    https://www.abs.gov.au/statistics/people/people-and-communities/general-social-survey-summary-results-australia/2025

5.  Australian Bureau of Statistics --- Patient Experiences, 2024--25:\
    https://www.abs.gov.au/statistics/health/health-services/patient-experiences/2024-25

6.  Australian Data Archive --- HILDA Survey:\
    https://ada.edu.au/household-income-and-labour-dynamics-in-australia-hilda-survey/

------------------------------------------------------------------------

## 12. Change and decision log

  -----------------------------------------------------------------------
  Version                             Change
  ----------------------------------- -----------------------------------
  0.1                                 Initial conceptual framework,
                                      candidate dimensions,
                                      life-circumstance domains, evidence
                                      leads and implementation sequence

  -----------------------------------------------------------------------

Record future decisions here, including date, decision, rationale,
evidence and whether the decision is provisional or approved.

**Document rule:** No numerical calibration value or behavioural effect
should be promoted to an evidence-supported simulator parameter until
its source, population, measurement and limitations have been checked.
