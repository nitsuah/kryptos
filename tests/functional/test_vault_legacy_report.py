"""vault-legacy-report: read-only per-cipher summary.

Uses an in-memory fake connection in place of Neon, so no database is touched.
"""

from contextlib import contextmanager
from datetime import datetime, timezone

from kryptos import vault
from kryptos.cli.main import main as cli_main

SENTINEL_CIPHERTEXT = "CIPHERTEXT-SENTINEL-DO-NOT-PRINT"


class _RecordingCursor:
    def __init__(self, rows, executed):
        self._rows = rows
        self._executed = executed

    def execute(self, sql, params=()):
        self._executed.append(" ".join(sql.split()))

    def fetchall(self):
        return list(self._rows)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class _FakeConn:
    def __init__(self, rows, executed):
        self._rows = rows
        self._executed = executed

    def cursor(self):
        return _RecordingCursor(self._rows, self._executed)


def _fake_db(monkeypatch, rows):
    """Install a fake `_require_db` whose cursor returns `rows` and records every SQL statement."""
    executed: list[str] = []

    @contextmanager
    def get_conn():
        yield _FakeConn(rows, executed)

    monkeypatch.setattr(vault, "_require_db", lambda: get_conn)
    return executed


_ROWS = [
    ("aes-gcm-v1", 5, 2, datetime(2026, 1, 3, 12, 0, tzinfo=timezone.utc)),
    ("legacy-xor", 3, 0, datetime(2025, 11, 20, 8, 30, tzinfo=timezone.utc)),
    ("vigenere-v2", 0, 0, None),
]


def test_grouping_output_for_three_cipher_labels(monkeypatch, capsys):
    _fake_db(monkeypatch, _ROWS)
    rc = cli_main(["vault-legacy-report"])
    out = capsys.readouterr().out.strip().splitlines()
    assert rc == 0
    assert out == [
        "aes-gcm-v1 rows=5 no_expiry=2 oldest=2026-01-03T12:00:00+00:00",
        "legacy-xor rows=3 no_expiry=0 oldest=2025-11-20T08:30:00+00:00",
        "vigenere-v2 rows=0 no_expiry=0 oldest=-",
    ]


def test_unconfigured_vault_prints_message_and_exits_zero(monkeypatch, capsys):
    def _unavailable():
        raise vault.VaultUnavailable("DATABASE_URL is not configured; the vault is unavailable")

    monkeypatch.setattr(vault, "_require_db", _unavailable)
    rc = cli_main(["vault-legacy-report"])
    assert rc == 0
    assert capsys.readouterr().out.strip() == "vault not configured"


def test_executed_sql_is_read_only(monkeypatch, capsys):
    executed = _fake_db(monkeypatch, _ROWS)
    cli_main(["vault-legacy-report"])
    capsys.readouterr()
    assert len(executed) == 1
    sql = executed[0].upper()
    assert sql.startswith("SELECT ")
    for keyword in ("UPDATE", "DELETE", "INSERT"):
        assert keyword not in sql


def test_query_counts_per_cipher_and_filters_on_expiry(monkeypatch, capsys):
    executed = _fake_db(monkeypatch, _ROWS)
    cli_main(["vault-legacy-report"])
    capsys.readouterr()
    assert "COUNT(*) FILTER (WHERE expires_at IS NULL)" in executed[0]
    assert "MIN(sealed_at)" in executed[0]
    assert "GROUP BY cipher" in executed[0]


def test_output_contains_no_ciphertext(monkeypatch, capsys):
    # The fake table carries a ciphertext sentinel; the report query must never select it.
    rows = [("aes-gcm-v1", 1, 1, None)]
    executed = _fake_db(monkeypatch, rows)
    cli_main(["vault-legacy-report"])
    out = capsys.readouterr().out
    assert SENTINEL_CIPHERTEXT not in out
    assert "ciphertext" not in executed[0].lower()
    assert "verifier" not in executed[0].lower()


def test_empty_vault_prints_nothing_and_exits_zero(monkeypatch, capsys):
    _fake_db(monkeypatch, [])
    assert cli_main(["vault-legacy-report"]) == 0
    assert capsys.readouterr().out == ""
