"""`vault-legacy-report` CLI command: read-only per-cipher summary of vault payloads."""

from __future__ import annotations

import argparse

from kryptos import vault


def cmd_vault_legacy_report(args: argparse.Namespace) -> int:
    """Print row counts per cipher label. Read-only; never prints tokens or ciphertext."""
    try:
        groups = vault.legacy_report()
    except vault.VaultUnavailable:
        print("vault not configured")
        return 0
    for group in groups:
        oldest = group["oldest_sealed_at"] or "-"
        print(f"{group['cipher']} rows={group['rows']} no_expiry={group['no_expiry']} oldest={oldest}")
    return 0
