"""Crib-constraint engine: test whole cipher families against the 24 known letters.

Every sweep in phases 1-7 guessed a fully specified (transposition, key) pair,
decrypted all 97 letters and scored the result. This module works the other
way round. Each confirmed crib letter fixes the key *value* at one position
(for a given cipher family), so a family is only viable if some parameter
choice reproduces all 24 values. Checking that is exact, cheap, and covers
the whole family instead of a hand-picked sample.

Tests (each returns the parameter sets that survive):

- ``ciphertext_autokey`` / ``plaintext_autokey``: key_i = letter at i - lag, plus a constant.
- ``linear_key``: key_i = a*i + b (progressive / arithmetic keys).
- ``digit_key``: Gronsfeld / Gromark-style keys limited to 0-9 on a keyed alphabet.
- ``running_key_scan``: key_i = source_text[offset + i] (+ constant) over a sculpture corpus.
- ``columnar_period_scan``: periodic key composed with every columnar transposition of a
  given width, in both layer orders.
- ``geometry_period_scan``: the same, over the 24-column geometric permutations
  the phase 6-7 sweeps used.

Read "no survivors" as "this family, with these parameter ranges, cannot
produce the confirmed cribs". That is stronger than a null sweep, which
only says the sampled keys were wrong. Each test also reports how many
constraints it actually applied, so weak cases (a lag or period where
only one or two crib pairs interact) are visible rather than counted as
eliminations.

The code lives in sibling ``crib_*`` modules by test family; this module re-exports it, keeps
the suite runner, and forwards patched names to those modules.
"""

from __future__ import annotations

import itertools  # noqa: F401
import json
import logging
import os
import random  # noqa: F401
import threading
from collections.abc import Callable, Iterable  # noqa: F401
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np  # noqa: F401

from . import crib_core, crib_dictionary, crib_keystream, crib_running_key, crib_transposition
from ._facade import forward_patches
from .crib_core import (  # noqa: F401
    STANDARD,
    KeyFn,
    _offset_consistent,
    crib_letters,
    families,
    key_values,
    keyed_alphabet,
    monoalphabetic_conflicts,
)
from .crib_dictionary import (
    KRYPTOS_VOCABULARY,
    dictionary_source,
    dictionary_words,
    keyword_alphabet_scan,
    quagmire4_dictionary_scan,
    quagmire4_scan,
)
from .crib_keystream import (  # noqa: F401
    _solvable_mod_prime,
    ciphertext_autokey,
    digit_key,
    double_periodic_consistency,
    linear_key,
    plaintext_autokey,
    progressive_key,
)
from .crib_running_key import _best_alignment, running_key_scan, sculpture_corpus  # noqa: F401
from .crib_transposition import (  # noqa: F401
    _columnar_pt_to_ct,
    _LazyLabels,
    _min_violations,
    _period_survivors,
    _scan_mappings,
    columnar_period_scan,
    geometry_period_scan,
    tolerance_study,
)
from .keystream_validator import K4_CRIBS  # noqa: F401
from .physical_grid import K4  # noqa: F401

logger = logging.getLogger(__name__)


DEFAULT_ARTIFACT_PATH = "K4_CRIB_CONSTRAINTS_NULL.json"

DIGIT_KEYWORDS = [
    "KRYPTOS", "PALIMPSEST", "ABSCISSA", "BERLIN", "CLOCK", "SHADOW", "SANBORN", "SCHEIDT",
    "LODESTONE", "COMPASS", "WELTZEITUHR", "URANIA", "LANGLEY", "NORTHEAST", "LAYERTWO",
]  # fmt: skip


def _summarize_scan(scan: dict[str, Any]) -> dict[str, Any]:
    """Collapse to total survivors per model/family/period so the artifact stays small."""
    out: dict[str, Any] = {}
    for model in ("sub_then_trans", "trans_then_sub"):
        out[model] = {
            fam: {p: v["survivors"] for p, v in per.items() if v["survivors"]} for fam, per in scan[model].items()
        }
    return out


def _structural_summary() -> dict[str, Any]:
    """Cheap exact checks from :mod:`kryptos.k4.structural_checks` (a few seconds in total)."""
    from . import structural_checks as sc

    rot = sc.double_rotation_period_scan()
    auto = sc.transposition_autokey_scan(widths=range(2, 8))
    return {
        "output_alphabet": sc.output_alphabet_eliminations(),
        "null_gap_periodic": {f: len(v) for f, v in sc.null_gap_periodic().items()},
        "hill": sc.hill_consistency(),
        "double_rotation": {
            "mappings": rot["mappings"],
            **{
                m: {f: sum(v["survivors"] for v in per.values()) for f, per in rot[m].items()}
                for m in ("sub_then_trans", "trans_then_sub")
            },
        },
        "transposition_autokey": {
            w: {f: v["survivors"] for f, v in r.items() if f != "permutations"} for w, r in auto.items()
        },
        "chaocipher": sc.chaocipher_scan(KRYPTOS_VOCABULARY),
    }


def _summarize_keywords(scan: dict[str, Any]) -> dict[str, Any]:
    """Keep only periods with survivors so the suite artifact stays small."""
    out: dict[str, Any] = {"alphabets": scan["alphabets"]}
    for name in ("quagmire1", "quagmire2", "quagmire3"):
        if name in scan:
            out[name] = {p: v for p, v in scan[name].items() if v["survivors"]}
    return out


def run_crib_constraint_suite(
    widths: Iterable[int] = range(2, 10),
    artifact_path: str | Path | None = DEFAULT_ARTIFACT_PATH,
) -> dict[str, Any]:
    """Run every test, write one artifact, return the summary."""
    ts = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    widths = list(widths)
    columnar = columnar_period_scan(widths=widths)
    geometry = geometry_period_scan()
    dict_source, dict_words = dictionary_source()
    summary: dict[str, Any] = {
        "status": "complete",
        "timestamp": ts,
        "ciphertext_autokey": ciphertext_autokey(),
        "plaintext_autokey": plaintext_autokey(),
        "linear_key": linear_key(),
        "progressive_key": progressive_key(),
        "digit_key": digit_key(DIGIT_KEYWORDS),
        "running_key": running_key_scan(sculpture_corpus()),
        "columnar_period": {w: {"permutations": r["permutations"], **_summarize_scan(r)} for w, r in columnar.items()},
        "geometry_period": {"mappings": geometry["mappings"], **_summarize_scan(geometry)},
        "keyword_alphabets": _summarize_keywords(keyword_alphabet_scan(dict_words)),
        "structural": _structural_summary(),
        "run_params": {
            "widths": widths,
            "periods": [1, 26],
            "dictionary_source": dict_source,
            "dictionary_words": len(dict_words),
        },
    }
    if artifact_path:
        # Write-then-rename so a reader never sees a half-written artifact.
        path = Path(artifact_path)
        tmp = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
        tmp.write_text(json.dumps(summary, indent=2, default=str))
        os.replace(tmp, path)
    from .run_store import save_run

    save_run(summary)
    return summary


__all__ = [
    "quagmire4_dictionary_scan",
    "tolerance_study",
    "quagmire4_scan",
    "double_periodic_consistency",
    "ciphertext_autokey",
    "columnar_period_scan",
    "crib_letters",
    "dictionary_source",
    "dictionary_words",
    "digit_key",
    "families",
    "geometry_period_scan",
    "key_values",
    "keyword_alphabet_scan",
    "keyed_alphabet",
    "linear_key",
    "monoalphabetic_conflicts",
    "plaintext_autokey",
    "progressive_key",
    "run_crib_constraint_suite",
    "running_key_scan",
    "sculpture_corpus",
]

forward_patches(globals(), crib_core, crib_dictionary, crib_keystream, crib_running_key, crib_transposition)
