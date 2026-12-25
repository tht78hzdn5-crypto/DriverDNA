# Retrospective period analysis design (issue #101, SPEC A70)

Status: design accepted as the working plan 2026-12-24; slice 1
(measurement only) implemented with this doc. Nothing driver-facing
reads this yet. Any surface that states a retrospective claim requires
its own SPEC amendment and the gates named below.

## What a retrospective is, and is not

A retrospective compares two periods of a driver's own history: what
changed, where, with what evidence. It is a query over stored rows,
not a new measurement: eras (A59) freeze summaries, sessions (A61)
partition by outing, beliefs carry trend, and every observation row
already records its cohort, corner class, detector results, metric
values, and (since A68) config fingerprint.

It is not a causation instrument. "Detector rate fell after the
change" is a fact about two samples. "The change caused the fall" is
not claimable from this data: car/track mix, config, model version,
sample size, and the driver's own learning all move together, and
none is controlled. Every output shape below carries its confounders
beside its deltas for exactly this reason. Narration, when it comes,
states engine-computed deltas and confounders; it does not upgrade
them to causes (the A61 narration rule, applied here).

## Period definition options

1. **Calendar ranges** (slice 1): half-open [start, end) date ranges.
   Matches how a driver asks ("this month vs last"). Adjacent ranges
   partition cleanly. Weakness: calendar boundaries cut sessions and
   eras arbitrarily, and a thin month is thin.
2. **Era boundaries** (A59): closed era vs closed era, or era vs open
   era. Equal lap counts by construction, frozen summaries already
   exist, and tendency states already speak this language. Weakness:
   eras are 500 laps by default; at the owner's volume that is a
   season, not a month. Era comparison is the long-horizon view.
3. **Session counts** (A61): last N sessions vs the N before, or
   first-visit vs return-visit at a track (the session dimension
   already computes these slices). Matches practice structure.
   Weakness: sessions vary wildly in lap count.
4. **User-marked events**: "before/after I changed the wheelbase /
   seat / cue". The most decision-relevant boundary and the most
   causation-tempting, so it needs the confounder surfacing most.
   Needs a stored marker (new table, owner-scoped) — follow-up F1
   designs it; slice 1 does not store anything.

Undated laps are in no period, as in eras. Reference laps never enter
any period (standing rule). Pit-flagged laps (A66) are excluded from
aggregates and counted in the open, never silently dropped.

## Comparison metrics from existing stored data

Slice 1 (`coaching/retrospective.py`, pure functions over
stored-row-shaped records):

- Period shape: counted laps, pit-flagged laps excluded, sessions,
  observations, date span, cohort (car, track) mix shares.
- Detector trigger rates per detector slug (input-error counts as
  rates with N, from `detector_results`).
- Metric medians per metric name (from `metric_values`; None values
  are missing, never zero).
- Minimum-speed medians by corner class (slow/medium/fast) — the
  stored proxy for loss-by-corner-class until F3.
- Deltas (later − earlier) for rates and medians present on both
  sides; a metric absent on one side has no delta, not a zero delta.

Designed, not in slice 1 (F3):

- **Beliefs per period**: `_bucket_score` already scores a fundamental
  over a lap bucket (history.py, dm-hist-v1); a period is a bucket.
  Caveats travel with it: opportunity baseline is period-relative,
  buckets pool cohorts (history.py CAVEATS, verbatim applicable).
- **Tendency states per period**: era summaries are frozen; a period
  spanning eras reads states, it does not recompute them.
- **Loss by corner class / phase**: attribution loss is computed, not
  stored; a period view either recomputes attribution over the
  period's laps (expensive, exact) or stores phase loss at measure
  time (schema change). F3 decides with numbers, not taste.
- **Consistency**: metric IQRs per period, same insufficient-data
  rules; consistency claims need more laps than level claims.

## Confounders: surfaced, never hidden

Every comparison carries, at minimum:

- **Cohort mix shift**: total variation distance between (car, track)
  lap shares, 0..1 (slice 1). A delta measured across different
  tracks is partly a track fact. Per-cohort comparison (same car,
  same track, both periods) is the clean form and F1's read path
  should offer it first.
- **Config fingerprint change / unknown** (A68): observations measured
  under different effective configs are comparisons across
  instruments. Pre-A68 rows are NULL = unknown, stated as unknown.
- **Model/payload version change**: beliefs and tendencies carry
  versions; a period boundary crossing a version bump compares two
  instruments. F3 surfaces the version sets per period the same way
  slice 1 surfaces fingerprints.
- **Pit-lap exclusion boundary** (A66): laps measured before A66 may
  include pit laps in old cohorts; pit-flagged counts per period are
  reported so the asymmetry is visible.
- **Suspect corner maps** (A67): observations under a suspect map are
  stranger geometry; F1's read path should carry the map-check
  verdict per cohort in the period.
- **Sample sizes**: every rate/median carries N; period lap counts
  are always printed beside deltas. No delta without its Ns.

## Evidence gates

Slice 1 invents no threshold: `compare_periods` takes `min_laps` from
the caller and returns insufficient with a named reason below it.
Gates proposed for F2, each config-labeled unvalidated until corpus
evidence exists:

- `retrospective.min_laps_per_period`: proposed starting point is the
  existing `gates.min_phase_samples` floor's logic (the smallest
  sample the eligibility machinery trusts), validated by checking
  delta stability under bootstrap resampling of the owner's corpus:
  the gate is where sign flips under resampling become rare. That
  method, not a round number, sets the default.
- Per-metric minimum N before a median delta is stated, same method.
- A mix-shift ceiling above which pooled deltas are suppressed in
  favor of per-cohort deltas only; proposed from corpus mix values,
  not taste.

## Output shape

Deterministic numbers first: period aggregates, deltas, Ns,
confounder list — a payload section in the tendencies style
(references and counts, not raw evidence ID lists; A59's size lesson).
Narration later (F4), deterministic renderer or coach-prompt clause
under the A61 rule; no LLM requirement. Driver-facing words live in
the engine when they come, never in the SPA.

## Slices and follow-ups

- Slice 1 (this PR): `coaching/retrospective.py` aggregates/deltas/
  confounders + tests, this design, SPEC A70. No DB read path, no
  payload/ontology/scoring/tendency change, no version bumps, because
  no existing number moves and nothing driver-facing reads the code.
- F1 (#121): DB read path (owner-scoped, self laps only) + period
  definitions beyond calendar (era, session-count, user-marked event
  storage design).
- F2 (#122): evidence gates in config with corpus validation report.
- F3 (#123): belief/tendency/loss-by-class period views; attribution
  recompute-vs-store decision.
- F4 (#124): driver-facing surface: payload section + deterministic
  narration, confounders rendered beside deltas.

Issue #101 is design-first; this PR completes the design and slice 1.
F1–F4 are filed so #101 can close without the implementation
pretending to be done. Project item "Retrospective period analysis"
moves to Done on merge; F1–F4 carry the work.
