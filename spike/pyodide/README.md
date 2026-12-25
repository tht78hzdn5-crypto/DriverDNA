# Pyodide spike harness (issue #107, step 2)

Measures whether the DriverDNA engine can run on Ben's iPhone in Safari
via Pyodide (CPython on WebAssembly), against the kill criteria set in
#107 before starting:

- Cold start (interpreter + numpy + engine import) over ~5 s: kill.
- Cohort run over ~60 s: kill.
- Any numeric difference from desktop: kill.

## What runs

`payload.py` is shared verbatim between desktop and phone: parse ->
segment -> corner metrics -> detectors over the 12 committed fixture
laps (168 corners), SHA-256 checksum over rounded results. Desktop
reference: `expected.json`, regenerate with
`.venv/bin/python spike/pyodide/run_desktop.py` from the repo root.

The browser page fetches the 11 engine modules it needs from `src/`
and the fixtures from `tests/fixtures/`, writes them into Pyodide's
in-memory filesystem, and times each stage. No live DB, no private
data, nothing shipped in the package.

## Import blockers found

The analysis path (parser, segmenter, signals, technique, detectors)
imports numpy plus stdlib only, with one exception: `driverdna.config`
imports pydantic. Everything else heavy is outside this path: typer
(CLI), FastAPI (UI), sqlite3 (db.py; Pyodide ships it but the spike
does not need it), provider SDKs (lazy).

Pydantic handling: the harness first tries real pydantic via micropip
(pydantic-core publishes PyEmscripten wheels; Pyodide also bundles a
build). If that fails it falls back to `pydantic_stub.py`, a minimal
BaseModel/Field/ConfigDict/model_validator stub with no validation,
and says so on screen. Verified on desktop 2026-12-25: stub and real
pydantic produce the identical checksum, because config defaults are
the shipped defaults either way. Which path the phone took is part of
the measurement; a stub-only pass still validates engine speed and
numbers, and leaves the real-pydantic question for the app build.

## How Ben runs it

Serve the repo root on the LAN (the page fetches `src/` and
`tests/fixtures/` relative to itself):

PowerShell, from the repo root:

```powershell
python -m http.server 8000
```

Then on the iPhone, same Wi-Fi, open
`http://<PC-LAN-IP>:8000/spike/pyodide/` in Safari and tap
**Run measurement** once. Wait for `DONE`. Report every line:
stage times, cold start total, cohort run, checksum match/mismatch,
pydantic mode, heap line, userAgent. A screenshot is enough.

First run downloads Pyodide + numpy from the jsDelivr CDN (pinned
v0.29.0); Safari may cache for later runs, so note whether it was the
first run. iOS notes: single-threaded (no SharedArrayBuffer without
COOP/COEP headers, not needed here), WASM memory is the ceiling to
watch if it errors, `performance.memory` is usually absent on Safari
and the page says so rather than guessing.

## Verified here vs only on the phone

Verified on desktop: payload checksum with real pydantic and with the
stub (identical), JS syntax, fixture/module lists against the repo.
Only the iPhone can verify: actual cold start, cohort run time,
micropip pydantic install on iOS Safari, WASM memory headroom.
