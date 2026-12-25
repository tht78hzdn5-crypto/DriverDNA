# DriverDNA — Coaching Intelligence (COACHING.md) · M7 design

Status: **design ADOPTED (owner decision, 2026-07-20) — built (2026-07-20).**
This is the M7 spec Claude Code implemented against — see docs/SPEC.md's
"Milestone 7" section for the build summary, including two ambiguities in
this document that were resolved (and flagged, not picked silently) during
implementation: headline eligibility requires the notable/major gap band
specifically (this doc's "moderate...never headline" vs. "insufficient data
if nothing clears moderate" read as slightly inconsistent — the more specific,
more repeated rule won), and gap band (volume) and `signal_status`
(conviction) turned out to need to be independent axes, not one field
governing both. This is both the coaching constitution (the voice and its
rules) and the M7 milestone spec (the ontology, the grounding mechanism, the
seed principle set). It sits under
`docs/ARCHITECTURE_VISION.md` (the *why*) and beside `docs/SPEC.md` (the engine
*how*). Where they meet: the engine measures, the Driver Model (M6) scores, and
**Coaching Intelligence (M7) turns scores into what a good instructor would
actually say — grounded in the same evidence, never improvised.**

## The problem this solves

A telemetry tool says *"brake-release slope decreased 17%."* A coach says
*"you're letting the front tires off the hook before they finish slowing the
car, so they've got nothing left when you ask them to steer."* Same event, two
different languages. Today DriverDNA's AI speaks the second language, but it
*improvises* it — our grounding validator checks that every **number** traces to
evidence, and nothing checks the **coaching concepts**. So a plausible-but-wrong
mental model can pass review as long as it cites the right numbers. M7 closes
that: coaching language becomes a **selection from a fixed, evidence-triggered
ontology**, not free LLM prose.

## The prime coaching rule

> **The driver's data decides *whether* to say something. The ontology decides
> *how* to say it. Neither the AI nor a book ever decides *that* something is
> true of this driver.**

Three consequences, binding:

1. **Coaching is interpretation, not measurement.** Every coaching statement is
   the *"why we think this helps"* around a deterministic finding — labeled as
   interpretation, exactly like the existing `hypotheses` discipline. It never
   claims to be a measured fact about the driver.
2. **Books lend language, not authority.** Racing instruction (Bentley, Barber,
   Bondurant, *Going Faster*, *Speed Secrets*, …) is where the *vocabulary and
   mental models* come from — decades of instructors converging on what works.
   We extract the enduring **concepts** and express them **in our own words**.
   We never reproduce copyrighted text, structure, or drills verbatim, and we
   **never justify advice with "an author said so."** The justification is always
   this driver's evidence plus sound vehicle dynamics.
3. **"Insufficient data" applies to coaching too.** If no coaching principle is
   triggered by the data, the coach says *"not enough to coach this yet"* — never
   filler to fill a silence.

## The coaching ontology (extends the M6 pyramid)

M6 gives us `observable → technique → fundamental` (the *what*). M7 adds a second
facet hanging off each **technique**:

```
Technique  (e.g. Brake Release)
  ├── Driving Principle   — the vehicle-dynamics "why" (physics, universal)
  └── Coaching Principle  — how an instructor expresses + drills it (our words)
```

A **CoachingPrinciple** is a structured, versioned object. Its shape depends on
`signal_status` — this is the field that keeps a confidence number from ever
being bolted onto something we can't measure (see "Conviction where measured,
silence or self-check where not," below).

```
id                    "cp.brake_release.finish_the_front"
technique             "brake_release"
fundamental           "braking"
signal_status         "measured"   — measured | proxy | no_signal.
                       measured: trigger is a real detector/finding/opportunity.
                       proxy: trigger is a weak, indirect stand-in (labeled as
                       such wherever shown).
                       no_signal: the fundamental has no telemetry channel at
                       all (vision/eye-line, tire slip). A no_signal principle
                       NEVER carries coaching_expression, confidence_floor, or
                       any confidence value — it carries self_check instead.
driving_principle     "Front tires can't both decelerate and steer at the
                       limit. Releasing brake pressure well before turn-in
                       unloads the front axle before it has finished slowing
                       the car, so there's no grip left to rotate."
coaching_expression   "Let the fronts finish their work before you ask them to
                       steer — trail the brake in, don't drop it."
                       (measured/proxy only — omitted when signal_status is
                       no_signal)
drill                 "Next session: on medium-speed corners, deliberately
                       delay full brake release ~0.2 s into the corner. Ignore
                       lap time. Feel the car keep pointing at the apex."
                       (measured/proxy only)
self_check            a driver-runnable check performed IN THE CAR, replacing
                       coaching_expression + drill when signal_status is
                       no_signal (see the dedicated section below). Present
                       only on no_signal principles.
trigger               deterministic conditions over THIS driver's measured
                       pattern that must hold for the principle to be eligible
                       (see next section). For a no_signal principle there is
                       no measured pattern to trigger on — it is always
                       eligible for quiet, self-check delivery (offered as a
                       labeled hypothesis alongside or after the loud, measured
                       headline) and NEVER eligible to lead or to be delivered
                       loud. That restriction — quiet-only, never the headline
                       — is itself the "trigger."
evidence_binding      which findings/observables justify it, so the AI cites
                       them (e.g. detector "brake-release-taper", entry-phase
                       vs-self opportunity). Empty/absent for no_signal
                       principles — there is no evidence, which is the point.
confidence_floor      caps how strongly a MEASURED or PROXY principle is
                       stated when its own evidence is thin (few laps, wide
                       spread). Absent — not zero, ABSENT — on no_signal
                       principles: they don't get a softened confidence
                       number, they don't get any confidence number.
version               "coach-onto-v1"
```

The ontology is **the entire vocabulary of coaching the AI is allowed to
speak.** Adding a new coaching concept means adding a versioned principle with
its trigger — a deliberate, reviewable act, exactly like adding a config
threshold. The AI can never introduce a coaching concept that isn't in the
ontology and isn't triggered by the data.

## Trigger-gated selection — the grounding mechanism

This is the crux, and it reuses the machinery we already trust.

**Step 1 — deterministic eligibility (engine, no AI).** From the Driver Model
and findings, the engine computes the set of coaching principles whose
`trigger` conditions are met for this driver/cohort. A trigger is a boolean over
measured quantities — e.g. *"detector `brake-release-taper` fires on ≥ 50 % of
this corner's laps AND the corner's entry-phase vs-self opportunity ≥ the effect
floor."* No principle is eligible unless the data says it applies.

**Step 2 — deterministic ranking and gap-band tone (engine, no AI).** Eligible
principles are ranked by impact, reusing the existing signals: cumulative
seconds attributable to the technique, the vs-self rank (opportunity ×
repeatability), and a bias toward the highest-opportunity / practicable item.
This yields *the one priority* — deterministically. The **magnitude** of that
impact is also bucketed into a **gap band** (`negligible` / `moderate` /
`notable` / `major`), which controls how confidently it's delivered — loud on
a real, sizeable gap; quiet on a small one; silent below the floor. Mechanics
in "Gap bands," below.

**Step 3 — the AI selects and phrases (constrained).** The coach/chat payload
carries the eligible, ranked principles with their evidence. The AI's entire job
is to (a) choose which to lead with, honoring the deterministic ranking, (b)
express the `coaching_expression` and `drill` in fluent, personal instructor
language, and (c) explain it against the cited evidence. It may not invent a
principle, promote an ineligible one, or coach beyond the ontology.

**Step 4 — grounding enforcement (extends the existing validator).** The current
validator rejects unknown evidence IDs and numbers absent from the payload. M7
adds: every coaching statement must cite a `coaching_principle_id` from the
**eligible** set. A response invoking an unknown or ineligible principle, or
asserting a coaching claim with no principle behind it, is rejected and
regenerated once, then surfaced as an error — identical to how an unknown
evidence ID is handled today. (Honest caveat, unchanged: mechanical enforcement
of natural language is approximate; the tests define exactly which violations
are guaranteed caught. What's guaranteed: no ineligible/unknown principle ID,
and no number outside the payload.)

### Gap bands — mechanics

*(Formalizing intent from prior discussion into a concrete rule; flag if this
diverges from what was scoped earlier — nothing here is built yet, so it's
cheap to correct.)*

Not every eligible principle deserves the same tone, and the strict M3/M6
finding-level statistical gates (≥ 10 phase samples, ≥ 2 sessions) shouldn't be
the only lever the coach has for confidence — a driver with four laps still has
*something* real and sizeable to hear about, even if no individual finding has
cleared full statistical significance yet.

- Every technique-level measured quantity a principle can trigger on
  (cumulative typical loss vs. baseline from M3's `cumulative_loss`, or a
  detector's trigger rate from M2) is bucketed into a band by **absolute,
  versioned thresholds in `ConfigStore`** — seconds of loss, or a trigger-rate
  floor. Banding adds **no new number**; it's a coarser label on one already
  computed.
- **Bands are looser-gated than statistical findings, on purpose.**
  `cumulative_loss` is a plain measured median — it exists, and is usually
  nonzero, well before a corner's phase clears the sample/session bar a
  *finding* needs to be `shown`. That's why there's typically something real
  to point to even early in a driver's data: the coarse signal arrives before
  the fine-grained one does. It is still a real, engine-computed number —
  never invented for the coach's convenience.
- **Delivery tone by band:**
  - `major` / `notable` → **loud.** The coach commits to it as the session's
    one priority, states the drill plainly. No hedging.
  - `moderate` → **quiet.** Mentioned only if asked, or as a minor secondary
    note — never the headline.
  - `negligible` → **silent.** Not surfaced. This isn't where the time is.
- **The headline never lowers the bar to have something to say.** Ranking
  (Step 2) picks the single largest gap-band-eligible item to lead. If
  *nothing* clears `moderate` — one lap, or a driver whose laps are already
  near-identical — the coach says exactly that: insufficient data for the
  headline slot too. "There's usually plenty visible" describes what real
  driving data looks like; it is never a license to manufacture a loud-sounding
  priority out of noise.
- **Gap bands govern tone, not truth.** A `major`-band item still cites only
  the evidence actually behind it — a real cumulative-loss number, not a
  fabricated N or confidence it hasn't earned. If the driver asks "how sure
  are you," the honest answer is the real evidence, including "this isn't
  fully gated yet, n=4" when that's what it is. Loud tone is about conviction
  in *what to work on*, never about overstating *how well-measured* it is.

Net: **deterministic decides what to coach and whether, and how loud to say it;
the AI decides only how to phrase it, inside a fixed vocabulary.** That is the
whole design.

## Voice and vocabulary

The target voice is the **calm engineer who has watched you drive for six
weekends** — not a hype man, not a stats readout. Rules:

- **Speak in mental models and feel, not metrics.** The metric is the trigger;
  the driver never hears it unless they ask.
- **One priority, one drill, one explanation. Never overwhelm.** A session has
  one thing to work on.
- **Process goals over outcomes.** *"Ignore lap time this session; only feel the
  car keep rotating"* — not *"go faster in sector 1."*
- **Consistent identity.** Because the vocabulary is a fixed ontology, the coach
  sounds like the same instructor every time. The goal is a driver eventually
  saying *"I knew it'd tell me to let the fronts finish before I turn in"* — a
  recognizable coaching philosophy, not a mood.

Translation, always evidence-triggered (these are `coaching_expression`s, not
free metaphors):

| The engine sees | The coach says |
|---|---|
| brake release completes well before turn-in | "let the fronts finish before you ask them to steer" |
| throttle & brake overlap beyond the blip | "one pedal at a time — hand the car cleanly from brake to throttle" |
| multiple steering corrections entry→apex | "one commitment at turn-in, not a conversation with the wheel" |
| throttle lifts/stabs before full throttle | "roll it on and mean it; if you have to lift, you opened it too early" |
| long coast between brake and throttle | "the car should always be working — shrink the gap where it's doing nothing" |

## Conviction where measured, silence or self-check where not (owner decision, 2026-07-20)

COACHING.md previously said "confidence caps tone" and left it there — which
under-specified the failure mode that actually matters: a confidence *number*
can itself become the lie, dressing up a guess as a measurement. This section
replaces the old "Confidence caps tone" bullet with the binding rule and its
two consequences.

> **A confidence value never launders an unmeasured inference.**

- **On measured ground** — the trigger is a real detector, finding, or
  opportunity — **the coach commits.** No hedging, no "might," no qualifier
  salad. State the priority and the drill like a coach who is sure, because
  the data is sure. `confidence_floor` here only softens phrasing when the
  *measured* evidence itself is thin (few laps, wide spread) — it never turns
  real signal into false bravado, and it never turns real signal into mush
  either. This is what fixes "too hedged to be useful" without loosening the
  grounding: the fix isn't "hedge less everywhere," it's "hedge exactly where
  the ground is actually soft, and nowhere else."
- **On no-signal ground** — the fundamental has no telemetry channel at all
  (vision/eye-line, tire slip/utilization) — **the principle carries no score
  and no confidence value, at any level.** *"Vision, 30% confident"* is
  forbidden: a low number bolted onto a no-signal claim is a guess wearing the
  costume of rigor, and it is worse than silence, because it *looks*
  disciplined and a driver will practice it. No-signal fundamentals never emit
  a score. They carry a **self-check** instead (next section).
- **On proxy ground** — a weak, indirect measurement (e.g. commitment via
  entry-speed retention) — the principle is explicitly labeled `proxy` and
  stated tentatively ("this *might* be…"). This is the one place a soft
  qualifier belongs, because it's the one place there's some real signal, just
  known to be indirect. `confidence_floor` governs this tone.

Loud on measured ground. Quiet — or a self-check, never a fake number — on
ground we can't measure. Nothing here is optional: `signal_status` is what a
principle's schema enforces (previous section), this is *why*.

**Constitution check (same edit).** Does "— · 0% · no telemetry signal" in
`ARCHITECTURE_VISION.md`'s Scoring Contract contradict "no confidence value at
any level"? No — that "0%" is a fixed, invariant *not-applicable* marker,
identical on every no-signal fundamental, chosen by nobody and never varying.
It can't be mistaken for a real degree of belief the way a graduated "30%"
can. The Driver Model's score table (M6) never fakes a *number*; the coaching
layer (M7) never fakes a *confidence*. Same rule, two layers.

## Self-checks replace scores for no-signal fundamentals (owner decision, 2026-07-20)

A no-signal fundamental doesn't get a hedged score — it gets a **self-check**:
a short, driver-runnable exercise performed *in the car*, because the driver
is the sensor the telemetry doesn't have. This turns "we can't measure this"
from an apology into a coaching move, and it's the piece that makes the tool
feel like a coach instead of a gauge.

A **self-check** is a structured field on a `no_signal` `CoachingPrinciple`:

```
self_check.instruction   what the driver does, in the car, to test the idea
                          themselves (e.g. "say out loud where you're looking
                          the instant you turn in — if you can't answer before
                          you're at the apex, you're looking too late")
self_check.label         always shown alongside it: "coaching hypothesis, not
                          a measurement" (or equivalent) — never omitted
self_check.basis         the driving principle behind it, in plain language,
                          same as any other principle's driving_principle
```

No score field, no confidence field — the object literally has nowhere to put
one.

**What a 10-second driver hears** (illustrative phrasing, not literal UI copy —
note the loud/measured half never recites a raw number either; per Voice and
Vocabulary, the driver hears mental models, the metric is the trigger, not the
message):

> *"Your biggest loss right now is mid-corner speed at C09 — Pouhon. This
> session: carry more speed through the apex before you think about the exit.
> Don't chase lap time — chase the number on the speedo at the apex."*
>
> *"One more thing, and I want to be straight about this: I can't see your
> eyes, so I can't measure whether you're looking through the corner early
> enough — that's a coaching hypothesis, not something in your telemetry. Try
> it yourself next session: say out loud where you're looking the instant you
> turn in. If you can't answer before you're already at the apex, you're
> looking too late."*

Loud, coarse, and confident on the measured gap (there's always something
real once there's more than a lap or two — see Gap bands). Then the
unmeasurable fundamental offered as a clearly labeled hypothesis with a way
for the driver to test it themselves — never a percentage.

**Constitution check (same edit).** Self-checks are **interpretation, not
measurement** — clean under philosophy #2 (AI never computes or invents a
measurement; a self-check is a suggested exercise, not a number, and the AI's
only role is to phrase a self-check that's already in the ontology, same as
any other coaching_expression). They're also what philosophy #3
("insufficient data" is a first-class result) *does* here instead of going
mute — a first-class "we don't know" can still hand the driver something
useful to do; it doesn't have to be a dead end. And they don't contradict
`ARCHITECTURE_VISION.md`'s Scoring Contract: a no-signal fundamental still
shows "— · 0% · no telemetry signal" wherever the **Driver Model** (M6)
presents its score table — that's unchanged. The self-check is what the
**coaching layer** (M7) offers in the slot where a scored fundamental would
offer a drill. M6 never fakes a number; M7 never fakes a confidence; neither
contradicts the other.

## Honesty guardrails (recap, binding)

- Coaching principles are **interpretation**, labeled, versioned — never
  measurement.
- **`signal_status` governs everything.** `measured` → commit. `proxy` →
  labeled and tentative. `no_signal` → self-check, never a score or
  confidence value at any level (see above).
- **No authority-justified advice, no verbatim copyrighted text.** Concepts in
  our own words; justification is always the driver's data.

## Seed coaching-principle set (v1)

Nine principles (was eight — see the fix at #8/#9 below), each tied to
something we **already measure** or explicitly marked for what it isn't. In our
own words; drills/self-checks are process-goal framed. `signal_status` shown
for every entry now, not just the edge case, so the pattern is visible
throughout.

1. **`finish_the_front`** [measured] (Braking / brake release) — trigger: `brake-release-taper` fires. *"Trail the brake in; let the fronts finish slowing before they steer."*
2. **`clean_handoff`** [measured] (Braking / rotation seam) — trigger: `throttle-brake-overlap` beyond the blip. *"One pedal at a time — hand the car cleanly from brake to throttle."*
3. **`one_commitment`** [measured] (Rotation / turn-in) — trigger: `one-steering-input` (corrections > N). *"Settle the entry, then one committed input to the apex."*
4. **`roll_it_on`** [measured] (Corner exit / throttle) — trigger: `throttle-monotonic` (stabs before full throttle). *"Pick up later but build smoothly; if you have to lift, you opened too early."*
5. **`always_working`** [measured] (Rotation / mid) — trigger: `coast-window` beyond threshold. *"Shrink the coast — the car should always be braking, turning, or driving."*
6. **`carry_the_middle`** [measured] (Rotation / minimum speed) — trigger: mid-phase vs-self opportunity high with low apex speed vs baseline. *"Lap time hides in mid-corner speed, not entry bravery."*
7. **`same_lap_twice`** [measured] (Consistency) — trigger: high phase spread across laps. *"Match a lap before you try to beat it — repeatability comes before pace."*
8. **`trust_the_proxy`** [**proxy**] (Commitment) — trigger: entry-speed-retention proxy crosses its floor. Stated tentatively, `confidence_floor` applied: *"This might be about commitment more than outright speed — you're giving up entry speed sooner than the corner needs. Worth testing: hold your entry line half a beat longer and see if the exit actually gets worse."*
9. **`look_further`** [**no_signal**] (Vision / eye-line) — no trigger; always eligible for quiet, self-check-only delivery, never the headline (see the `trigger` field note, above). **Fixes seed-eight defect:** the original `be_patient` conflated a measurable-but-weak fundamental (commitment, → #8, proxy) with a truly unmeasurable one (vision/eye-line, no telemetry channel at all) under one id, and described the latter as "low confidence, labeled" — exactly the pattern the new rule forbids. Split cleanly: `self_check.instruction`: *"Say out loud where you're looking the instant you turn in. If you can't answer before you're already at the apex, you're looking too late."* `self_check.label`: "coaching hypothesis, not a measurement — we can't see your eyes." No score, no confidence, at any level.

Each ships as data (`coaching_principle_id` + fields above), versioned; weights
and thresholds in `ConfigStore`.

## M7 milestone — scope & done-criteria

**Depends on:** M6 for fundamental-level coaching (scores/trends as triggers).
Note: principles 1–5 trigger off M2 detectors / M3 findings that **already
exist**, so a detector-level subset is groundable on today's engine — but M7 is
sequenced **after M6** so the coach speaks in the Driver Model's terms.

**Build:**
- Coaching ontology as versioned data (the seed set), every principle mapping to
  exactly one technique/fundamental, every principle carrying `signal_status`.
- Deterministic **eligibility + ranking + gap-band engine** (pure function of
  Driver Model + findings + `cumulative_loss`; two runs → identical
  eligible/ranked/banded set). Gap-band thresholds versioned in `ConfigStore`.
- Coach/chat payload gains the eligible, ranked, banded principles + evidence
  bindings; `no_signal` principles carry `self_check`, never a confidence field.
- **Grounding validator extended**: coaching statements must cite an eligible
  `coaching_principle_id`; ineligible/unknown/invented → rejected. **A response
  attaching any confidence/percentage language to a `no_signal` principle is
  rejected**, same mechanism, new check.
- Artifact: `driverdna coaching` — per-cohort eligible principles, ranked, with
  triggers and gap bands shown (the inspectable "why this advice, and why this
  loud").

**Done when:** eligibility, ranking, and gap-band assignment are deterministic
and versioned; a mocked-provider coach/chat response that invokes an ineligible
or invented principle is rejected, not shown; a response putting a confidence
value on a `no_signal` principle is rejected, not shown; "nothing clears
`moderate`" yields insufficient-data coaching for the headline slot, not a
manufactured priority; every surfaced piece of advice cites a principle that
cites evidence (or, for `no_signal`, is clearly labeled a self-check); no
`no_signal` principle ever renders with a score or confidence, at any level,
in any test.

## Status of the open questions (updated 2026-07-20)

1. **The grounding model** — **adopted as written**: deterministic eligibility
   + AI phrases within a fixed ontology.
2. **Conviction/silence and self-checks** — **adopted, this edit** (the two
   sections above): loud on measured ground, self-check (never a laundered
   confidence) on no-signal ground.
3. **Gap-band eligibility** — **adopted, formalized this edit, built
   2026-07-20**. During implementation, two sentences in this section read as
   mutually inconsistent ("moderate...never headline" vs. "insufficient data
   if nothing clears moderate") — resolved in favor of the more specific,
   more repeated rule (headline requires notable/major); flag if the intended
   reading was actually the looser one.
4. **The seed set** — nine principles now (the vision/commitment split fixes a
   defect the new rules exist to catch). **Built as specified**, unchanged.
   Still open: does the rest of the set match your read of coaching
   priorities? Anything to cut or add?
5. **The voice** — "calm engineer who watched you for six weekends" stands
   unless corrected. Encoded in the coach/chat system prompts as of the M7
   build; not yet exercised against a live provider (mocked-provider tests
   only, same as M4/M5).
6. **Sequencing** — M7 after M6 stands as written; built after M6 as
   specified.
7. **The library horizon** — starting with this seed set and growing
   organically stands unless corrected.

Items 4–7 default to what's written above per no correction received; flag any
of them and they change in a future revision — the ontology is versioned data
specifically so that's cheap.

## A second grounded-citation surface: incidents (2026-07-21, SPEC.md A20)

Findings aren't the only thing the coach can now cite — a detected incident
(`incidents/detector.py` + `classify.py`, SPEC.md A19) can be too, through the
same trigger-gated discipline this document specifies for findings: the
engine decides eligibility deterministically (a fixed `classification ->
coaching_principle_id` map, `incidents/coaching.py`, reusing this document's
existing seed set — no new principles), the AI only narrates, and the
mechanical validator rejects any deviation exactly as it rejects an unknown
evidence ID or an ineligible `coaching_principle_id`. The one incident-specific
rule beyond what findings already require: the cited principle must match the
engine's verdict *exactly*, not merely be "an eligible principle" — the
mapping is 1:1, so there's nothing for the AI to choose. `unclassified`/
`external` incidents map to no principle and cannot be explained at all,
mirroring a `no_signal` fundamental one level down.

## The strength half of the ontology (2026-08-16, SPEC.md A51)

Everything above describes finding what is *wrong*. That is half a coaching
layer, and it was the half that shipped: all nine seed principles were phrased
as error modes, and nothing in the engine could say a driver was good at
anything. `CoachingPrinciple` now also carries `strength_expression`.

**Where the signal comes from — and the trap.** It is tempting to read the
`negligible` gap band as "does this well". It is not. A `CoachingCandidate`
exists **only where a gate cleared** — the detector triggers above
`min_trigger_rate`, the dispersion sits above its floor. `negligible` therefore means
*the fault pattern is present and costs almost no time*. Reading it as a
strength would praise a driver for the exact thing they are worst at.

The real signal is the strict inverse: corners where there **is** evidence and
the gate stayed shut. That produced no record at all until `eligible_strengths`,
which walks the same tables, with the same thresholds, for the opposite
outcome. Because both passes read one gate, a strength and a fault can never be
claimed for the same (principle, corner) — a test pins exactly that.

Three rules keep a strength as honest as a finding:

- **`no_signal` never becomes a strength.** A self-check exists precisely
  because nothing was measured; there is nothing to be good at. Enforced by the
  same rule that stops a confidence value laundering an unmeasured inference.
- **Thin evidence yields no strength at all** — not a flagged one. A candidate
  merely sets `thin_evidence`, because "this cost you time" survives being
  hedged. "You do this well" is a positive claim about the driver and is
  withheld below `thin_evidence_floor_n` entirely.
- **`FindingGate` reads the ranker's own words.** Its strength signal is the
  suppression reason `"no effect: faster and slower laps do not differ here"` —
  the one gate string that means competence rather than ignorance. Read off the
  string rather than re-deriving the test, the same discipline `census.py`
  follows, so the two can never disagree about what "no effect" means.

`silent_count` is untouched. A51 explains that pile; it does not repurpose it.

## Gap bands live on the normalized scale (2026-08-16, SPEC.md A52)

`same_lap_twice` bands on a **per-unit normalized** pooled dispersion, not a
raw one. That scale has fixed anchors, and every threshold compared against
it must be read in those terms. The history below is A52's; the current
statistic is A58's (see the A58 section at the end of this document):

| value | meaning |
|---|---|
| `0.0` | perfectly repeatable |
| `1.0` | **exactly reference-typical** — dm-v3 scores this component 0.667 |
| `2.0` | `dispersion_band_major` — the coaching tone choice for "major" |

So `1.15` means "15% above typical", and `0.15` means "85% *better* than
typical". A42 changed the quantity from raw to normalized CV, updated these
descriptions, and left the numbers at their raw-CV values — which is how a
driver with exactly average consistency came to be told, at every corner,
that their repeatability was a "major" problem (BUG-029).

**If you touch a dispersion threshold, state which anchor it sits against.**
The `major` band used to be deliberately *equal to*
`consistency_cv_ceiling` so the coaching layer and the Driver Model agreed
on what "as bad as it gets" means; A56 re-based scoring on a 3.0 dispersion
ceiling and A58 moved coaching onto the dispersion scale with its own 2.00
major band, so that equality is gone — 2.00 is a coaching tone choice, not
a cross-layer agreement, and breaking it further is a decision, not a
tuning.

`commitment_dispersion_floor` is **not** on the pooled scale.
`trust_the_proxy` gates on a single metric, so `_corner_candidate` takes
the single-metric path and never pools. Its `1.15` is a normalized scaled-MAD
dispersion — 15% above typical for `brake_point_dist_pct` — and replaces the
old raw-CV `commitment_cv_floor` of 0.15 (A58).

### Any band can headline

`headline_eligible` used to require `magnitude_kind == "seconds_lost"`, which
permanently excluded `same_lap_twice` — so the Driver Model could name
`consistency` the driver's weakest fundamental while coaching could never tell
them to work on it (BUG-030). It now depends on band alone.

Ranking across kinds needs `_severity`: each magnitude as a multiple of the
`major` floor **for its own kind**, which is unit-free and therefore
comparable. Ranking on raw `magnitude` would compare seconds against a
normalized dispersion and always pick the dispersion, purely because
dispersions are bigger numbers. `_severity` is a private sort key and must
stay one — a number with no unit has no business in the payload, where the
grounding validator would let the AI cite it. (This is exactly the distortion
BUG-044's inflated CVs caused before A58: severities up to 8.6× seized every
cohort headline.)

## The entry-phase tranche: metric-statistic gates (2026-10-08, SPEC.md A57)

The fundamentals review (`docs/COACHING-FUNDAMENTALS-REVIEW.md` §3) found
seven measured techniques with no principle — measured, scored, and silent.
Tranche 1 gives three of them a voice, all in the entry phase:
`cp.trail_braking.carry_the_brake`, `cp.brake_application.get_to_peak`, and
`cp.brake_point_selection.same_marker`. `ONTOLOGY_VERSION` is now
`coach-onto-v5`; the nine v4 principles are byte-for-byte untouched, so every
v4 eligibility outcome is reproducible from them alone.

**A new gate type, because none of the four fit.** DetectorGate needs a
detector; none exists for these techniques. FindingGate needs a vs-self
finding; these faults are levels and spreads, not opportunity gaps.
MetricCVGate states a coefficient of variation — the wrong statistic twice
over here: for `brake_point_dist_pct` a CV divides by a mean that can
approach zero (the BUG-042/043/044 pathology), and for overlap/rate the
fault is a *level*, not a variability. So `MetricStatGate` states one
statistic of one metric — **median** or **iqr** — crossing a config floor in
a stated direction, with an optional guard (a second metric's median) that
scopes the corner in or out entirely. The IQR is the dispersion: in the
metric's own units, robust to outliers, and it never divides by anything.
All three principles band on the entry phase's cumulative loss, the
`trust_the_proxy` shape: the statistic is the trigger, the seconds are the
tone. Thresholds live in `config.coaching` with their corpus anchors written
into their descriptions (per-corner percentiles over the owner's 282 laps) —
if you move one, restate its anchor the way the A52 section above demands
for dispersion thresholds.

**Measured-over-proxy precedence.** `same_marker` and `trust_the_proxy`
read the same evidence — `brake_point_dist_pct` at a corner — with different
statistics and different conviction. Where the measured principle has any
verdict at a corner (candidate *or* strength), the proxy is not presented
for that corner, in either presentation path (`select_coaching`, the driver
rollup). One voice per piece of evidence; the measured voice wins; the
proxy remains the fallback exactly where a proxy belongs — corners where
the measured statistic cannot be stated (too few laps for an IQR) or has
not cleared its evidence bar. Eligibility is deliberately *not* where this
rule lives: `eligible_principles` still returns both, and a test pins that.

## The BUG-044 coaching migration: dispersion gates (2026-10-29, SPEC.md A58)

A56 fixed the scoring layer's CV pathology and deliberately deferred the
coaching layer. This migration closes that deferral: `same_lap_twice` and
`trust_the_proxy` move off dm-v2 normalized CVs onto dm-v3's statistic —
per-metric scaled MAD normalized by the A56 reference dispersions, pooled
two levels — and `MetricCVGate` is deleted, replaced by
`MetricDispersionGate`. `ONTOLOGY_VERSION` is now `coach-onto-v6`.

What changes in what the driver sees:

- `same_lap_twice` magnitudes read "× typical" (seconds stay "s"). A value
  of 2.0 means twice reference-typical dispersion across the pooled
  metrics — not a CV, not seconds, and not comparable to either as a raw
  number. The headline ranking already handles that: `_severity` divides
  each magnitude by its own kind's major floor.
- The old CV magnitudes are gone because they were the defect: a
  near-origin brake landmark read ~110×, a wrap-around apex ~95×, and
  those severities seized every cohort headline. On the 851-lap corpus,
  all 20 headlines change; 9 stay `same_lap_twice` (now on dispersions
  1.56–8.66) and 11 go to seconds principles.
- `trust_the_proxy` fires more often (24 → 75 candidates): brake-point
  dispersion genuinely above typical at a large-mean landmark used to read
  as a small raw CV and stay silent. Its bands are unchanged — they ride
  entry seconds, which the migration does not touch.
- Corners can now have *neither* a proxy candidate *nor* a proxy strength:
  where the gate fires but the corner has no entry loss to band on, there
  is nothing to say in either direction. That is the strict complement
  working as designed, not a gap — a strength claims settled brake points,
  and a fired gate forbids that claim.

The A56 anchors are reused, verified on the current corpus (per-metric
medians 0.84×–1.27× the anchors). The full record — statistic, anchors
decision with evidence, thresholds, corpus numbers — is SPEC.md A58; the
defect register entry is `docs/BUG-LOG.md` BUG-044.

## Stage 2: fixed eras and the persisted tendency layer (2026-10-30, SPEC.md A59)

Stage 1 annotated patterns with era states from A36's re-cut buckets and
persisted nothing. Stage 2 fixes the eras and persists the projection.

An era is now a lap block of a per-driver size (default 500 laps, the
owner's size), assigned in date order, set once, never re-cut. When an
era fills it closes with a frozen summary computed from its laps alone;
only the open era is computed live. A closed era's membership and
summary never change — a backdated lap lands in the open era, never in
a frozen one. The projection lives in `driver_tendencies`, which keeps
`first_seen` across upserts: unlike beliefs, tendencies do not upsert
their history away.

What changes in what the driver sees:

- Four new states. `improving` means the band fell a full rank and held
  there for two eras; `regression` is the mirror. `dormant` means quiet
  for one era — not yet a fix. `resolved` means clear for K consecutive
  eras (K = 2), where a clearing era is one where the principle did not
  fire and either showed as a strength or was evaluated below its gate.
  Stage 1's one-era resolved is now dormant; a fix takes two quiet eras
  to claim.
- Strengths get tendency lines too. A strength that cleared before but
  not lately reads `lapsed`; one holding across eras reads `persistent`.
- Persistent patterns carry a second assignment. The first drill says
  what to try; the followup escalates it — a longer, more committed
  version for a habit that has survived era after era.
- The payload gains a `tendencies` section (driver payload and
  per-cohort coaching payloads) with per-era references: which corners
  and cohorts, and how many evidence observations sit behind each era.
  Raw per-observation evidence IDs stay in the database, not the
  payload — on the owner corpus they measured 546KB, over a third of
  the whole payload.

On the owner corpus today, every fault pattern reads persistent across
both fixed eras (era 0 closed at 500 laps, era 1 open at 333) — nothing
has cleared for two eras yet, so no dormant or resolved states appear.
That is the honest reading at two eras, not a gap: the first dormant
states appear when a principle stops firing in an era, and the first
resolved states when an era closes with the absence continued.

The full record — era rules, state partition, K anchoring, payload
measurement, version bumps, and what is left open (raw-lap retention
tier, era-size UI, dormant/resolved report listing) — is SPEC.md A59.

## The steering/throttle tranche: metric-statistic gates, rotation and exit (2026-10-30, SPEC.md A60)

Tranche 1 (A57) gave the three entry-phase braking techniques a voice. This
tranche gives the remaining measured-but-voiceless techniques one:
`cp.steering_smoothness.smooth_hands` (rotation),
`cp.throttle_modulation.one_squeeze` and `cp.exit_acceleration.commit_early`
(corner exit). `ONTOLOGY_VERSION` is now `coach-onto-v8`; the twelve v7
principles are byte-for-byte untouched, so every v7 eligibility outcome is
reproducible from them alone.

**The same gate, no new machinery.** All three are `MetricStatGate` on a
per-corner median, following A57 exactly: steering roughness is median RMS
steering acceleration turn-in to apex at or above 500 deg/s²; throttle
modulation is median stab-and-lift count at or above 1.0; weak exit is
median exit acceleration at or below 1.25 m/s². Thresholds live in
`config.coaching` with their corpus anchors written into their descriptions
(per-corner percentiles over the owner's 851 laps) — if you move one,
restate its anchor the way the A52 section above demands for dispersion
thresholds.

**What was deliberately not built.** `full_throttle_dist_pct` stays out of
the exit gate even though it is the most obvious "earliest full throttle"
number: it reads lap position, not technique — Brands Hatch medians run
10.2 → 93.8 across C01→C09 — so leveling it across corners would fault late
corners for being late. The exit gate reads `exit_accel_ms2` only, and its
words say "get to full throttle earlier" qualitatively. The corner-type
confound in `exit_accel_ms2` itself (fast corners read lower regardless of
driver) is handled by the band: the tone comes from exit cumulative_loss
seconds, so a weak-accel trigger only surfaces where real exit loss exists.

**Measured-over-detector precedence.** `one_squeeze` and `roll_it_on` read
the same evidence — stab-and-lift between pickup and full throttle — with
different statistics: the detector flags any modulated lap at trigger rate
≥ 0.5; the measured principle fires when the median lap modulates. Where
the measured principle has any verdict at a corner (candidate or strength),
the detector is not presented for that corner, in either presentation path
(`select_coaching`, the driver rollup). One voice per piece of evidence; the
measured voice wins; the detector remains the fallback exactly where a
detector belongs — corners where the measured statistic cannot be stated or
has not cleared its evidence bar. Eligibility is deliberately not where this
rule lives: `eligible_principles` still returns both, and a test pins that.
A plain consequence: the detector's strength voice is fully subsumed (a
trigger rate below 0.5 implies a median of 0), while its candidate voice
survives exactly in the thin-evidence zone — on the owner corpus, its rollup
fault instances go 53 → 8 and its strength instances 173 → 0.

The two reinforce pairs needed no rule: `smooth_hands` vs `one_commitment`
measure different things (RMS steering acceleration vs correction count)
with different drills, and `commit_early` vs the throttle pair is outcome vs
input shape — so both voices speak at the same corner.

## Racing-school fundamentals language (2026-12-23, extended 2026-12-24)

Owner supplied paraphrase summaries of a racing-school text (chapters 1-12
on 2026-12-23; chapters 13-16 and a braking/throttle telemetry reference on
2026-12-24) and directed that the learnings be recorded here. Per the prime
coaching rule above, this section records enduring concepts in our own words.
Books lend language, not authority: no advice is justified by a source, only
by this driver's evidence plus vehicle dynamics, and no coaching concept
enters the ontology without a versioned principle and a deterministic trigger.

### Priority and diagnosis order

- Diagnose in this order: line, then corner-exit speed, then corner entry.
  Exit speed carries down the following straight, so check it before chasing
  later braking. Near the pace, minimum corner speed from turn-in to apex is
  the gauge; earlier in learning, exit speed or exit RPM serves.
- Needing more steering after the apex, or being unable to unwind the wheel
  at exit, is an early-apex / line symptom. Check line before treating excess
  steering purely as a pedal or rotation problem. Unused road at exit is the
  opposite symptom: apex too late, entry speed given away.
- Apex placement follows corner shape: constant radius slightly past the
  midpoint, decreasing radius later, increasing radius earlier, tight
  hairpin usually a single late apex. Banking, camber, surface, and
  elevation change grip and therefore the line; compression adds grip,
  crests remove it.

### Corner types, name-free cues (owner preference, 2026-12-23)

The owner does not remember turn names and will never do specific drills; he
just races. Coaching cues therefore describe the type of corner and the
technique, never a named corner, and arrive as one cue per race: one action,
one feel to look for. Explanation belongs after the race. Corner names may
remain in trace analysis for the record. Where an ontology principle carries
a drill field, its driver-facing expression for this owner is an in-race cue,
not an isolated practice routine.

- A corner that leads onto a straight rewards exit speed and a later apex.
- A corner that ends a straight rewards braking deep and arriving at the
  right speed.
- A corner that leads into another corner is the sacrifice in a linked pair:
  give up the less important corner to set up the one that leads onto the
  straight. The longer the gap between them, the less is given up.

Tranche 2 design for turning this language into measured principles
(corner context, apex placement, corner prioritization) is in
docs/LINE-GEOMETRY-DESIGN.md (SPEC A69, issue #100). Nothing there is
activated coaching until its principle and trigger validate.

### Four blocks of corner entry

Entry decomposes into throttle-to-brake transition, straight-line
deceleration, brake-turn (holding or releasing pressure while turning), and
brake-to-throttle transition. Not every corner uses all four. The later the
throttle point, the more brake-turning a corner wants. Slower, tighter
corners want more trail braking to rotate the car; faster, sweeping corners
want less, sometimes maintenance throttle instead. Brake-turn release has two
shapes: a steady bleed-off, and a constant light level held through a long
or decreasing-radius entry.

Brake procedure: find threshold pressure first by pressing harder each lap,
then move the brake point later in small steps, and back up if the line or
throttle point suffers. Arriving at the right speed matters more than
braking hardest. For small speed cuts, lighter braking or a partial lift
beats threshold braking. Earlier throttle bought with a slower entry usually
does not repay the time lost.

### Balance and recovery language

- Understeer is front slip angle exceeding rear; oversteer is the reverse;
  neutral is equal slip angles with yaw still present. Peak grip lives in a
  narrow slip range; more slide is not more speed.
- Snapping off the brake, pausing between brake and throttle, and lifting
  the throttle all tend toward oversteer, in proportion to abruptness.
  Gradual throttle tends toward understeer; abrupt throttle toward
  oversteer. Fix exit understeer with less throttle, not more steering.
- Slide recovery is correction toward where the rear is going, a pause while
  the slide stops, then recovery by unwinding quickly before the car snaps
  back. Match throttle to the cause, small changes only, never snap it shut.
  Once spun, both feet in and stay stopped until rejoining is safe.
- Vision is a no-signal fundamental under the rules above: eyes up, look
  where you want to go, anticipation over reaction. It carries a self-check,
  never a score or confidence value.
- Judgment beats bravery: approach the limit in small steps in entry speed
  and throttle timing. A spin is not required to find the limit.

### Tires, load, and where grip comes from

- Grip does not grow in proportion to load. Doubling the vertical load on a
  tire less than doubles its grip, so load transfer is a net loss at the
  axle: the loaded outside tire gains less than the unloaded inside tire
  gives up. Smooth inputs that limit transfer keep more total grip than
  abrupt inputs that spike it. This is the physics under the balance
  language above.
- Every tire has a slip peak. Lateral grip peaks at a modest slip angle,
  braking and drive grip at a modest percent slip; past the peak, more
  slide produces less grip. The peak's location and the falloff past it
  depend on the tire: slicks peak higher and narrower, street tires lower
  and broader, and some tires drop sharply past the peak while others
  decline gently. Coaching language stays qualitative here: the engine has
  no tire channel, so slip is inferred from behavior, never stated as a
  measured angle.
- Pressure, camber, and temperature each have a grip optimum, and working
  one end of the car harder than the other moves the balance as the tires
  heat. In sim terms this is setup and stint language, not driver scoring:
  it explains why the same inputs produce a different car late in a run.

### Load transfer totals, balance tools, and setup discipline

- Total load transfer is set by physics the driver cannot tune away: mass,
  center-of-gravity height, wheelbase under braking and acceleration, track
  width in cornering, and how hard the car is being accelerated. Springs,
  bars, and dampers do not change that total. They change how the load is
  distributed front to rear, how quickly it arrives, and how the body
  moves while it transfers. Dampers mostly shape transitions; springs and
  bars shape steady-state balance.
- Balance tools, directionally: stiffening one end (spring or bar) moves
  grip balance away from that end, so a stiffer front tends toward
  understeer and a stiffer rear toward oversteer. Wing changes act the
  same way at speed, with downforce and drag both rising steeply as speed
  grows. Brake bias belongs to the same family: set warm, fronts reaching
  their limit just before rears, rechecked while braking and turning.
- Consistency comes before setup changes. A driver whose laps vary by more
  than the change being tested cannot measure the change. Coaching never
  recommends chasing setup to fix driver variance: when the traces show
  input scatter, the cue is about the input, and setup talk waits until
  repeatability makes it readable. Report what the car does and where,
  then check the driving before the car.

### Fundamentals across cars

The technique carries across cars; the demands change. Line, exit speed,
entry order, and balance language stay the same from a momentum car to a
high-downforce car. What changes is timing and magnitude: how much input,
how early, how much rotation the car tolerates, how grip varies with
speed, and which limit arrives first (brakes, rear tires, downforce
falling away under braking). A cue learned in one car is re-timed in the
next, not relearned. When coaching compares across cars, it names the
demand that changed rather than treating the driver as starting over.

### Candidate braking and throttle indicators (proposed, unvalidated)

The telemetry reference proposes ten braking/throttle indicators. They are
recorded here as candidates, not metrics: none is an engine number, none
carries a threshold, and each requires validation against this driver's
own traces, ideally recurring across corners and tracks, before it can
become a metric or principle under the prime rule.

1. Brake onset distance to turn-in, relative to a reference lap.
2. Brake application rise time, from first pressure to near peak.
3. Pressure held during straight braking, as a ratio to peak, excluding
   the initial rise and final release.
4. Brake pressure dip around downshifts.
5. Trail-off shape: steady bleed versus step-down-and-hold, and time from
   turn-in to full release.
6. Brake-to-throttle transition time, including release duration.
7. Pause time with neither pedal meaningfully applied.
8. Over-slowing: minimum-speed deficit and where it occurs.
9. Exit scrub: countersteer amount and duration against speed gained.
10. Upshift time off full throttle.

Reading rules that travel with them:

- Pair brake onset with minimum speed. Early braking alone is not the
  diagnosis; holding hard braking too long and arriving slow is a
  different fault with the same onset.
- A pause is not automatically a fault. It can be deliberate rotation
  control; read the steering before and after it.
- More throttle is not automatically better. A slower car can accept more
  throttle and still lose segment time.
- Exit speed alone is not enough near the pace; minimum speed from
  turn-in to apex separates drivers the exit speed does not.
- Corner type sets expectations: shorter trail braking onto long
  straights, longer at the end of straights and in linked corners.
- Sim pedal data is percentage, not force. Indicators use ratios and
  timing only, never converted book values, and short timings respect the
  sample interval. ABS, sequential gearboxes, and auto-blip change what
  the downshift and upshift indicators mean, so they are tagged by car.
  Steering angle is a proxy for yaw, not yaw itself.

### Racecraft, when the data or the race raises it

The overtaking driver carries primary responsibility. Passing with exit
speed, leaving a gap before the corner to accelerate early, is preferred
where possible. Look past the car ahead for your own references. Grade your
own driving after a race, not only the finishing position. These are
interpretation and race-management language; they never become measured
claims about the driver without evidence.
