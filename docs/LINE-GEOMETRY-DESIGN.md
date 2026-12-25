# Tranche 2 design: line and geometry coaching (issue #100, SPEC A69)

Status: design accepted as the working plan 2026-12-24; slice 1
(measurement only) implemented with this doc. No principle is activated
by this document. Activation of any candidate below requires its own
SPEC amendment, ontology version bump, and the validation named for it.

## Why this tranche, and the prime rule

COACHING-FUNDAMENTALS-REVIEW.md names line/geometry the largest
curriculum hole: absent as coaching, present as measurement. The
fundamentals language in COACHING.md already carries the diagnosis
order (line, then exit speed, then entry), apex placement by corner
shape, and corner types by what they lead to. Per the prime rule, none
of that language becomes coaching until a versioned principle with a
deterministic trigger exists. This doc designs those triggers honestly:
what the current data can measure, what it cannot, and what evidence
would validate each threshold.

## What the data actually contains (verified 2026-12-24)

Trace channels (ingest/contract.py, locked): Speed, LapDistPct, Lat,
Lon, Brake, Throttle, RPM, SteeringWheelAngle, Gear, Clutch, ABSActive,
DRSActive, LatAccel, LongAccel, VertAccel, Yaw, YawRate, PositionType.
60 Hz. No track-edge, centerline, track-width, or racing-line channel
exists, and no per-track geometry database is in the repo.

Already measured per corner per lap (metrics/technique.py):
`turn_in_dist_pct`, `apex_dist_pct` (minimum-speed point),
`throttle_pickup_dist_pct`, `full_throttle_dist_pct`, `min_speed_kmh`,
plus brake landmarks. The frozen corner map (corners/identity.py)
stores each corner's apex GPS centroid and median apex lap distance.
Corner class is speed-band only (corners/classify.py: slow/medium/fast
by median minimum speed, with hysteresis). Attribution computes
per-phase cumulative loss (entry/mid/exit) vs self and vs reference.

### The Lat/Lon question, stated plainly

GPS position exists, so a lateral line is not unmeasurable in
principle. It is unmeasurable *as a judgement* today, for three
reasons:

1. No track edges or centerline: "used all the road at exit" needs to
   know where the road ends. Nothing in the repo knows that for any
   track.
2. No reference line: a reference lap's GPS trace could serve as a
   comparison line, but reference laps are other drivers (or the
   owner's best) on possibly different lines; lateral offset from a
   stranger's line is a fact, not a fault.
3. GPS precision in the export is unvalidated for sub-car-width
   claims. Apex centroids are used at a 20 m match tolerance (A67);
   line coaching wants ~1 m honesty. Nobody has measured the noise.

So: lateral position relative to a comparison trace is a candidate
measurement (C5 below) gated on a noise study. Track-out usage,
outside-inside-outside shape, and "you left road unused" are NOT
measurable from current data and must not be coached as if they were.
The exit-steering symptom in COACHING.md ("needing more steering after
the apex") is measurable as steering behavior; it is not a line
measurement and must be labeled as the symptom it is.

## Candidate measurements

Each candidate: data source, trigger shape, insufficient-data
behavior, threshold validation, risks. "Trigger" here means the
deterministic eligibility shape a principle would use, in the existing
gate vocabulary (DetectorGate / MetricDispersionGate / MetricStatGate /
FindingGate) where possible.

### C1. Corner context: what the corner leads to (slice 1, done)

- Measurement: apex-to-apex lap-fraction gaps to next/previous corner,
  exit-run rank, longest-exit-run flag (`coaching/geometry.py`,
  `corner_contexts`). Pure function of the frozen map.
- Honesty bound: apex gaps include half of each corner, so this ranks
  corners by what follows; it is not a straight length. The refinement
  (exit-window to next entry-window) needs canonical windows per corner
  identity, which the map does not store today; follow-up F1.
- Trigger shape: none by itself. Context is a *modifier*: it scopes
  other principles (exit principles weigh more onto long runs; entry
  principles at the end of long runs) and phrases cues by corner type,
  which is the owner's stated cue format. Any weighting is a ranking
  change and needs its own amendment; slice 1 wires nothing.
- Insufficient data: fewer than two corners returns None fields.
- Risks: a defective map (BUG-057 spurious corner) produces a
  near-zero gap and a wrong rank. Context must be recomputed after any
  rebuild-map, never stored stale; A67's suspect verdict should gate
  context use once wired.

### C2. Apex phase fraction: where the minimum-speed point sits

- Measurement: `(apex - turn_in) / (exit - turn_in)` in unwrapped lap
  distance (`apex_phase_fraction`, slice 1). Per lap; aggregate
  median/IQR per corner identity like other metrics.
- What it is not: an early/late verdict. The right fraction depends on
  corner shape (constant/decreasing/increasing radius), which the
  engine does not classify. Coaching "apex later" from fraction alone
  would be book authority, which the prime rule forbids.
- Trigger shape (future): MetricStatGate on the fraction's IQR
  (placement repeatability — a consistency claim, shape-free), or
  MetricDispersionGate. A level claim ("your apex sits earlier than
  your own fastest laps at this corner") needs C3's within-driver
  comparison, not a universal band.
- Insufficient data: missing turn-in/exit landmark, degenerate window,
  apex outside window → None (implemented).
- Validation: distribution of the fraction on the owner's corpus per
  corner class; check fraction stability lap-to-lap before any floor
  is proposed. Floors, when proposed, are config with the corpus
  evidence cited, labeled unvalidated until they survive a second
  track/car.
- Risks: exit landmark is end of steering activity, which moves with
  the driver's own corrections; fraction conflates apex placement with
  exit behavior. Multi-apex complexes: primary apex only, matching
  existing metrics; complexes may need exclusion or per-apex handling.

### C3. Landmark placement vs comparison lap (self-best first)

- Measurement: signed offset in % of lap for turn-in, apex, throttle
  pickup, full throttle (`landmark_offset_pct`, slice 1) between the
  typical lap and a comparison lap at the same corner identity.
- Comparison order matters. Self-best (owner's fastest clean lap in
  the cohort) first: same driver, same car, placement differences are
  his own. Reference lap second, labeled as another driver's geometry,
  never entering self history (standing rule).
- Trigger shape (future): FindingGate reuse — only speak placement
  where the phase already shows shown cumulative loss, so placement
  explains a measured loss instead of inventing a fault. This is the
  strongest honesty shape available: loss first, geometry as the
  named suspect.
- Insufficient data: no clean self-best lap, corner unmatched in the
  comparison lap, or comparison lap pit-flagged (A66 exclusion applies
  to comparison candidacy too).
- Validation: on the owner's corpus, check that placement offsets at
  high-loss corners are larger and more consistent in sign than at
  low-loss corners. If they are not, placement is not his loss
  mechanism and the principle does not ship.
- Risks: fastest lap is a biased comparator (it is fast partly by
  luck); median-of-top-k placement is the sturdier form. Reference
  geometry under canonical config only (A68 carve-out).

### C4. Entry/exit speed tradeoff per corner type

- Measurement: entry speed (at turn-in), minimum speed, exit speed
  (at full throttle or exit landmark) per lap; the tradeoff claim is
  within-driver: laps that arrive faster and leave slower, at corners
  whose context (C1) rewards exit.
- Data check: min speed exists; entry/exit speeds are not metrics yet
  but are trivially computable from landmarks. Adding them to
  METRIC_DEFS touches taxonomy mapping, reference dispersions in
  config, and pooled consistency — a real engine change needing SPEC
  amendment and model version bump, not a slice-1 add.
- Trigger shape (future): correlation-shaped claims do not fit the
  existing gates. Either a new gate type (declared, versioned) or a
  detector over per-lap pairs. Design that gate before building it;
  do not shoehorn into MetricStatGate.
- Insufficient data: minimum lap count per corner before any
  correlation is stated; the count is config, proposed from corpus
  stability, not from taste.
- Validation: the owner's known pattern (brakes early from fear of
  running off; entry speed given away) should show as the opposite
  sign at some corners. If the instrument cannot see a known pattern,
  it is not ready to find unknown ones.
- Risks: traffic, tire state, and fuel are unmeasured confounders;
  correlation language must stay "laps where X also Y", never causal.

### C5. Lateral offset vs comparison trace (gated on noise study)

- Measurement: signed lateral distance from the comparison lap's GPS
  path at matched LapDistPct, at turn-in/apex/exit.
- Gate before any design: measure GPS repeatability on fixture laps
  (same driver, same corner, lap to lap). If noise is car-width scale,
  C5 dies here and the doc records that. Follow-up F4 is the study,
  not the feature.
- Even if noise allows: offset vs a comparison line is a fact about
  difference, not about correctness, until paired with phase loss
  (C3's shape). Track-out usage stays unmeasurable without edges.

### Explicitly not measurable from current data

- Track-out road usage / unused road at exit (no edges).
- Outside-inside-outside line shape as a judgement (no edges, no
  reference line with authority).
- Corner radius profile / shape class (constant vs decreasing radius)
  from speed trace alone: speed shape confounds driver and geometry.
  GPS path curvature could estimate it; that is C5-adjacent research,
  not a claim.
- Vision/reference-point discipline (no eye channel; existing
  no_signal handling stands).
- Banking/camber/elevation effects (VertAccel exists but is unvalidated
  for this; do not infer grip from it).

## Principle proposals (ontology-ready, NOT activated)

Proposed taxonomy addition, when a candidate validates: a `line`
fundamental (label "Line") with techniques `apex_placement`,
`corner_prioritization`, and — only if C5 survives its noise study —
`lateral_placement`. Signal status: proxy at best for placement
(landmark position is measured; line quality is inferred), which the
taxonomy's tri-state already expresses. Adding the fundamental changes
scoring decomposition, so it lands with the first activated principle,
not before.

Draft principles, in ontology field shape, for review only:

1. `cp.apex_placement.same_apex_twice` — technique apex_placement,
   proxy. Gate: MetricStatGate(metric=apex_phase_fraction, stat=iqr,
   direction=above, floor=config). Claim is repeatability of placement,
   shape-free. Band phase: mid. Cue form: corner-type phrasing, one
   cue per race. Blocked on: fraction as a stored metric (F2) and an
   IQR floor from corpus evidence.
2. `cp.corner_prioritization.spend_it_where_it_pays` — technique
   corner_prioritization, proxy. Gate: FindingGate(exit) scoped to
   longest-exit-run corners (C1 context as scope, a gate extension to
   design). Claim: exit loss at the corner onto the longest run costs
   most; sacrifice linked corners for it. Blocked on: context scoping
   in the coaching engine (F3) and window-based gaps (F1).
3. `cp.apex_placement.later_where_it_pays` — only if C3 validates:
   placement offset vs self-best at shown-loss corners. Blocked on C3
   corpus validation (F2).

No drill text is drafted here on purpose: the owner's expression is
the in-race cue, and cue wording is written when a principle activates,
against its real evidence shape.

## Threshold honesty

Slice 1 introduces no thresholds. Every floor named above is deferred
with its validation method: corpus distribution first, config field
with cited evidence second, activation third. Universal apex-fraction
bands from books are explicitly rejected as triggers; they may appear
in explanation language only after a within-driver trigger fires.

## Risks carried across candidates

- Reference-founded maps (BUG-013b/A67): geometry from a suspect map
  is stranger geometry. Context and placement must respect the A67
  verdict once wired.
- Pit laps: excluded from analysis by A66; comparison-lap candidacy
  and map building must keep that exclusion. Pre-A66 measured pit laps
  remain in old cohorts until a reprocess path exists; geometry
  aggregates over those cohorts inherit the pollution and should say
  so via evidence counts.
- Per-user config (A68): segmentation thresholds move landmarks, so
  placement numbers carry the config fingerprint of their observations;
  comparisons across fingerprints are comparisons across instruments.
  Reference geometry stays canonical-config.
- Spurious/missing corners (BUG-057): context ranks and gaps are only
  as true as the map. A near-zero gap is surfaced as measured, and is
  itself a map-health signal worth a census line someday.

## Slices and follow-ups

- Slice 1 (this PR): `coaching/geometry.py` measurements + tests, this
  design, SPEC A69. No payload, ontology, scoring, or tendency change;
  no version bumps, because no existing number moves and nothing
  driver-facing reads the new code.
- F1 (#115): canonical corner windows on the map; window-based context gaps.
- F2 (#116): apex phase fraction + landmark offsets as stored metrics with
  corpus validation report; SPEC amendment + model bump at that point.
- F3 (#117): context-scoped coaching gates; corner-prioritization principle.
- F4 (#118): GPS repeatability study; C5 go/no-go recorded either way.
- F5 (#119): entry/exit speed metrics + tradeoff gate design (C4).

Issue #100 is design-first; this PR completes the design and slice 1.
F1–F5 are filed as follow-up issues so #100 can close without the
implementation pretending to be done.
