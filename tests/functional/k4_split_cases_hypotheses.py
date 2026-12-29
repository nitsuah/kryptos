"""``hypotheses`` cases for ``test_k4_split_characterization.py``; importing registers them."""

from __future__ import annotations

import random

import numpy as np

from kryptos.k4 import frontier_checks as fc
from kryptos.k4 import hypotheses as hyp
from tests.functional.k4_split_support import PLAIN, _canonical, case

# ── hypotheses ─────────────────────────────────────────────────────────────

HCT = fc.K4
KEYS_2X2 = [[[a, b], [c, 1]] for a in (1, 3, 5) for b in (0, 2, 4) for c in (0, 2, 6)]


def _small_hill(mp):
    mp.setattr(hyp, "invertible_2x2_keys", lambda: KEYS_2X2)


@case
def hyp_simple_ciphers(mp):
    return [
        _canonical(hyp.SimpleSubstitutionHypothesis().generate_candidates(HCT, limit=30)),
        hyp.SimpleSubstitutionHypothesis().generate_candidates(HCT, limit=2),
        _canonical(hyp.VigenereHypothesis(max_key_length=8, explicit_keywords=["berlin"]).generate_candidates(HCT, 40)),
        hyp.VigenereHypothesis()._find_best_keys_for_length(HCT, 7),
        _canonical(hyp.AutokeyHypothesis().generate_candidates(HCT, limit=10)),
        _canonical(hyp.BerlinClockVigenereHypothesis().generate_candidates(HCT, limit=24)),
    ]


@case
def hyp_polygraphic(mp):
    pf = hyp.PlayfairHypothesis()
    return [
        _canonical(pf.generate_candidates(HCT, limit=10)),
        pf._build_playfair_grid("KRYPTOS"),
        pf._playfair_decrypt("JABBA", "BERLIN"),
        _canonical(hyp.FourSquareHypothesis().generate_candidates(HCT, limit=10)),
        _canonical(hyp.BifidHypothesis().generate_candidates(HCT, limit=16)),
        hyp.BifidHypothesis(keyword="CLOCK", periods=[7]).generate_candidates("JABBERWOCKY", limit=1),
    ]


@case
def hyp_hill(mp):
    _small_hill(mp)
    random.seed(31)
    np.random.seed(31)
    genetic = hyp.HillCipher3x3GeneticHypothesis(population_size=12, generations=2).generate_candidates(HCT, limit=3)
    return [hyp.HillCipher2x2Hypothesis().generate_candidates(HCT, limit=4), genetic]


@case
def hyp_transposition(mp):
    h = hyp.BerlinClockTranspositionHypothesis(widths=[5, 6], max_perms=40, prune=False)
    return [
        h.generate_candidates(HCT, limit=6),
        hyp.BerlinClockTranspositionHypothesis().widths,
        hyp.BerlinClockTranspositionHypothesis(widths=[7], max_perms=60).generate_candidates(HCT, limit=3),
    ]


@case
def hyp_composites(mp):
    _small_hill(mp)
    kw = {"transposition_widths": [5], "transposition_limit": 12}
    built = {
        "sub": hyp.SubstitutionThenTranspositionHypothesis(**kw),
        "hill": hyp.HillThenTranspositionHypothesis(hill_candidates=3, **kw),
        "autokey": hyp.AutokeyThenTranspositionHypothesis(autokey_candidates=3, **kw),
        "playfair": hyp.PlayfairThenTranspositionHypothesis(playfair_candidates=3, **kw),
        "vig": hyp.VigenereThenTranspositionHypothesis(vigenere_candidates=3, vigenere_max_key_length=3, **kw),
        "double": hyp.DoubleTranspositionHypothesis(
            stage1_candidates=2, stage2_limit=8, stage1_widths=[5], stage2_widths=[6]
        ),
        "trans_hill": hyp.TranspositionThenHillHypothesis(
            transposition_candidates=2, hill_limit=3, transposition_widths=[5]
        ),
        "vig_hill": hyp.VigenereThenHillHypothesis(vigenere_candidates=2, hill_limit=3, vigenere_max_key_length=2),
    }
    out = {}
    for name, h in built.items():
        cands = h.generate_candidates(PLAIN[:60], limit=4)
        out[name] = [
            type(h.stage1).__name__,
            type(h.stage2).__name__,
            h.stage1_candidates,
            len(cands),
            _canonical(cands),
        ]
    return out


@case
def hyp_patched_globals(mp):
    mp.setattr(
        hyp, "search_columnar", lambda ct, **k: [{"text": "T", "score": 1.0, "cols": k["min_cols"], "perm": [0]}]
    )
    mp.setattr(hyp, "invertible_2x2_keys", lambda: ["k"])
    mp.setattr(hyp, "score_decryptions", lambda ct, keys, limit: [{"key": [[1, 2], [3, 4]], "text": "H", "score": 1.5}])
    mp.setattr(hyp, "genetic_algorithm_hill3x3", lambda ct, **k: [([[1, 0, 0], [0, 1, 0], [0, 0, 1]], 2.5, "G")])
    mp.setattr("kryptos.k4.scoring.combined_plaintext_score", lambda text: float(len(text)))
    return [
        hyp.BerlinClockTranspositionHypothesis(widths=[5]).generate_candidates("ABC"),
        hyp.HillCipher2x2Hypothesis().generate_candidates("ABC"),
        hyp.HillCipher3x3GeneticHypothesis().generate_candidates("ABC"),
        hyp.TranspositionThenHillHypothesis(transposition_widths=[5]).generate_candidates("ABC", limit=2),
        hyp.BerlinClockVigenereHypothesis(hours=[1]).generate_candidates("ABC"),
    ]


@case
def hyp_patched_classes(mp):
    """Replacing a class on the facade must affect the composites that build it."""

    class FakeStage:
        def __init__(self, *a, **k):
            self.kwargs = sorted(k)

        def generate_candidates(self, ciphertext, limit=10):
            return [hyp.Candidate(id="fake", plaintext=ciphertext, key_info={}, score=float(limit))]

    for name in ("BerlinClockTranspositionHypothesis", "HillCipher2x2Hypothesis", "VigenereHypothesis"):
        mp.setattr(hyp, name, FakeStage)
    return [
        hyp.DoubleTranspositionHypothesis().generate_candidates("ABC", limit=2),
        hyp.VigenereThenHillHypothesis(hill_limit=7).generate_candidates("ABC", limit=2),
    ]
