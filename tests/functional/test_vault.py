"""Vault tests: cipher round-trip, seal/unseal/peek flow, and HTTP error mapping.

A small in-memory fake stands in for the Neon ``vault_payloads`` table so the
real seal -> unseal -> peek logic (including expiry, exhaustion, wrong-key, and
the atomic read-decrement) is exercised without Postgres.
"""

import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from kryptos import vault
from kryptos.api.app import create_app
from kryptos.ciphers import vigenere_decrypt, vigenere_encrypt
from kryptos.rag.index import ArtifactIndex

pytestmark = pytest.mark.slow


# --- Cipher round-trip --------------------------------------------------------


def test_vigenere_encrypt_decrypt_roundtrip():
    plain = "MEET AT THE BERLIN CLOCK"
    ct = vigenere_encrypt(plain, "PALIMPSEST", preserve_non_alpha=True)
    assert ct != plain
    assert vigenere_decrypt(ct, "PALIMPSEST", preserve_non_alpha=True) == plain


# --- Fake DB ------------------------------------------------------------------


class _FakeCursor:
    def __init__(self, store):
        self._store = store
        self._result = None

    def execute(self, sql, params=()):
        s = " ".join(sql.split())
        if s.startswith("INSERT INTO vault_payloads"):
            token, cipher, ciphertext, verifier, max_reads, expires_at = params
            self._store[token] = {
                "cipher": cipher,
                "ciphertext": ciphertext,
                "verifier": verifier,
                "max_reads": max_reads,
                "reads_used": 0,
                "failed_attempts": 0,
                "last_failed_at": None,
                "sealed_at": datetime.now(timezone.utc),
                "expires_at": expires_at,
            }
            self._result = None
        elif s.startswith("SELECT cipher, max_reads, reads_used"):  # peek
            row = self._store.get(params[0])
            self._result = (
                (
                    row["cipher"],
                    row["max_reads"],
                    row["reads_used"],
                    row["sealed_at"],
                    row["expires_at"],
                    row["failed_attempts"],
                    row["last_failed_at"],
                )
                if row
                else None
            )
        elif s.startswith("SELECT cipher, ciphertext, verifier"):  # unseal load
            row = self._store.get(params[0])
            self._result = (
                (
                    row["cipher"],
                    row["ciphertext"],
                    row["verifier"],
                    row["max_reads"],
                    row["reads_used"],
                    row["expires_at"],
                )
                if row
                else None
            )
        elif s.startswith("UPDATE vault_payloads SET failed_attempts"):
            cap, now, token, _cap, cutoff = params
            row = self._store.get(token)
            unlocked = row and (
                row["failed_attempts"] < cap or row["last_failed_at"] is None or row["last_failed_at"] <= cutoff
            )
            if unlocked:
                row["failed_attempts"] = 1 if row["failed_attempts"] >= cap else row["failed_attempts"] + 1
                row["last_failed_at"] = now
                self._result = (row["failed_attempts"],)
            else:
                self._result = None
        elif s.startswith("UPDATE vault_payloads SET cipher"):  # legacy row upgrade
            cipher, ciphertext, token = params
            row = self._store[token]
            row["cipher"], row["ciphertext"], row["verifier"] = cipher, ciphertext, None
            self._result = None
        elif s.startswith("UPDATE vault_payloads SET reads_used"):
            row = self._store.get(params[0])
            if row and row["reads_used"] < row["max_reads"]:
                row["reads_used"] += 1
                row["failed_attempts"] = 0
                row["last_failed_at"] = None
                self._result = (row["reads_used"],)
            else:
                self._result = None
        else:  # pragma: no cover - unexpected SQL
            raise AssertionError(f"Unexpected SQL: {s}")

    def fetchone(self):
        return self._result

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class _FakeConn:
    def __init__(self, store):
        self._store = store

    def cursor(self):
        return _FakeCursor(self._store)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


@pytest.fixture
def fake_vault(monkeypatch):
    store: dict = {}

    @contextmanager
    def _get_conn():
        yield _FakeConn(store)

    monkeypatch.setattr(vault, "_require_db", lambda: _get_conn)
    return store


# --- Module-level flow --------------------------------------------------------


def test_seal_then_unseal_roundtrip(fake_vault):
    sealed = vault.seal("ATTACK AT DAWN", "KRYPTOS", ttl_seconds=3600, max_reads=2)
    token = sealed["token"]
    assert sealed["cipher"] == vault.CIPHER_LABEL
    assert sealed["max_reads"] == 2

    opened = vault.unseal(token, "KRYPTOS")
    assert opened["plaintext"] == "ATTACK AT DAWN"
    assert opened["reads_remaining"] == 1


def test_wrong_key_does_not_consume_read(fake_vault):
    token = vault.seal("SECRET", "RIGHTKEY", max_reads=1)["token"]
    with pytest.raises(vault.VaultWrongKey):
        vault.unseal(token, "WRONGKEY")
    # Read was not burned: the correct key still works.
    assert vault.unseal(token, "RIGHTKEY")["plaintext"] == "SECRET"


def test_exhausted_after_max_reads(fake_vault):
    token = vault.seal("ONESHOT", "KEY", max_reads=1)["token"]
    assert vault.unseal(token, "KEY")["reads_remaining"] == 0
    with pytest.raises(vault.VaultGone):
        vault.unseal(token, "KEY")


def test_expired_payload_is_gone(fake_vault):
    token = vault.seal("OLD", "KEY", ttl_seconds=3600)["token"]
    fake_vault[token]["expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)
    with pytest.raises(vault.VaultGone):
        vault.unseal(token, "KEY")


def test_peek_reports_status(fake_vault):
    token = vault.seal("HELLO", "KEY", max_reads=1)["token"]
    meta = vault.peek(token)
    assert meta["status"] == "sealed"
    assert meta["reads_remaining"] == 1
    vault.unseal(token, "KEY")
    assert vault.peek(token)["status"] == "exhausted"


def test_unknown_token_not_found(fake_vault):
    with pytest.raises(vault.VaultNotFound):
        vault.peek("00000000-0000-0000-0000-000000000000")


def test_seal_requires_database(monkeypatch):
    monkeypatch.setattr(vault, "vault_enabled", lambda: False)
    with pytest.raises(vault.VaultUnavailable):
        vault.seal("X", "KEY")


# --- HTTP layer ---------------------------------------------------------------


def _client(tmp_path):
    return TestClient(create_app(index=ArtifactIndex(index_dir=tmp_path / "index")))


def test_http_seal_unseal_peek(fake_vault, tmp_path):
    client = _client(tmp_path)

    resp = client.post(
        "/api/vault/seal",
        json={"plaintext": "BERLIN CLOCK", "key": "ABSCISSA", "ttl_seconds": 600, "max_reads": 1},
    )
    assert resp.status_code == 200
    token = resp.json()["token"]

    meta = client.get(f"/api/vault/{token}")
    assert meta.status_code == 200
    assert meta.json()["status"] == "sealed"

    opened = client.post("/api/vault/unseal", json={"token": token, "key": "ABSCISSA"})
    assert opened.status_code == 200
    assert opened.json()["plaintext"] == "BERLIN CLOCK"

    # Second unseal -> 410 Gone (max_reads exhausted).
    again = client.post("/api/vault/unseal", json={"token": token, "key": "ABSCISSA"})
    assert again.status_code == 410


def test_http_wrong_key_403(fake_vault, tmp_path):
    client = _client(tmp_path)
    token = client.post("/api/vault/seal", json={"plaintext": "X", "key": "RIGHT"}).json()["token"]
    resp = client.post("/api/vault/unseal", json={"token": token, "key": "WRONG"})
    assert resp.status_code == 403


def test_http_unknown_token_404(fake_vault, tmp_path):
    client = _client(tmp_path)
    resp = client.get("/api/vault/11111111-1111-1111-1111-111111111111")
    assert resp.status_code == 404


def test_http_unavailable_503(monkeypatch, tmp_path):
    monkeypatch.setattr(vault, "vault_enabled", lambda: False)
    client = _client(tmp_path)
    resp = client.post("/api/vault/seal", json={"plaintext": "X", "key": "K"})
    assert resp.status_code == 503


# --- Verifier, attempt limits, size caps -------------------------------------


def _insert_legacy_row(store, plaintext, key, verifier, max_reads=2):
    """Insert a row exactly as pre-hardening versions stored it (Vigenere + verifier)."""
    token = str(uuid.uuid4())
    store[token] = {
        "cipher": "vigenere-keyed",
        "ciphertext": vigenere_encrypt(plaintext, key, preserve_non_alpha=True),
        "verifier": verifier,
        "max_reads": max_reads,
        "reads_used": 0,
        "failed_attempts": 0,
        "last_failed_at": None,
        "sealed_at": datetime.now(timezone.utc),
        "expires_at": None,
    }
    return token


def test_new_rows_use_authenticated_encryption_and_store_no_plaintext_verifier(fake_vault):
    # GHSA-x5q8-wp3w-f5h6 (vault crypto hardening)
    token = vault.seal("SAME TEXT", "KEY")["token"]
    row = fake_vault[token]
    assert row["cipher"] == vault.CIPHER_LABEL == "aes256gcm-scrypt-v1"
    assert row["verifier"] is None
    assert "SAME TEXT" not in row["ciphertext"]
    assert row["ciphertext"] != vigenere_encrypt("SAME TEXT", "KEY", preserve_non_alpha=True)


def test_same_plaintext_encrypts_differently_each_time(fake_vault):
    a = vault.seal("SAME TEXT", "KEY")["token"]
    b = vault.seal("SAME TEXT", "KEY")["token"]
    assert fake_vault[a]["ciphertext"] != fake_vault[b]["ciphertext"]  # random salt and nonce


def test_tampered_ciphertext_is_rejected(fake_vault):
    token = vault.seal("SECRET", "KEY", max_reads=2)["token"]
    ct = fake_vault[token]["ciphertext"]
    fake_vault[token]["ciphertext"] = ct[:-4] + ("AAAA" if not ct.endswith("AAAA") else "BBBB")
    with pytest.raises(vault.VaultWrongKey):
        vault.unseal(token, "KEY")
    assert fake_vault[token]["reads_used"] == 0


def test_ciphertext_is_bound_to_its_token(fake_vault):
    first = vault.seal("SECRET", "KEY")["token"]
    second = vault.seal("OTHER", "KEY")["token"]
    fake_vault[second]["ciphertext"] = fake_vault[first]["ciphertext"]
    with pytest.raises(vault.VaultWrongKey):
        vault.unseal(second, "KEY")


def test_passphrase_may_contain_any_characters(fake_vault):
    token = vault.seal("SECRET", "correct horse 1234 battery!")["token"]
    assert vault.unseal(token, "correct horse 1234 battery!")["plaintext"] == "SECRET"


def test_legacy_sha256_row_still_unseals_and_is_migrated(fake_vault):
    # GHSA-x5q8-wp3w-f5h6: existing Vigenere rows keep working and are re-encrypted on first good unseal.
    import hashlib

    token = _insert_legacy_row(fake_vault, "OLD ROW", "KEY", hashlib.sha256(b"OLD ROW").hexdigest()[:16])
    with pytest.raises(vault.VaultWrongKey):
        vault.unseal(token, "OTHER")
    assert fake_vault[token]["cipher"] == "vigenere-keyed"  # a wrong key must not migrate anything
    assert vault.unseal(token, "KEY")["plaintext"] == "OLD ROW"
    assert fake_vault[token]["cipher"] == vault.MIGRATED_CIPHER_LABEL
    assert fake_vault[token]["verifier"] is None
    assert vault.unseal(token, "KEY")["plaintext"] == "OLD ROW"  # second read uses the new format


def test_legacy_scrypt_verifier_row_is_migrated(fake_vault):
    token = _insert_legacy_row(fake_vault, "OLD ROW", "KEY", vault._verifier("OLD ROW"))
    assert vault.unseal(token, "KEY")["plaintext"] == "OLD ROW"
    assert fake_vault[token]["cipher"] == vault.MIGRATED_CIPHER_LABEL
    assert vault.unseal(token, "KEY")["plaintext"] == "OLD ROW"


def test_migrated_legacy_row_keeps_legacy_key_equivalence(fake_vault):
    # The old cipher treated "Key", "KEY" and "k-e-y" as the same key. Migration must not
    # pin the row to whichever spelling unsealed it first.
    token = _insert_legacy_row(fake_vault, "OLD ROW", "Key", vault._verifier("OLD ROW"), max_reads=4)
    assert vault.unseal(token, "KEY")["plaintext"] == "OLD ROW"
    assert fake_vault[token]["cipher"] == vault.MIGRATED_CIPHER_LABEL
    assert vault.unseal(token, "Key")["plaintext"] == "OLD ROW"
    assert vault.unseal(token, "k-e-y")["plaintext"] == "OLD ROW"
    with pytest.raises(vault.VaultWrongKey):
        vault.unseal(token, "OTHER")


def test_new_rows_keep_exact_passphrase_semantics(fake_vault):
    token = vault.seal("SECRET", "Key", max_reads=2)["token"]
    with pytest.raises(vault.VaultWrongKey):
        vault.unseal(token, "KEY")
    assert vault.unseal(token, "Key")["plaintext"] == "SECRET"


def test_token_is_normalised_to_canonical_uuid(fake_vault):
    token = vault.seal("SECRET", "RIGHTKEY", max_reads=2)["token"]
    assert vault.peek(token.upper())["token"] == token
    assert vault.unseal(token.upper(), "RIGHTKEY")["plaintext"] == "SECRET"


def test_uppercase_token_migration_binds_the_canonical_token(fake_vault):
    token = _insert_legacy_row(fake_vault, "OLD ROW", "KEY", vault._verifier("OLD ROW"), max_reads=3)
    assert vault.unseal(token.upper(), "KEY")["plaintext"] == "OLD ROW"
    assert vault.unseal(token, "KEY")["plaintext"] == "OLD ROW"


@pytest.mark.parametrize("bad", ["not-a-uuid", "", "1234"])
def test_non_uuid_token_is_not_found(fake_vault, bad):
    with pytest.raises(vault.VaultNotFound):
        vault.unseal(bad, "RIGHTKEY")
    with pytest.raises(vault.VaultNotFound):
        vault.peek(bad)


def test_legacy_row_without_verifier_is_never_migrated(fake_vault):
    # Without a verifier a wrong key cannot be detected, so re-encrypting would store garbage.
    token = _insert_legacy_row(fake_vault, "OLD ROW", "KEY", None)
    vault.unseal(token, "KEY")
    assert fake_vault[token]["cipher"] == "vigenere-keyed"


def test_payload_locks_after_failed_attempts(fake_vault):
    token = vault.seal("SECRET", "RIGHTKEY")["token"]
    for _ in range(vault.MAX_FAILED_ATTEMPTS):
        with pytest.raises(vault.VaultWrongKey):
            vault.unseal(token, "WRONGKEY")
    # Even the right key is refused once locked.
    with pytest.raises(vault.VaultGone):
        vault.unseal(token, "RIGHTKEY")
    assert vault.peek(token)["status"] == "locked"


def test_successful_unseal_resets_failed_attempts(fake_vault):
    token = vault.seal("SECRET", "RIGHTKEY", max_reads=3)["token"]
    for _ in range(vault.MAX_FAILED_ATTEMPTS - 1):
        with pytest.raises(vault.VaultWrongKey):
            vault.unseal(token, "WRONGKEY")
    assert vault.unseal(token, "RIGHTKEY")["plaintext"] == "SECRET"
    assert fake_vault[token]["failed_attempts"] == 0


def test_plaintext_and_key_length_caps(fake_vault, tmp_path):
    with pytest.raises(ValueError):
        vault.seal("A" * (vault.MAX_PLAINTEXT_CHARS + 1), "KEY")
    client = _client(tmp_path)
    too_long = client.post("/api/vault/seal", json={"plaintext": "A" * (vault.MAX_PLAINTEXT_CHARS + 1), "key": "K"})
    assert too_long.status_code == 422
    long_key = client.post("/api/vault/seal", json={"plaintext": "X", "key": "K" * (vault.MAX_KEY_CHARS + 1)})
    assert long_key.status_code == 422


def test_lock_clears_after_cooldown(fake_vault):
    token = vault.seal("SECRET", "RIGHTKEY")["token"]
    for _ in range(vault.MAX_FAILED_ATTEMPTS):
        with pytest.raises(vault.VaultWrongKey):
            vault.unseal(token, "WRONGKEY")
    with pytest.raises(vault.VaultGone):
        vault.unseal(token, "RIGHTKEY")
    # Time passes: the last failure is older than the cooldown.
    fake_vault[token]["last_failed_at"] = datetime.now(timezone.utc) - vault.lock_cooldown() - timedelta(seconds=1)
    assert vault.peek(token)["status"] == "sealed"
    assert vault.unseal(token, "RIGHTKEY")["plaintext"] == "SECRET"


def test_lock_cooldown_is_configurable(monkeypatch):
    monkeypatch.setenv("KRYPTOS_VAULT_LOCK_HOURS", "6")
    assert vault.lock_cooldown() == timedelta(hours=6)
    monkeypatch.setenv("KRYPTOS_VAULT_LOCK_HOURS", "junk")
    assert vault.lock_cooldown() == timedelta(hours=vault.DEFAULT_LOCK_HOURS)


def test_malformed_key_does_not_burn_an_attempt(fake_vault):
    token = vault.seal("SECRET", "RIGHTKEY")["token"]
    for bad in ("", "K" * (vault.MAX_KEY_CHARS + 1)):
        with pytest.raises(ValueError):
            vault.unseal(token, bad)
    assert fake_vault[token]["failed_attempts"] == 0


def test_legacy_row_rejects_keys_the_old_cipher_cannot_use_without_burning_an_attempt(fake_vault):
    token = _insert_legacy_row(fake_vault, "SECRET", "RIGHTKEY", vault._verifier("SECRET"))
    for bad in ("1234", "é" * 3):
        with pytest.raises(ValueError):
            vault.unseal(token, bad)
    assert fake_vault[token]["failed_attempts"] == 0


def test_vault_logs_never_contain_the_token(fake_vault, caplog):
    with caplog.at_level("INFO", logger="kryptos.vault"):
        sealed = vault.seal("ATTACK AT DAWN", "KRYPTOS")
        vault.unseal(sealed["token"], "KRYPTOS")
    assert caplog.records
    assert all(sealed["token"] not in r.getMessage() for r in caplog.records)
    assert any(vault.token_ref(sealed["token"]) in r.getMessage() for r in caplog.records)
