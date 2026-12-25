"""ReportBuilder: Markdown + JSON + self-contained static HTML (M4).

All three render from the same deterministic payload (report/payload.py) —
the JSON report IS the payload. HTML is one self-contained file per cohort
plus a rolling driver.html: inline CSS, inline hand-rolled SVG charts
(cumulative loss by phase, loss by class, lap trend). No server, no external
assets, no build step, no timestamps.

Styling (U4, 2026-07-21): mirrors `ui/tokens.json`, the SPA's single visual
source of truth (UI-SPEC.md, "Design language and tokens" — "consumed by
both [surfaces]"). `_TOKENS` below is that mirror, made explicit because a
static HTML file has no JS runtime to import the JSON at render time (the
SPA's `main.jsx` does the equivalent by injecting each color as a CSS custom
property); `tests/test_report.py` asserts `_TOKENS` matches `ui/tokens.json`
byte-for-byte so the two surfaces can't silently drift. Declared as CSS
custom properties in one `:root` block so both the stylesheet and the
inline SVG (`fill="var(--dim)"` etc. — a standard SVG presentation-attribute
capability) reference the same names. Fonts name IBM Plex first, same as
the SPA, but the files themselves are not bundled into reports (SPA-only,
owner decision 2026-07-21) — an unavailable named font just falls through
to the next stack entry, so this stays fully offline and self-contained.
"""

from __future__ import annotations

import html
from typing import Any

from driverdna.attribution.ranker import PHASE_LABELS
from driverdna.coaching.engine import GAP_BANDS
from driverdna.coaching.ontology import strength_tendency_line, tendency_line
from driverdna.model.taxonomy import FUNDAMENTALS

#: Foundations first, higher-order skills after — the Driver Model pyramid's
#: own fixed order (ui/src/views/model.jsx's ORDER). Fixed, so the reading
#: order never implies a ranking that moved with the data.
FUNDAMENTAL_ORDER = (
    "braking", "rotation", "corner_exit",
    "commitment", "consistency", "vehicle_management", "vision",
)

# Mirrors ui/tokens.json exactly — kept in sync by test_report.py.
_TOKENS = {
    "base": "#101318", "panel": "#171B22", "raised": "#1F242D", "line": "#2A303A",
    "text": "#E8EAED", "dim": "#8C93A0", "best": "#B48CFF", "ok": "#3ECF8E",
    "warn": "#E8A13C", "bad": "#E5484D", "accent": "#6EA8D8",
    # v3 chrome-only accent (SPEC.md A35): never a measurement, so the
    # static reports have no legitimate use for it yet — present purely so
    # this dict stays byte-identical to ui/tokens.json's `color` group.
    "chrome": "#3FC7DE",
    "mono": "'IBM Plex Mono', ui-monospace, 'SF Mono', 'Cascadia Mono', Menlo, Consolas, monospace",
    "sans": "'IBM Plex Sans', -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', sans-serif",
    # v2 display face (structure labels only) — used since A48 for the
    # fundamental section headings, the same role it plays in the SPA. The
    # font files themselves stay SPA-only, so an unavailable named family just
    # falls through this stack and the report stays self-contained.
    "display": "'IBM Plex Sans Condensed', 'Roboto Condensed', 'Archivo Narrow', 'Arial Narrow', var(--sans)",
}

# The SPA's own default chart-bar fill (app.css `.lossrow .bar i`) — one
# non-semantic data color, not itself a design token, kept identical here
# so bar/line charts read the same on both surfaces (UI-SPEC: "share one
# appearance"). The single largest bar highlights in `--warn`, mirroring
# `.lossrow.max .bar i` — direction, not alarm (color grammar rule 1).
_DATA_COLOR = "#46566B"

_CSS = ("""
:root {{
  --base: {base}; --panel: {panel}; --raised: {raised}; --line: {line};
  --text: {text}; --dim: {dim}; --best: {best}; --ok: {ok};
  --warn: {warn}; --bad: {bad}; --accent: {accent};
  --mono: {mono}; --sans: {sans}; --display: {display};
}}
body {{
  font-family: var(--sans); max-width: 60rem; margin: 2rem auto; padding: 0 1rem;
  background: var(--base); color: var(--text); line-height: 1.45;
}}
h1, h2, h3 {{ line-height: 1.2; }}
a {{ color: var(--accent); }}
table {{ border-collapse: collapse; margin: 0.75rem 0; font-size: 0.9rem;
         width: 100%; font-variant-numeric: tabular-nums; }}
th, td {{ border-top: 1px solid var(--line); padding: 0.4rem 0.55rem; text-align: left; }}
th {{ border-top: 0; color: var(--dim); font-weight: 500; font-size: 0.72rem;
      letter-spacing: 0.08em; text-transform: uppercase; }}
.suppressed {{ color: var(--dim); }}
.tag {{ font-size: 0.68rem; letter-spacing: 0.08em; text-transform: uppercase;
        color: var(--dim); border: 1px solid var(--line); border-radius: 2px;
        padding: 0.05rem 0.4rem; margin-right: 0.4rem; background: var(--raised); }}
/* A48: a fundamental reads as a section landmark here too, and its racing
   takeaway sits above the measurements — the SPA's "lens rule", within what a
   scriptless single file can do. Neutral ink only: a fundamental is never
   colour-coded, so its identity can't be mistaken for a verdict. */
h3.fgroup {{ font-family: var(--display); text-transform: uppercase;
             letter-spacing: 0.08em; font-size: 1.2rem; margin: 2rem 0 0.5rem;
             padding-left: 0.8rem; border-left: 3px solid var(--dim); }}
.lede {{ padding-left: 0.85rem; border-left: 3px solid var(--line);
         max-width: 42rem; margin: 0 0 0.9rem; }}
.lede .say {{ font-size: 1.02rem; font-weight: 500; margin: 0; }}
.lede .why {{ color: var(--dim); font-size: 0.88rem; margin: 0.35rem 0 0; }}
.lede .drill {{ font-size: 0.88rem; margin: 0.5rem 0 0; }}
.none {{ color: var(--dim); font-size: 0.88rem; }}
svg {{ max-width: 100%; height: auto; }}
svg text {{ fill: var(--dim); font-family: var(--mono); }}
.caveat {{ background: var(--raised); border-left: 3px solid var(--warn);
           padding: 0.5rem 0.8rem; margin: 0.5rem 0; color: var(--text); }}
""".strip()).format(**_TOKENS)


def _bar_chart(title: str, data: list[tuple[str, float]], unit: str = "s") -> str:
    if not data:
        return ""
    width, bar_h, gap, label_w = 640, 26, 8, 130
    peak = max(abs(v) for _, v in data) or 1.0
    max_abs = max(abs(v) for _, v in data)
    rows = []
    for i, (label, value) in enumerate(data):
        y = i * (bar_h + gap)
        w = max(1.0, abs(value) / peak * (width - label_w - 90))
        fill = "var(--warn)" if abs(value) == max_abs else _DATA_COLOR
        rows.append(
            f'<text x="{label_w - 8}" y="{y + bar_h * 0.7:.0f}" '
            f'text-anchor="end" font-size="12">{html.escape(label)}</text>'
            f'<rect x="{label_w}" y="{y}" width="{w:.1f}" height="{bar_h}" '
            f'fill="{fill}"/>'
            f'<text x="{label_w + w + 6:.1f}" y="{y + bar_h * 0.7:.0f}" '
            f'font-size="12">{value:.3f} {unit}</text>'
        )
    height = len(data) * (bar_h + gap)
    return (
        f"<h3>{html.escape(title)}</h3>"
        f'<svg viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="{html.escape(title)}">' + "".join(rows) + "</svg>"
    )


def _line_chart(title: str, values: list[float], unit: str = "s") -> str:
    if len(values) < 2:
        return ""
    width, height, pad = 640, 200, 40
    lo, hi = min(values), max(values)
    span = (hi - lo) or 1.0
    pts = []
    for i, v in enumerate(values):
        x = pad + i * (width - 2 * pad) / (len(values) - 1)
        y = height - pad - (v - lo) / span * (height - 2 * pad)
        pts.append(f"{x:.1f},{y:.1f}")
    return (
        f"<h3>{html.escape(title)}</h3>"
        f'<svg viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="{html.escape(title)}">'
        f'<polyline fill="none" stroke="{_DATA_COLOR}" stroke-width="2" '
        f'points="{" ".join(pts)}"/>'
        f'<text x="{pad}" y="{height - 8}" font-size="11">first lap</text>'
        f'<text x="{width - pad}" y="{height - 8}" text-anchor="end" '
        f'font-size="11">latest lap</text>'
        f'<text x="8" y="{pad}" font-size="11">{hi:.2f} {unit}</text>'
        f'<text x="8" y="{height - pad}" font-size="11">{lo:.2f} {unit}</text>'
        "</svg>"
    )


def _coaching_ledes(coaching: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    """Each fundamental's lede coaching principle: the headline first, then
    `secondary` in the engine's own ranked order (A48).

    This mirrors `ui/src/views/shared.jsx`'s `FundamentalSections` exactly, and
    deliberately reads the same two payload fields in the same order rather
    than a third precomputed one — `tests/test_report.py` anchors both surfaces
    to the payload's own `headline`, so the two cannot silently start leding
    with different principles.
    """
    if not coaching:
        return {}
    ranked = ([coaching["headline"]] if coaching.get("headline") else []) + list(
        coaching.get("secondary") or []
    )
    ledes: dict[str, dict[str, Any]] = {}
    for candidate in ranked:
        ledes.setdefault(candidate.get("fundamental") or "_other", candidate)
    return ledes


def _by_fundamental(
    findings: list[dict[str, Any]],
    coaching: dict[str, Any] | None = None,
) -> list[tuple[str, str, list[dict[str, Any]]]]:
    """(id, label, findings) grouped by racing fundamental, in the pyramid's
    fixed order (A46) — the same order model.jsx renders, so the two surfaces
    agree.

    Grouping is presentation only: each finding keeps its own source tag and
    its own arithmetic (SPEC decision 3), and no group carries a combined
    figure. A finding with no fundamental — impossible today, but a taxonomy
    gap tomorrow — lands in a stated "Other" group rather than vanishing.

    A fundamental the engine can coach but has no *shown* finding for still
    gets its section (A48). On the real fixture cohort that is `consistency`:
    a major signal at sixteen corners with nothing clearing the finding gates.
    The SPA has always rendered that group; a report that dropped it would be
    hiding the loudest thing the engine has to say about this driver.
    """
    groups: dict[str, list[dict[str, Any]]] = {}
    for f in findings:
        groups.setdefault(f.get("fundamental") or "_other", []).append(f)
    for fid in _coaching_ledes(coaching):
        groups.setdefault(fid, [])
    ordered = [fid for fid in FUNDAMENTAL_ORDER if fid in groups]
    ordered += sorted(k for k in groups if k not in FUNDAMENTAL_ORDER)
    return [
        (fid, FUNDAMENTALS[fid].label if fid in FUNDAMENTALS else "Other", groups[fid])
        for fid in ordered
    ]


def _coaching_lede_md(lede: dict[str, Any] | None) -> list[str]:
    """A fundamental's racing takeaway, above its measurements (A48).

    Every word is `coaching/ontology.py`'s, verbatim — the report composes no
    sentence of its own, exactly as the SPA doesn't. The drill rides along
    because it is written practice the driver could otherwise only ever see on
    the single headline principle.
    """
    if not lede or not lede.get("coaching_expression"):
        return []
    lines = [f"> **{lede['coaching_expression']}**", ">"]
    lines.append(f"> {lede['driving_principle']}")
    if lede.get("drill"):
        lines += [">", f"> _Try this:_ {lede['drill']}"]
    return lines + [""]


def _coaching_lede_html(lede: dict[str, Any] | None) -> str:
    """The Markdown lede's HTML twin — same words, same order, styled to echo
    the SPA's lens rule within a static file's means (a left rule and the
    fundamental named in the display face; no script, no external asset)."""
    if not lede or not lede.get("coaching_expression"):
        return ""
    parts = [
        "<div class='lede'>",
        f"<p class='say'>{html.escape(lede['coaching_expression'])}</p>",
        f"<p class='why'>{html.escape(lede['driving_principle'])}</p>",
    ]
    if lede.get("drill"):
        parts.append(
            f"<p class='drill'><b>Try this:</b> {html.escape(lede['drill'])}</p>"
        )
    return "".join(parts) + "</div>"


def _findings_rows_md(findings: list[dict[str, Any]]) -> list[str]:
    lines = [
        "| source | finding | s | n | spread | evidence |",
        "|---|---|---|---|---|---|",
    ]
    for f in findings:
        seconds = "—" if f["seconds"] is None else f"{f['seconds']:.3f}"
        spread = "—" if f["spread"] is None else f"{f['spread']:.3f}"
        evidence = f"{len(f['evidence_ids'])} refs"
        lines.append(
            f"| {f['source']} | {f['description']} | {seconds} | {f['n']} "
            f"| {spread} | {evidence} |"
        )
    return lines


def _format_lap_time(seconds: float) -> str:
    """m:ss.mmm — the only lap-time format the reports print."""
    total_ms = round(seconds * 1000)
    minutes, rem_ms = divmod(total_ms, 60000)
    return f"{minutes}:{rem_ms // 1000:02d}.{rem_ms % 1000:03d}"


def _summary_sentences(payload: dict[str, Any]) -> list[str]:
    """Plain-English summary sentences for the cohort report's top.

    Presentation only: every value comes from the payload itself — lap
    counts, durations, cumulative loss, shown vs-reference gaps, the
    coaching headline. Nothing is measured here, nothing is invented:
    a missing piece is stated as missing, never filled in.
    """
    c = payload["cohort"]
    durations = c.get("lap_durations_s") or []
    incomplete = c.get("lap_incomplete") or [False] * len(durations)
    pitlane = c.get("lap_pitlane") or [False] * len(durations)
    complete = [
        d
        for d, inc, pit in zip(durations, incomplete, pitlane, strict=True)
        if not inc and not pit
    ]
    if c.get("n_sessions"):
        scope = f"{c['n_laps']} laps across {c['n_sessions']} sessions"
    else:
        scope = f"{c['n_laps']} laps (no session metadata)"
    first = f"{scope} at {c['car']} @ {c['track']}."
    if complete:
        first += f" Best lap {_format_lap_time(min(complete))}."
    else:
        first += " No complete laps recorded."
    sentences = [first]
    loss = payload.get("cumulative_loss") or {}
    by_phase = loss.get("by_phase") or {}
    if by_phase:
        phase, value = max(by_phase.items(), key=lambda kv: kv[1])
        sentences.append(
            f"Most of the typical loss sits in the "
            f"{PHASE_LABELS.get(phase, phase)} phase ({value:.3f} s/lap)."
        )
    by_class = loss.get("by_class") or {}
    if by_class:
        cls, value = max(by_class.items(), key=lambda kv: kv[1])
        sentences.append(
            f"{cls.capitalize()} corners carry the largest share "
            f"({value:.3f} s/lap)."
        )
    gaps = [
        f for f in payload.get("findings") or []
        if f.get("source") == "vs-reference" and f.get("shown")
        and f.get("kind") == "gap"
    ]
    if gaps:
        biggest = max(
            gaps, key=lambda f: (f.get("details") or {}).get("gap_median_s", 0.0)
        )
        details = biggest.get("details") or {}
        phase = PHASE_LABELS.get(biggest.get("phase"), biggest.get("phase"))
        sentences.append(
            "Against the reference laps, the biggest typical gap is "
            f"{biggest['corner_id']} {phase} "
            f"({details.get('gap_median_s', 0.0):+.3f} s)."
        )
    else:
        sentences.append("There is no reference comparison for this cohort.")
    return sentences


def _summary_headline(payload: dict[str, Any]) -> str | None:
    coaching = payload.get("coaching") or {}
    return (coaching.get("headline") or {}).get("coaching_expression")


def _summary_block_md(payload: dict[str, Any]) -> list[str]:
    """The Summary section's Markdown lines, ending with a blank line."""
    sentences = _summary_sentences(payload)
    lines = [sentences[0], ""]
    if len(sentences) > 1:
        lines += [" ".join(sentences[1:]), ""]
    headline = _summary_headline(payload)
    if headline:
        lines += [f"> **{headline}**", ""]
    return lines


def _summary_block_html(payload: dict[str, Any]) -> str:
    """The Summary section's HTML — same sentences, same order as Markdown."""
    sentences = _summary_sentences(payload)
    parts = [f"<p>{html.escape(sentences[0])}</p>"]
    if len(sentences) > 1:
        parts.append(f"<p>{html.escape(' '.join(sentences[1:]))}</p>")
    headline = _summary_headline(payload)
    if headline:
        parts.append(
            "<div class='lede'>"
            f"<p class='say'>{html.escape(headline)}</p></div>"
        )
    return "".join(parts)


def render_cohort_markdown(payload: dict[str, Any]) -> str:
    c = payload["cohort"]
    lines = [
        f"# DriverDNA report — {c['driver']} / {c['car']} @ {c['track']}",
        "",
        f"Laps: {c['n_laps']} · sessions: {c['n_sessions']} · payload v"
        f"{payload['payload_version']}. Grouped by racing fundamental; "
        "sources are never blended, and every finding keeps its own source "
        "tag, N, spread, and evidence IDs.",
        "",
        "## Summary",
        "",
    ]
    lines += _summary_block_md(payload)
    lines += ["## Findings", ""]
    shown = [f for f in payload["findings"] if f["shown"] and not f.get("annotation")]
    annotated = [f for f in payload["findings"] if f["shown"] and f.get("annotation")]
    suppressed = [f for f in payload["findings"] if not f["shown"]]
    ledes = _coaching_ledes(payload.get("coaching"))
    groups = _by_fundamental(shown, payload.get("coaching"))
    if groups:
        for fid, label, group in groups:
            lines += [f"### {label}", ""]
            lines += _coaching_lede_md(ledes.get(fid))
            if group:
                lines += _findings_rows_md(group) + [""]
            else:
                lines += ["_No finding clears the evidence gates here yet._", ""]
    else:
        lines.append(
            "No findings pass the confidence gates yet — insufficient data "
            "is the honest state, not a failure. Import more laps."
        )
    if annotated:
        lines += ["", "### Acknowledged / intentional (by you — measurement kept)", ""]
        for f in annotated:
            a = f["annotation"]
            note = f" — {a['note']}" if a.get("note") else ""
            lines.append(f"- {f['description']} ({a['status']}{note})")
    lines += ["", f"Suppressed findings: {len(suppressed)} (each with its "
              "stated reason — see the JSON report for the full list).", ""]

    loss = payload["cumulative_loss"]
    if loss["by_phase"]:
        lines += ["## Cumulative typical loss (s/lap vs robust baseline)", ""]
        lines += ["| by phase | s |", "|---|---|"] + [
            f"| {k} | {v:.3f} |" for k, v in sorted(loss["by_phase"].items())
        ] + [""]
        lines += ["| by class | s |", "|---|---|"] + [
            f"| {k} | {v:.3f} |" for k, v in sorted(loss["by_class"].items())
        ] + [""]

    lines += ["## Corner map", "", "| corner | class | apex (% lap) |", "|---|---|---|"]
    for corner in payload["corner_map"]:
        lines.append(
            f"| {corner['corner_id']} | {corner['class'] or 'unclassified'} "
            f"| {corner['apex_pct']:.1f} |"
        )
    lines += [
        "",
        "## Data quality",
        "",
        f"Flag counts: {payload['quality']['flag_counts'] or 'none'} · laps "
        f"with flags: {payload['quality']['n_laps_flagged']}/{c['n_laps']}",
        "",
        "## Not measured (never inferred)",
        "",
    ]
    lines += [f"- {u}" for u in payload["unavailable_fundamentals"]]
    lines += ["", "## Caveats", ""]
    lines += [f"- {v}" for v in payload["caveats"]]
    return "\n".join(lines) + "\n"


def render_cohort_html(payload: dict[str, Any]) -> str:
    c = payload["cohort"]
    shown = [f for f in payload["findings"] if f["shown"]]
    suppressed = [f for f in payload["findings"] if not f["shown"]]
    loss = payload["cumulative_loss"]

    parts = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'>",
        f"<title>DriverDNA — {html.escape(c['car'])} @ {html.escape(c['track'])}</title>",
        f"<style>{_CSS}</style></head><body>",
        f"<h1>DriverDNA — {html.escape(c['driver'])} / "
        f"{html.escape(c['car'])} @ {html.escape(c['track'])}</h1>",
        f"<p>Laps: {c['n_laps']} · sessions: {c['n_sessions']} · payload "
        f"v{payload['payload_version']}. Grouped by racing fundamental; "
        "sources are never blended.</p>",
        "<h2>Summary</h2>",
        _summary_block_html(payload),
        "<h2>Findings</h2>",
    ]
    ledes = _coaching_ledes(payload.get("coaching"))
    groups = _by_fundamental(shown, payload.get("coaching"))
    if groups:
        for fid, label, group in groups:
            parts.append(f"<h3 class='fgroup'>{html.escape(label)}</h3>")
            parts.append(_coaching_lede_html(ledes.get(fid)))
            if not group:
                parts.append("<p class='none'>No finding clears the evidence "
                             "gates here yet.</p>")
                continue
            parts.append("<table><tr><th>source</th><th>finding</th><th>s</th>"
                         "<th>n</th><th>spread</th><th>evidence</th></tr>")
            for f in group:
                seconds = "—" if f["seconds"] is None else f"{f['seconds']:.3f}"
                spread = "—" if f["spread"] is None else f"{f['spread']:.3f}"
                parts.append(
                    f"<tr><td><span class='tag'>{f['source']}</span></td>"
                    f"<td>{html.escape(f['description'])}</td><td>{seconds}</td>"
                    f"<td>{f['n']}</td><td>{spread}</td>"
                    f"<td>{len(f['evidence_ids'])} refs</td></tr>"
                )
            parts.append("</table>")
    else:
        parts.append(
            "<p class='caveat'>No findings pass the confidence gates yet — "
            "insufficient data is the honest state. Import more laps.</p>"
        )
    # Suppressed findings keep their exact stated reasons, one click away
    # rather than absent (A46) — <details> is inert markup, so the report
    # stays a single self-contained file with no script.
    if suppressed:
        parts.append(
            f"<details><summary>{len(suppressed)} findings not shown yet — "
            "evidence gates</summary><table><tr><th>source</th>"
            "<th>finding</th><th>reason</th></tr>"
        )
        for f in suppressed:
            parts.append(
                f"<tr class='suppressed'><td><span class='tag'>{f['source']}"
                f"</span></td><td>{html.escape(f['description'])}</td>"
                f"<td>{html.escape(f['gate_reason'] or '')}</td></tr>"
            )
        parts.append("</table></details>")

    if loss["by_phase"]:
        parts.append(_bar_chart(
            "Cumulative typical loss by phase (s/lap)",
            sorted(loss["by_phase"].items()),
        ))
        parts.append(_bar_chart(
            "Cumulative typical loss by corner class (s/lap)",
            sorted(loss["by_class"].items()),
        ))
    chart_durations = [
        d for d, inc, pit in zip(
            c["lap_durations_s"],
            c.get("lap_incomplete", [False] * len(c["lap_durations_s"])),
            c.get("lap_pitlane", [False] * len(c["lap_durations_s"])),
            strict=True,
        )
        if not inc and not pit
    ] or c["lap_durations_s"]
    parts.append(_line_chart(
        "Lap time trend (imported order)", chart_durations
    ))

    parts.append("<h2>Corner map</h2><table><tr><th>corner</th><th>class</th>"
                 "<th>apex (% lap)</th></tr>")
    for corner in payload["corner_map"]:
        parts.append(
            f"<tr><td>{corner['corner_id']}</td>"
            f"<td>{corner['class'] or 'unclassified'}</td>"
            f"<td>{corner['apex_pct']:.1f}</td></tr>"
        )
    parts.append("</table>")

    parts.append("<h2>Not measured (never inferred)</h2><ul>")
    parts += [f"<li>{html.escape(u)}</li>" for u in payload["unavailable_fundamentals"]]
    parts.append("</ul><h2>Caveats</h2>")
    parts += [f"<div class='caveat'>{html.escape(v)}</div>" for v in payload["caveats"]]
    parts.append("</body></html>")
    return "".join(parts)


def _reading_md(reading: dict[str, Any] | None) -> list[str]:
    """A51's reading, mirrored into the static report — the SPA and the
    report must not read as two different products."""
    if not reading:
        return []
    lines = ["", "## Where you stand", ""]
    if not reading.get("strongest"):
        return lines + [f"_{reading.get('verdict_reason', 'no verdict yet')}._", ""]
    for label, key in (("Strongest", "strongest"), ("Weakest", "weakest")):
        e = reading[key]
        lines.append(
            f"- **{label}: {e['fundamental'].replace('_', ' ')}** — {e['score']:.1f} "
            f"(confidence {e['confidence']:.2f}, {e['evidence_count']} laps)"
        )
        if e.get("basis_reason"):
            lines.append(f"    - {e['basis_reason']}")
    lines += [
        "",
        f"_{reading['separation_points']:.1f} points apart. Ranked within this "
        "driver only — never against other drivers, and never against an "
        "absolute standard. Only measured fundamentals can take a verdict "
        "slot._",
        "",
    ]
    return lines


def _tendency_line(pattern: dict[str, Any]) -> str | None:
    """The pattern's era sentence, or None when the annotation states
    nothing. The words are the ontology's (`coaching/ontology.py`'s
    tendency_line); this only reduces the pattern's own instances to
    their loudest gap band and the corner count at it — data reduction,
    not wording. A59 adds the band two eras ago (improving/regression)
    and the clearing streak (resolved) from the persisted row."""
    if pattern.get("tendency_state") is None:
        return None
    bands = [i.get("gap_band") for i in pattern.get("instances") or []]
    bands = [b for b in bands if b in GAP_BANDS]
    current_band = (
        max(bands, key=GAP_BANDS.index) if bands else None
    )
    return tendency_line(
        state=pattern["tendency_state"],
        eras_fired=pattern["eras_fired"],
        eras_total=pattern["eras_total"],
        current_band=current_band,
        current_band_corners=(
            sum(1 for b in bands if b == current_band) if current_band else 0
        ),
        band_before=pattern.get("band_before"),
        clearing_streak=pattern.get("clearing_streak") or 0,
    )


def _strength_tendency_line(pattern: dict[str, Any]) -> str | None:
    """A59: a strength's era sentence, or None when the annotation
    states nothing. Strengths carry no band, so no reduction is needed
    — the ontology's sentence takes the era counts directly."""
    if pattern.get("tendency_state") is None:
        return None
    return strength_tendency_line(
        state=pattern["tendency_state"],
        eras_fired=pattern["eras_fired"],
        eras_total=pattern["eras_total"],
    )


def _coaching_rollup_md(rollup: dict[str, Any] | None) -> list[str]:
    if not rollup or not rollup.get("patterns"):
        return []
    shown = [p for p in rollup["patterns"] if p["shown"]]
    suppressed = [p for p in rollup["patterns"] if not p["shown"]]
    lines = ["", "## Work on this everywhere (cross-track patterns)", ""]
    if not shown:
        lines.append(
            f"_No pattern yet appears at {rollup['min_tracks']} or more tracks._"
        )
    for p in shown:
        lines.append(
            f"- **{p['coaching_expression']}** — {p['fundamental'].replace('_', ' ')}, "
            f"{p['n_tracks']} tracks, {p['n_instances']} corners"
        )
        if p.get("drill"):
            lines.append(f"    - _Try this:_ {p['drill']}")
        line = _tendency_line(p)
        if line:
            lines.append(f"    - _Tendency:_ {line}")
        if p.get("tendency_variant"):
            lines.append(f"    - _History:_ {p['tendency_variant']}")
        if p.get("drill_followup"):
            lines.append(f"    - _Next step:_ {p['drill_followup']}")
    strengths = [s for s in (rollup.get("strengths") or []) if s["shown"]]
    if strengths:
        lines += ["", "### Holding up across tracks", ""]
        for s in strengths:
            lines.append(
                f"- {s['strength_expression']} — {s['n_tracks']} tracks, "
                f"{s['n_instances']} corners"
            )
            line = _strength_tendency_line(s)
            if line:
                lines.append(f"    - _Tendency:_ {line}")
    if suppressed:
        lines += ["", f"{len(suppressed)} pattern(s) seen at one track only:", ""]
        for p in suppressed:
            lines.append(f"- {p['coaching_principle_id']} — {p['gate_reason']}")
    lines.append("")
    return lines


def render_driver_markdown(payload: dict[str, Any]) -> str:
    lines = ["# DriverDNA — driver rollup", ""]
    for c in payload["cohorts"]:
        lines.append(
            f"- {c['driver']} / {c['car']} @ {c['track']}: {c['n_laps']} laps, "
            f"{c['n_sessions']} sessions"
        )
    lines += _reading_md((payload.get("driver_model") or {}).get("reading"))
    lines += _coaching_rollup_md(payload.get("coaching_rollup"))
    lines += ["", "## Cross-track rollups (within car, within class)", "",
              "| car | class | loss s/lap | tracks | status |", "|---|---|---|---|---|"]
    for r in payload["cross_track_rollups"]:
        status = "shown" if r["shown"] else f"suppressed — {r['gate_reason']}"
        lines.append(
            f"| {r['car']} | {r['class']} | {r['loss_s']:.3f} | {r['n_tracks']} "
            f"| {status} |"
        )
    lines += ["", f"_{payload['note']}._", ""]
    return "\n".join(lines)


def render_driver_html(payload: dict[str, Any]) -> str:
    parts = [
        "<!DOCTYPE html><html><head><meta charset='utf-8'>",
        "<title>DriverDNA — driver rollup</title>",
        f"<style>{_CSS}</style></head><body><h1>DriverDNA — driver rollup</h1><ul>",
    ]
    for c in payload["cohorts"]:
        parts.append(
            f"<li>{html.escape(c['driver'])} / {html.escape(c['car'])} @ "
            f"{html.escape(c['track'])}: {c['n_laps']} laps</li>"
        )
    parts.append("</ul>")

    reading = (payload.get("driver_model") or {}).get("reading")
    if reading:
        parts.append("<h2>Where you stand</h2>")
        if reading.get("strongest"):
            parts.append("<ul>")
            for label, key in (("Strongest", "strongest"), ("Weakest", "weakest")):
                e = reading[key]
                basis = (
                    f"<br><small>{html.escape(e['basis_reason'])}</small>"
                    if e.get("basis_reason") else ""
                )
                parts.append(
                    f"<li><b>{label}: "
                    f"{html.escape(e['fundamental'].replace('_', ' '))}</b> — "
                    f"{e['score']:.1f} (confidence {e['confidence']:.2f}, "
                    f"{e['evidence_count']} laps){basis}</li>"
                )
            parts.append(
                f"</ul><p><em>{reading['separation_points']:.1f} points apart. "
                "Ranked within this driver only — never against other drivers, "
                "and never against an absolute standard. Only measured "
                "fundamentals can take a verdict slot.</em></p>"
            )
        else:
            parts.append(
                f"<p><em>{html.escape(reading.get('verdict_reason') or '')}</em></p>"
            )

    rollup = payload.get("coaching_rollup")
    if rollup and rollup.get("patterns"):
        parts.append("<h2>Work on this everywhere (cross-track patterns)</h2><ul>")
        shown = [p for p in rollup["patterns"] if p["shown"]]
        if not shown:
            parts.append(
                f"<li><em>No pattern yet appears at {rollup['min_tracks']} or "
                "more tracks.</em></li>"
            )
        for p in shown:
            drill = (
                f"<br><small><b>Try this:</b> {html.escape(p['drill'])}</small>"
                if p.get("drill") else ""
            )
            line = _tendency_line(p)
            tendency = (
                f"<br><small><b>Tendency:</b> {html.escape(line)}</small>"
                if line else ""
            )
            variant = (
                f"<br><small><b>History:</b> "
                f"{html.escape(p['tendency_variant'])}</small>"
                if p.get("tendency_variant") else ""
            )
            followup = (
                f"<br><small><b>Next step:</b> "
                f"{html.escape(p['drill_followup'])}</small>"
                if p.get("drill_followup") else ""
            )
            parts.append(
                f"<li><b>{html.escape(p['coaching_expression'])}</b> — "
                f"{html.escape(p['fundamental'].replace('_', ' '))}, "
                f"{p['n_tracks']} tracks, {p['n_instances']} corners"
                f"{drill}{tendency}{variant}{followup}</li>"
            )
        parts.append("</ul>")
        strengths = [s for s in (rollup.get("strengths") or []) if s["shown"]]
        if strengths:
            parts.append("<h3>Holding up across tracks</h3><ul>")
            for s in strengths:
                line = _strength_tendency_line(s)
                tendency = (
                    f"<br><small><b>Tendency:</b> {html.escape(line)}</small>"
                    if line else ""
                )
                parts.append(
                    f"<li>{html.escape(s['strength_expression'])} — "
                    f"{s['n_tracks']} tracks, {s['n_instances']} corners"
                    f"{tendency}</li>"
                )
            parts.append("</ul>")

    parts.append("<h2>Cross-track rollups (within car, within class)</h2>")
    shown = [(f"{r['car']} · {r['class']}", r["loss_s"])
             for r in payload["cross_track_rollups"] if r["shown"]]
    if shown:
        parts.append(_bar_chart("Loss by car and class (s/lap)", shown))
    parts.append("<table><tr><th>car</th><th>class</th><th>loss s/lap</th>"
                 "<th>tracks</th><th>status</th></tr>")
    for r in payload["cross_track_rollups"]:
        status = "shown" if r["shown"] else html.escape(f"suppressed — {r['gate_reason']}")
        parts.append(
            f"<tr><td>{html.escape(r['car'])}</td><td>{r['class']}</td>"
            f"<td>{r['loss_s']:.3f}</td><td>{r['n_tracks']}</td><td>{status}</td></tr>"
        )
    parts.append(f"</table><p><em>{html.escape(payload['note'])}</em></p></body></html>")
    return "".join(parts)
