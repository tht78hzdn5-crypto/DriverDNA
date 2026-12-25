"""BUG-032a: `ConfigStore.revert` had no owner filter, and
`GET /api/config/history` returned every user's rows. Either was enough
for one authenticated caller to reach into another user's config: revert
by guessing (or leaking) a small integer `change_pk`; read by asking.

`config_history` had carried `owner_user_pk` since migration 009 — the
audit trail *looked* per-user while the reads did not, which is worse
than plainly global (the write side spelled out an isolation guarantee
the read side did not honour). Pinned here (SPEC.md A53).

Scope: BUG-032**a** (missing owner filter) plus, since A68, the
BUG-032**b** per-user redesign pins at the bottom of this file. An
`apply()` through the served API now writes only the caller's override
row; the instance TOML is defaults and is never written per-user.

Runs at the HTTP layer (not just the ConfigStore layer), because the
attack shape is a user posting an integer at a URL, and the fix has to
hold together across `config.py` (the store) and `ui/api.py` (the
history endpoint).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from driverdna.db import Database
from driverdna.ui.api import create_app
from driverdna.ui.auth import hash_password


SECRET = "config-tenancy-test-secret-passphrase-long-enough"
ALICE_EMAIL, ALICE_PW = "alice@example.com", "alice-not-bob-password"
BOB_EMAIL, BOB_PW = "bob@example.com", "bob-not-alice-password"

# A safe, boring config key with a known default and a valid range.
# `detectors.max_corrections` is used by test_api.py's config tests too,
# so the write path is proven to work.
CFG_KEY = "detectors.max_corrections"
CFG_ORIG = 1
CFG_NEW = 3


def _seed_two_users(db_path: Path) -> None:
    with Database.open(db_path) as db:
        with db.conn:
            db.conn.execute(
                "INSERT INTO users (email, password_hash) VALUES (?, ?)",
                (ALICE_EMAIL, hash_password(ALICE_PW)),
            )
            db.conn.execute(
                "INSERT INTO users (email, password_hash) VALUES (?, ?)",
                (BOB_EMAIL, hash_password(BOB_PW)),
            )


@pytest.fixture
def two_user_app(tmp_path):
    db_path = tmp_path / "config-tenancy.db"
    config_path = tmp_path / "cfg.toml"  # starts absent; apply() creates it
    _seed_two_users(db_path)
    app = create_app(db_path, config_path, session_secret=SECRET)
    return {
        "app": app, "db_path": db_path, "config_path": config_path,
    }


def _login(app, email: str, password: str) -> TestClient:
    c = TestClient(app)
    r = c.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return c


def _apply(client: TestClient) -> int:
    """Apply `CFG_KEY: CFG_ORIG -> CFG_NEW` as the current user; return the
    change_pk of the created history row."""
    r = client.post("/api/config/propose", json={"key": CFG_KEY, "new_value": CFG_NEW})
    assert r.status_code == 200, r.text
    proposal = r.json()
    r = client.post("/api/config/apply", json={"proposal": proposal})
    assert r.status_code == 200, r.text
    return int(r.json()["change_pk"])


def test_bob_cannot_revert_alices_config_change(two_user_app):
    """The BUG-032a pinning test. Alice applies a change; Bob POSTs to
    /api/config/revert/{alice_change_pk}. Bob's request must be refused
    — not silently succeed and rewrite the TOML back to Alice's old
    value. Any status in [400, 500) is acceptable; the fix chose 404
    (matches an unknown-change_pk, so the endpoint does not confirm the
    change exists)."""
    alice = _login(two_user_app["app"], ALICE_EMAIL, ALICE_PW)
    bob = _login(two_user_app["app"], BOB_EMAIL, BOB_PW)

    alice_change_pk = _apply(alice)
    # A68: Alice's apply wrote her override row, not the instance TOML.
    assert alice.get("/api/config").json()[CFG_KEY]["value"] == CFG_NEW
    toml_after_alice = (
        two_user_app["config_path"].read_text(encoding="utf-8")
        if two_user_app["config_path"].exists() else None
    )

    r = bob.post(f"/api/config/revert/{alice_change_pk}")
    assert 400 <= r.status_code < 500, (
        f"Bob's revert on Alice's change_pk must be refused; got "
        f"{r.status_code}: {r.text}"
    )

    # Bob's revert must not have rewritten anything: Alice's effective
    # value stands and the instance TOML is untouched.
    assert alice.get("/api/config").json()[CFG_KEY]["value"] == CFG_NEW
    toml_now = (
        two_user_app["config_path"].read_text(encoding="utf-8")
        if two_user_app["config_path"].exists() else None
    )
    assert toml_now == toml_after_alice


def test_bob_cannot_read_alices_config_history(two_user_app):
    """`GET /api/config/history` returned every user's rows. Alice's key,
    values, source and note (her own words about her own change) were
    visible to every authenticated caller."""
    alice = _login(two_user_app["app"], ALICE_EMAIL, ALICE_PW)
    bob = _login(two_user_app["app"], BOB_EMAIL, BOB_PW)

    _apply(alice)

    r = bob.get("/api/config/history")
    assert r.status_code == 200, r.text
    rows = r.json()
    # Bob has made no changes of his own, so the list must be empty for him.
    assert rows == [], (
        f"GET /api/config/history returned Alice's rows to Bob: {rows}"
    )

    # And Alice still sees her own.
    r = alice.get("/api/config/history")
    assert r.status_code == 200
    assert len(r.json()) == 1
    assert r.json()[0]["key"] == CFG_KEY


def test_alice_can_revert_her_own_change(two_user_app):
    """Regression guard: the fix must not break the legitimate path.
    Alice applies then reverts her own change — her effective config
    returns to the instance default (A68: override row, not TOML)."""
    alice = _login(two_user_app["app"], ALICE_EMAIL, ALICE_PW)
    alice_pk = _apply(alice)
    assert alice.get("/api/config").json()[CFG_KEY]["value"] == CFG_NEW

    r = alice.post(f"/api/config/revert/{alice_pk}")
    assert r.status_code == 200, r.text
    revert_row = r.json()
    assert revert_row["key"] == CFG_KEY
    got = alice.get("/api/config").json()[CFG_KEY]["value"]
    assert got == CFG_ORIG, f"revert did not restore {CFG_KEY}: got {got!r}"


# --- BUG-032b: per-user config (SPEC A68) ---------------------------------
# Alice's apply must change Alice's effective config only: Bob still reads
# the instance default, the instance TOML is untouched, and Bob's own
# apply does not move Alice. Secret-shaped and instance-operational keys
# are rejected, never stored per-user.


def test_alices_apply_does_not_change_bobs_config_or_the_toml(two_user_app):
    alice = _login(two_user_app["app"], ALICE_EMAIL, ALICE_PW)
    bob = _login(two_user_app["app"], BOB_EMAIL, BOB_PW)
    _apply(alice)

    assert alice.get("/api/config").json()[CFG_KEY]["value"] == CFG_NEW
    assert bob.get("/api/config").json()[CFG_KEY]["value"] == CFG_ORIG
    # The instance TOML is the defaults layer; a per-user apply never
    # writes it (it did not exist before, and still must not carry CFG_NEW).
    cfg_path = two_user_app["config_path"]
    if cfg_path.exists():
        from driverdna.config import config_snapshot, load_config
        assert config_snapshot(load_config(cfg_path))[CFG_KEY] == CFG_ORIG


def test_bobs_apply_does_not_change_alices_config(two_user_app):
    alice = _login(two_user_app["app"], ALICE_EMAIL, ALICE_PW)
    bob = _login(two_user_app["app"], BOB_EMAIL, BOB_PW)
    _apply(alice)
    r = bob.post(
        "/api/config/propose", json={"key": CFG_KEY, "new_value": 2}
    )
    assert r.status_code == 200, r.text
    r = bob.post("/api/config/apply", json={"proposal": r.json()})
    assert r.status_code == 200, r.text

    assert bob.get("/api/config").json()[CFG_KEY]["value"] == 2
    assert alice.get("/api/config").json()[CFG_KEY]["value"] == CFG_NEW


def test_no_overrides_means_instance_config_byte_identical(two_user_app):
    """Fallback identity: with no per-user overrides, every user's
    /api/config equals the instance snapshot exactly."""
    from driverdna.config import config_snapshot, load_config

    alice = _login(two_user_app["app"], ALICE_EMAIL, ALICE_PW)
    expected = config_snapshot(load_config(two_user_app["config_path"]))
    got = {
        k: v["value"] for k, v in alice.get("/api/config").json().items()
    }
    assert got == expected


def test_secret_shaped_and_instance_keys_rejected(two_user_app):
    alice = _login(two_user_app["app"], ALICE_EMAIL, ALICE_PW)
    for key, value in [
        ("coach.api_key", "sk-whatever"),
        ("sync.garage61_token", "tok"),
        ("auth.session_ttl_hours", 1),
        ("api.max_upload_mb", 1),
        ("sync.max_cohorts", -1),  # out of range (ge=0)
    ]:
        r = alice.post(
            "/api/config/propose", json={"key": key, "new_value": value}
        )
        assert r.status_code == 422, (key, r.status_code, r.text)


def test_measurements_carry_effective_config_fingerprint(tmp_path):
    """A53/A68 mandatory mitigation: stored observations name the
    config that produced them. A user's override changes their
    fingerprint; another user on instance defaults keeps the default
    fingerprint — engine isolation at the measurement layer."""
    from driverdna.config import (
        ConfigStore, DriverDNAConfig, config_fingerprint, load_config,
    )
    from driverdna.pipeline import import_lap_file

    fixtures = Path(__file__).parent / "fixtures"
    lap_file = sorted(fixtures.glob("Garage_61_*.csv"))[0]
    cfg_path = tmp_path / "cfg.toml"

    fingerprints = {}
    for user_pk, override in [(1, None), (2, 3)]:
        db_path = tmp_path / f"u{user_pk}.db"
        with Database.open(db_path, user_pk=user_pk) as db:
            if user_pk == 2:
                with db.conn:
                    db.conn.execute(
                        "INSERT INTO users (email, password_hash) "
                        "VALUES ('u2@example.com', 'x')"
                    )
            store = ConfigStore(cfg_path, db, per_user=True)
            if override is not None:
                store.apply(
                    store.propose(CFG_KEY, override), source="test"
                )
            config = store.current()
            import_lap_file(
                db, lap_file, driver="d", car="GR86",
                track="Spa-Francorchamps", config=config,
                canonical_config=load_config(cfg_path),
            )
            rows = db.conn.execute(
                "SELECT DISTINCT config_fingerprint FROM corner_observations"
            ).fetchall()
            assert len(rows) == 1
            fingerprints[user_pk] = rows[0]["config_fingerprint"]
            assert fingerprints[user_pk] == config_fingerprint(config)

    assert fingerprints[1] == config_fingerprint(DriverDNAConfig())
    assert fingerprints[2] != fingerprints[1]


def test_reference_lap_measured_under_canonical_config(tmp_path):
    """A53 carve-out: a reference lap imported by a user with overrides
    is measured under the canonical instance config, and its stored
    fingerprint says so."""
    from driverdna.config import (
        ConfigStore, DriverDNAConfig, config_fingerprint, load_config,
    )
    from driverdna.pipeline import import_lap_file

    fixtures = Path(__file__).parent / "fixtures"
    self_file = sorted(fixtures.glob("Garage_61_*.csv"))[0]
    ref_file = fixtures / "spa-blind-2026-07" / "Garage_61_60GBCK.csv"
    cfg_path = tmp_path / "cfg.toml"
    with Database.open(tmp_path / "ref.db", user_pk=1) as db:
        store = ConfigStore(cfg_path, db, per_user=True)
        store.apply(store.propose(CFG_KEY, 3), source="test")
        config = store.current()
        canonical = load_config(cfg_path)
        import_lap_file(
            db, self_file, driver="d", car="GR86",
            track="Spa-Francorchamps", config=config,
            canonical_config=canonical,
        )
        import_lap_file(
            db, ref_file, driver="teammate", car="GR86",
            track="Spa-Francorchamps", role="reference", config=config,
            canonical_config=canonical,
        )
        ref_fps = {
            r["config_fingerprint"]
            for r in db.conn.execute(
                "SELECT o.config_fingerprint FROM corner_observations o "
                "JOIN laps l ON l.lap_pk = o.lap_pk WHERE l.role='reference'"
            )
        }
        self_fps = {
            r["config_fingerprint"]
            for r in db.conn.execute(
                "SELECT o.config_fingerprint FROM corner_observations o "
                "JOIN laps l ON l.lap_pk = o.lap_pk WHERE l.role='self'"
            )
        }
    assert ref_fps == {config_fingerprint(DriverDNAConfig())}
    assert self_fps == {config_fingerprint(config)}
    assert ref_fps != self_fps
