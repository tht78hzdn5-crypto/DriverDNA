# DriverDNA — Bug log

The defect register. One row per real bug: what broke, why, what it touched,
and **how it was caught or how it was missed**.

This is deliberately *not* another status doc. `docs/STATUS.md` stays the
single dated snapshot of verified counts (AGENTS.md); `docs/SPEC.md`'s
amendment log stays the record of decisions and their reasoning. This file
answers a different question — *what has actually been wrong with this
instrument, and would we catch it again* — and cross-references the amendment
that carries the full narrative rather than restating it.

## Why this file exists

A measurement instrument's credibility is the sum of its defects found. Most
of the entries below were **not** caught by the test suite: they were caught
by running the thing on real data, by a live API call, or by a human reading
output that looked plausible. Several were missed by tests that existed,
passed honestly, and were pinned one layer above where the bug actually was.
Writing that down is the point.

## Conventions

- **ID**: `BUG-nnn`, assigned in order of *discovery*, never reused. The
  2026-12-23 renumbering of BUG-055/BUG-056 is the recorded exception
  repair: those IDs were assigned a second time in Aug 2026 after
  BUG-037/BUG-038 already belonged to earlier discoveries.
- **Open entries are tracked as GitHub issues**, linked in the entry.
- **Status**: `open` · `fixed` · `mitigated` (real fix deferred, exposure
  reduced) · `wontfix` (with a reason) · `closed-premise-falsified` (the
  filed diagnosis was wrong; BUG-019) · `closed-undiagnosed` (never
  reproduced or explained; BUG-018).
- **Severity**: `silent-wrong` (produced a wrong number or claim without
  saying so — the worst class in this product) · `breaks` (fails loudly) ·
  `security` · `data-loss` · `cosmetic`.
- Every entry names **how it was caught**. If a test caught it, say which. If
  nothing did, say that plainly — that gap is the useful information.
- A bug is not fixed until a test pins it. If no test can, say why.
- Filing one is a data change, like adding a config threshold: cheap, and
  never a judgement on whoever wrote the code.

---

## Index

Open entries first, then fixed and closed, newest first.

| ID | Title | Status | Issue |
|---|---|---|---|
| BUG-062 | Store copy to Postgres generated SQLite scalar MAX(a, b) for composite-PK table | fixed | #99 |
| BUG-061 | Pit-lane laps counted, not dropped; trace path fixed, API boolean open | fixed | #103 |
| BUG-057 | Hockenheim corner map misses Südkurve, admits spurious Parabolika corner | fixed | #95 |
| BUG-032 | Config is instance-wide, and any user can revert another's change | fixed | #99 |
| BUG-013b | Cohorts founded by a reference lap keep stranger-built geometry | fixed | #98 |
| BUG-060 | Google OAuth linked by email with no email_verified check and no google_sub | fixed | #102 |
| BUG-059 | Dependency advisories | fixed | — |
| BUG-058 | Password reset allowed passwords shorter than the register minimum | fixed | — |
| BUG-056 | Driver payload calculation | fixed | — |
| BUG-055 | Garage61 multi-cohort sync exhausts memory on 1GB hosts | fixed | — |
| BUG-054 | Coach prompt lets the model write bare percentages the validator must… | fixed | — |
| BUG-053 | Cohort page crashes when an incident event has a null lap_id | fixed | — |
| BUG-052 | Engine crashes on a legal principle configuration | fixed | — |
| BUG-051 | Gitleaks flags the new exit-acceleration threshold key as a generic API… | fixed | — |
| BUG-050 | Migration 019 breaks the v5-rewind blob tests | fixed | — |
| BUG-049 | Import tab's Garage61 Sync section stayed hidden on a token-only… | fixed | — |
| BUG-048 | Driver home's Sync button was unreachable until a cohort already existed | fixed | — |
| BUG-047 | A cold deployment had no browser-only path to its first account | fixed | — |
| BUG-046 | Vision tier blank and incident speculative attach dead | fixed | — |
| BUG-045 | Auth session-rotation test red in CI | fixed | — |
| BUG-044 | CV is the wrong dispersion statistic for '% lap' position metrics | fixed | — |
| BUG-043 | Trend can read "improving" for a belief saturated at exactly 0.0 | fixed | — |
| BUG-042 | dm-v2 consistency component saturates to exactly 0.0 on a realistic… | fixed | — |
| BUG-041 | Chat grounding rejects finding IDs with parentheses and unclassified… | fixed | — |
| BUG-040 | Driver model phase | fixed | — |
| BUG-039 | Logging out hides third-party login options | fixed | — |
| BUG-038 | Chat sessions were addressable by ID with no ownership check | fixed | — |
| BUG-037 | Google OAuth callback had no CSRF state parameter | fixed | — |
| BUG-036 | The tenancy test gate was specified and never written | fixed | — |
| BUG-035 | All pre-A32 data belongs to an account nobody can log into | fixed | — |
| BUG-034 | Registering with a capital letter locks you out permanently | fixed | — |
| BUG-033 | `/api/sync` falls back to the owner's Garage61 token | fixed | — |
| BUG-031 | `finding_annotations` was never partitioned; annotations cross tenants | fixed | — |
| BUG-030 | The weakest fundamental could never be coached | fixed | — |
| BUG-029 | A42 changed the unit and left every threshold behind | fixed | — |
| BUG-028 | Six methodology texts written, none reachable; the guard only checked… | fixed | — |
| BUG-027 | An expired Garage61 token surfaces as a raw traceback | fixed | — |
| BUG-026 | SSE streams died during the silent phases they were added to survive | fixed | — |
| BUG-025 | Browser tests skipped silently, hiding a broken assertion for two… | fixed | — |
| BUG-024 | `ruff check .` is red on `main` from dead scratch scripts | fixed | — |
| BUG-023 | `main` merged red | fixed | — |
| BUG-022 | A towed lap's trace duration is used as if it were a lap time | fixed | — |
| BUG-021 | The methodology-id guard did not see hook-referenced ids | fixed | — |
| BUG-020 | Committed artifacts could drift from what the code regenerates | fixed | — |
| BUG-019 | Test failures on the Oracle VM | closed-premise-falsified | — |
| BUG-018 | Service unreachable on the Oracle VM | closed-undiagnosed | — |
| BUG-017 | A detector's per-lap rationale was printed as the corner's figure | fixed | — |
| BUG-016 | Postgres blob roots collided on the URL's last path segment | fixed | — |
| BUG-015 | Google sign-in did not invalidate a prior session | fixed | — |
| BUG-014 | `--db ""` silently opened an evaporating temp database | fixed | — |
| BUG-013 | Reference laps defined the driver's own corner geometry | fixed | — |
| BUG-012 | Upload endpoint hardcoded `driver="owner"` regardless of role | fixed | — |
| BUG-011 | Coach token ceiling silently starved the thinking-model provider | fixed | — |
| BUG-010 | Every deployed `/api` route was unauthenticated | fixed | — |
| BUG-009 | A negative capability claim was an inference presented as fact | fixed | — |
| BUG-008 | Cohort labels drift between `sync` and manual import | fixed | — |
| BUG-007 | Re-download suffix assumed a space that was never observed | fixed | — |
| BUG-006 | Two silent-corruption risks in the Postgres move | fixed | — |
| BUG-005 | `rebuild-map` destroyed recoverable phase times | fixed | — |
| BUG-004 | `same_lap_twice` pooled CVs across metric types | fixed | — |
| BUG-003 | `consistency` scoring pooled CVs across metric types | fixed | — |
| BUG-002 | ConfigStore's TOML writer emitted invalid TOML for dict values | fixed | — |
| BUG-001 | One incident lap inflated vs-self opportunity | fixed | — |

---

## Open

### BUG-057 — Hockenheim corner map misses Südkurve, admits spurious Parabolika corner
- **Status**: fixed 2026-12-25 (SPEC A71) · **Severity**: silent-wrong · **Found**: 2026-12-14/15 · **Issue**: #95
- **Root causes** (live map had grown to 25 corners by 205 laps):
  Mobil 1 -> Sachs -> Südkurve merged into one 21-31 s span, so
  Südkurve was only a secondary apex inside Sachs' observation; the
  flat-out Parabolika kink (no brake, ~1 m/s speed range) segmented as
  a corner; alternate segmentations with apex wander beyond the 75 m
  match radius were admitted as duplicate identities with no proximity
  guard. Südkurve had eventually been admitted live (C08, 111 laps),
  buried among duplicates.
- **Fix**: speed-recovery span splitting, brake-or-speed-range corner
  evidence gate, 150 m admission minimum separation — all config
  thresholds (A71). Fresh import of the 10 scratch laps builds a
  stable 8-corner map, Südkurve founded, no Parabolika corner.
- **Recovery**: existing inflated maps keep duplicate identities;
  rebuild-map refreezes geometry but never removes a corner. The
  prune/consolidation path (`driverdna prune-map`, SPEC A72, issue
  #135) is the recovery: dry-run plan, explicit apply, suspect maps
  need `--force-suspect`. Dry-run on a live-DB copy: Hockenheim
  25 -> 10 corners, Mercedes Spa 27 -> 15, Mustang Spa 29 -> 13,
  Road America 32 -> 20; live DB not yet pruned. Pin:
  `tests/test_map_prune.py`.
- **Pin**: `tests/test_hockenheim_corner_map.py` (7 tests), red first,
  red-checked by disabling each guard via config.
- **Symptom**: corner mapping for Mercedes-AMG GT4 @ Hockenheimring
  Baden-Württemberg (Grand Prix) misses a real braking corner and admits a
  spurious one on a flat-out section. Found running 10 self laps plus 2
  reference laps in a scratch DB (live DB untouched); filed as issue #95 on
  2026-12-15.
- **What the map built**: 9 corners after 10 self laps. Südkurve (T16/17, lap
  dist ~0.90) has no corner, although it is a real braking corner: self min
  speed 87 kmh, reference min 104–111 kmh, brake peak ~0.57 in the best self
  lap. Own-trace analysis puts the gap to reference there at +0.75 s in the
  best lap, the second-largest loss on the lap, and DriverDNA cannot see it
  because no corner exists there.
- **Spurious corner**: C09 admitted at lap dist 0.354, class fast, when lap
  960 imported. That is the Parabolika, flat out (speed 228–244 kmh, throttle
  full, brake zero across dist 0.20–0.40), already covered by C03 at 0.334.
- **Instability**: the map grew from 7 to 9 corners during one session, with
  C08 and C09 admitted out of sequence, while Südkurve was never admitted.
  C07 Sachs has only 9 phase samples from 10 laps, below the evidence gate,
  and the Südkurve loss is invisible to the vs-reference gap table.
- **How it was caught**: own-trace lap analysis against reference laps, not
  by a test. No test pins corner admission against a flat-out section.
- **Open question** (from issue #95): whether admission criteria weight
  braking/speed-drop evidence over steering/lateral evidence, since the
  Parabolika has sustained lateral load at full throttle while Südkurve has a
  clear brake event and speed minimum.

### BUG-032 — Config is instance-wide, and any user can revert another's change
- **Status**: fixed 2026-12-24 (part a 2026-08-18; part b A68) · **Issue**: #99 · **Severity**: security · **SPEC**: A53 (found), A68 (part b)
- **Symptom**: (a) any authenticated user posting `POST /api/config/revert/{change_pk}`
  with a small integer could revert *another* user's change and rewrite the
  instance's TOML; and (b) `GET /api/config/history` returned every user's
  rows to every user, exposing keys/values/notes across tenants.
- **Root cause (both halves)**: `config_history` had carried `owner_user_pk`
  since migration 009, so the audit trail *looked* per-user while the read
  paths did not filter on it — worse than plainly global, because it
  contradicted the guarantee the write side spelled out.
  `ConfigStore.revert` (`config.py:855`) selected by `change_pk` alone;
  `/api/config/history` (`ui/api.py:1547`) selected without any owner term
  at all.
- **Blast radius**: every threshold, including measurement thresholds. Zero
  impact on the live instance (one real account); reachable on day one of a
  beta.
- **What's fixed here (part a — the IDOR halves)**: `ConfigStore.revert` now
  filters on `(change_pk, owner_user_pk)` and raises `KeyError` for another
  user's `change_pk` — same shape as an unknown pk, so the endpoint does not
  confirm the change exists (translated to HTTP 404 by the handler).
  `GET /api/config/history` filters on `owner_user_pk`.
- **Part b fixed (A68, 2026-12-24)**: per-user overrides
  (`user_config_overrides`, migration 022) layer over the instance TOML
  defaults; served apply/revert writes only the caller's override row;
  `/api/config` returns the caller's effective config and sits in
  `TENANT_SCOPED_READS`. A53's mandatory mitigation shipped with it:
  `config_fingerprint` beside every stored measurement (observations,
  beliefs, tendencies; pre-A68 rows NULL = unknown), and reference laps
  measure under the canonical instance config. Carve-outs: `auth.*` /
  `api.*` stay instance-operational and reject per-user overrides;
  secret-shaped keys reject, secrets stay env-only.
- **Pinned by**: `test_config_tenancy.py` (revert IDOR, history scope,
  legitimate revert, cross-user read/write isolation, fallback
  identity, secret/instance rejection, fingerprint isolation,
  canonical reference config) and `test_tenancy.py` (`/api/config` in
  `TENANT_SCOPED_READS` against a seeded owner override).

---

## Fixed and closed

Newest first. The amendment named in each entry carries the full narrative.

### BUG-062 — Store copy to Postgres generated SQLite scalar `MAX(a, b)` for a composite-PK table
- **Status**: fixed 2026-12-24 · **Severity**: breaks · **Found**:
  2026-12-24, PR #114 CI Postgres leg (3 tests) · **Issue**: #99
- **Symptom**: `psycopg.errors.UndefinedFunction: function
  max(integer, text) does not exist` in `_resync_sequences`, in SQL
  containing `COALESCE((SELECT MAX(owner_user_pk, key) …`. Every store
  copy to Postgres failed, even with zero override rows, because the
  resync runs unconditionally per listed table.
- **Cause**: A68 added `user_config_overrides` to the copy list and to
  `IDENTITY_COLUMNS` with its composite PK `"owner_user_pk, key"`.
  That dict means "auto-assigned surrogate with a sequence to resync";
  a composite-PK table has no sequence. Interpolating the composite
  into `MAX({pk})` produced SQLite's scalar max(), invalid on
  Postgres. The other composite-PK tables (phase_times, metric_values,
  detector_results, garage61_sync_state) were correctly only in
  `_ORDER`; this one broke the pattern.
- **Fixed in**: PR #114 follow-up commit. Entry removed from
  `IDENTITY_COLUMNS`; table stays in `TABLES` and `_ORDER`, so rows
  still copy in stable order. Whole copy path audited for other
  SQLite-isms with composite keys (ordering, placeholders, column
  list incl. unquoted `key`, checksum): none found.
- **Pinned by**:
  `test_store_copy.py::test_resync_sequences_only_touch_single_surrogate_keys`
  (generated-SQL pin: no resync statement names the composite table,
  every identity column is single; meaningful without local
  Postgres), red first against the unfixed dict. `_populate` now
  seeds an override row so the CI Postgres copy tests carry one.
  CI Postgres leg is the executing receipt.
- **How it was caught**: CI, exactly as designed — local SQLite cannot
  see this class. Missed locally because the SQLite leg passes with
  the composite entry present.

### BUG-013b — Cohorts founded by a reference lap keep stranger-built geometry
- **Status**: fixed 2026-12-24 (A67) · **Issue**: #98 · **Severity**: silent-wrong · **Found**: 2026-08-03 (A34)
- **Symptom**: residue of BUG-013. A34's refusal guards *new* imports; a cohort
  whose map was already founded or shifted by a reference lap keeps that
  geometry.
- **Blast radius**: none in this repo (both fixture manifests hold zero
  reference laps, and 7/7 committed reports were byte-identical after the fix)
  — but unknown in the owner's production store.
- **Mitigation**: `driverdna rebuild-map` is the recovery path, and after A34
  its refreeze queries are self-only.
- **Detection (the open part, closed 2026-12-24)**: provenance was never
  recorded, so detection is a dry-run rebuild. `driverdna rebuild-map
  --dry-run` (omit --car/--track to scan every cohort) recomputes each
  corner's centroid and canonical windows from self observations only —
  the exact inputs a real rebuild uses — and diffs them against the frozen
  map. Verdicts per corner and cohort: `ok`, `suspect` (centroid or window
  beyond the `identity.map_check_*` tolerances, or reference observations
  with no self observation), `insufficient` (too few self observations to
  judge). Read-only, owner-scoped, exits 1 on any suspect cohort. A suspect
  verdict means self laps cannot reproduce the frozen geometry — reference
  founding is the known cause, an unrepresentative founding self lap reads
  the same, and `rebuild-map` is the recovery either way.
- **Pinned by**: `tests/test_map_check.py` (reference-founded cohort
  flagged, self-founded passes, too-few-self-laps insufficient,
  reference-only corner suspect, check writes nothing, CLI dry-run exit
  codes), red-checked by disabling the tolerance comparisons.

### BUG-061 — Pit-lane laps counted, not dropped; trace path fixed, API boolean open
- **Status**: fixed for the trace path 2026-12-24 (A66); API-boolean
  boundary remains, tracked in issue #111 · **Severity**:
  silent-wrong · **Found**: 2026-08-11 (A49), filed as issue #103 in
  the 2026-12-23 cleanup · **Issue**: #103
- **Symptom**: pit-involved laps entered cohorts, corner maps, and
  tendencies. The API boolean `pitlane` is defined nowhere (spec names
  `pitlane`/`pitIn`/`pitOut`, defines none; public docs checked
  2026-12-24 do not either), so `skip_pitlane_laps` shipped off rather
  than guess between opposite readings.
- **Evidence**: owner-supplied Okayama GT4 exports 2026-12-24. In-lap
  with stop: PositionType 1 from LapDistPct 0.881 (1616 samples), 2 from
  0.977 (17061), 0 stationary in the box (5791). Out-lap: type 1 from
  0.00003 to 0.0515 (410). Trace semantics settled; location
  distinguishes in-lap from out-lap.
- **Fixed in**: A66. Parser flag extended to stationary type 0 (moving
  type 0 excluded: malformed channels parse to 0). New
  `sync.exclude_pitlane_trace_laps` defaults on: flagged laps are stored
  and countable (`lap_pitlane`/`n_pitlane_laps`, sync
  `laps_pitlane_excluded`, payload v15) but never segmented/measured.
  `skip_pitlane_laps` stays off: the API boolean is still undefined.
  Laps measured before A66 keep their observations; no reprocess/purge
  path exists yet.
- **Pinned by**: `tests/test_pitlane_exclusion.py` (10 tests: in/out/stop/
  stationary/moving-type-0/clean/config-off/payload counts), red-checked
  by disabling the exclusion default; earlier flag pins in
  `test_parser.py` and `test_garage61_sync.py` stand.

### BUG-060 — Google OAuth linked accounts by email with no `email_verified` check and no `google_sub`
- **Status**: fixed 2026-12-24 · **Severity**: security · **Found**:
  2026-08-18 (SPEC A53 audit; filed as issue #102 in the 2026-12-23
  bug-log verification, which confirmed neither check existed in `src/`)
- **Symptom**: the Google callback resolved accounts by the token's email
  alone. An unverified Google email matching an existing account would
  log straight into it, and an email change at Google would mint a second
  account instead of resolving the first.
- **Fixed in**: migration 021 (`users.google_sub`, nullable, partial
  unique index) plus callback checks per SPEC A65: unverified email or
  missing `sub` rejected before lookup; identity resolves by `google_sub`
  first; first verified login backfills the sub on a pre-existing account;
  email linked to a different sub is rejected.
- **Pinned by**: six tests in `tests/test_auth_api.py`
  (`test_google_unverified_email_creates_no_account`,
  `test_google_unverified_email_does_not_link_existing_account`,
  `test_google_verified_email_creates_account_with_sub`,
  `test_google_first_login_backfills_sub_on_existing_account`,
  `test_google_sub_mismatch_on_linked_account_is_rejected`,
  `test_google_email_change_same_sub_resolves_same_account`), written red
  first against the unfixed callback.
- **How it was caught**: the A53 audit read the code against
  ACCOUNTS-SPEC, which had specified `google_sub` from the start; the
  2026-12-23 verification confirmed it was still unbuilt and filed #102.

### BUG-059 — Dependency advisories: critical vite/cross-spawn in the UI toolchain, opentelemetry-api in the Python lockfile
- **Status**: fixed 2026-12-23 · **Severity**: security · **Found**: 2026-12-23
  (backfilled 2026-12-23 during bug-log consolidation)
- **Symptom**: the advisory CI audit job reported 6 npm vulnerabilities
  (2 critical: `vite` 8.3.5 and `cross-spawn` 7.0.6, plus moderate
  `minimatch`/`semver` and dependents) from advisories published after the
  2026-11-06 main head, and pip-audit flagged `opentelemetry-api` 1.45.1
  (CVE-2026-126360).
- **Blast radius**: dev/build toolchain and a transitive Python dependency;
  no engine number was affected. The exposure was shipping a build produced
  by a critically-flagged toolchain while the audit job sat red.
- **Fixed in**: PR #97, merged 2026-12-23 as `8a47f75` — lockfile-only
  updates within existing ranges (vite 8.4.5, cross-spawn 7.1.2, minimatch
  11.0.22, semver 6.3.2, eslint 10.17.0; `uv.lock` opentelemetry-api
  1.46.2), SPA bundle rebuilt. An earlier round of the same class was cleared
  by PR #68 (vite 5 → 8, vitest 2 → 4) under a merge hold until the audit job
  went green.
- **Pinned by**: the CI `audit` job (pip-audit on the locked set,
  `npm audit --audit-level=high`). No unit test can pin an advisory feed;
  the audit job is the pin, and it is advisory, so a red audit does not block
  a merge by itself — the merge hold is a human rule, recorded here.
- **How it was caught**: the audit job failing on PR #96, whose branch
  predated the advisories; the failure was in main's lockfiles, not the PR.

### BUG-058 — Password reset allowed passwords shorter than the register minimum
- **Status**: fixed 2026-10-26 · **Severity**: security · **Found**: 2026-10-26
  (backfilled 2026-12-23 during bug-log consolidation; the fix merged without
  an entry)
- **Symptom**: register enforced an 8-character minimum password; the reset
  path did not, so a password reset could set a password shorter than 8
  characters.
- **Fixed in**: `f82dc8d` (PR #61) — the reset handler mirrors the register
  check and message, rejecting under 8 characters with HTTP 400.
- **Pinned by**: `tests/test_password_reset.py::test_reset_password_changes_password_and_clears_token`
  (asserts a too-short reset password is rejected with the 8-character
  message).
- **How it was caught**: salvage review of the unmerged
  driverdna-beta-readiness branch, not by a test — the pin was written with
  the fix.

### BUG-056 — Driver payload calculation (census) triggers N² query explosion
- **Status**: fixed 2026-08-20 · **Severity**: breaks · **Found**: 2026-08-20, live report
- **Renumbered** 2026-12-23; filed as BUG-038 in Aug 2026 after that ID was already assigned.
- **Symptom**: On accounts with many cohorts, the Driver page progress bar stalls at "27 of 27 — computing driver model" and eventually shows "load failed". Navigating to the Model tab restarts the stall.
- **Root cause**: `build_census`'s `_suppression_section` iteratively called `build_cohort_payload` for all cohorts without `_skip_driver_model=True`, redundantly executing `compute_all_beliefs` (~17,000 queries) per cohort just to check if findings were suppressed. It also triggered a recursive `build_driver_payload` to retrieve cross-track rollups. Compounding this, the frontend aborted no orphaned requests on tab switches and failed to cache the payload module-wide, spawning stacked backend threads. Total N² explosion: ~500,000+ queries per page load.
- **Blast radius**: `/api/driver` endpoint. Complete denial of service for multi-cohort accounts on the micro VM.
- **Fix**:
  1. (Backend) Passed `_skip_driver_model=True` to cohort payloads during suppression check.
  2. (Backend) Threaded pre-computed `cross_track_rollups` through to avoid recursion.
  3. (Backend) Cached the `_CohortCache` across the date-bucketed `_trend` calls in `compute_all_beliefs`.
  4. (Frontend) Implemented a module-level `useDriverPayload` hook with ref-counting, `AbortController`, and invalidation.
  5. (Frontend) Fixed `readSSE` to drain the buffer and throw if the stream ends without `"complete"`.
- **Pinned by**: `tests/test_census.py::test_suppression_uses_precomputed_rollups`
  (every cohort payload built with `_skip_driver_model=True`, exactly one
  `compute_all_beliefs` per census, zero `build_driver_payload` calls when
  rollups are handed in precomputed) and
  `tests/test_scoring.py::test_trend_uses_prebuilt_caches` (exactly three
  `_CohortCache` builds — full history plus earlier/recent trend buckets —
  with per-cohort detector/metric tables fetched once per cache, not once
  per fundamental). History kept honest: these tests were named in the
  original entry but never written; the Dec 23, 2026 verification found
  them missing and filed issue #104, and the tests were added Dec 24, 2026
  under those names, each red-checked by temporarily bypassing its half of
  the fix.
- **How it was caught**: Live user report of UI hanging after syncing 27 cohorts.
- **How it was missed**: Local test accounts had 1-3 cohorts where the query explosion completed fast enough to mask the exponential scaling.

### BUG-055 — Garage61 multi-cohort sync exhausts memory on 1GB hosts (Cloudflare 1033)
- **Status**: fixed 2026-08-20 · **Severity**: breaks · **Found**: 2026-08-20, live outage during initial sync
- **Renumbered** 2026-12-23; filed as BUG-037 in Aug 2026 after that ID was already assigned.
- **Symptom**: Triggering a Garage61 sync on a newly registered account locks up the host VM and causes Cloudflare to return Error 1033 (service unreachable).
- **Root cause**: `sync_driver` sequentially processed up to 40 cohorts (default raised in A53) and all associated laps. For each lap, raw multi-megabyte CSV bytes, decoded strings, parsed `TelemetryLap` objects, and intermediate trace segmentation/detection structures were allocated in Python memory without being unreferenced or collected between laps/cohorts. On memory-constrained hosts (the E2.1.Micro Oracle VM with ~960MB RAM and 0 swap), the rapid heap accumulation triggered unrecoverable Linux kernel OOM thrashing, freezing all host processes (including `cloudflared` and `sshd`).
- **Blast radius**: `/api/sync` and `driverdna sync` on memory-constrained single-worker hosts running large initial syncs.
- **Fix**:
  1. Configured and persisted a 2GB swapfile (`/swapfile` in `/etc/fstab`) on the deployment VM to provide memory cushion against spikes.
  2. In `src/driverdna/garage61/sync.py`: explicitly deleted raw `csv_bytes` and `lap` references immediately after use and invoked `gc.collect()` at the end of every cohort iteration.
  3. In `src/driverdna/ui/api.py`: invoked `gc.collect()` after retention enforcement in `/api/sync`.
- **Pinned by**: `tests/test_garage61_sync.py::test_sync_driver_cleans_up_memory_between_cohorts` (verifies GC collection runs per cohort during multi-cohort sync).
- **How it was caught**: live user report after creating a new account and triggering sync.
- **How it was missed**: local development machines and CI runners have 8GB+ RAM and swap, masking memory buildup across 40 cohorts.

### BUG-054 — Coach prompt lets the model write bare percentages the validator must reject
- **Status**: fixed (2026-11-06) · **Severity**: breaks · **Found**: 2026-11-06,
  on the first live coach-v6 run for Navarra (gemini-3.6-flash, DB copy):
  the mechanical grounding validator rejected the output, twice, on the
  same tripwire.
- **Symptom**: the model wrote "a single, uninterrupted squeeze to 100%"
  for full throttle. "100%" is ordinary coaching language, not a
  measurement — but the validator treats any number+unit as a measurement
  claim (`coach/grounding.py`: the claim regex catches "100 %", and
  `number_pool` is every numeric value in the payload), and 100.0 is not
  in the Navarra payload's number pool, so the whole plan is rejected and
  `driverdna coach` exits 1 with nothing stored. No coach output was
  producible for any cohort until the prompt changed. The first attempt
  also invented "27.26% of braking time", a number not in the data at
  all — a genuine catch by the same rule.
- **Root cause**: the v6 prompt's grounding rule ("every number with a
  unit must appear in the payload") never said what to do with pedal
  positions, so the model reached for the natural "100%" phrasing. The
  validator was right both times; the prompt was under-specified.
- **Blast radius**: every coach run whose output contains a bare
  percentage for a pedal position — the most natural way to write one.
  Chat replies shared the defect (its `_validate` applies the same
  `unsupported_claims` check to free text). No number was wrong: no
  coach output was ever stored from these runs, and the validator
  rejected before anything persisted.
- **How it was caught**: a live Gemini run on real data, not by a test.
  Mocked-provider tests cannot produce the phrasing, and the synthetic
  payload's driver-model beliefs score exactly 100.0, so "100%" passes
  validation against it — the test suite was blind to this tripwire on
  both counts.
- **Fix**: prompt-side only (SPEC.md A64). Both prompts gain the rule
  "Pedal positions are words, never numbers: write 'full throttle',
  never '100%'... and 'full brake', never '100% brake'. A percentage is
  a number with a unit: never write one unless that number appears in
  the payload" (chat: bundle/tool results). Coach prompt v6 → v7, chat
  v5 → v6. The validator is untouched.
- **How it was pinned**: `tests/test_coaching_coachv7.py` — the rule's
  wording appears once in each prompt; a plan action saying "squeeze to
  full throttle" validates; the exact live "squeeze to 100%" phrasing is
  still rejected against the fixture cohort (GR86/Spa), whose number
  pool holds no 100.0; the invented "27.26%" is rejected too.

### BUG-053 — Cohort page crashes when an incident event has a null lap_id
- **Status**: fixed (2026-11-06) · **Severity**: breaks · **Found**: 2026-11-04,
  in the parent audit of PR #80 (tranche 4): the live SPA click verification
  for the new `gate_statistic` magnitude branch could not run on the
  Charlotte Mustang cohort — the page blanked instead of rendering.
- **Symptom**: `IncidentCard` (`ui/src/views/shared.jsx`) rendered
  `{event.lap_id.slice(0, 6)}` with no null guard. Any incident event whose
  `lap_id` is null throws `TypeError: Cannot read properties of null
  (reading 'slice')` at render time, and React unmounts the whole cohort
  page (blank page, zero incident cards). The Charlotte Mustang GT4 cohort
  payload carries 7 such events; Spa Mustang carries 0, so Spa rendered
  and the bug stayed invisible there.
- **Root cause**: two layers, one crash. The payload's `lap_id` comes from
  `incidents_for_cohort`'s join onto `laps.lap_id`, and 44 laps on the
  owner corpus have `laps.lap_id` NULL (38 self, 6 reference) — their
  lap_id was never stored at import. The sampled self rows are
  browser-download CSVs whose filenames do carry a trailing ULID (e.g.
  lap_pk 297, `..._-_01M5WSW28FPD7NFY2FAYECHBXV.csv`) that the importer
  did not store as `lap_id`. Nothing in the engine promises `lap_id` is
  non-null, and nothing in the SPA defended against it. The upstream
  import gap is left open here: fixing it would rewrite stored lap
  identity, which is out of scope for a render guard.
- **Blast radius**: any cohort whose incidents touch a null-`lap_id` lap
  is unviewable in the SPA — the whole page, not just the incident
  section. On the owner corpus that is Charlotte Mustang (7 events),
  Navarra Mustang (2), and Okayama MX-5 (14 null-lap_id incidents out of
  32 events). No number is wrong: the payload itself is correct, only its
  rendering crashed. No engine, scoring, or threshold change.
- **How it was caught**: a live browser check on real corpus data, not by
  a test. The vitest suite pins `magnitudeText` (a pure function) and no
  test had ever rendered `IncidentCard` with a real payload event; the
  fixture import produces incidents with real lap_ids only, so the null
  shape never occurred in the suite.
- **Fix**: `lapIdShort(lap_id, lap_pk)` in `ui/src/views/shared.jsx`
  (exported, vitest-pinned): a present lap_id renders its first six
  characters as before; a null lap_id falls back to `#<lap_pk>`, which the
  payload always carries — the same fallback the engine's own incidents
  report uses (`lap_id or lap_pk`) and `laps.jsx` renders as `#${lap_pk}`.
  Only a missing lap_pk as well reads as "—". The committed SPA bundle
  was rebuilt. No SPEC amendment: this changes no engine number, no
  threshold, no ontology, and no payload shape.
- **How it was pinned**: `tests/test_incident_null_lap_id_ui.py` (browser)
  imports the fixtures, nulls one incident lap's `lap_id` in the test-only
  DB, and asserts the cohort page loads with no page error, renders one
  card per incident event, and shows the `#<lap_pk>` fallback; plus
  vitest cases for `lapIdShort` in `ui/src/views/shared.test.js`.
- **Other sites checked, not changed**: `api.js`/`app.jsx`/`config.jsx`
  `.slice` calls operate on strings/arrays by construction; `shared.jsx:445`
  slices a Map-derived array guarded by a length check; `cohort.jsx:352–353`
  only compares `lap_id` for equality (a null there under-reports the
  incident chip, it cannot crash); `driver.jsx:144` renders a possibly-null
  `lap_id` as text, which React renders as empty; `laps.jsx:25` already
  falls back to `#${lap_pk}`. `references.contributors` never renders
  `lap_id` at all.

### BUG-052 — Engine crashes on a legal principle configuration: stat gate with band_phase None reads an unbound dispersion
- **Status**: fixed (2026-10-30) · **Severity**: breaks · **Found**: 2026-10-30,
  in the tranche 4 build's test run: the invariant test
  `test_band_phase_is_a_real_fundamental_phase_or_none` failed for the
  new ABS principle, and tracing the failure showed the None path
  itself was broken for stat gates.
- **Symptom**: `_corner_candidate` (`src/driverdna/coaching/engine.py`)
  bands a `band_phase=None` principle in an else branch that reads
  `dispersion`, a variable assigned only in the `MetricDispersionGate`
  branch. For a `MetricStatGate` principle with `band_phase=None` the
  name is unbound: the engine raises `UnboundLocalError` at report
  time. The field comment already promised the missing meaning
  ("None = band by CV", stale since A58 replaced CV with dispersion):
  None was always meant to mean "band by the gate's own statistic",
  but only the dispersion case implemented it.
- **Root cause**: the banding block dispatched on `band_phase` alone
  (set vs None) instead of on (band_phase, gate type). Every shipped
  principle happened to fit the two implemented shapes — set phase
  with any gate, or None with a dispersion gate — so the hole was
  latent until the first measured principle on a phaseless
  fundamental (`vehicle_management` has no phases) needed None with
  a stat gate.
- **Blast radius**: none in production — no shipped principle occupied
  the crashing state (the only None-banded shipped principle is
  `same_lap_twice`, a dispersion gate; no_signal principles never
  reach the candidate loop). The crash would have fired only for the
  unmerged tranche 4 WIP had it shipped with `band_phase=None` and no
  dispatch. The WIP as found shipped with `band_phase="entry"` and
  failed the invariant test instead — the visible symptom that led
  here.
- **Fix**: SPEC.md A62 replaces the else branch with a dispatch on
  gate type when `band_phase is None`: dispersion gate keeps
  dispersion banding, stat gate gets new stat banding (magnitude is
  the gate's own statistic, `magnitude_kind="gate_statistic"`, band
  from multiples of its floor), and any other gate with None raises
  a loud `ValueError` naming the principle instead of the latent
  crash.
- **How it was caught**: the suite, not a user report — the invariant
  test failed on the WIP, and code reading (not a failing run) found
  the unbound name. Pinned by `tests/test_coaching_stat_banding.py`:
  the dispatch ValueError test, the stat band scale tests, and the
  invariant test passing unchanged with the ABS principle at None.

### BUG-051 — Gitleaks flags the new exit-acceleration threshold key as a generic API key, reddening the required secrets check
- **Status**: fixed (2026-10-30) · **Severity**: breaks · **Found**: 2026-10-30,
  in CI on PR #78 (tranche 3, SPEC.md A60): the `secrets` job failed on
  both runs with "leaks found: 1".
- **Symptom**: gitleaks 8.30.1 (pinned, checksummed) reports one
  `generic-api-key` finding at `src/driverdna/coaching/ontology.py:841`,
  in commit bc8f62e: `floor_key="exit_accel_floor_ms2"`.
- **Root cause**: a false positive, not a leak. The value is a
  `CoachingConfig` field name naming the exit-acceleration floor — the
  same `floor_key="..."` shape every other gate in the file already uses
  (brake, steering, throttle keys all pass) — but this one's entropy
  crosses the generic rule's threshold while the others do not. Nothing
  secret is present: no credential, token, or key material exists in the
  file, and the redacted CI log shows only the assignment shape.
- **Blast radius**: CI only. The `secrets` check is required by the main
  protection ruleset, so PR #78 could not merge while it was red. No
  engine number, test, or artifact is affected.
- **Fix**: a narrow allowlist regex in `.gitleaks.toml` naming the exact
  flagged value `exit_accel_floor_ms2` (allowlist regexes match the secret
  value, so the first attempt — matching the whole `floor_key="..."`
  assignment — did not exempt it and was corrected before pushing).
  It exempts this config-key name wherever it appears as a finding, and
  nothing else. Renaming the config
  field was rejected: it would ripple through config, tests, and SPEC
  for a scanner's entropy heuristic, and any replacement name could trip
  the same rule. Allowlisting the whole file was rejected: it is source
  the scan is meant to cover.
- **How it was caught**: CI, not the suite — no test can pin a scanner
  allowlist entry, so the pin is the `secrets` job itself going green on
  the fix commit (verified locally first with the same pinned gitleaks
  binary: 0 leaks over the full 272-commit history). The gap this
  exposes: a new config-key name can redden CI with no local signal, so
  any future `floor_key` value should be checked against gitleaks before
  pushing.

### BUG-050 — Migration 019 breaks the v5-rewind blob tests: the rewind fixture's table drop list did not include the new tendency tables
- **Status**: fixed (2026-10-30) · **Severity**: breaks · **Found**: 2026-10-30,
  in the affected-files suite run for Stage 2 (SPEC.md A59).
- **Symptom**: `test_old_database_still_reads_its_blobs_before_draining` and
  `test_draining_is_lossless_and_idempotent` failed on reopen with
  `sqlite3.OperationalError: table driver_tendency_settings already exists`.
- **Root cause**: the v5-rewind fixture (`tests/test_blobs.py`) simulates a
  pre-006 database by deleting `schema_version` rows >= 6 and dropping
  tables created by later migrations. Its drop list was last extended for
  018's `driver_payload_cache` and did not include 019's four tables, so
  the rewound file carried version 5 alongside existing tendency tables
  and `_migrate` re-applied 019 onto them.
- **Blast radius**: test-only. No production database is affected: no
  shipped database contains 019 tables with a version below 19, and real
  018 → 019 migration is pinned by the Stage 2 migration-path test.
- **Fix**: the fixture drops `driver_tendency_settings`, `tendency_eras`,
  `tendency_era_laps`, and `driver_tendencies`, restoring the rewind
  shape; the two existing tests pin it.
- **How it was caught**: the suite — but note the gap it exposes: nothing
  enforces that the fixture's drop list tracks `MIGRATIONS`. Every future
  migration that adds a table must extend that list, as 018 did and 019
  initially did not.

### BUG-049 — Import tab's Garage61 Sync section stayed hidden on a token-only deployment
- **Status**: fixed (2026-10-26) · **Severity**: breaks · **Found**: 2026-08-16,
  during a manual E2E walkthrough (signup → import → Garage61 sync → Driver
  Model → cohort/corner drill) run against a real Garage61 account.
- **Symptom**: on a deployment configured with a bare `GARAGE61_TOKEN` (no
  `GARAGE61_CLIENT_ID`/`GARAGE61_CLIENT_SECRET` OAuth app registered — the
  shape `docs/garage61-api.md`'s `sync` documentation describes), the Import
  tab's entire "Garage61 Sync" panel never rendered, and driver home's `Sync`
  button was separately unreachable (BUG-048). Combined, a fresh user had **no
  UI path to their first sync at all** on this deployment shape — only manual
  CSV upload.
- **Root cause**: `ui/src/views/upload.jsx` gated the whole Garage61 Sync
  section on `garage61Enabled` (`/api/auth/status`'s `garage61_enabled`,
  `garage61_client_id is not None`) — a flag about whether the *OAuth login
  button* has anything to call. But `runSync()` posts to `/api/sync`, which
  works off a bare env token with no OAuth app involved
  (`Garage61Client(token=stored_token) if stored_token else Garage61Client()`,
  the latter reading `GARAGE61_TOKEN` from the environment). `garage61_linked`
  (the other flag passed in) also only checked the per-user
  `garage61_tokens` OAuth table, never the env fallback — so it couldn't
  compensate.
- **Fix**: `/api/auth/status`'s `garage61_linked` now also reports `true` when
  `GARAGE61_TOKEN` is set and no per-user OAuth token is stored — the same
  fallback `/api/garage61/status` already implemented independently.
  `upload.jsx`'s gate changed from `garage61Enabled` to
  `(garage61Enabled || garage61Linked)`, so the section shows whenever sync is
  actually usable, offering "Sync from Garage61" directly when there's no
  OAuth app to link. Pinned by
  `test_garage61_linked_reflects_the_env_token_fallback`
  (`tests/test_register_cold_start.py`), and confirmed live: `Sync from
  Garage61` renders on a clean instance with `GARAGE61_TOKEN` set and no
  OAuth client configured.
- **How it was caught**: not by a test — nothing exercised this endpoint
  combination. Caught by actually registering a fresh account and walking the
  browser flow end to end against a real Garage61 token, the same discipline
  `docs/LAP-ANALYSIS-PROTOCOL.md` and the Spa blind acceptance test (BUG-001)
  already established for this repo: run it for real before trusting it.
- **Salvage note**: originally filed as BUG-030 in closed PR #29 (2026-08-16); renumbered because BUG-030 is taken on main by another bug. Re-applied 2026-10-26.

### BUG-048 — Driver home's Sync button was unreachable until a cohort already existed
- **Status**: fixed (2026-10-26) · **Severity**: breaks · **Found**: 2026-08-16,
  same E2E walkthrough as BUG-049.
- **Symptom**: a signed-in driver with zero laps sees only an "Import laps"
  link on driver home — no way to trigger a Garage61 sync. The button exists
  (`SyncPanel` in `ui/src/views/driver.jsx`) but was never reached: the
  zero-cohort empty state returned early, before `<SyncPanel>` in the render
  tree.
- **Root cause**: `driver.jsx`'s `if (coldStart || (cohorts.data &&
  cohorts.data.length === 0)) { return <empty panel>; }` covered two different
  situations with one early return — an unreachable store (`coldStart`, where
  a sync attempt really would 404) and a reachable, merely-empty store (where
  it would work fine) — and neither branch rendered `SyncPanel`.
- **Fix**: split the two cases. `coldStart` keeps the plain "Import laps"
  panel (a sync attempt against a store that doesn't exist would just surface
  a confusing 404). A reachable store with zero cohorts now also renders
  `<SyncPanel>`, so a first-time driver can sync before importing anything
  manually. Confirmed live end-to-end: registered a fresh account on a truly
  cold DB (via BUG-047's register fix), synced 24 real laps from a real
  Garage61 account via this exact button on the first visit to driver home.
- **How it was caught**: same as BUG-047/BUG-049 — a real, browser-driven
  signup → import → sync walkthrough, not a unit test. No test previously
  asserted what driver home renders at zero cohorts.
- **Salvage note**: originally filed as BUG-029 in closed PR #29 (2026-08-16); renumbered because BUG-029 is taken on main by another bug. Re-applied 2026-10-26.

### BUG-047 — A cold deployment had no browser-only path to its first account
- **Status**: fixed (2026-10-26) · **Severity**: breaks · **Found**: 2026-08-16,
  during a manual E2E walkthrough of "new user signs up, imports via Garage61,
  views their Driver Model" against a fresh local instance (no pre-existing
  SQLite file).
- **Symptom**: `POST /api/auth/register` — listed in `PUBLIC_API_PATHS`, so
  reachable without a session — 404'd with `no DB at <path> — run
  \`driverdna import\` first` on a deployment where the SQLite file had never
  been created. Reproduced by pointing `driverdna ui --db <path>` at a path
  that had never existed and registering through the browser: 404, no
  account, no way forward from the UI. Login has the same shape but isn't a
  real gap by itself — an account can only exist once the DB does, so a
  successful login already implies the DB exists.
- **Root cause**: `register`'s handler called the shared `open_db(request)`
  helper, which 404s via `missing_reason(db_path)` whenever the SQLite file
  is absent — correct for every *read* endpoint, wrong for the one endpoint
  meant to be reachable before anything exists. `/api/laps/upload` is the
  only other endpoint that creates the store fresh (`Database.open` creates
  + migrates on connect), and it requires an authenticated session — which a
  brand-new driver, on a brand-new deployment, cannot yet have. Register
  needed the DB; only login-gated upload could create it; nothing could log
  in without an account. A closed loop with no browser-only entry point.
- **Blast radius**: only a genuinely cold deployment (no DB file yet) — the
  owner's own instance already has one, so this never fired there. But it is
  exactly the failure mode a new-user-signup review would hit first, and the
  one this repo's multi-user auth code (`ui/src/views/login.jsx`,
  `src/driverdna/ui/auth.py`) exists to serve.
- **Fix**: `open_db()` gained a `create_if_missing` flag that skips the
  `missing_reason` check (Postgres was already unaffected — `missing_reason`
  returns `None` for a `postgresql://` URL unconditionally, since a hosted
  store creates its schema on connect); `register` passes it, mirroring how
  `/api/laps/upload` already bypasses the check by calling `Database.open`
  directly. Pinned by three tests in the new
  `tests/test_register_cold_start.py`
  (`test_register_creates_the_db_when_it_does_not_exist_yet`,
  `test_registered_user_can_then_log_in`,
  `test_duplicate_registration_is_still_refused_on_a_cold_db` — the last one
  guards against the fix accidentally weakening the existing duplicate-email
  check). All three fail against the pre-fix code (confirmed by reverting the
  fix and re-running) and pass with it. Confirmed live: registering against a
  path that had never held a file returned 200 and created the file.
- **How it was caught**: not by a test — `/api/auth/register` had zero prior
  test coverage of any kind, cold-start or otherwise. Caught by actually
  running the signup flow against a genuinely fresh deployment instead of the
  suite's pre-populated fixture DBs, the same discipline BUG-001 and
  BUG-025 already established for this repo: a mocked or pre-seeded path
  proves the code runs, not that a real first-time user can get through it.
- **Salvage note**: originally filed as BUG-028 in closed PR #29 (2026-08-16); renumbered because BUG-028 is taken on main by another bug. Re-applied 2026-10-26.

### BUG-046 — Vision tier blank and incident speculative attach dead: payload read output_json off coach_history, which never returns it
- **Status**: fixed · **Severity**: breaks (missing UI content; no wrong numbers) · **Found**: 2026-10-24
- **Symptom**: The Driver Model view's Vision tier showed only the honest `insufficient_reason` and never the A54 red-flagged speculative guess the UI already renders (`ui/src/views/model.jsx`), because the payload never supplied `beliefs.vision.speculative_guess`. The same defect silently disabled the incident path: `incidents_section` read `latest["output_json"]` off `db.coach_history`, which returns only output_pk/provider/plan_titles, so the read raised KeyError into a bare `except: pass` and every incident's guess stayed None.
- **Root cause**: Retrieval/assembly mismatch, not a missing feature. The UI and the A54 decision existed; the payload assembly read from a history accessor that never carried the stored AI output.
- **Blast radius**: Display only. No engine number was wrong or moved; no score or confidence for vision ever existed. Any stored coach run's incident explanations were silently dropped from payloads.
- **How it was caught**: Code inspection during the A54 vision work, not by a test — no test covered either attach path.
- **How it was fixed**:
  1. New `Database.latest_coach_output` retrieval (latest run by output_pk, optionally cohort-scoped, corrupt JSON yields None) used by both the beliefs attach and the incident attach; the bare except is gone.
  2. `driver_model_section` attaches `speculative_guess` (None default) to every belief, gated at read time to no_signal beliefs only.
  3. Coach output schema gains an optional `fundamental_guesses` section (text only; validator rejects measured/proxy fundamentals, score/confidence keys, percentages, and empty guesses); the system prompt (coach-v4) directs guesses there.
  4. `PAYLOAD_VERSION` 9 → 10 at the time. (Corrected 2026-12-23: PR #54 has since merged and the payload is at v13; the stale note claiming PR #54 unmerged and BUG-042–044 held by it is removed.)

### BUG-045 — Auth session-rotation test red in CI: per-request cookie duplicates jar cookie
- **Status**: fixed · **Severity**: breaks (CI only; no app defect) · **Found**: 2026-10-24
- **Symptom**: `tests/test_auth_api.py::test_google_callback_invalidates_prior_session_for_existing_user` failed in CI (pytest 3.11 and 3.12) with `assert 200 == 401`, while passing locally. It left one red pytest job on PRs #54 and #56.
- **Root cause**: The test's final check passed the old session cookie per-request on a TestClient whose jar already held the newer cookie from the Google login. A per-request cookie does not override a jar cookie of the same name: the request carries both values, and which duplicate the server parses is TestClient-version-dependent (starlette 1.7: jar first, per-request last, so the old cookie parsed and the test passed; starlette 1.10: per-request first, jar last, so the new cookie parsed and the test failed). CI resolves a newer starlette via unpinned deps; the local venv had 1.7.
- **Blast radius**: Test-only. The app's session invalidation is correct: with a fresh client the old cookie returns 401, and the DB epoch matches the new cookie. No user-facing or security impact.
- **How it was caught**: CI red on PRs #54 and #56; diagnosed by logging the Cookie header the server received (two values for one name) and decoding both payloads.
- **How it was fixed**: Clear the client cookie jar before the final assertion so the old cookie is the only value sent, on every TestClient version. No app code changed, and the assertion itself is unchanged, not weakened.
- **Numbering note**: BUG-042–044 are held by unmerged PR #54, so this entry takes BUG-045.

### BUG-044 — CV is the wrong dispersion statistic for '% lap' position metrics
- **Status**: fixed 2026-10-08 (scoring layer) and 2026-10-29 (coaching layer — see Fix) · **SPEC**: A56, A58 · **Severity**: silent-wrong · **Found**: 2026-10-08, critical review of the owner's synced corpus
- **Symptom**: the largest normalized CVs in the live corpus are all
  `_dist_pct` landmark metrics: `brake_point_dist_pct` at **149.2×**
  reference (Brands Hatch C01, n=5) and **110.1×** (C10, n=5);
  `apex`/`turn_in`/`throttle_pickup`/`full_throttle_dist_pct` at
  Silverstone C18 all ≈ **93–95×** (n=4). These samples feed the
  '% lap' unit mean (6.77) that drives BUG-042's saturation.
- **Root cause**: coefficient of variation divides dispersion by the
  mean, so for a *position* metric it measures where the landmark sits
  as much as how much it moves. Two failure modes, both measured on
  the live corpus:
  1. **Mean-dependence.** Brands Hatch C10's brake points are
     [0.24, 0.24, 0.30, 0.76, 1.27] % lap — absolute scatter under
     half a percentage point (std 0.44) — but because the mean is
     0.57, raw CV is 0.77 and the normalized value is 110. The same
     absolute repeatability at a landmark sitting at 50% of lap
     would normalize to ~1.3. Identical driving, 85× different
     evidence.
  2. **Single-sample fragility at small n.** Silverstone C18's apex
     positions are [99.0, 98.4, **0.013**, 93.9]: three laps agree
     within ~5 points and one lap's landmark sits at the lap origin
     (a wrap-around/segmentation edge case, not driving). That one
     sample makes std 48.6, raw CV 0.667, normalized ≈ 95 — a
     unit-mean-moving term manufactured by one anomalous landmark.
     Per-(corner, metric) CVs are computed from as few as 4 laps and
     enter the unit mean at the same weight as a 30-lap sample.
  A third shape, genuine bimodality (Brands Hatch C01 brake points
  [0.81, 9.27, 1.13, 1.52, 10.92] — two distinct braking zones), also
  yields raw CV ≈ 1.0 regardless of how tight each cluster is; CV
  cannot distinguish "two tight habits" from "no habit at all".
- **Blast radius**: every fundamental's consistency component (the
  '% lap' metrics belong to braking/rotation/corner_exit techniques);
  `braking`'s '% lap' unit mean on this corpus is 10.52, the worst
  measured. Also the coaching layer: `same_lap_twice` pools the same
  normalized CVs through the same reference table (BUG-004's layer),
  so the pathology reaches coaching gates as well as scores.
- **How it was caught**: reading the top contributors to BUG-042's
  pooled value back to their raw per-lap values. The aggregate
  statistic alone (149.2×) looked like wild driving; the raw values
  show two distinct mechanisms and one data anomaly instead.
- **How it was missed**: dm-v2's normalization was validated against
  fixture telemetry whose landmark means sit mid-lap and whose corner
  maps are clean, so neither a near-origin landmark nor a wrap-around
  sample existed in the validation data. BUG-003 fixed *pooling*
  across metric types; nobody re-asked whether CV suits each type.
- **Pinned by**: `tests/test_scoring_saturation.py::test_brake_point_near_origin_is_not_a_dispersion_explosion`, `::test_wrap_around_sample_cannot_manufacture_a_corner_verdict`, and `::test_bimodal_brake_points_read_as_poor_not_absurd` — this entry's three measured shapes (near-origin landmark, wrap-around sample, bimodality) as scorer-level tests on the real values quoted above, added with the fix. (The gap recorded when this entry was filed — no scorer-level fixture with a near-origin landmark — is closed by stubbing `self_metric_table` directly, the pattern test_scoring.py already used; no synthetic-lap builder was needed.)

- **Fix**: dm-v3 (SPEC.md A56) adopted the direction recorded below: dispersion is now absolute and robust — each (corner, metric) sample contributes its scaled MAD (1.4826 × median absolute deviation from the sample median, with a resolution floor for majority-tied samples), normalized by that metric's own measured reference dispersion. No sample mean is ever a denominator, so landmark position cannot masquerade as dispersion (C10's sample now normalizes to ~0.21), and the estimator is median-based, so one wrap-around sample moves a reading by a bounded amount (C18's apex sample ~8.6× its metric anchor — loose, truly — not ~95×). The driver's data is untouched: the statistic changed, nothing was filtered or winsorized. **Still open at A56, closed by A58**: the coaching layer's
`same_lap_twice` gates pooled the same dm-v2 normalized CVs through the
same reference table, so this pathology still reached coaching gates;
migrating that layer was deliberately deferred (A56), as A21 deferred it
before.

- **Coaching migration (2026-10-29, SPEC.md A58).** Both CV gates
  migrated: `same_lap_twice` (pooled) and `trust_the_proxy`
  (`brake_point_dist_pct`) now read `MetricDispersionGate` — per-metric
  scaled MAD normalized by the A56 reference dispersions, pooled two
  levels, reusing `model.scoring._scaled_mad` rather than a second
  implementation. `MetricCVGate` is deleted; `ONTOLOGY_VERSION`
  `coach-onto-v5` → `coach-onto-v6`; `SCORING_MODEL_VERSION` unchanged
  (Driver Model report byte-identical on the 851-lap corpus). Anchors
  reused, verified on the current corpus (per-metric medians 0.84×–1.27×
  the A56 anchors). The old CV config fields are retained for
  stored-config compatibility only; no gate reads them. Corpus effect
  (20 cohorts, default config): `same_lap_twice` candidates 292 → 175,
  strengths 29 → 146; `trust_the_proxy` candidates 24 → 75, strengths
  178 → 115; all 20 cohort headlines change (before, every headline was
  `same_lap_twice` on a CV of 2.37–17.22 — inflated severities seizing
  the headline slot). Pinned by
  `tests/test_coaching_cv_migration.py` (the three BUG-044 shapes at gate
  level) and `tests/test_coaching_dispersion_calibration.py` (bands,
  floors, and fixture spread on the new scale); the old CV calibration
  file is superseded and deleted. Every non-migrated principle's
  candidates and strengths are identical before/after, and two report
  generations are byte-identical on each side.

### BUG-043 — Trend can read "improving" for a belief saturated at exactly 0.0
- **Status**: fixed 2026-10-08 · **SPEC**: A56 · **Severity**: silent-wrong · **Found**: 2026-10-08, critical review of the owner's synced corpus
- **Symptom**: the owner's live payload (282 laps, 2026-10-08) reports
  `vehicle_management` score **0.0** with trend **"improving"** — a
  direction asserted for a number that is pinned at the floor of its
  scale and cannot express one.
- **Root cause**: `_trend` re-scores two independent date-halves of the
  evidence and bands their delta against `trend_delta_points`; the
  headline score is computed separately over the full pool. For
  `vehicle_management` the halves straddle BUG-042's clamp: earlier-half
  pooled normalized CV 2.56 (bucket score 0.0), recent-half 1.84 (bucket
  score 7.88), full pool 2.03 (score 0.0). The +7.9 delta clears the
  5-point band, so the pair (0.0, "improving") is emitted even though the
  full-history measurement saturates. Near the ceiling the trend is
  hypersensitive: pooled movement of a few tenths flips bucket scores
  between 0 and ~8 while the headline never moves.
- **Blast radius**: any fundamental whose full pool saturates under
  BUG-042 while one date-half does not — in practice the two
  consistency-only beliefs (`consistency` itself reported "stable" on
  this corpus only because its own delta, −2.2, fell inside the band).
- **How it was caught**: a human read the payload and refused the pair.
  No test compares a belief's trend against its own score.
- **How it was missed**: `_trend`'s bucket independence is documented
  design, and its tests exercise dated synthetic cohorts whose scores
  sit mid-scale, where score and trend cannot diverge this way.
- **Pinned by**: `tests/test_scoring_saturation.py::test_vehicle_management_trend_never_improves_a_zero_score` (retired from xfail pin to a genuine pass by this fix) and `::test_trend_is_suppressed_with_reason_when_headline_score_is_clamped` (the gate case: a dm-v3 pool engineered to still clamp, halves straddling it).

- **Fix**: a gate in `compute_belief`, not a band tweak (the entry above records why a band tweak would hide the divergence): when the headline score is pinned at a scale bound (0.0 or 100.0), a directional trend is suppressed — trend reads `unavailable` and the belief carries `trend_reason` (payload-visible, payload v10) stating the suppression and the bound. On the live corpus `vehicle_management` now reads 68.87 / "stable" under dm-v3 — a measurement, not a straddle — and the gate stands for any future corpus that still clamps.

### BUG-042 — dm-v2 consistency component saturates to exactly 0.0 on a realistic corpus
- **Status**: fixed 2026-10-08 · **SPEC**: A56 · **Severity**: silent-wrong · **Found**: 2026-10-08, critical review of the owner's synced corpus
- **Symptom**: after the owner's Garage61 history finished syncing
  (282 laps, 5 cohorts, 3 cars), the `consistency` belief reads **0.0
  at 100% confidence** (36,264 component observations) and
  `vehicle_management` reads **0.0** (was 18.74 on the earlier 29-lap
  corpus). 0.0 is the same value the scale assigns the worst driver it
  can express; nothing in the payload flags that the number is a clamp,
  not a measurement.
- **Root cause**: `_consistency_component` maps the pooled normalized
  CV through `max(0, 1 - pooled / consistency_cv_ceiling)` with the
  ceiling at 2.0. Measured on the live corpus (engine run against a
  copy of the live DB, intermediates replicated exactly): pooled =
  **2.3898**, so the component clamps to exactly 0.0. The saturation is
  broad-based, not one outlier: per-unit means are '% lap' 6.77,
  'km/h' 3.14, 'm/s^2' 2.68, 'rad/s' 2.36, 's' 1.72, 'count' 1.51,
  'fraction/s' 1.19, 'fraction' 1.15, 'deg/s^2' 0.99 — five of nine
  units above the ceiling; deleting the worst unit ('% lap') entirely
  still leaves pooled ≈ 1.84, a score of ~8. The anchors are the weak
  point: `consistency_unit_reference_cv` values are *medians* from a
  smaller 2026-07-21 sample (different cars/tracks), so a driver whose
  raw CVs run 2–3× those medians on speed/accel units is off the scale
  by construction. `vehicle_management` inherits the same clamp
  through its only component: its pooled value is 2.0252, barely past
  the ceiling, over its single metric (`abs_active_ratio`).
- **Blast radius**: both beliefs that rest on the consistency component
  alone (`consistency`, `vehicle_management`) on any corpus whose
  pooled normalized CV reaches 2.0 — i.e., plausibly most real
  multi-car corpora, since the reference anchors came from fixture-scale
  telemetry. Every other fundamental dilutes the same component across
  three weights, so the clamp also silently floors their scores'
  consistency third: on this corpus `braking`'s own consistency
  component is pooled 3.466 and likewise zeroed (its 68.0 survives on
  adherence/opportunity alone).
- **Cross-check**: an independent replication of the pooling from the
  payload side (2026-10-08) reproduced pooled = 2.390, every per-unit
  mean, and the component n (36,264) exactly. The '% lap' unit's
  extreme tail is a separate defect — see BUG-044.
- **How it was caught**: a human read the post-sync report and refused
  "0.0 at 100% confidence" as a measurement. The number had already
  shipped in the 29-lap report as a known artifact without a register
  entry; this entry is that debt paid.
- **How it was missed**: the suite's consistency tests stub small
  synthetic tables calibrated to land mid-scale (normalized ≈ 1.0) and
  assert the *formula*, so they pass at any calibration. No test feeds
  the scorer data at a realistic scale and asserts a fundamental stays
  off the floor. The suite was green on the commit that produced 0.0.
- **Pinned by**: `tests/test_scoring_saturation.py::test_consistency_component_does_not_saturate_at_live_corpus_profile` (retired from xfail pin to a genuine pass by this fix), plus the golden-driver calibration tests in `tests/test_scoring_calibration.py` — the meaning-ward tests whose absence this entry's "How it was missed" records.

- **Fix**: dm-v3 (SPEC.md A56). The consistency component's statistic and calibration were replaced together: scaled MAD against per-metric reference dispersions (BUG-044's fix) with anchors measured from this corpus, and the ceiling re-anchored to 3.0 so reference-typical dispersion (pooled 1.0) scores 0.667 instead of sitting past the maximum. On the same evidence: `consistency` 0.0 → 56.19, `vehicle_management` 0.0 → 68.87; every other belief's movement decomposes exactly through the shared component. Of the candidate directions recorded below when this entry was filed, the adopted one is absolute-scale dispersion; the saturating map keeps its zero floor, now reachable only at 3× typical dispersion in every unit at once, and no separate saturation flag was needed once BUG-043's `trend_reason` made bound-pinning payload-visible where it misleads.

### BUG-041 — Chat grounding rejects finding IDs with parentheses and unclassified incidents
- **Status**: fixed · **Severity**: breaks · **Found**: 2026-08-20
- **Symptom**: The AI chat gets stuck on "thinking..." and eventually fails with "response rejected by the grounding contract... unknown evidence ID cited".
- **Root cause**: 
  1. Finding IDs derived from track names with parentheses (e.g., `Road_America_(Full_Course)`) were truncated by the `_ID_TOKEN` regex because `()` were not in the allowed character class.
  2. The prompt instructed the AI to guess the classification of unclassified incidents, but the grounding contract forbids citing unclassified incidents, causing a rejection when the AI naturally cited them (e.g., `incident:837`).
- **Blast radius**: Chat sessions on tracks with parentheses in their name or when discussing unclassified incidents would fail to generate responses.
- **How it was caught**: Live user report with screenshot of "thinking..." and error message.
- **How it was fixed**: 
  1. Added `()` to the `_ID_TOKEN` regex character class in `src/driverdna/chat/session.py`.
  2. Updated the system prompt to explicitly forbid citing `incident:<id>` for unclassified incidents.

### BUG-040 — Driver model phase (N² query explosion) hangs UI
- **Status**: fixed · **Severity**: breaks · **Found**: 2026-08-20
- **Symptom**: The Driver view freezes on "computing driver model..." and eventually fails with a "stream worker stopped without completing" error during the SSE payload fetch.
- **Root cause**: `cumulative_loss` executed `db.phase_history` (a database query) per-corner and per-phase. For a driver with 29 cohorts across 3 cache periods, this resulted in nearly 7,000 queries per payload generation. On an external Postgres database, the network latency caused the driver payload generation to exceed timeout limits, dropping the SSE connection.
- **Blast radius**: Multi-cohort accounts could never load their Driver view.
- **How it was caught**: Manual testing revealed the "load failed" symptom and visual UI progress sticking at "computing driver model".
- **How it was fixed**: Added a bulk fetch method `db.all_self_phase_times` to fetch all phase history for a cohort in a single query, collapsing 80 queries per cohort down to 1. Also fixed the UI state machine in `useDriverPayload.js` to correctly display "computing driver coaching..." instead of "computing census" during the coaching rollup phase.

### BUG-039 — Logging out hides third-party login options
- **Status**: fixed · **Severity**: breaks · **Found**: 2026-08-20
- **Symptom**: Logging out of the application removes the Google and Garage61 login buttons from the resulting sign-in page.
- **Root cause**: `signOut()` in `app.jsx` called `setSession({ required: true, authenticated: false })`, which dropped the `google_enabled` and `garage61_enabled` fields previously loaded by the `/api/auth/status` endpoint.
- **Blast radius**: The user is unable to log back in using external providers without hard-refreshing the application to force a new `/api/auth/status` fetch.
- **How it was caught**: Manual user testing after logging out of a Google-linked account.
- **How it was fixed**: Updated `setSession` in `signOut()` to spread the existing session state `setSession(s => ({ ...s, required: true, authenticated: false }))`, mirroring the handling in `onLost`.

### BUG-038 — Chat sessions were addressable by ID with no ownership check
- **Status**: fixed · **Severity**: security · **Found**: 2026-08-16
- **Symptom**: any authenticated user who learned another user's 12-hex-char
  chat session ID could post messages to it and confirm its staged config
  proposals.
- **Root cause**: `_touch_chat_session` looked sessions up by ID alone in the
  in-process dict; the ID was treated as a capability without being one.
- **Blast radius**: another account's chat transcript and, via `/confirm`, its
  staged `propose_config_change` — a write path.
- **How it was caught**: the same 2026-08-16 audit. No test covered a second
  account against `/api/chat/*`; `test_chat_api.py` seeds two users but exercised
  one.
- **Fixed in**: `e196c2d` — `user_pk` stored at session creation and checked on
  every access, returning 404 (not 403) so the ID is not confirmed to exist.

### BUG-037 — Google OAuth callback had no CSRF state parameter
- **Status**: fixed · **Severity**: security · **Found**: 2026-08-16
- **Symptom**: an attacker who got a victim to load a crafted callback URL could
  link the attacker's Google account to the victim's session.
- **Root cause**: the callback accepted a `code` with nothing binding it to the
  browser that started the flow. The Garage61 OAuth flow already had the right
  pattern; the Google one, written earlier, never gained it.
- **Blast radius**: account linkage on any deployment with Google sign-in
  configured.
- **How it was caught**: a security audit of the auth surface, not a test.
- **Fixed in**: `e196c2d` — cryptographic random state in a signed, short-lived
  cookie set on `/login`, compared constant-time on `/callback`, mirroring
  Garage61's flow.
- **Note**: two related weaknesses in the same callback are still open and are
  recorded in A53 and now tracked as issue #102, because they are design
  gaps rather than regressions: there is no `email_verified` check and no `google_sub` column
  (`ui/api.py:626-650`), so accounts are linked by email string alone —
  `docs/ACCOUNTS-SPEC.md:88-91` specified `google_sub`.
- **Filed late**: Both were found and fixed on 2026-08-16 in `e196c2d` and merged without a BUG-LOG entry, contrary to AGENTS.md's decision discipline. Their IDs follow discovery-order convention as closely as the already-assigned range allows; the **Found** dates are the real ones. Recorded during A53's audit (2026-08-18).

### BUG-036 — The tenancy test gate was specified and never written
- **Status**: fixed 2026-08-18 · **Severity**: security · **SPEC**: A53 (found), fix landed same day
- **Symptom**: not a defect in itself — the absence that let BUG-031, BUG-032
  and BUG-033 all ship unnoticed.
- **Root cause**: `docs/ACCOUNTS-SPEC.md:150-157` made `tests/test_tenancy.py`
  the **gate** for Phase 2 — "seed two users with overlapping car/track, then
  enumerate every read endpoint and assert user A never sees a row, a count,
  an evidence ID or a corner map belonging to user B", modelled on the
  route-enumeration test for the stated reason that a hand-written endpoint
  list will miss one. The partitioning shipped; the gate did not.
- **Blast radius**: the whole multi-tenant surface. Across 74 test files, the
  only cross-user isolation tests were `tests/test_byok_api.py:125` and
  `:131`, covering AI keys alone — and they were green, which is what made
  the rest look covered.
- **Fix**: `tests/test_tenancy.py` — the route-enumerated gate. Walks
  `app.routes` and classifies every non-public `/api/*` route into exactly
  one of three buckets:
  - **TENANT_SCOPED_READS** — 11 endpoints. Bob's request must return an
    empty result, a 404, or otherwise none of Alice's data. Per-endpoint
    assertions (parametrized so a leak on one endpoint doesn't hide leaks
    on others). Includes SSE payloads (`/api/driver`,
    `/api/driver/score-history`) and JSON reads.
  - **WRITES_INDIRECTLY_TESTED** — 16 endpoints, each naming the focused
    test file that pins its cross-tenant behaviour (BUG-031, BUG-032a,
    BUG-033 pinning tests; `test_byok_api.py` for AI keys;
    `test_reference_curation.py` for lap exclusion; the e196c2d chat
    session ownership fix).
  - **INSTANCE_WIDE_TODAY** — 2 endpoints (`/api/config`, `/api/explain`)
    whose current design is deliberately not tenant-scoped; when BUG-032b
    lands, `/api/config` moves to TENANT_SCOPED_READS.
  An unclassified route fails `test_every_api_route_is_classified_for_tenancy`
  — the exact enumeration property ACCOUNTS-SPEC required, so a future
  endpoint has to be classified before it can ship.
- **Pinned by**: itself (17 tests). Includes a positive-control test
  (`test_owner_still_sees_their_own_data_positive_control`) that guards
  against a fix "closing the leak" by returning empty to every user, and
  a sanity check (`test_owner_data_is_actually_seeded`) so the 404
  assertions can't pass vacuously against a cohort that didn't exist for
  anyone.

### BUG-035 — All pre-A32 data belongs to an account nobody can log into
- **Status**: fixed 2026-08-18 · **Severity**: data-loss · **SPEC**: A53 (found), fix landed same day
- **Symptom**: on the live VM the owner is `user_pk=2`; every lap, belief and
  transcript predating 2026-07-28 was owned by `user_pk=1` (the migration-
  seeded `owner@example.com` placeholder) and invisible to them. Not deleted,
  stranded — the deploy runbook itself instructs the owner to register a new
  account (Part D step 5), which quietly leaves the old history behind.
- **Root cause**: migration 008 seeds the placeholder user with a literal
  `'placeholder'` password hash that `verify_password` (`ui/auth.py:81-89`)
  can never match. Migration 009 backfills every pre-A32 row to
  `owner_user_pk=1`. Neither is wrong on its own; together they orphan
  everything that predates A32.
- **Blast radius**: all pre-A32 history on any deployed instance where the
  owner registered a fresh account instead of retrofitting the placeholder.
  On the live VM the owner's Driver Model dated history and every chat/coach
  transcript from before 2026-07-28 sits there.
- **Fix**: `driverdna reassign-owner --from N --to M [--dry-run]` (SQLite
  only for now — A40's deployment topology). `Database.reassign_owner`
  walks every partitioned table (discovered at runtime via
  `partitioned_tables()`, so future partitioning is picked up
  automatically), reassigns each source row, and on a unique-constraint
  collision DELETEs the source — the A53 "live row wins, no merge
  heuristic" rule.
  - Atomicity: one transaction across the whole run, commit-or-rollback
    at the end. `--dry-run` uses the same code path and rolls back, so
    the counts the runbook previews are the counts the live run will
    produce.
  - Corner-map collision: `corner_observations.corner_pk` has no
    ON DELETE clause, so the cascade from `corner_maps → corners`
    cannot reach it and DELETE would otherwise fail with a FK error.
    Handled in `reassign_owner`: null those observations first
    (a state `admit_pending_candidates` already treats as valid) so
    the DELETE cascade completes cleanly.
  - Owner-side guards refuse `--from == --to` and any pk that doesn't
    exist in `users`, so the runbook can't accidentally produce
    orphaned rows pointing at nothing.
- **Pinned by**: `test_reassign_owner.py` (7 tests) — base reassignment,
  unique-constraint collision (finding_annotations, live row wins),
  FK cascade completeness (corner_maps discard also removes downstream
  corners), dry-run writes nothing, CLI end-to-end, and both guards.
- **Not fixed here** (deliberate): the migration 008 seed itself. The
  placeholder row stays; the tool moves data off it. A future migration
  could DELETE `user_pk=1` after reassignment completes, but that risks
  breaking the "user_pk=1 is always reserved" mental model some tests
  rely on (`test_auth_ui.py:29-34` explicitly documents it), and this
  fix is the runbook step the owner needs today. Runbook update to
  document this tool is a docs follow-up.

### BUG-034 — Registering with a capital letter locks you out permanently
- **Status**: fixed 2026-08-18 · **Severity**: breaks · **SPEC**: A53 (found), fix landed same day
- **Symptom**: register as `User@Example.com`, then no password on earth
  logs that account in. The error was the generic "incorrect email or
  password", so the driver had no way to diagnose it — and password reset
  had the same bug, so the reset flow could not rescue them.
- **Root cause**: `register` normalized (`ui/api.py:407`,
  `email.strip().lower()`); `login` (`:453`), `forgot-password` (`:493`),
  and the outgoing SMTP address in `forgot-password` (`:504`) all used
  `body.email` unchanged. Text columns are `COLLATE "C"` (A23), so
  Postgres does not case-fold either — the storage layer was doing
  exactly what it was told. The Google callback lookup at `:635` had
  already been normalized (`:629`) so it stayed passing.
- **Blast radius**: any user who typed a capital letter or a leading
  space at register. Silent until the driver tried to log in and
  couldn't, then silent again through reset. Not reachable on the live
  instance today because the owner registered lowercase, but a real
  hazard for a beta.
- **Fix**: all three sites now normalize the same way `register` does.
  `forgot-password` normalizes before the SMTP `to_email` argument too —
  a partial fix would find the account but still send the mail to the
  attacker-supplied casing, which is both a bounce risk and a subtle
  anti-enumeration break.
- **Pinned by**: `test_auth_email_normalization.py` — four cases across
  login (register mixed, log in mixed; register lower, log in
  UPPER/PADDED via `parametrize`) and two on forgot-password (mismatched
  case finds the account and sends to the normalized address; genuinely
  unknown address still stays silent). The parametrized guard against a
  strip-only or lower-only partial fix is deliberate.

### BUG-033 — `/api/sync` falls back to the owner's Garage61 token
- **Status**: fixed 2026-08-18 · **Severity**: security · **SPEC**: A53 (found), fix landed same day
- **Symptom**: a second account that had never connected Garage61 clicked
  **Sync** and imported **the owner's laps** into its own cockpit.
  `/api/garage61/status` compounded it by reporting `connected: true` to that
  user from the same env var — a misleading state that actively invited the
  action.
- **Root cause**: `_resolve_garage61_token` correctly returned `None` for a
  user with no stored token, but the caller in `/api/sync` then built a bare
  `Garage61Client()` regardless — which reads the process-wide
  `GARAGE61_TOKEN` (`garage61/client.py:167`), set on the VM by
  `deploy/driverdna.service`. The status endpoint fell back to the same var.
- **Blast radius**: cross-account telemetry disclosure, owner → any other
  account, through a supported button. Never triggered on the live instance
  because it has one real account; would have fired on day one of a beta.
- **Fix**: when auth is configured, `/api/sync` returns HTTP 400 with a
  directive to connect Garage61 — never constructs a `Garage61Client()`
  from the env — and `/api/garage61/status` reports `connected: false` for
  a user with no stored token of their own. The env fallback stays for the
  no-auth loopback mode, which is what it was written for.
- **Pinned by**: `test_cockpit_api.py::test_sync_with_auth_configured_never_falls_back_to_env_token`
  (the RED test written first: seeds a second user, sets `GARAGE61_TOKEN`,
  posts `/api/sync`, asserts 400 and zero rows imported into the beta
  tenant); `::test_garage61_status_with_auth_never_reports_env_token_as_users_connection`
  (status endpoint pin); `::test_garage61_status_without_auth_still_uses_env_fallback`
  (no-auth loopback path pinned so a future tightening cannot silently break
  the single-user local cockpit).
- **Not fixed here** (deliberate; separate bug per plan): the finding
  annotations tenancy hole (BUG-031), the config revert IDOR (BUG-032), and
  the missing route-enumerated tenancy gate (BUG-036). The comprehensive
  gate lands next; this fix ships now because the exposure is a supported
  button on the live topology.

### BUG-031 — `finding_annotations` was never partitioned; annotations cross tenants
- **Status**: fixed 2026-08-18 · **Severity**: security · **SPEC**: A53 (found), fix landed same day
- **Symptom**: with two accounts on the same car/track, one driver annotating
  a finding changed what the *other* driver saw, and either could delete the
  other's annotation. The annotating driver's free-text note also entered the
  other's chat bundle via `chat/session.py:311` and the rendered payload via
  `report/payload.py:259`.
- **Root cause**: two independent gaps that only bit together. The table was
  from migration 001 (`db.py:157`); migration 009 skipped it though
  `docs/ACCOUNTS-SPEC.md:143-148` explicitly listed it, so
  `finding_annotations` had `UNIQUE(finding_id)` and no owner column.
  Separately, `_finding_id(source, car, track, corner, phase, kind)`
  (`attribution/ranker.py:70`) contains no user and no driver term by design,
  so two accounts on GR86/Spa generate byte-identical IDs. Neither is
  harmful alone; together they made one row serve two tenants — the exact
  "evidence-ID collisions across tenants … must *prove* uniqueness, not
  assume it" hazard `ACCOUNTS-SPEC.md:257-259` named.
- **Blast radius**: every annotated finding on any car/track two accounts
  shared. Zero impact on the live instance — one real account — which is
  exactly why it would first appear in the beta.
- **Fix**: migration 017 partitions the table (`owner_user_pk` column,
  `UNIQUE(owner_user_pk, finding_id)`, existing rows backfilled to
  `user_pk=1`, mirroring migration 009's rewrite shape).
  `annotate_finding`/`annotations()`/`clear_annotation` all filter and
  scope by `self.user_pk`. `finding_id` itself keeps its shape (A53
  decision) — changing it would orphan every stored citation in
  annotations, chat transcripts' `evidence_cited` and coach outputs.
- **Pinned by**: `test_finding_annotations_tenancy.py` — three cross-user
  tests (parallel annotations, cross-user clear, upsert isolation) plus a
  fourth **guard** test `test_no_table_declares_a_bare_unique_on_finding_id`
  that parses `MIGRATIONS` and asserts no future table may key on a bare
  `finding_id` without an `owner_user_pk` companion. That guard is the
  substitute A53 named for changing `finding_id`'s shape: the next table
  to store an identity per finding_id cannot repeat this defect.
- **Not fixed here** (separate follow-ups): the config revert IDOR
  (BUG-032, part a — same class of missing-owner-filter defect), the
  route-enumerated tenancy gate (BUG-036), and the login email
  normalization (BUG-034).

### BUG-030 — The weakest fundamental could never be coached
- **Status**: fixed 2026-08-16 · **Severity**: breaks · **SPEC**: A52
- **Symptom**: `consistency` was the driver's lowest measured fundamental
  (34.3) and fired at 16 corners, and the coaching layer was structurally
  incapable of ever making it the headline.
- **Root cause**: `headline_eligible` was
  `magnitude_kind == "seconds_lost" and band in (notable, major)`.
  `same_lap_twice` bands on a coefficient of variation, so it failed the first
  clause permanently — no quantity of evidence could change it. The two halves
  of the product therefore disagreed by construction: the Driver Model named
  consistency the weakness while coaching could only ever talk about something
  else.
- **Why the restriction existed**: removing it alone would have introduced a
  worse bug. The ranker picked `max(..., key=magnitude)`, which compares 0.591
  **seconds** against a CV of **2.724** and takes the CV every time — not
  because it is worse but because CVs are bigger numbers. Fixed with a
  unit-free `_severity` (magnitude as a multiple of the `major` floor for its
  own kind), kept private so a number with no unit never reaches the payload
  or the grounding validator's citable pool.
- **How it was caught**: an audit against the product's stated goal, and only
  because A51 had just built the reading that named consistency the weakness —
  the contradiction was invisible until two layers stated the same thing in
  different words.
- **Lesson**: a hard `and` in an eligibility predicate is a permanent
  exclusion, not a threshold. It deserves the same scrutiny as a magic number,
  and none of the tests around it had ever asked "can this branch be reached
  at all?"

### BUG-029 — A42 changed the unit and left every threshold behind
- **Status**: fixed 2026-08-16 · **Severity**: breaks · **SPEC**: A52
- **Symptom**: every one of the 16 fixture corners banded `major` on
  `same_lap_twice`, and every one cleared the eligibility gate. The loudest
  tone in the coaching vocabulary was the only tone it could produce, so the
  band carried no information at all — a driver saw sixteen identical maximum
  alarms and could not tell which corner was actually the problem.
- **Root cause**: A42 changed the gated quantity from a **raw** coefficient of
  variation to a **per-unit normalized** one. On the new scale `1.0` is exactly
  unit-typical and `consistency_cv_ceiling` (2.0) is the worst dm-v2 will
  score. The thresholds were never converted: `cv_band_major` stayed `0.50`, so
  a perfectly average driver banded "major" at twice the threshold. `git log -L`
  shows commit `d588921` **editing the description** of that very field from
  "coefficient-of-variation floor" to "normalized-CV floor" while the
  `default=0.50` on the line above it went untouched.
- **Second instance, same commit**: `consistency_cv_floor = 0.15` with a
  description reading "0.15 = '15% above typical variability'". On the
  normalized scale that value means 85% *better* than typical, so the
  eligibility gate filtered nothing. The description described the intended
  reading; the number never got it.
- **Blast radius**: coaching tone and eligibility only. `dm-v2` reads
  `config.model.*` and these are `config.coaching.*`, so no Driver Model score
  was ever affected — confirmed empirically when
  `docs/driver-model-report.md` and `docs/census-report.md` regenerated
  byte-identical across the fix.
- **How it was missed**: no test asserted a *relationship* between the
  thresholds and the scale they sit on — only that banding used CV rather than
  seconds, which stayed true throughout. The synthetic fixture behind that test
  produced a normalized CV of **0.388** (i.e. a driver 61% more repeatable than
  typical) and "triggered the inconsistency principle" purely because the floor
  was broken, so the test passed for the wrong reason and its own fixture
  hid the defect. The committed `coaching-report.md` showed the sixteen
  identical `major` rows on every regeneration and was read past for weeks.
- **Fix**: thresholds recalibrated to the scale's own anchors; a test now pins
  that exactly-unit-typical is not `major`, that the major band equals
  `consistency_cv_ceiling`, and that the old values would have called all
  sixteen observed corners `major`. The fixture was rebuilt to vary three
  properties instead of one so it is genuinely inconsistent.
- **Lesson**: when a change redefines what a number *means*, the thresholds
  compared against it are part of the change. Editing the docstring to describe
  the new unit — and stopping there — is the most convincing possible way to
  look done. Same family as BUG-003/BUG-009: a recorded description got trusted
  in place of the value it described.

### BUG-028 — Six methodology texts written, none reachable; the guard only checked one direction
- **Status**: fixed 2026-08-16 · **Severity**: dead-weight · **SPEC**: A51 (found during)
- **Symptom**: `explain.py` defined `model.adherence`, `model.opportunity`,
  `model.consistency`, `model.evidence_count`, `baseline.spread` and
  `baseline.outliers_screened`. Grepping the SPA for each returned **zero**
  references. Six carefully written driver-facing explanations shipped in the
  package and could not be reached from any route.
- **Root cause**: `tests/test_explain.py` checks JSX -> engine (every id a view
  names must exist in the dict) and nothing checks engine -> JSX. A typo'd id
  fails loudly; an unused id is silent forever. The three component texts were
  the most costly case: they explain exactly the decomposition that A14
  requires a composite score to expose, and the payload was not carrying the
  components at all, so the texts had nothing to attach to even if a view had
  wanted them.
- **Blast radius**: no wrong number and no wrong claim — purely absent
  explanation. But it is the direct cause of `#/model` reading as seven
  uninterpretable scores, which is half of what A51 exists to fix.
- **How it was caught**: an audit of the product against its own stated goal,
  not by a test. Grepping each defined id against `ui/src/` took one command
  and nothing had ever run it.
- **Fix**: the three component texts are now rendered behind each meter's
  disclosure on `#/model` (A51 work item 1). The remaining three
  (`model.evidence_count`, `baseline.spread`, `baseline.outliers_screened`)
  are **still unreferenced** and left open deliberately — they belong to
  surfaces this change did not touch, and inventing a home for them to clear a
  grep would be worse than leaving them listed here.
- **Lesson**: a cross-reference test has two directions and checking one of
  them feels like checking both. Same shape as BUG-013 — the guard was pinned
  where the failure was loud, not where it was silent.

### BUG-027 — An expired Garage61 token surfaces as a raw traceback
- **Status**: fixed (2026-08-15) · **Severity**: breaks · **Found**: 2026-08-11
  (production journal)
- **Symptom**: `driverdna.garage61.client.Garage61AuthError: GET
  /laps/…/csv: Bad authentication: operation GetLapCSV: security "OAuth2":
  expired access token.` followed by `ERROR: Exception in ASGI application`.
  The driver gets an error string, not "your Garage61 sign-in expired,
  reconnect".
- **Root cause**: the OAuth access token expires and nothing refreshes it or
  detects the expiry ahead of a call. `_resolve_garage61_token` decrypts a
  stored token and hands it over without checking validity; a stale one only
  fails at the point of use, deep inside a sync.
- **Blast radius**: `/api/sync` and the CLI `sync`. No measurement is affected
  — nothing is imported — but the recovery path is invisible to the driver even
  though the OAuth flow and `/api/garage61/status` already exist.
- **How it was caught**: production journal, during BUG-018 triage.
- **Fix**: `Garage61AuthError` is now caught at both sync surfaces. The SSE
  worker in `api.py` emits `{"type": "error", "detail": "Garage61 sign-in
  expired — reconnect…", "auth_expired": true}` — the SPA detects
  `auth_expired` in both `SyncPanel` (driver home) and `#/import` and renders a
  reconnect link to the OAuth flow instead of the raw traceback. The CLI prints
  the same message and exits 2. Refresh-token handling is still the deeper fix
  if the API offers one.
- **Test**: `test_sync_auth_expired_returns_structured_error` in
  `test_cockpit_api.py`.

### BUG-026 — SSE streams died during the silent phases they were added to survive
- **Status**: fixed 2026-08-11 · **Severity**: breaks · **Found**: 2026-08-11,
  from the production journal while diagnosing BUG-018
- **Symptom**: `cloudflared[…] ERR Request failed error="Incoming request ended
  abruptly: context canceled" dest=https://driver-dna.com/api/driver`. The
  Driver page hangs and then dies — the exact failure the SSE work was built to
  eliminate, still happening after it shipped.
- **Root cause**: `build_driver_payload` emits one `progress_phase` event
  *before* `driver_model` and one before `census`, then computes. On a real
  cohort count each of those phases runs for minutes with nothing to report
  (`census` re-enters `build_driver_payload` internally). The three SSE queue
  loops used a bare blocking `q.get()`, so the stream emitted **nothing** for
  that entire window, and a reverse proxy cannot distinguish a working stream
  from a dead one: Cloudflare's idle timeout (~100 s) closed the connection
  mid-compute.
- **Blast radius**: `/api/driver`, `/api/driver/score-history`, `/api/sync` —
  every long-running stream, and worst exactly where the payload is biggest, so
  it got *more* likely as the corpus grew. Local and CI never saw it: the
  fixture corpus computes in seconds, and neither `TestClient` nor a loopback
  request has an idle timeout.
- **Fix**: one `_drain_sse` helper for all three loops, `q.get(timeout=…)` with
  an SSE **comment** (`: keepalive`) on each idle tick — ignored by EventSource,
  so no client change and no payload change. Interval is
  `config.api.sse_heartbeat_seconds` (default 15 s, well inside 100 s). The
  helper also ends the stream with an error event if the worker dies without
  posting a terminal event, instead of heartbeating forever against a dead
  thread.
- **How it was caught**: reading the production journal. Not by any test —
  and the two new tests only exist because a real log line pointed at the
  route. Pinned now by `test_sse_emits_keepalives_while_the_worker_is_silent`
  (a deliberately stalled worker must produce keepalives) and
  `test_sse_keepalives_are_comments_not_events`; the first was verified to fail
  against a reverted `q.get()`.
- **How it was missed**: the SSE work was reviewed and tested for *event
  correctness* — the right events in the right order — and never for *timing*.
  Nothing in the suite models a proxy, an idle timeout, or a slow phase, so a
  stream that is correct but silent looked identical to a healthy one.
  Related: the same diagnosis initially mis-attributed this to an expired
  Garage61 token (see BUG-027) — two real defects in the same journal, 21
  minutes apart, on different routes.

### BUG-025 — Browser tests skipped silently, hiding a broken assertion for two commits
- **Status**: fixed 2026-08-11 · **Severity**: breaks · **SPEC**: A49 (found during)
- **Symptom**: `tests/test_upload_ui.py::test_upload_flow_end_to_end_through_the_real_browser`
  asserted `GET /api/cohorts` equalled a four-key dict. Two commits earlier on
  the same branch, `/api/cohorts` gained `n_laps`, `n_reference_laps` and
  `last_synced_at` for the Garage cards. The test had been failing ever since
  and nobody saw it.
- **Root cause of the *hiding*** (the interesting half): `tests/browser.py`
  asks Playwright for `p.chromium.executable_path` and skips the whole
  browser-marked suite when that path does not exist. The installed Playwright
  resolves `/opt/pw-browsers/chromium-1234/chrome-linux64/chrome`; the image
  ships build **1194** at `chromium-1194/chrome-linux/chrome`. Nothing was
  broken in the repo — the environment simply had a different Chromium build,
  so all 26 browser tests reported as skips and the suite read green.
- **Blast radius**: no product behaviour; the endpoint change was correct and
  the SPA consumed the new fields fine. What was lost was the guarantee — for
  two commits, every browser-gated trust gate (render parity, offline, auth UI,
  feedback hierarchy, cockpit, reference curation) was unverified while
  appearing to pass.
- **Fix**: expected dict updated to the endpoint's real shape, keeping exact
  equality. Chromium made discoverable in this environment by symlinking the
  expected build path at the real one — an environment fix, no repo change:
  `ln -sfn /opt/pw-browsers/chromium-1194/chrome-linux /opt/pw-browsers/chromium-1234/chrome-linux64`.
  All 26 browser tests then ran and passed.
- **How it was caught**: reading the skip list instead of the pass count —
  AGENTS.md's "a skipped test is not a pass" applied literally. 42 skips broke
  down as 16 Postgres (expected, no `DRIVERDNA_TEST_DATABASE_URL`) and 26
  browser (not expected — the environment advertises a pre-installed Chromium).
- **Why the guard did not fire**: `browser.py`'s docstring says its whole reason
  for existing is that a *previous* hardcoded-layout version silently stopped
  matching after Playwright changed its unpack layout, and that CI's grep-based
  guard caught it but was non-blocking. Asking Playwright for its own path
  removed the layout guess but not the failure mode: the answer can still point
  at a build the machine does not have, and the result is still a silent skip.
  CI is unaffected (its `browser-tests` job installs the matching build and
  fails if the skip guard triggers) — this bites local and remote dev
  environments, which is where most of this repo's work happens.

### BUG-024 — `ruff check .` is red on `main` from dead scratch scripts
- **Status**: fixed 2026-08-11 · **Severity**: breaks · **SPEC**: A49
- **Symptom**: `python3 -m ruff check .` reports 25 findings (22 auto-fixable):
  unused imports, `E741` ambiguous `l`, `E402` late import. CI's `lint` job is a
  declared merge gate, so it is red for every PR regardless of the PR's content.
- **Root cause**: one-off migration/patch scripts were committed at the repo
  root and never removed: `apply_phase1_phase2.py`, `db_patch.py`,
  `db_patch2.py`, `db_patch3.py`, `fix_patch.py`, `inject.py`, `inject2.py`,
  `inject3.py`, `phase1.py`, `phase2.py`, `refactor_db_1.py`,
  `refactor_db_2.py`, `rewrite_queries.py`, plus `tests/run_blobs.py` and
  `tests/run_blobs_debug.py`. Nothing in the package imports any of them; the
  only cross-reference is `fix_patch.py` naming its siblings.
- **Blast radius**: no product behaviour — but a permanently red gate is
  indistinguishable from a newly red gate, so it hides real lint regressions.
  All of `src/driverdna/` and the real test files pass cleanly.
- **How it was caught**: running `ruff check .` before committing A49, per
  AGENTS.md's command list.
- **Fix**: all fifteen deleted (owner-directed). They are one-shot source
  rewriters — each opens `src/driverdna/db.py`, runs string replacements and
  writes it back — left over from the identity/`users` phase work and the
  Postgres move (A23). Their output has been in `db.py` for months, so the
  scripts were both dead and misleading: a reader could mistake them for a
  supported migration path. Auto-fixing the imports instead was rejected for
  exactly that reason — it would have left dead code lint-clean and still dead.
  Verified before removal: no module imports any of them (the only
  cross-references were `fix_patch.py` naming its siblings, and the English
  word "inject" in unrelated prose). After: `ruff check .` passes repo-wide for
  the first time, and the suite is unchanged at 993 passed / 16 skipped.
- **Worth noting**: this had been red long enough that a permanently-red gate
  read as normal. That is the actual cost — BUG-023 (a genuine regression on
  `main`) sat in the same CI run and was nearly dismissed as environmental.

### BUG-023 — `main` merged red: an endpoint field with no test update
- **Status**: fixed 2026-08-11 · **Severity**: breaks · **SPEC**: A49 (found during)
- **Symptom**: `tests/test_auth_api.py::test_status_reports_whether_auth_is_required_and_met`
  failed on `main` and on every branch cut from it.
- **Root cause**: commit `4414117` ("add Garage61 import to upload view", PR #21)
  added `garage61_linked` to `GET /api/auth/status` (`ui/api.py:891`) without
  updating the test's exact-equality assertion. The endpoint change is correct;
  only the assertion was stale.
- **Fix**: added `"garage61_linked": False` to all three expected dicts. The
  assertion keeps its exact-equality form — the strong version that caught this
  in the first place — rather than being relaxed to a subset check.
- **Blast radius**: no product behaviour. The cost was to trust: a red suite on
  `main` trains everyone to treat red as background noise, which is exactly what
  AGENTS.md's "never assume a failure is synthetic" rule exists to prevent. It
  was very nearly written off here as "branch is behind main" — `git rev-list
  --count HEAD..origin/main` returned 0, which disproved that in one command.
- **How it was missed**: nothing enforces the checks. AGENTS.md already records
  that the PR-to-`main` rule is convention-only (a Ruleset was blocked by a
  paid-plan restriction on private repos), so a red `pytest` job does not block
  a merge. This is the first entry where that gap actually cost something.
- **Related, still open**: `ruff check .` is also red on `main` — 25 findings,
  all in dead root-level scratch scripts (`apply_phase1_phase2.py`, `db_patch*.py`,
  `inject*.py`, `phase1.py`, `phase2.py`, `refactor_db_*.py`, `rewrite_queries.py`,
  `tests/run_blobs*.py`), which are referenced only by each other. Untouched
  here: deleting fifteen tracked files is an owner call, not a side effect of a
  sync change. Filed as **BUG-024**.

### BUG-022 — A towed lap's trace duration is used as if it were a lap time
- **Status**: fixed (2026-08-14, A50) · **Severity**: silent-wrong · **Found**: 2026-08-11 (A49),
  **scope corrected the same day** after owner input — see "The first filing was
  wrong" below.
- **Symptom**: a lap that ends early — the driver crashes, calls a virtual tow,
  and is returned to the pits — carries a `duration_s` of however long the
  *trace* ran. Nothing checks completeness before treating that as a lap time,
  so the towed lap becomes the cohort's fastest and every real lap renders as
  slower than a lap that was never completed.
- **Measured on real fixture telemetry** (`Garage_61_HKWPXX.csv`, truncated to
  40% to simulate a tow):

  | | `duration_s` | `lap_dist` span | corners found |
  |---|---|---|---|
  | complete | 171.25 s | 1.000 | 14 |
  | towed at 40% | **68.50 s** | 0.414 | 4 |

  `min(duration_s)` across that two-lap cohort becomes 68.50 s, so the genuine
  lap renders at **+102.75 s**.
- **Root cause**: `report/payload.py:183-186` computes `lap_delta_s` against
  `min(duration_s)` over every self lap with no completeness filter, and
  `references_section` (`payload.py:149`) feeds the same unfiltered `duration_s`
  into `reference_envelope`, so a towed *reference* lap sets a bogus "best".
  `duration_s` is `n_samples / SAMPLE_RATE_HZ` (`parser.py:348`) — trace length,
  which equals lap time only when the lap is complete.
- **Blast radius**: whole-lap figures only — `lap_durations_s`, `lap_delta_s`,
  and the reference envelope. Zero on the committed fixtures (all complete), so
  no artifact moves. The exposure is the owner's production store, and it grows
  precisely as incident capture succeeds.
- **Not the per-corner layer, which is correct by construction.** The segmenter
  finds only corners actually present in the trace (4 vs 14 above), so an
  incomplete lap contributes *fewer valid* observations, never fabricated ones.
  Phase times, metrics, the Driver Model and trend are unaffected.
- **The first filing was wrong, and how.** This was originally filed as
  "`INCOMPLETE_LAP` is flagged and never read → partial laps are measured as if
  complete", with a blast radius of "baselines, vs-self ranking, the Driver Model
  and trend". The *premise* is accurate — the flag genuinely is raised at
  `parser.py:328` and consumed nowhere — but the consequence was **inferred from
  that fact rather than checked**, and checking disproves it. The unread flag is
  a real loose end; it is not the defect. Same failure the repo already has a
  standing lesson for (A28: a capability claim needs a source, not an inference;
  A25: an unverified guess presented as observed).
- **Product intent, owner-stated (2026-08-11), now on the record**: an incomplete
  lap is **wanted**. A lap that ends in a tow is the incident record — "measure
  the driver, not the lap" (A19). Any fix here must keep ingesting and measuring
  these laps; excluding them would delete exactly the evidence the incidents
  subsystem exists to capture. That also retires the original entry's proposed
  next step of gating measurement on `INCOMPLETE_LAP` — it would have been the
  wrong fix, and would have thrown away real data.
- **Fix (2026-08-14, SPEC.md A50)**: `INCOMPLETE_LAP`-flagged laps are excluded
  from the lap-time comparison only. `lap_delta_s` is computed from
  `min(duration_s)` of complete laps; an incomplete lap's entry is `null`.
  `lap_incomplete` boolean array added to the cohort payload (parallel to
  `lap_ids`). Reference envelope filters incomplete reference laps. The HTML
  line chart excludes them. SPA renders "incomplete" chip and "—" delta.
  `PAYLOAD_VERSION` 7→8 (additive field + type change). Per-corner measurement
  unchanged — incomplete laps still contribute their valid corners. Number-neutral
  on committed fixtures (all complete). Pinned by
  `test_incomplete_lap_excluded_from_lap_time_comparison`.
- **How it was caught**: not by a test — by the owner saying they *wanted*
  incomplete laps, which forced the original filing to be re-examined and the
  mechanism actually measured. Worth recording: the entry read as authoritative
  while resting on an inference nobody had run.

### BUG-021 — The methodology-id guard did not see hook-referenced ids
- **Status**: fixed 2026-08-09 · **Severity**: silent-wrong
- **Symptom**: `test_every_jsx_methodology_id_reference_exists` matched only
  `<Methodology id="...">`. Ids reached through `useMethodologyText("...")`
  were invisible to it — the four in `SourceLegend`, plus every
  `incident.*` id — so a typo in one would render as **nothing** in the
  browser with the whole suite still green. That is precisely the failure the
  test's own docstring says it exists to prevent.
- **Root cause**: the guard was written when `<Methodology>` was the only way
  to name an id. `useMethodologyText` was extracted later as a public hook
  (for `IncidentCard`'s inline empathy line) and the guard was never widened
  to follow it. A46 then added four more references through the hook.
- **Blast radius**: no live typo — all eleven hook-referenced ids resolve. The
  exposure was the missing guard, not a wrong string on screen.
- **How it was caught**: reading the test to confirm a claim before writing it
  into `CLAUDE.md`. Nothing failed; the gap was only visible in the regex.
- **Fix**: the pattern matches both forms, and an assertion pins that the hook
  form is still reachable so the guard cannot silently narrow again.
  Template-literal ids (`incident.${cls}`) *cannot* be checked statically, so
  two new tests cover them dynamically instead: every classification
  `classify.py` can emit has an `incident.<cls>` explanation, and empathy text
  exists for exactly the mechanisms the engine names a cause for — the
  deliberate absence on `unclassified`/`external` is now pinned as a decision
  rather than looking like an oversight.
- **Lesson**: a guard is only as wide as the syntax it happened to be written
  against. When you add a second way to do the thing a test protects, widen
  the test in the same commit.

### BUG-020 — Committed artifacts could drift from what the code regenerates
- **Status**: fixed 2026-08-09 · **Severity**: silent-wrong · **SPEC**: A46 (found), fix in `tests/test_artifact_freshness.py`
- **Symptom**: `docs/coaching-report.md`, `driver.*` and
  `gr86-spa-francorchamps.*` sat stale for days across two merges. They are
  committed as regression anchors and read as current, by humans and agents.
- **Root cause**: A42 (`coach-onto-v2` CV renormalization) and A43 (census in
  the driver payload) each changed numbers those files contain without
  regenerating them. Nothing failed when they drifted.
- **Blast radius**: anyone reading a committed report got pre-A42 consistency
  numbers. The A46 session initially misread the staleness as its own
  regression and had to regenerate on a clean checkout to prove otherwise —
  the cost of the missing guard was paid in doubt, not just wrong data.
- **How it was caught**: by hand, during A46's number-neutrality check.
- **Fix**: `tests/test_artifact_freshness.py` regenerates all fourteen
  committed artifacts from `tests/fixtures/` into a temp dir and
  byte-compares. One shared fixture import, ~8 s, no secrets or browser.
  A failure names the first differing line and quotes the exact regeneration
  command. Three things make it more than a green tick:
  - `test_the_guard_covers_every_committed_docs_report` fails if a new
    `docs/*-report.md` is committed without being added to the table — the
    same drift, one level up.
  - `test_the_guard_would_catch_a_stale_artifact` mutates one digit of a real
    artifact and asserts rejection (the
    `test_crawler_would_catch_an_invented_number` precedent).
  - Proven end-to-end before commit by changing a real engine string
    (`PHASE_LABELS["exit"]`) and confirming it named exactly the three
    affected artifacts, then reverting.
- **Verified, not assumed, before adopting a strict byte-compare**: all
  fourteen regenerate byte-identical under both CI matrix versions (3.11 and
  3.12) and across two numpy majors. If it ever fails for a platform reason
  — a numpy release moving a last decimal, or a platform divergence (BUG-019's
  ARM64 premise was falsified; the VM is x86_64) —
  that is a finding, not noise. Investigate; never loosen it to go green.
- **Found while building the guard**: `driverdna corners` prints the
  fixtures directory it was handed into its own report header, so
  `docs/corners-report.md` is **cwd-dependent** — only the documented
  invocation from the repo root reproduces the committed bytes. The test now
  pins that invocation. Not otherwise fixed: relativising the header would
  itself change a committed artifact, which belongs in its own change.

### BUG-019 — Test failures on the Oracle VM (originally filed as ARM64 divergence)
- **Status**: closed-premise-falsified (2026-08-17) · **Severity**: was "breaks" · **Found**: 2026-08-08
- **Original symptom**: `pytest` on the Oracle VM showed `F` markers at roughly
  15%, 31% and 38% of the run. Same commit green on x86 CI. Tracebacks were
  never captured. The VM was recorded as "Ampere A1 ARM64" (STATUS.md, commit
  152f291), and the bug was filed as an architecture-dependent float/collation
  divergence.
- **What the 2026-08-16 diagnostic found**: the VM at `147.5.99.21` is
  **x86_64** (E2.1.Micro, ~960 MB RAM, no swap), not ARM64. `uname -m` returns
  `x86_64`. The ARM64 premise was never verified and is false.
- **Re-run results** (commit `216df3b`, 7 batches, all 70 test files): **944
  passed, 42 skipped, 1 failed.** The single failure
  (`test_auth_api::test_status_reports_whether_auth_is_required_and_met`) is a
  code-test mismatch from PR #21 (BUG-023, already fixed on main) — not
  platform-specific. The 42 skips are Postgres (16) and Chromium (26), expected
  per AGENTS.md.
- **Leading hypothesis for the original failures**: OOM. The VM has ~960 MB
  total, no swap. Running the full suite in one shot (as the original session
  did) crashed the VM — SSH and ping became unreachable, requiring a hard reboot
  from the Oracle Cloud console. An OOM crash mid-run would produce scattered
  failures at arbitrary positions. A deterministic float or collation divergence
  does not heal on its own; OOM is exactly the kind of thing that appears once
  and not the next time. The journal (`journalctl -k | grep -i "out of memory"`)
  showed no records, but the VM was hard-rebooted and journald may have been
  volatile at the time (persistent storage was added by PR #26, after the
  original 2026-08-08 session).
- **Bearing on BUG-018**: same date, same machine, same session. If pytest OOMs
  the VM, the DriverDNA service goes unreachable and Cloudflare returns 1033 —
  matching BUG-018's symptom exactly. This may be the reproduction BUG-018's
  entry said it needed, though the evidence is circumstantial (no journal
  survived).
- **How it was caught**: running the suite on the deployed machine.
- **How it was missed**: the architecture claim was written as fact (STATUS.md)
  without verification, then read as fact for a week. A diagnostic guide
  (BUG-019-ARM64-GUIDE.md) with five failure categories and 80-bit-x87 reasoning
  was merged to main (PR #27) built entirely on that unverified claim.
- **Artifacts superseded**: `docs/BUG-019-ARM64-GUIDE.md` is marked superseded
  — its categories, reasoning, and commands assume ARM64 and do not apply.

### BUG-018 — Service unreachable on the Oracle VM (Cloudflare 1033)
- **Status**: closed-undiagnosed (2026-08-15) · **Severity**: breaks · **Found**: 2026-08-08
- **Symptom**: `driver-dna.com` returns Cloudflare error 1033. Persisted after
  a service restart following `pip install .[dev]` against the live venv.
- **Root cause**: never established. The journal was not captured before the
  service recovered (systemd's volatile default drops logs on reboot). Two real
  bugs were found in the same triage session — BUG-026 (SSE heartbeat: the
  proxied connection died during silent compute phases) and BUG-027 (expired
  Garage61 token surfaced as a raw traceback) — but neither is a 1033. The
  leading candidate remains the `pip install` shifting a dependency or the A41
  interlock refusing a start on a missing/stale `DRIVERDNA_SESSION_SECRET`, but
  that is an inference, not a diagnosis.
- **2026-08-17 update (BUG-019 diagnostic)**: a third candidate emerged. The VM
  is an E2.1.Micro with ~960 MB RAM and no swap (not the 12 GB Ampere A1 it was
  recorded as). Running the full test suite on this machine in the BUG-019
  diagnostic session crashed it — SSH and ping became unreachable, requiring a
  hard reboot from the Oracle Cloud console. Same date, same machine, same
  session as BUG-018: if `pip install .[dev]` plus `pytest` exhausted memory, the
  DriverDNA service would go down and Cloudflare would return 1033. This is
  consistent but circumstantial — `journalctl -k | grep -i "out of memory"`
  returned nothing, likely because the journal was volatile at the time
  (persistent storage shipped in PR #26, after the 2026-08-08 session).
- **Blast radius**: the deployed instrument was down. Local and test paths
  unaffected. The outage was transient — the service recovered, likely on the
  next `Restart=always` cycle or the next reboot.
- **How it was caught**: owner-visible outage.
- **How it was missed**: journald defaults to volatile storage on most
  distributions. A crash-loop or a refused start leaves no trace after the next
  reboot. Persistent journal storage is now documented in DEPLOY-RUNBOOK.md
  Part G and shipped as `deploy/journald-driverdna.conf`.
- **Why closed without a root cause**: the evidence is gone (no journal), the
  service is up, and the two real bugs found in the same triage are both fixed.
  Reopening requires a reproduction or a fresh journal capture.

### BUG-017 — A detector's per-lap rationale was printed as the corner's figure
- **Status**: fixed 2026-08-09 · **Severity**: silent-wrong · **SPEC**: A46
- **Root cause**: `vs_principle_findings` built its description as
  `f"...{rationale}"` where `rationale = rows[0]["rationale"]` — the **first
  triggering lap's** value. "3.63 s with neither pedal" read as the corner's
  characteristic, not one observation's.
- **Fix**: description is a summary; the rationale moved to
  `details["rationale"]` and renders behind the evidence disclosure, labelled
  as one lap.
- **How it was caught**: reading the string while rewriting it for
  readability. No test asserted anything about it, and none could have — the
  sentence was true, just about the wrong scope.

### BUG-016 — Postgres blob roots collided on the URL's last path segment
- **Status**: fixed 2026-08-06 · **Severity**: data-loss · **SPEC**: A45
- **Root cause**: `default_blob_root` keyed a DSN's blob directory on the last
  URL path segment. Two projects whose path ends `/postgres` — the Supabase
  default — shared one blob root.
- **Fix**: key on `SHA-256(DSN)[:16]`.
- **How it was caught**: source review, not a failure. Lower urgency after
  Supabase was retired, but live in the Postgres backend either way.

### BUG-015 — Google sign-in did not invalidate a prior session
- **Status**: fixed 2026-08-06 · **Severity**: security · **SPEC**: A45
- **Root cause**: `google_callback` did not bump `session_epoch` for existing
  users; the password login path always did. An old cookie stayed valid.
- **How it was caught**: comparing the two auth paths against each other.

### BUG-014 — `--db ""` silently opened an evaporating temp database
- **Status**: fixed 2026-08-05 · **Severity**: silent-wrong · **SPEC**: A41
- **Root cause**: an unset deploy secret passed `--db ""`, which SQLite
  accepts as "private temporary database". Every write went to a store that
  vanished on restart.
- **Blast radius**: presented as a sign-in bounce. **Four prior sessions tried
  to fix it by editing auth code** — the auth layer was innocent.
- **Fix**: `resolve_store("")` raises; the ephemeral session-secret fallback
  is retired and the interlock fails closed; `/health` reports `store`/`auth`.
- **How it was caught**: a session that stopped editing the suspected
  component and read the actual deploy configuration.
- **Lesson**: a symptom in layer A is not evidence of a bug in layer A.

### BUG-013 — Reference laps defined the driver's own corner geometry
- **Status**: fixed 2026-08-03 · **Severity**: silent-wrong · **SPEC**: A34
- **Root cause**: role isolation was enforced in the measurement layer but not
  in the **coordinate system** those measurements are taken in. Three paths
  wrote reference geometry into the corner map: founding (first lap in a
  cohort builds the map, role unchecked), admission (reference laps counted
  toward `min_laps_for_admission` and fed the new centroid), and rebuild
  (A22's refreeze read tables that did not even join `laps`).
- **Blast radius**, measured on the real GT4 cohort: **11 of 14 corners moved**
  (largest 46.94 m), 11 of 14 windows differed, **154 of 191 phase times
  changed** by up to 1.57 s.
- **How it was missed**: `test_reference_import_perturbs_gap_sections_only`
  existed, passed, and **was pinned one layer above the break** — its
  synthetic reference lap matched existing corners, so the admission path
  never ran and it never rebuilt. An audit for an unfiltered `JOIN laps`
  also missed it, because the offending queries did not join `laps` at all.
- **How it was caught**: the owner supplied real reference laps, so the
  vs-reference path ran on real data for the first time.

### BUG-012 — Upload endpoint hardcoded `driver="owner"` regardless of role
- **Status**: fixed 2026-08-03 · **Severity**: silent-wrong · **SPEC**: A39
- **Root cause**: `POST /api/laps/upload` stamped every upload as the owner,
  so a reference lap imported through the browser lost its contributor
  identity.
- **How it was caught**: building R2, which made the `driver` column
  load-bearing for the first time.

### BUG-011 — Coach token ceiling silently starved the thinking-model provider
- **Status**: fixed 2026-08-02 · **Severity**: breaks · **SPEC**: A38
- **Root cause**: `coach.max_tokens` defaulted to 4000, spent on reasoning
  before any output existed. Two prompt ambiguities in the coach system prompt
  were also hit reliably (`coach-v2`→`coach-v3`, wording only).
- **How it was caught**: **a real live API run.** Every provider test is
  mocked by policy, and mocks cannot surface a token ceiling. Nothing else
  would have found this.

### BUG-010 — Every deployed `/api` route was unauthenticated
- **Status**: fixed 2026-07-27 · **Severity**: security · **SPEC**: A31
- **Root cause**: DEPLOY-SPEC track H1 (single-driver auth) was adopted
  2026-07-26 and never built, while the Cloud Run deploy shipped anyway. The
  live service was protected by nothing but
  `--no-allow-unauthenticated`.
- **Fix**: one app-level FastAPI dependency guarding every route, plus a
  done-criterion test that enumerates `app.routes` so a future endpoint is
  guarded by default.
- **How it was caught**: reconciling what the deploy spec said was done
  against what was actually in the code.

### BUG-009 — A negative capability claim was an inference presented as fact
- **Status**: fixed 2026-07-27 · **Severity**: silent-wrong · **SPEC**: A28
- **Root cause**: M0b concluded `/laps` caps at ~1 saved lap per driver per
  cohort. The census was accurate; the conclusion was not — it was `group`'s
  default (`driver` = PB per driver; `group=none` = all laps). The wrong
  premise silently shaped three later decisions.
- **How it was caught**: reading `https://garage61.net/api/openapi/v1.json` —
  the spec the "unreachable" JS developer portal fetches for itself, its URL a
  plain string in the SPA bundle.
- **Lesson, standing**: when a docs site will not render, read its client
  before declaring the documentation unavailable; a negative capability claim
  needs a source, not a probe inference.

### BUG-008 — Cohort labels drift between `sync` and manual import
- **Status**: fixed (detection only) 2026-07-26 · **Severity**: silent-wrong · **SPEC**: A27
- **Root cause**: `sync` labels a track `"Name (Variant)"` from the API;
  manual import uses the filename's bare name. Doing both splits one cohort in
  two, silently halving the evidence behind every baseline, trend and
  consistency number.
- **Fix**: `cohorts.find_label_drift` flags it in `history` and at the end of
  `import`. **Reported, never auto-merged** — the right label is not derivable
  from the strings, and cohort keys are load-bearing for evidence IDs.
- **How it was caught**: reasoning about what happens when both ingest paths
  are used on one car/track.

### BUG-007 — Re-download suffix assumed a space that was never observed
- **Status**: fixed 2026-07-26 · **Severity**: breaks · **SPEC**: A24 → A25
- **Root cause**: A24 stripped a browser re-download's `" (1)"` assuming a
  leading space. The owner's next real Windows re-download produced
  `...(1).csv` with **no space**, and the parser rejected it — the same error
  A24 existed to close.
- **How it was caught**: the owner hit it.
- **Lesson**: A24 itself warned against unverified guesses presented as
  observations, and then made one. Only the no-space spelling is confirmed
  against a real file.

### BUG-006 — Two silent-corruption risks in the Postgres move
- **Status**: fixed 2026-07-26 · **Severity**: silent-wrong · **SPEC**: A23
- **Root cause**: (a) Postgres `REAL` is float4 and would have **truncated
  every metric**; (b) Supabase's `en_US.UTF-8` collation would have
  **reordered every report**.
- **Fix**: `REAL`→`DOUBLE PRECISION`, and every text column `COLLATE "C"`.
  Equivalence is tested, not claimed: the same corpus in either backend
  produces byte-identical artifacts.
- **How it was caught**: reading the dialect differences before trusting them.
  Neither would have failed loudly. Four further latent bugs were found on the
  same pass.

### BUG-005 — `rebuild-map` destroyed recoverable phase times
- **Status**: fixed 2026-07-26 · **Severity**: data-loss · **SPEC**: A26
- **Root cause**: after blobs moved to local disk, an unreadable trace meant
  either "evicted here" (gone) or "imported on another machine" (intact
  there). `rebuild_cohort_map` treated both as eviction: `delete_phase_times`
  plus a report blaming retention.
- **Fix**: eviction writes a tombstone in the **blob store** (per-machine, not
  a DB column — the store may be shared); a pre-flight raises
  `RawTracesUnavailable` before touching anything.
- **How it was caught**: reasoning about the multi-machine case A23 had just
  created.

### BUG-004 — `same_lap_twice` pooled CVs across metric types
- **Status**: fixed 2026-08-06 · **Severity**: silent-wrong · **SPEC**: A42
- **Root cause**: the same defect as BUG-003, one layer down, in
  `coaching/engine.py`'s gate. Five "% lap" metrics with tiny natural CVs
  diluted one "count" metric's genuine signal under a flat mean.
- **How it was caught**: BUG-003 was flagged at the time as probably recurring
  here. It did.

### BUG-003 — `consistency` scoring pooled CVs across metric types
- **Status**: fixed 2026-07-21 · **Severity**: silent-wrong · **SPEC**: A21
- **Root cause**: a "% lap" metric's naturally tiny CV (~0.007) against a
  "count" metric's naturally huge one (~0.99), flat-averaged — so the pooled
  figure tracked which metric types a corner had, not how consistent the
  driver was.
- **Blast radius**: `consistency` 5.1 → 34.3; `commitment`, inflated the
  *other* way by the same mechanism, 96.5 → 56.1. `dm-v1` → `dm-v2`.
- **How it was caught**: investigating a "Known v1 limitation" note — **whose
  own stated diagnosis was wrong.** The note blamed cross-cohort raw-magnitude
  pooling; each CV was already per-cohort. Fixing the documented cause would
  have changed nothing.
- **Lesson**: a recorded diagnosis is a hypothesis, not a finding.

### BUG-002 — ConfigStore's TOML writer emitted invalid TOML for dict values
- **Status**: fixed 2026-07-21 · **Severity**: breaks · **SPEC**: A21
- **Root cause**: the hand-rolled writer had no dict-value branch and fell
  through to Python `repr()`.
- **How it was caught**: incidentally — A21 introduced the first dict-valued
  config field, so the path had never executed.

### BUG-001 — One incident lap inflated vs-self opportunity
- **Status**: fixed 2026-07-21 · **Severity**: silent-wrong · **SPEC**: A18
- **Root cause**: `vs_self_findings` screened outliers out of the *baseline*
  but not out of the fast/slow tercile split, so a single spin manufactured a
  phantom "opportunity" — ~2.5× at one corner.
- **Fix**: reuse `baseline()`'s own median±k·MAD fence at the same
  per-corner-phase granularity, before the split. The raw observation still
  counts in `n` and `evidence_ids`; only the computed figures exclude it.
- **How it was caught**: the **Spa blind acceptance test** on 11 real,
  independent laps. The same run also retracted the spec's original ground
  truth, which had never been engine-corroborated on any dataset.
- **Lesson**: this is the entry that justifies the whole practice of running
  the instrument blind against real laps.

---

## Patterns worth not repeating

Read as a set, the entries above cluster:

1. **The guard was pinned one layer above the break** (BUG-013, and BUG-017 in
   a softer form). A passing test proves what it asserts, not what it is named
   after. When a guarantee spans layers, test it at the lowest one.
2. **A recorded diagnosis got trusted as a finding** (BUG-003, BUG-009,
   BUG-007). This repo's docs are unusually good, which makes their occasional
   wrong claims unusually dangerous. Re-derive before fixing.
3. **Mocks cannot find what only reality has** (BUG-011, BUG-001, BUG-007).
   The provider tests are mocked by policy and should stay so — but "all
   green" and "it works" are different claims.
4. **A symptom's location is not the bug's location** (BUG-014). Four sessions
   edited auth code for a database-configuration bug.
5. **Adopted-but-not-built is a live exposure** (BUG-010, BUG-020, and the
   whole BUG-031..033 cluster). A decision in a spec does not defend anything.
6. **A spec's own gate is not a gate until someone writes it** (BUG-036, and
   therefore BUG-031/029/030). `docs/ACCOUNTS-SPEC.md` named the test that
   would have caught all three, named the hazard one of them realises, and was
   right about both. The design work was done and the verification work was
   not — so the partitioning *looked* finished, and the suite stayed green
   because nothing asked it the question. When a spec names a gate, the gate is
   part of the deliverable, not a follow-up.
7. **Documentation drift is a defect, with a blast radius** (BUG-031..033, all
   found in one audit). Three weeks of documents contradicted A32 while the
   code moved on, so each new session re-derived the wrong mental model —
   "personal instrument for one driver" — and none of them looked for tenant
   bugs. `docs/ACCOUNTS-SPEC.md:37-56` predicted exactly this and specified the
   reconciling edits; skipping them cost more than writing them would have.
